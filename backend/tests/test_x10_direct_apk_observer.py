"""Synthetic ZIPs and SDK transcripts only. No signing, install or device evidence."""
import hashlib
import json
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
        policy["hub"] = dict(anchor, sha256=save(root / "physical.json", record))
        if case == "wrong_run":
            policy["hub"]["workflow_run_id"] = "56"
        if case in ("upgrade", "physical"):
            save(root / (case + ".json"), {})
    return save(root / "policy.json", policy, duplicate=case == "duplicate")


@pytest.mark.parametrize("case", [
    "pair", "no_receipt", "hold", "rotation", "play", "stale", "tamper", "package", "uninstall", "resign",
    "clear", "migration", "sentinel_after", "backup_readback", "previous_sha256", "wrong_run", "upgrade",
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
    rc = mod.main([str(tmp_path), "--policy-sha256", "0"*64 if case == "pin" else pin])
    out = json.loads(capsys.readouterr().out)
    assert not any(out[k] for k in ("physical_device_verified", "data_retention_verified", "delivery_authorized",
                                     "independent_provenance_verified", "store_ready"))
    if case in ("pair", "no_receipt"):
        assert rc == 0 and out["state"] == "PAIR_MATCH_ONLY"
        assert out["receipt"] == ("BOUND_CLAIM_ONLY" if case == "pair" else "NOT_VERIFIED")
    else:
        assert rc == 2 and out["state"] == "BLOCKED"
