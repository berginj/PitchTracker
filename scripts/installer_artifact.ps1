function Assert-InstallerReleaseVersion {
    param([string]$Tag, [string]$ProductVersion)
    if ($Tag -notmatch '^v(\d+\.\d+\.\d+)$') { throw "Invalid release tag: $Tag" }
    $expected = $Matches[1]
    if ($ProductVersion -notmatch '^(\d+\.\d+\.\d+)(?:\.0)?$' -or $Matches[1] -ne $expected) {
        throw "Installer product version '$ProductVersion' does not match release $Tag"
    }
}

function Get-FreshInstallerArtifact {
    param(
        [Parameter(Mandatory = $true)][string]$DefinitionPath,
        [Parameter(Mandatory = $true)][string]$OutputDirectory,
        [Parameter(Mandatory = $true)][datetime]$BuiltAfter
    )
    $definition = Get-Content -LiteralPath $DefinitionPath -Raw
    $versionMatch = [regex]::Match($definition, '#define AppVersion "([A-Za-z0-9.-]+)"')
    $tagMatch = [regex]::Match($definition, '#define ReleaseTag "([A-Za-z0-9.-]+)"')
    if (-not $versionMatch.Success -or -not $tagMatch.Success) {
        throw "Cannot determine installer version/tag from installer.iss"
    }
    $name = "PitchTracker-Setup-v$($versionMatch.Groups[1].Value)-$($tagMatch.Groups[1].Value).exe"
    $path = Join-Path $OutputDirectory $name
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        throw "Expected installer not found: $path"
    }
    $artifact = Get-Item -LiteralPath $path
    if ($artifact.LastWriteTime -lt $BuiltAfter) {
        throw "Compiler did not produce a fresh installer: $path"
    }
    return $artifact
}

function Get-InstallerSignatureIdentity {
    param([Parameter(Mandatory = $true)][string]$InstallerPath)
    $signature = Get-AuthenticodeSignature -LiteralPath $InstallerPath
    if ($signature.Status -ne [System.Management.Automation.SignatureStatus]::Valid) {
        throw "Installer Authenticode signature is not valid: $($signature.Status)"
    }
    $certificate = $signature.SignerCertificate
    if ($null -eq $certificate) {
        throw "Installer has no Authenticode signer certificate."
    }
    $eku = $certificate.Extensions |
        Where-Object { $_.Oid.Value -eq '2.5.29.37' } | Select-Object -First 1
    if ($null -eq $eku) {
        throw "Installer signer certificate has no enhanced-key-usage extension."
    }
    $enhanced = New-Object System.Security.Cryptography.X509Certificates.X509EnhancedKeyUsageExtension -ArgumentList $eku, $eku.Critical
    if ('1.3.6.1.5.5.7.3.3' -notin @($enhanced.EnhancedKeyUsages | ForEach-Object { $_.Value })) {
        throw "Installer signer certificate is not valid for code signing."
    }
    $sha256 = [System.Security.Cryptography.SHA256]::Create()
    try {
        $fingerprint = ([System.BitConverter]::ToString(
            $sha256.ComputeHash($certificate.RawData)
        )).Replace('-', '').ToLowerInvariant()
    } finally {
        $sha256.Dispose()
    }
    return [pscustomobject]@{
        CertificateSha256 = $fingerprint
        Subject = $certificate.Subject
    }
}

function Assert-TrustedInstallerSignature {
    param(
        [Parameter(Mandatory = $true)][string]$InstallerPath,
        [Parameter(Mandatory = $true)]
        [ValidatePattern('^[a-fA-F0-9]{64}$')]
        [string]$TrustedCertificateSha256,
        [Parameter(Mandatory = $true)][string]$TrustedPublisherSubject
    )
    $identity = Get-InstallerSignatureIdentity -InstallerPath $InstallerPath
    if ($identity.CertificateSha256 -ne $TrustedCertificateSha256.ToLowerInvariant()) {
        throw "Installer signer certificate is not the trusted release certificate."
    }
    if ($identity.Subject -ne $TrustedPublisherSubject) {
        throw "Installer publisher subject is not the trusted release publisher."
    }
    return $identity
}
