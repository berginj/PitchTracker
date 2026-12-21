"""Security defaults and publisher verification for application updates."""

import inspect
import json
from unittest.mock import Mock

import updater
import update_authenticity
from updater import download_update, install_update, is_auto_update_enabled


def test_download_update_requires_checksum_by_default():
    parameter = inspect.signature(download_update).parameters["require_checksum"]

    assert parameter.default is True


def test_automatic_install_defaults_off(monkeypatch, tmp_path):
    monkeypatch.setattr(updater, "UPDATE_SETTINGS_PATH", tmp_path / "missing.json")
    assert not is_auto_update_enabled()


def test_authenticode_rejects_untrusted_signer_with_valid_signature(monkeypatch, tmp_path):
    installer = tmp_path / "PitchTracker-Setup.exe"
    installer.write_bytes(b"test")
    monkeypatch.setattr(update_authenticity.sys, "platform", "win32")
    monkeypatch.setattr(
        update_authenticity,
        "TRUSTED_UPDATE_SIGNERS",
        {"AA" * 32: "CN=PitchTracker"},
    )
    signature = {
        "status": "Valid",
        "subject": "CN=Attacker",
        "certificate_sha256": "BB" * 32,
        "has_code_signing_eku": True,
    }
    monkeypatch.setattr(
        update_authenticity.subprocess,
        "run",
        lambda *_args, **_kwargs: Mock(returncode=0, stdout=json.dumps(signature), stderr=""),
    )
    assert not update_authenticity.verify_installer_authenticity(installer)


def test_authenticode_accepts_valid_pinned_code_signer(monkeypatch, tmp_path):
    installer = tmp_path / "PitchTracker-Setup.exe"
    installer.write_bytes(b"test")
    fingerprint = "AA" * 32
    subject = "CN=PitchTracker"
    monkeypatch.setattr(update_authenticity.sys, "platform", "win32")
    monkeypatch.setattr(
        update_authenticity,
        "TRUSTED_UPDATE_SIGNERS",
        {fingerprint: subject},
    )
    signature = {
        "status": "Valid",
        "subject": subject,
        "certificate_sha256": fingerprint.lower(),
        "has_code_signing_eku": True,
    }
    monkeypatch.setattr(
        update_authenticity.subprocess,
        "run",
        lambda *_args, **_kwargs: Mock(returncode=0, stdout=json.dumps(signature), stderr=""),
    )
    assert update_authenticity.verify_installer_authenticity(installer)


def test_authenticode_rejects_certificate_without_code_signing_eku(monkeypatch, tmp_path):
    installer = tmp_path / "PitchTracker-Setup.exe"
    installer.write_bytes(b"test")
    fingerprint = "AA" * 32
    monkeypatch.setattr(update_authenticity.sys, "platform", "win32")
    monkeypatch.setattr(
        update_authenticity,
        "TRUSTED_UPDATE_SIGNERS",
        {fingerprint: "CN=PitchTracker"},
    )
    signature = {
        "status": "Valid",
        "subject": "CN=PitchTracker",
        "certificate_sha256": fingerprint,
        "has_code_signing_eku": False,
    }
    monkeypatch.setattr(
        update_authenticity.subprocess,
        "run",
        lambda *_args, **_kwargs: Mock(returncode=0, stdout=json.dumps(signature), stderr=""),
    )
    assert not update_authenticity.verify_installer_authenticity(installer)


def test_install_rechecks_authenticity_before_execution(monkeypatch, tmp_path):
    installer = tmp_path / "PitchTracker-Setup.exe"
    installer.write_bytes(b"x" * 1_000_000)
    monkeypatch.setattr(updater, "verify_installer_authenticity", lambda _path: False)
    monkeypatch.setattr(
        updater.subprocess,
        "Popen",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("untrusted installer launched")),
    )
    assert not install_update(installer, silent=True)
