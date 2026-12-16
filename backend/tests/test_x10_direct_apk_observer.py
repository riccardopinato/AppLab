"""Synthetic ZIPs and SDK transcripts only. No signing, install or device evidence."""
import hashlib
import io
import json
import urllib.request
from pathlib import Path
from zipfile import ZipFile

import pytest
import test_x10_signed_release_provenance as sample


def save(path, data, duplicate=False):
    raw = json.dumps(data).encode()
    if duplicate:
        raw = b'{"release_hold": true,' + raw[1:]
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def fixture(root, module, case):
    policy = dict(repository=sample.REPO, package_id="com.example.app", signing_cert_sha256=sample.CERT,
                  key_role="PERMANENT_DIRECT", lineage=[sample.CERT], delivery_lane="DIRECT_APK",
                  release_hold=case == "hold")
    if case == "rotation":
        policy["lineage"].append("d" * 64)
    if case == "play":
        policy["delivery_lane"] = "PLAY"
    for i, side in enumerate(("previous", "candidate")):
        folder = root / side
        folder.mkdir()
        request, contract = sample.setup(folder)
        item = request["artifacts"][0]
        if i:
            apk = folder / "app.apk"
            with ZipFile(apk, "a") as out:
                out.writestr("asset", b"new")
            item.update(artifact_id=988, artifact_url=item["artifact_url"][:-1] + "8",
                        size_bytes=apk.stat().st_size, sha256=hashlib.sha256(apk.read_bytes()).hexdigest())
            request["version_code"] = "42" if case == "stale" else "43"
            contract["apk"].update(version_code=request["version_code"], size_bytes=item["size_bytes"],
                                   sha256=item["sha256"])
            if case == "tamper":
                apk.write_bytes(b"tamper")
            if case == "package":
                request["package_id"] += ".debug"
        request["contract_sha256"] = save(folder / "contract.json", contract)
        policy[side] = request
    if case != "no_receipt":
        claim = dict(previous_sha256=policy["previous"]["artifacts"][0]["sha256"], candidate_sha256=item["sha256"],
                     installed=dict(package_id=policy["package_id"], version_code="42", signing_cert_sha256=sample.CERT),
                     delivery_lane="DIRECT_APK", operation="adb install -r", uninstalled=case == "uninstall",
                     resigned=case == "resign", data_cleared=case == "clear", migrations_passed=case != "migration",
                     restart_offline_readback=True, backup="e"*64, backup_readback="e"*64,
                     sentinel_before="f"*64, sentinel_after="f"*64)
        if case in ("sentinel_after", "backup_readback", "previous_sha256"):
            claim[case] = "1" * 64
        if case == "reinstalled":
            claim["reinstalled"] = True
        report = save(root / "upgrade.json", claim)
        anchor = dict(workflow_run_id="55", workflow_run_attempt="1", trusted_applab_sha=sample.ENGINE)
        record = module.hub.make_record(
            repository=sample.REPO, resolved_sha=sample.SHA, artifact_sha256=item["sha256"],
            package_id=policy["package_id"], version_code="43", version_name="1.0", actor="fixture",
            device_manufacturer="fixture", device_model="fixture", os_name="Android", os_version="14",
            os_build="mock", scenario_id="upgrade_preserve_data", scenario_title="test", capabilities=["storage"],
            preconditions=[], steps=[dict(action="test", expected="test", observed="test")],
            expected_result="test", observed_result="test", result="PASS", captured_at="2026-01-01T00:00:00Z",
            evidence_refs=[dict(kind="report", uri="file-sha256://" + report, sha256=report)],
            workflow_repository="riccardopinato/AppLab", **anchor)
        # These contradictions survive ordinary digest checks: repin all local inputs.
        if case == "wrong_uri":
            record["evidence_refs"][0]["uri"] = "file-sha256://" + "f" * 64
        if case == "forged_id":
            record["record_id"] = "0" * 64
        if case == "injected_verification":
            record["verification"] = {"state": "VERIFIED"}
        if case == "boolean_schema":
            record["schema_version"] = True
        if case == "wrong_os":
            record["device"]["os_name"] = "other"
        if case == "invented_trust":
            record["evidence_reference_integrity"]["reference_bytes_verified_by_hub"] = True
        if case == "no_operator":
            record["capture"].pop("operator")
        if case == "no_storage":
            record["scenario"]["capabilities"] = ["gps"]
        record["attestation"]["record_digest_sha256"] = module.hub.compute_record_digest(record)
        policy["hub"] = dict(anchor, sha256=save(root / "physical.json", record))
        if case == "wrong_run":
            policy["hub"]["workflow_run_id"] = "56"
        if case in ("upgrade", "physical"):
            save(root / (case + ".json"), {})
    if case == "non_finite":
        policy["x"] = float("nan")
    if case == "wrong_top_level":
        policy = []
    return save(root / "policy.json", policy, duplicate=case == "duplicate")


def mock_hub(root, case, monkeypatch):
    # No real credentials or network. A trusted-looking run alone must not be enough.
    repo = "riccardopinato/AppLab"
    base = f"https://api.github.com/repos/{repo}/actions/"
    raw = (root / "physical.json").read_bytes()
    zip_path = root / "hub.zip"
    with ZipFile(zip_path, "w") as archive:
        archive.writestr("physical-session.json", b"{}" if case == "remote_record" else raw)
    if case == "remote_archive":
        zip_path.write_bytes(b"not-a-zip")
    artifact = dict(id=555, name="applab-physical-evidence-55-1", expired=case == "remote_expired",
                    digest="sha256:" + hashlib.sha256(zip_path.read_bytes()).hexdigest(),
                    size_in_bytes=zip_path.stat().st_size,
                    workflow_run=dict(id=55, head_sha=sample.ENGINE, head_branch="main",
                                      repository_id=1382433587, head_repository_id=1382433587))
    run = dict(repository=dict(full_name=repo), path=".github/workflows/physical-evidence-hub.yml",
               event="workflow_dispatch", conclusion="success", head_branch="main",
               head_sha=sample.ENGINE, run_attempt=1)
    if case == "remote_digest":
        artifact["digest"] = "sha256:" + "0" * 64
    if case == "remote_workflow":
        run["path"] = ".github/workflows/other.yml"
    if case == "remote_attempt":
        run["run_attempt"] = 2
    if case == "remote_artifact":
        artifact["workflow_run"]["id"] = 56
    if case == "remote_sha":
        run["head_sha"] = "f" * 40
    if case == "remote_failure":
        run["conclusion"] = "failure"
    if case == "remote_branch":
        run["head_branch"] = "feature"

    owner = artifact["workflow_run"]
    if case == "remote_meta_fork":
        owner["head_repository_id"] = 42
    if case == "remote_meta_other":
        owner.update(repository_id=42, head_repository_id=42)
    if case == "remote_meta_branch":
        owner["head_branch"] = "topic"
    if case == "remote_meta_missing":
        del owner["repository_id"]
    if case == "remote_meta_size":
        artifact["size_in_bytes"] += 1
    if case == "remote_meta_float":
        artifact["size_in_bytes"] = float(artifact["size_in_bytes"])

    def provider(req, timeout):
        assert req.get_method() == "GET" and 0 < timeout <= 20
        if case == "remote_unavailable":
            raise TimeoutError
        data = {base + "runs/55": run, base + "artifacts/555": artifact}[req.full_url]
        raw_meta = json.dumps(data).encode()
        if data is run:
            return io.BytesIO(raw_meta)
        assert req.get_header("Authorization") == "Bearer fixture-token"
        assert "Authorization" not in req.headers  # not propagated by urllib on redirects
        if case == "remote_meta_duplicate":
            raw_meta = b'{"expired":true,' + raw_meta[1:]
        if case == "remote_meta_large":
            raw_meta = raw_meta.ljust(1048577)
        if case == "remote_meta_nonfinite":
            raw_meta = b'{"extra":1e9999,' + raw_meta[1:]
        response = io.BytesIO(raw_meta)
        response.status = 206 if case == "remote_meta_partial" else 200
        response.geturl = lambda: base + "artifacts/56" if case == "remote_meta_redirect" else req.full_url
        return response
    monkeypatch.setattr(urllib.request, "urlopen", provider)
    monkeypatch.setenv("GITHUB_TOKEN", "" if case == "remote_no_token" else "fixture-token")
    return ["--hub-artifact-id", "555"]


@pytest.mark.parametrize("case", [
    "pair", "no_receipt", "hold", "rotation", "play", "stale", "tamper", "package", "uninstall", "resign",
    "clear", "migration", "sentinel_after", "backup_readback", "previous_sha256", "wrong_run", "upgrade",
    "wrong_uri", "forged_id", "injected_verification", "boolean_schema", "wrong_os", "no_operator",
    "invented_trust", "no_storage", "reinstalled", "non_finite", "wrong_top_level",
    "remote_match", "remote_expired", "remote_record", "remote_digest", "remote_workflow", "remote_attempt",
    "remote_artifact", "remote_sha", "remote_failure", "remote_branch", "remote_unavailable", "remote_no_token",
    "remote_archive", "remote_meta_fork", "remote_meta_other", "remote_meta_missing", "remote_meta_branch",
    "remote_meta_size", "remote_meta_float", "remote_meta_large", "remote_meta_duplicate",
    "remote_meta_nonfinite", "remote_meta_partial", "remote_meta_redirect",
    "physical", "pin", "missing", "debug", "split", "multi", "wrong_cert", "testOnly", "unknown", "duplicate",
])
def test_observer(case, monkeypatch, tmp_path, capsys):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "scripts"))
    import x10_direct_apk_observer as mod

    def fake(cmd):
        if cmd[0] == "aapt":
            version = 42 if Path(cmd[-1]).parent.name == "previous" or case == "stale" else 43
            return f"package: name='com.example.app' versionCode='{version}' versionName='1.0'"
        if cmd[0] == "apksigner":
            cert = "1" * 64 if case == "wrong_cert" else sample.CERT
            return (f"Number of signers: {2 if case == 'multi' else 1}\nSigner #1 certificate DN: CN=Fixture\n"
                    f"Signer #1 certificate SHA-256 digest: {cert}")
        if cmd[2] == "debuggable":
            return {"debug": "true", "unknown": ""}.get(case, "false")
        flag = 'android:testOnly="true"' if case == "testOnly" else ""
        split = 'split="lang"' if case == "split" else ""
        return f'<manifest xmlns:android="http://schemas.android.com/apk/res/android" {split}><application {flag}/></manifest>'

    monkeypatch.setattr(mod.shutil, "which", lambda name: None if case == "missing" else name)
    monkeypatch.setattr(mod.sdk, "run_text", fake)
    pin = fixture(tmp_path, mod, case)
    flags = mock_hub(tmp_path, case, monkeypatch) if case.startswith("remote_") else []
    rc = mod.main([str(tmp_path), "--policy-sha256", "0"*64 if case == "pin" else pin, *flags])
    out = json.loads(capsys.readouterr().out)
    assert not any(out[k] for k in ("physical_device_verified", "data_retention_verified", "delivery_authorized",
                                     "independent_provenance_verified", "store_ready"))
    assert "fixture-token" not in json.dumps(out)
    if case == "remote_match":
        assert rc == 0 and out["state"] == "PAIR_MATCH_ONLY"
        assert out["receipt"] == "BOUND_CLAIM_ONLY" and out["hub_binding"] == "RUN_AND_ARCHIVE_MATCH_ONLY"
    elif case in ("pair", "no_receipt"):
        assert rc == 0 and out["state"] == "PAIR_MATCH_ONLY"
        assert out["receipt"] == ("BOUND_CLAIM_ONLY" if case == "pair" else "NOT_VERIFIED")
    else:
        assert rc == 2 and out["state"] == "BLOCKED"
