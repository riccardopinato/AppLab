"""Opt-in X10-031 direct APK observation, not an installer or a release gate.

Run from trusted AppLab + SDK on read-only inputs. Supply --policy-sha256
out of band, never from either download. A digest checks bytes, not who
supplied them. Hub provenance and on-device outcomes remain unverified.
"""
import argparse
import hashlib
import json
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import package_build_contract as sdk
import physical_evidence as hub
from x10_signed_release_provenance import ProvenanceGateError, SHA256, assess, digest_file, require


def pinned(path, digest):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 1048576,
            "UNSAFE_INPUT")
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == digest, "PIN_MISMATCH")

    def unique(pairs):
        require(len(dict(pairs)) == len(pairs), "DUPLICATE_KEY")
        return dict(pairs)
    return json.loads(data, object_pairs_hook=unique)


def inspect_profile(path, cert):
    signer, analyzer = sdk.android_build_tool("apksigner"), shutil.which("apkanalyzer")
    require(signer and analyzer, "SDK_REQUIRED")
    report = sdk.run_text([signer, "verify", "--verbose", "--print-certs", str(path)])
    digests = re.findall(r"^Signer #\d+ certificate SHA-256 digest: ([\da-fA-F:]+)$", report, re.M)
    require(re.findall(r"^Number of signers: (\d+)$", report, re.M) == ["1"]
            and [d.replace(":", "").lower() for d in digests] == [cert]
            and re.search(r"^Signer #1 certificate DN: .+", report, re.M)
            and not re.search(r"Android\s+Debug", report, re.I), "SIGNER_PROFILE")
    require(sdk.run_text([analyzer, "manifest", "debuggable", str(path)]) == "false", "DEBUG_OR_UNKNOWN")
    raw = sdk.run_text([analyzer, "manifest", "print", str(path)])
    require(0 < len(raw) <= 4194304 and "<!DOCTYPE" not in raw and "<!ENTITY" not in raw, "MANIFEST_UNAVAILABLE")
    doc = ET.fromstring(raw)
    app, = doc.findall("application")
    ns = "{http://schemas.android.com/apk/res/android}"
    require(doc.tag == "manifest" and not doc.get("split") and not doc.findall("uses-split")
            and doc.get(ns + "isFeatureSplit", "false") == "false"
            and not any(node.get(ns + "requiredSplitTypes") for node in (doc, app))
            and all(app.get(ns + k, "false") == "false"
                    for k in ("debuggable", "testOnly", "isSplitRequired")), "UNSUPPORTED_APK")


def check_receipt(root, anchor, old, new):
    record = pinned(root / "physical.json", anchor["sha256"])
    hub.validate_record_structure(record)
    att = record["attestation"]
    require("verification" not in record and record["result"] == "PASS"
            and record["scenario"]["id"] == "upgrade_preserve_data"
            and record["source"] == dict(repository=new["repository"], resolved_sha=new["source_sha"])
            and record["artifact"] == dict(sha256=new["artifacts"][0]["sha256"], **{
                k: new[k] for k in ("version_code", "version_name", "package_id")})
            and att["workflow_repository"] == "riccardopinato/AppLab"
            and re.fullmatch(r"[1-9][0-9]*", att["workflow_run_attempt"])
            and re.fullmatch(r"[1-9][0-9]*", att["workflow_run_id"])
            and att["trusted_applab_sha"] != "0" * 40
            and all(att[k] == anchor[k] for k in
                    ("workflow_run_id", "workflow_run_attempt", "trusted_applab_sha")), "HUB_BINDING")
    ref, = (r for r in record["evidence_refs"] if r["kind"] == "report")
    claim = pinned(root / "upgrade.json", ref["sha256"])
    require(claim["previous_sha256"] == old["artifacts"][0]["sha256"]
            and claim["candidate_sha256"] == new["artifacts"][0]["sha256"]
            and claim["delivery_lane"] == "DIRECT_APK"
            and claim["installed"] == {k: old[k] for k in
                                       ("package_id", "version_code", "signing_cert_sha256")}
            and claim["operation"] == "adb install -r"
            and all(claim[k] is False for k in ("uninstalled", "resigned", "data_cleared"))
            and claim["migrations_passed"] is True and claim["restart_offline_readback"] is True,
            "UNBOUND_OR_UNSAFE_UPGRADE")
    for before, after in (("backup", "backup_readback"), ("sentinel_before", "sentinel_after")):
        require(SHA256.fullmatch(claim[before]) and claim[before] != "0" * 64
                and claim[before] == claim[after], "DATA_NOT_PRESERVED")


def observe(root, pin):
    policy = pinned(root / "policy.json", pin)
    cert = policy["signing_cert_sha256"]
    require(policy["delivery_lane"] == "DIRECT_APK" and policy["key_role"] == "PERMANENT_DIRECT"
            and policy["release_hold"] is False and policy["lineage"] == [cert]
            and cert != "0" * 64, "HOLD_OR_UNSUPPORTED_LANE")
    pair = []
    for side in ("previous", "candidate"):
        folder, request = root / side, policy[side]
        require(not folder.is_symlink(), "UNSAFE_ROOT")
        contract = pinned(folder / "contract.json", request["contract_sha256"])
        item, = request["artifacts"]
        require(type(request["schema_version"]) is int and item["kind"] == "APK"
                and item["relative_path"] == "app.apk"
                and request["repository"] == policy["repository"] and request["package_id"] == policy["package_id"]
                and request["expected_signing_cert_sha256"] == cert
                and request["source_sha"] != "0" * 40 and request["trusted_applab_sha"] != "0" * 40
                and re.fullmatch(r"[1-9][0-9]{0,9}", request["version_code"])
                and int(request["version_code"]) <= 2100000000, "INVALID_DIRECT_IDENTITY")
        proof = assess(request, contract, artifact_root=folder,
                       apk_identity=sdk.apk_identity, apk_signing=sdk.apk_signing)
        path = folder / "app.apk"
        inspect_profile(path, cert)
        require(digest_file(path) == item["sha256"], "ARTIFACT_CHANGED")
        pair.append(proof)
    old, new = pair
    a, b = old["artifacts"][0], new["artifacts"][0]
    require(old["repository"] == new["repository"] and old["package_id"] == new["package_id"]
            and a["abi"] == b["abi"] and a["sha256"] != b["sha256"]
            and a["artifact_url"] != b["artifact_url"]
            and int(old["version_code"]) < int(new["version_code"]), "INCOMPATIBLE_PAIR")
    if "hub" in policy:
        check_receipt(root, policy["hub"], old, new)
    return dict(previous=old, candidate=new, policy_sha256=pin, state="PAIR_MATCH_ONLY",
                receipt="BOUND_CLAIM_ONLY" if "hub" in policy else "NOT_VERIFIED")


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--policy-sha256", required=True)
    args = cli.parse_args(argv)
    result = dict(authority="OBSERVATION_ONLY", delivery_authorized=False, store_ready=False,
                  physical_device_verified=False, data_retention_verified=False,
                  independent_provenance_verified=False)
    try:
        result.update(observe(args.root.resolve(strict=True), args.policy_sha256))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, ET.ParseError, RecursionError) as exc:
        result.update(state="BLOCKED", reason=str(exc) if isinstance(exc, ProvenanceGateError)
                      else "INVALID_OR_MISSING_INPUT")
    print(json.dumps(result, sort_keys=True))
    return 2 if result["state"] == "BLOCKED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
