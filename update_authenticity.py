"""Authenticode verification for downloaded Windows installers."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

from loguru import logger

# Map SHA-256 certificate fingerprints to exact Authenticode subject names.
# Keep empty until the reviewed release certificate is available; empty fails closed.
TRUSTED_UPDATE_SIGNERS: dict[str, str] = {}


def has_trusted_update_signers() -> bool:
    """Return whether this build pins at least one release signer."""
    return bool(TRUSTED_UPDATE_SIGNERS)


def verify_installer_authenticity(installer_path: Path) -> bool:
    """Require valid Authenticode from a pinned code-signing certificate."""
    if sys.platform != "win32":
        logger.error("Authenticode verification is unavailable on this platform")
        return False
    if not has_trusted_update_signers():
        logger.error("No trusted update signing certificate is configured")
        return False
    try:
        result = subprocess.run(
            _authenticode_command(installer_path),
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        logger.exception("Failed to inspect installer Authenticode signature")
        return False
    if result.returncode != 0:
        logger.error("Authenticode inspection failed: {}", result.stderr.strip())
        return False
    try:
        signature = json.loads(result.stdout)
    except (json.JSONDecodeError, TypeError):
        logger.error("Authenticode inspection returned invalid output")
        return False

    fingerprint = str(signature.get("certificate_sha256", "")).upper()
    expected_subject = {key.upper(): value for key, value in TRUSTED_UPDATE_SIGNERS.items()}.get(fingerprint)
    if signature.get("status") != "Valid":
        logger.error("Installer Authenticode status is not valid")
        return False
    if not signature.get("has_code_signing_eku"):
        logger.error("Installer signer lacks the code-signing EKU")
        return False
    if expected_subject is None or signature.get("subject") != expected_subject:
        logger.error("Installer signer certificate or publisher is not trusted")
        return False
    logger.info("Authenticode verification passed for {}", expected_subject)
    return True


def _authenticode_command(installer_path: Path) -> list[str]:
    literal_path = str(installer_path.resolve()).replace("'", "''")
    script = f"""
$signature = Get-AuthenticodeSignature -LiteralPath '{literal_path}'
$certificate = $signature.SignerCertificate
$fingerprint = ''
$hasCodeSigningEku = $false
if ($null -ne $certificate) {{
    $sha256 = [System.Security.Cryptography.SHA256]::Create()
    try {{
        $fingerprint = ([System.BitConverter]::ToString(
            $sha256.ComputeHash($certificate.RawData)
        )).Replace('-', '')
    }} finally {{
        $sha256.Dispose()
    }}
    $eku = $certificate.Extensions | Where-Object {{
        $_.Oid.Value -eq '2.5.29.37'
    }} | Select-Object -First 1
    if ($null -ne $eku) {{
        $enhanced = New-Object System.Security.Cryptography.X509Certificates.X509EnhancedKeyUsageExtension -ArgumentList $eku, $eku.Critical
        $hasCodeSigningEku = @($enhanced.EnhancedKeyUsages | ForEach-Object {{
            $_.Value
        }}) -contains '1.3.6.1.5.5.7.3.3'
    }}
}}
[pscustomobject]@{{
    status = [string]$signature.Status
    subject = if ($null -eq $certificate) {{ '' }} else {{ $certificate.Subject }}
    certificate_sha256 = $fingerprint
    has_code_signing_eku = $hasCodeSigningEku
}} | ConvertTo-Json -Compress
"""
    return [
        "powershell.exe",
        "-NoLogo",
        "-NoProfile",
        "-NonInteractive",
        "-Command",
        script,
    ]
