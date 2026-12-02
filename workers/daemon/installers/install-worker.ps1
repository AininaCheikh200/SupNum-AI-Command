<#
.SYNOPSIS
    SUPNUM AI COMMAND Worker Installer for Windows

.DESCRIPTION
    Installs and configures the SUPNUM AI COMMAND worker daemon on Windows.
    Checks prerequisites, installs Python dependencies, configures the daemon,
    and optionally registers it as a Windows service.

.NOTES
    Author: SUPNUM AI COMMAND Team
    Version: 0.1.0
    Requires: Windows 10/11, PowerShell 5.1+, Administrator privileges
#>

param(
    [Parameter(Mandatory=$true)]
    [string]$HubUrl,

    [Parameter(Mandatory=$true)]
    [string]$EnrollmentToken,

    [string]$DataDir = "$env:PROGRAMDATA\supnum-worker",

    [string]$PythonVersion = "3.12",

    [switch]$InstallAsService,

    [switch]$StartService,

    [switch]$ForceReinstall,

    [switch]$SkipDockerCheck
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

# Colors for output
$GREEN = [ConsoleColor]::Green
$YELLOW = [ConsoleColor]::Yellow
$RED = [ConsoleColor]::Red
$CYAN = [ConsoleColor]::Cyan

function Write-Status {
    param([string]$Message, [ConsoleColor]$Color = $CYAN)
    Write-Host "[$(Get-Date -Format 'HH:mm:ss')] $Message" -ForegroundColor $Color
}

function Write-Success {
    param([string]$Message)
    Write-Status "✓ $Message" $GREEN
}

function Write-Warning {
    param([string]$Message)
    Write-Status "⚠ $Message" $YELLOW
}

function Write-ErrorMsg {
    param([string]$Message)
    Write-Status "✗ $Message" $RED
}

function Check-AdminRights {
    $principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Check-OSVersion {
    $version = [System.Environment]::OSVersion.Version
    Write-Status "OS: Windows $($version.Major).$($version.Minor).$($version.Build)"
    if ($version.Major -lt 10) {
        Write-ErrorMsg "Windows 10 or later required"
        exit 1
    }
}

function Check-Python {
    Write-Status "Checking Python $PythonVersion..."

    # Check if Python is installed
    try {
        $python = Get-Command "python" -ErrorAction Stop
        $versionOutput = & $python --version 2>&1
        Write-Status "Found: $versionOutput"

        # Check version
        if ($versionOutput -match "Python (\d+)\.(\d+)") {
            $major = [int]$matches[1]
            $minor = [int]$matches[2]
            if ($major -lt 3 -or ($major -eq 3 -and $minor -lt 11)) {
                Write-Warning "Python 3.11+ recommended, found $major.$minor"
            }
        }
        return $python.Source
    }
    catch {
        Write-ErrorMsg "Python not found in PATH"
        Write-Status "Install Python from https://python.org/downloads/ or use winget:"
        Write-Status "  winget install Python.Python.3.12"
        exit 1
    }
}

function Check-Docker {
    if ($SkipDockerCheck) {
        Write-Warning "Skipping Docker check (--SkipDockerCheck)"
        return
    }

    Write-Status "Checking Docker..."
    try {
        $docker = Get-Command "docker" -ErrorAction Stop
        $versionOutput = & docker --version 2>&1
        Write-Status "Found: $versionOutput"

        # Check if Docker daemon is running
        $info = & docker info 2>&1
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "Docker is installed but daemon is not running"
            Write-Status "Start Docker Desktop and try again"
            return $false
        }

        # Check WSL2 backend
        if ($info -match "WSL 2") {
            Write-Success "Docker with WSL2 backend detected"
        }

        return $true
    }
    catch {
        Write-Warning "Docker not found"
        Write-Status "Install Docker Desktop from https://www.docker.com/products/docker-desktop/"
        return $false
    }
}

function Check-Tailscale {
    Write-Status "Checking Tailscale..."
    try {
        $tailscale = Get-Command "tailscale" -ErrorAction Stop
        $status = & tailscale status 2>&1
        if ($LASTEXITCODE -eq 0) {
            Write-Success "Tailscale connected"
            return $true
        }
        else {
            Write-Warning "Tailscale installed but not connected"
            Write-Status "Run: tailscale up"
            return $false
        }
    }
    catch {
        Write-Warning "Tailscale not installed"
        Write-Status "Install from https://tailscale.com/download/windows"
        return $false
    }
}

function Create-DataDirectory {
    param([string]$Path)

    Write-Status "Creating data directory: $Path"
    if (-not (Test-Path $Path)) {
        New-Item -ItemType Directory -Path $Path -Force | Out-Null
    }

    # Set permissions for current user
    $acl = Get-Acl $Path
    $rule = New-Object System.Security.AccessControl.FileSystemAccessRule(
        $env:USERNAME,
        "FullControl",
        "ContainerInherit,ObjectInherit",
        "None",
        "Allow"
    )
    $acl.SetAccessRule($rule)
    Set-Acl -Path $Path -AclObject $acl

    Write-Success "Data directory ready"
}

function Install-Worker {
    param(
        [string]$PythonPath,
        [string]$DataDir,
        [string]$HubUrl,
        [string]$EnrollmentToken
    )

    Write-Status "Installing worker dependencies..."

    # Upgrade pip
    & $PythonPath -m pip install --upgrade pip --quiet

    # Install worker package in development mode
    $workerPath = Join-Path $PSScriptRoot "..\.."
    Write-Status "Installing from $workerPath"
    & $PythonPath -m pip install -e "$workerPath[dev]" --quiet

    Write-Success "Dependencies installed"
}

function Create-Config {
    param(
        [string]$DataDir,
        [string]$HubUrl,
        [string]$EnrollmentToken
    )

    Write-Status "Creating configuration..."

    $config = @{
        hub_url = $HubUrl
        data_dir = $DataDir
        name = $env:COMPUTERNAME
        labels = @("os=windows", "arch=$([Environment]::Is64BitOperatingSystem ? 'x64' : 'x86')")
        docker = @{
            binary = "docker"
            default_image = "ghcr.io/openhands/openhands:latest"
            pull_images = $true
            allow_network_jobs = $true
        }
        allow_unsafe_local_execution = $false
        keep_workspaces = 5
        artifact_max_bytes = 2MB
        artifact_inline_max_bytes = 64KB
        http_timeout_seconds = 30
        verify_tls = $true
        log_level = "INFO"
    }

    $configPath = Join-Path $DataDir "config.json"
    $config | ConvertTo-Json -Depth 5 | Set-Content -Path $configPath -Encoding UTF8

    # Set restrictive permissions
    $acl = Get-Acl $configPath
    $rule = New-Object System.Security.AccessControl.FileSystemAccessRule(
        $env:USERNAME,
        "Read,Write",
        "None",
        "Allow"
    )
    $acl.SetAccessRule($rule)
    Set-Acl -Path $configPath -AclObject $acl

    Write-Success "Configuration created at $configPath"
}

function Enroll-Worker {
    param(
        [string]$PythonPath,
        [string]$DataDir,
        [string]$HubUrl,
        [string]$EnrollmentToken
    )

    Write-Status "Enrolling worker with hub..."

    $script = @"
import sys
sys.path.insert(0, r'$PSScriptRoot\..\..')
from supnum_worker.cli import main
sys.argv = ['supnum-worker', 'enroll', '--hub', '$HubUrl', '--token', '$EnrollmentToken', '--data-dir', r'$DataDir', '--write-config']
sys.exit(main())
"@

    & $PythonPath -c $script
    if ($LASTEXITCODE -ne 0) {
        Write-ErrorMsg "Enrollment failed"
        exit 1
    }

    Write-Success "Worker enrolled successfully"
}

function Install-Service {
    param([string]$PythonPath, [string]$DataDir)

    Write-Status "Installing Windows service..."

    $serviceName = "SUPNUMWorker"
    $displayName = "SUPNUM AI COMMAND Worker"
    $description = "SUPNUM AI COMMAND distributed worker daemon"
    $exePath = "$PythonPath"
    $args = "-m supnum_worker run --data-dir `"$DataDir`""

    # Use nssm (Non-Sucking Service Manager) if available, otherwise use sc.exe
    $nssm = Get-Command "nssm" -ErrorAction SilentlyContinue
    if ($nssm) {
        & nssm install $serviceName $exePath $args
        & nssm set $serviceName DisplayName $displayName
        & nssm set $serviceName Description $description
        & nssm set $serviceName Start SERVICE_AUTO_START
        & nssm set $serviceName AppStdout (Join-Path $DataDir "service.log")
        & nssm set $serviceName AppStderr (Join-Path $DataDir "service-error.log")
        & nssm set $serviceName AppRotateFiles 1
        & nssm set $serviceName AppRotateBytes 10485760
        Write-Success "Service installed via NSSM"
    }
    else {
        Write-Warning "NSSM not found, using sc.exe (limited functionality)"
        & sc.exe create $serviceName binPath= "`"$exePath`" $args" DisplayName= "$displayName" start= auto
        Write-Success "Service created via sc.exe (consider installing NSSM for better management)"
    }
}

function Start-ServiceIfRequested {
    param([switch]$StartService)

    if ($StartService) {
        Write-Status "Starting service..."
        $serviceName = "SUPNUMWorker"
        try {
            Start-Service -Name $serviceName -ErrorAction Stop
            Write-Success "Service started"
        }
        catch {
            Write-ErrorMsg "Failed to start service: $($_.Exception.Message)"
        }
    }
}

function Verify-Installation {
    param([string]$PythonPath, [string]$DataDir)

    Write-Status "Verifying installation..."

    # Check if config exists
    $configPath = Join-Path $DataDir "config.json"
    if (-not (Test-Path $configPath)) {
        Write-ErrorMsg "Config file not found"
        return $false
    }

    # Check if credentials exist
    $credPath = Join-Path $DataDir "credentials.json"
    if (-not (Test-Path $credPath)) {
        Write-Warning "Credentials not found - worker may not be enrolled"
    }

    # Try to run worker doctor
    $script = @"
import sys
sys.path.insert(0, r'$PSScriptRoot\..\..')
from supnum_worker.cli import main
sys.argv = ['supnum-worker', 'doctor', '--data-dir', r'$DataDir']
sys.exit(main())
"@
    & $PythonPath -c $script
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "Doctor check reported issues"
    }
    else {
        Write-Success "Doctor check passed"
    }

    return $true
}

# ========== MAIN ==========

Write-Status "========================================"
Write-Status "SUPNUM AI COMMAND Worker Installer"
Write-Status "========================================"

# Check admin rights
if (-not (Check-AdminRights)) {
    Write-ErrorMsg "This installer requires Administrator privileges"
    Write-Status "Run PowerShell as Administrator and try again"
    exit 1
}

# Run checks
Check-OSVersion
$pythonPath = Check-Python
$dockerOk = Check-Docker
$tailscaleOk = Check-Tailscale

if (-not $dockerOk) {
    Write-Warning "Docker not fully ready - worker will be ONLINE_NOT_EXECUTION_READY"
}

if (-not $tailscaleOk) {
    Write-Warning "Tailscale not connected - worker may not reach hub"
}

# Create data directory
Create-DataDirectory -Path $DataDir

# Install worker
Install-Worker -PythonPath $pythonPath -DataDir $DataDir -HubUrl $HubUrl -EnrollmentToken $EnrollmentToken

# Create config
Create-Config -DataDir $DataDir -HubUrl $HubUrl -EnrollmentToken $EnrollmentToken

# Enroll worker
Enroll-Worker -PythonPath $pythonPath -DataDir $DataDir -HubUrl $HubUrl -EnrollmentToken $EnrollmentToken

# Install service if requested
if ($InstallAsService) {
    Install-Service -PythonPath $pythonPath -DataDir $DataDir
    Start-ServiceIfRequested -StartService $StartService
}

# Verify
Verify-Installation -PythonPath $pythonPath -DataDir $DataDir

Write-Status "========================================"
Write-Success "Installation complete!"
Write-Status "========================================"
Write-Status ""
Write-Status "Data directory: $DataDir"
Write-Status "Config: $DataDir\config.json"
Write-Status "Credentials: $DataDir\credentials.json"
Write-Status ""
if ($InstallAsService) {
    Write-Status "Service name: SUPNUMWorker"
    Write-Status "Manage with: sc start/stop SUPNUMWorker"
    Write-Status "Or use NSSM if installed"
}
else {
    Write-Status "Run manually: python -m supnum_worker run --data-dir $DataDir"
}
Write-Status ""
Write-Status "Check status: python -m supnum_worker status --data-dir $DataDir"
Write-Status "View logs:    Get-Content $DataDir\worker.log -Wait"