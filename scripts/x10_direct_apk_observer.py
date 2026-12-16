"""Opt-in X10-031 direct APK observation, not an installer or a release gate.

Run from trusted AppLab + SDK on read-only inputs. Supply --policy-sha256
out of band, never from either download. A digest checks bytes, not who
supplied them. Optional --hub-artifact-id checks an unmodified hub.zip
against live GitHub metadata (read-only GITHUB_TOKEN) via the existing hub.
Even a matched archive does not prove the operator's on-device outcomes.
"""
import argparse
import hashlib
import io
import json
import math
import os
import re
import shutil
import urllib.request
import xml.etree.ElementTree as ET
from http.client import HTTPException
from pathlib import Path
from zipfile import BadZipFile, ZipFile
from zlib import error as ZlibError

import package_build_contract as sdk
import physical_evidence as hub
from x10_signed_release_provenance import ProvenanceGateError, SHA256, assess, digest_file, require


# Pin the AppLab identity as well as its name; an unrelated fork is not the Hub.
HUB_REPO_ID = 1382433587
JSON_LIMIT = 1048576


def pinned(path, digest):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= JSON_LIMIT,
            "UNSAFE_INPUT")
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == digest, "PIN_MISMATCH")

    return strict_object(data)


def strict_object(data):
    require(len(data) <= JSON_LIMIT, "JSON_TOO_LARGE")

    def unique(pairs):
        require(len(dict(pairs)) == len(pairs), "DUPLICATE_KEY")
        return dict(pairs)
    def finite(text):
        value = float(text)
        require(math.isfinite(value), "NONFINITE_NUMBER")
        return value
    obj = json.loads(data.decode("utf-8"), object_pairs_hook=unique, parse_constant=finite, parse_float=finite)
    require(isinstance(obj, dict), "OBJECT_REQUIRED")
    return obj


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


def canonical_record(record):
    # Rebuild with the existing Hub constructor to check record_id, capture,
    # normalized fields and the operator-only integrity declaration, not just a self-hash.
    d, s, a = record["device"], record["scenario"], record["attestation"]
    rebuilt = hub.make_record(
        **record["source"], artifact_sha256=record["artifact"]["sha256"],
        **{k: record["artifact"][k] for k in ("package_id", "version_code", "version_name")},
        device_manufacturer=d["manufacturer"], device_model=d["model"], os_name="Android",
        os_version=d["os_version"], os_build=d["os_build"], scenario_id=s["id"], scenario_title=s["title"],
        **{k: s[k] for k in ("capabilities", "preconditions", "steps", "expected_result", "observed_result")},
        result=record["result"], actor=record["capture"]["operator"], captured_at=record["capture"]["captured_at"],
        evidence_refs=record["evidence_refs"], **{k: a[k] for k in
            ("workflow_repository", "workflow_run_id", "workflow_run_attempt", "trusted_applab_sha")})
    require(hub.canonical_bytes(record) == hub.canonical_bytes(rebuilt)
            and "storage" in s["capabilities"], "NONCANONICAL_HUB_RECORD")


def bind_archive(root, anchor, artifact_id):
    # Only the operator's explicit opt-in can make a request. No URL from evidence is opened.
    repo = "riccardopinato/AppLab"
    token = os.environ.get("GITHUB_TOKEN")
    require(token and re.fullmatch(r"[1-9][0-9]{0,18}", artifact_id), "HUB_ACCESS_REQUIRED")
    run = hub.verify_hub_run(repo, anchor["workflow_run_id"], token)
    require(run["run_attempt"] == anchor["workflow_run_attempt"]
            and run["head_sha"] == anchor["trusted_applab_sha"], "UNBOUND_RUN")
    url = f"https://api.github.com/repos/{repo}/actions/artifacts/{artifact_id}"
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                                   "X-GitHub-Api-Version": "2022-11-28"})
    request.add_unredirected_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=20) as response:
        require(response.status == 200 and response.geturl() == url, "UNEXPECTED_ARTIFACT_RESPONSE")
        meta = strict_object(response.read(JSON_LIMIT + 1))
    owner = meta["workflow_run"]
    require(type(meta["id"]) is int and str(meta["id"]) == artifact_id
            and meta["name"] == run["artifact_name"] and meta["expired"] is False
            and type(owner["id"]) is int and str(owner["id"]) == run["run_id"]
            and owner["head_sha"] == run["head_sha"] and owner["head_branch"] == "main"
            and all(type(owner[k]) is int and owner[k] == HUB_REPO_ID
                    for k in ("repository_id", "head_repository_id")), "UNBOUND_HUB_ARTIFACT")
    path = root / "hub.zip"
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 4194304, "UNSAFE_ARCHIVE")
    raw = path.read_bytes()
    require(type(meta["size_in_bytes"]) is int and meta["size_in_bytes"] == len(raw)
            and meta["digest"] == "sha256:" + hub.sha256_bytes(raw), "HUB_ARCHIVE_DIGEST")
    with ZipFile(io.BytesIO(raw)) as archive:
        entry, = (i for i in archive.infolist() if i.filename == "physical-session.json")
        require(entry.file_size <= 1048576 and hub.sha256_bytes(archive.read(entry)) == anchor["sha256"],
                "HUB_SESSION_MISMATCH")


def check_receipt(root, anchor, old, new):
    record = pinned(root / "physical.json", anchor["sha256"])
    hub.validate_record_structure(record)
    canonical_record(record)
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
    require(ref["uri"] == "file-sha256://" + ref["sha256"], "UNBOUND_REPORT_URI")
    claim = pinned(root / "upgrade.json", ref["sha256"])
    require(set(claim) == {"previous_sha256", "candidate_sha256", "installed", "delivery_lane", "operation",
                           "uninstalled", "resigned", "data_cleared", "migrations_passed", "restart_offline_readback",
                           "backup", "backup_readback", "sentinel_before", "sentinel_after"}, "UNKNOWN_UPGRADE_CLAIM")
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


def observe(root, pin, artifact_id=None):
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
    if artifact_id is not None:
        require("hub" in policy, "HUB_RECEIPT_REQUIRED")
        bind_archive(root, policy["hub"], artifact_id)
    return dict(previous=old, candidate=new, policy_sha256=pin, state="PAIR_MATCH_ONLY",
                hub_binding="RUN_AND_ARCHIVE_MATCH_ONLY" if artifact_id is not None else "NOT_VERIFIED",
                receipt="BOUND_CLAIM_ONLY" if "hub" in policy else "NOT_VERIFIED")


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--policy-sha256", required=True)
    cli.add_argument("--hub-artifact-id", help="Check ROOT/hub.zip against the AppLab run and GitHub artifact")
    args = cli.parse_args(argv)
    result = dict(authority="OBSERVATION_ONLY", delivery_authorized=False, store_ready=False,
                  physical_device_verified=False, data_retention_verified=False,
                  independent_provenance_verified=False)
    try:
        require(not args.root.is_symlink(), "UNSAFE_ROOT")
        result.update(observe(args.root.resolve(strict=True), args.policy_sha256, args.hub_artifact_id))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, ET.ParseError, RuntimeError,
            BadZipFile, ZlibError, EOFError, HTTPException) as exc:
        result.update(state="BLOCKED", reason=str(exc) if isinstance(exc, ProvenanceGateError)
                      else "INVALID_OR_MISSING_INPUT")
    print(json.dumps(result, sort_keys=True))
    return 2 if result["state"] == "BLOCKED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
