# PitchTracker Installer Build Script
# Builds PyInstaller bundle and creates Inno Setup installer

param(
    [switch]$Clean = $false,
    [switch]$SkipPyInstaller = $false,
    [switch]$SkipInnoSetup = $false,
    [switch]$SkipNativeKernel = $false,
    [switch]$CudaKernel = $false,
    [string]$SigningCertificateThumbprint = "",
    [string]$TrustedCertificateSha256 = "",
    [string]$TrustedPublisherSubject = "",
    [string]$TimestampUrl = "https://timestamp.digicert.com",
    [switch]$UnsignedTestBuild = $false
)

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "PitchTracker Installer Build Script" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Get script directory
$ScriptDir = $PSScriptRoot
Set-Location $ScriptDir
. (Join-Path $ScriptDir "scripts\installer_artifact.ps1")

# Check for required tools
function Test-Command {
    param($CommandName)
    return [bool](Get-Command -Name $CommandName -ErrorAction SilentlyContinue)
}

# Check Python and PyInstaller
if (-not $SkipPyInstaller) {
    if (-not (Test-Command "python")) {
        Write-Host "ERROR: Python not found in PATH" -ForegroundColor Red
        exit 1
    }

    $pythonVersion = python --version 2>&1
    Write-Host "✓ Found: $pythonVersion" -ForegroundColor Green

    python -c "import PyInstaller" 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: PyInstaller not installed" -ForegroundColor Red
        Write-Host "Install with: pip install pyinstaller" -ForegroundColor Yellow
        exit 1
    }
    Write-Host "✓ PyInstaller is installed" -ForegroundColor Green
}

# Check Inno Setup
if (-not $SkipInnoSetup) {
    $InnoSetupPath = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
    if (-not (Test-Path $InnoSetupPath)) {
        Write-Host "ERROR: Inno Setup 6 not found at: $InnoSetupPath" -ForegroundColor Red
        Write-Host "Download from: https://jrsoftware.org/isdl.php" -ForegroundColor Yellow
        exit 1
    }
    Write-Host "✓ Found: Inno Setup 6" -ForegroundColor Green
}

Write-Host ""

# Clean previous builds
if ($Clean) {
    Write-Host "[1/4] Cleaning previous builds..." -ForegroundColor Yellow

    $DirsToClean = @("build", "dist", "installer_output")
    foreach ($dir in $DirsToClean) {
        $target = [System.IO.Path]::GetFullPath((Join-Path $ScriptDir $dir))
        $workspacePrefix = $ScriptDir.TrimEnd('\') + '\'
        if (-not $target.StartsWith($workspacePrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
            throw "Refusing cleanup outside the build workspace: $target"
        }
        if (Test-Path -LiteralPath $target) {
            if ((Get-Item -LiteralPath $target).LinkType) {
                throw "Refusing recursive cleanup of linked build directory: $target"
            }
            Write-Host "  Removing $dir/" -ForegroundColor Gray
            Remove-Item -LiteralPath $target -Recurse -Force
        }
    }

    Write-Host "  ✓ Clean complete" -ForegroundColor Green
    Write-Host ""
}

# Step 1: Build with PyInstaller
if (-not $SkipPyInstaller) {
    Write-Host "[2/4] Building with PyInstaller..." -ForegroundColor Yellow
    Write-Host "  This may take 2-5 minutes..." -ForegroundColor Gray
    Write-Host ""

    $startTime = Get-Date

    if (-not $SkipNativeKernel) {
        Write-Host "  Building the float64 trajectory kernel..." -ForegroundColor Gray
        if ($CudaKernel) {
            python -m pip install ./native --config-settings=cmake.define.PITCHTRACKER_CUDA=ON
        } else {
            python -m pip install ./native
        }
        if ($LASTEXITCODE -ne 0) {
            throw "Native kernel build failed. Install the matching C++ toolchain, or supply a prebuilt wheel and use -SkipNativeKernel."
        }
    }

    # Run PyInstaller
    python -m PyInstaller --clean launcher.spec

    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: PyInstaller build failed" -ForegroundColor Red
        exit 1
    }

    $elapsedTime = (Get-Date) - $startTime
    Write-Host "  ✓ PyInstaller build complete ($($elapsedTime.TotalSeconds.ToString('0.0'))s)" -ForegroundColor Green

    # Check output
    if (-not (Test-Path "dist\PitchTracker\PitchTracker.exe")) {
        Write-Host "ERROR: PitchTracker.exe not found in dist/" -ForegroundColor Red
        exit 1
    }

    # Calculate bundle size
    $bundleSize = (Get-ChildItem "dist\PitchTracker" -Recurse | Measure-Object -Property Length -Sum).Sum / 1MB
    Write-Host "  Bundle size: $($bundleSize.ToString('0.0')) MB" -ForegroundColor Gray
    Write-Host ""
} else {
    Write-Host "[2/4] Skipping PyInstaller build" -ForegroundColor Gray
    Write-Host ""
}

# Step 2: Create icon (if missing)
Write-Host "[3/4] Checking assets..." -ForegroundColor Yellow

if (-not (Test-Path "assets")) {
    New-Item -ItemType Directory -Path "assets" | Out-Null
    Write-Host "  Created assets/ directory" -ForegroundColor Gray
}

if (-not (Test-Path "assets\icon.ico")) {
    Write-Host "  Warning: assets\icon.ico not found" -ForegroundColor Yellow
    Write-Host "  Installer will use default icon" -ForegroundColor Gray
} else {
    Write-Host "  ✓ Found assets\icon.ico" -ForegroundColor Green
}

Write-Host ""

# Step 3: Build Inno Setup installer
if (-not $SkipInnoSetup) {
    Write-Host "[4/4] Building Inno Setup installer..." -ForegroundColor Yellow
    Write-Host "  This may take 1-2 minutes..." -ForegroundColor Gray
    Write-Host ""

    $startTime = Get-Date

    # Run Inno Setup compiler
    & $InnoSetupPath "installer.iss"

    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Inno Setup build failed" -ForegroundColor Red
        exit 1
    }

    $elapsedTime = (Get-Date) - $startTime
    Write-Host "  ✓ Installer build complete ($($elapsedTime.TotalSeconds.ToString('0.0'))s)" -ForegroundColor Green

    # Bind checksum/reporting to this compiler's exact expected output, not an
    # arbitrary old executable retained in installer_output.
    $installerFile = Get-FreshInstallerArtifact -DefinitionPath (Join-Path $ScriptDir "installer.iss") `
        -OutputDirectory (Join-Path $ScriptDir "installer_output") -BuiltAfter $startTime
    $installerPath = $installerFile.FullName
    if ($UnsignedTestBuild) {
        Write-Warning "Unsigned test artifact: publication and updater execution are prohibited."
    } else {
        if (
            [string]::IsNullOrWhiteSpace($SigningCertificateThumbprint) -or
            [string]::IsNullOrWhiteSpace($TrustedCertificateSha256) -or
            [string]::IsNullOrWhiteSpace($TrustedPublisherSubject)
        ) {
            throw "Signed builds require certificate thumbprint, SHA-256 fingerprint, and publisher subject. Use -UnsignedTestBuild only for local smoke testing."
        }
        $signtool = Get-Command signtool.exe -ErrorAction SilentlyContinue
        if ($null -eq $signtool) {
            throw "signtool.exe was not found. Install the Windows SDK."
        }
        & $signtool.Source sign /sha1 $SigningCertificateThumbprint /fd SHA256 `
            /tr $TimestampUrl /td SHA256 $installerPath
        if ($LASTEXITCODE -ne 0) {
            throw "Authenticode signing failed."
        }
        Assert-TrustedInstallerSignature -InstallerPath $installerPath `
            -TrustedCertificateSha256 $TrustedCertificateSha256 `
            -TrustedPublisherSubject $TrustedPublisherSubject | Out-Null
        $installerFile = Get-Item -LiteralPath $installerPath
    }
    $installerSize = $installerFile.Length / 1MB
    $installerHash = (Get-FileHash -LiteralPath $installerPath -Algorithm SHA256).Hash.ToLowerInvariant()
    $checksumPath = "$installerPath.sha256"
    "$installerHash  $($installerFile.Name)" | Set-Content -LiteralPath $checksumPath -Encoding ascii

    Write-Host ""
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "Build Complete!" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Installer: $installerPath" -ForegroundColor Yellow
    Write-Host "Size:      $($installerSize.ToString('0.0')) MB" -ForegroundColor Yellow
    Write-Host "SHA-256:   $installerHash" -ForegroundColor Yellow
    Write-Host "Checksum:  $checksumPath" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "  1. Test installer on clean Windows machine" -ForegroundColor Gray
    Write-Host "  2. Upload to GitHub Releases" -ForegroundColor Gray
    Write-Host "  3. Distribute to coaches" -ForegroundColor Gray
    Write-Host ""
} else {
    Write-Host "[4/4] Skipping Inno Setup build" -ForegroundColor Gray
    Write-Host ""
}
