#!/usr/bin/env bash
# SUPNUM AI COMMAND Worker Installer for Linux/macOS
# Usage: ./install-worker.sh --hub-url <url> --token <token> [options]

set -euo pipefail

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Defaults
DATA_DIR="/var/lib/supnum-worker"
PYTHON_VERSION="3.12"
INSTALL_AS_SERVICE=false
START_SERVICE=false
FORCE_REINSTALL=false
SKIP_DOCKER_CHECK=false
HUB_URL=""
ENROLLMENT_TOKEN=""

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --hub-url) HUB_URL="$2"; shift 2 ;;
        --token) ENROLLMENT_TOKEN="$2"; shift 2 ;;
        --data-dir) DATA_DIR="$2"; shift 2 ;;
        --python-version) PYTHON_VERSION="$2"; shift 2 ;;
        --install-as-service) INSTALL_AS_SERVICE=true; shift ;;
        --start-service) START_SERVICE=true; shift ;;
        --force-reinstall) FORCE_REINSTALL=true; shift ;;
        --skip-docker-check) SKIP_DOCKER_CHECK=true; shift ;;
        -h|--help)
            cat <<EOF
Usage: $0 --hub-url <url> --token <token> [options]

Options:
  --hub-url <url>           Hub URL (required)
  --token <token>           Enrollment token (required)
  --data-dir <path>         Data directory (default: /var/lib/supnum-worker)
  --python-version <ver>    Python version (default: 3.12)
  --install-as-service      Install as systemd service
  --start-service           Start service after install
  --force-reinstall         Reinstall even if already installed
  --skip-docker-check       Skip Docker verification
  -h, --help                Show this help
EOF
            exit 0
            ;;
        *) echo "Unknown option: $1"; exit 1 ;;
    esac
done

# Validate required arguments
if [[ -z "$HUB_URL" || -z "$ENROLLMENT_TOKEN" ]]; then
    echo -e "${RED}Error: --hub-url and --token are required${NC}"
    exit 1
fi

# Helper functions
log() { echo -e "${CYAN}[$(date '+%H:%M:%S')] $*${NC}"; }
success() { echo -e "${GREEN}✓ $*${NC}"; }
warning() { echo -e "${YELLOW}⚠ $*${NC}"; }
error() { echo -e "${RED}✗ $*${NC}"; exit 1; }

check_root() {
    if [[ $EUID -ne 0 ]]; then
        error "This installer must be run as root (use sudo)"
    fi
}

check_os() {
    if [[ -f /etc/os-release ]]; then
        . /etc/os-release
        log "OS: $PRETTY_NAME"
    elif [[ "$(uname)" == "Darwin" ]]; then
        log "OS: macOS $(sw_vers -productVersion)"
    else
        warning "Unknown OS: $(uname -s)"
    fi
}

check_python() {
    log "Checking Python $PYTHON_VERSION..."

    if command -v python3 &>/dev/null; then
        PYTHON_CMD="python3"
    elif command -v python &>/dev/null; then
        PYTHON_CMD="python"
    else
        error "Python not found. Install Python $PYTHON_VERSION+"
    fi

    VERSION=$($PYTHON_CMD --version 2>&1)
    log "Found: $VERSION"

    # Check version
    if $PYTHON_CMD -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"; then
        success "Python version OK"
    else
        warning "Python 3.11+ recommended"
    fi
}

check_docker() {
    if [[ "$SKIP_DOCKER_CHECK" == "true" ]]; then
        warning "Skipping Docker check"
        return 1
    fi

    log "Checking Docker..."
    if command -v docker &>/dev/null; then
        DOCKER_VERSION=$(docker --version 2>&1)
        log "Found: $DOCKER_VERSION"

        if docker info &>/dev/null; then
            success "Docker daemon running"
            return 0
        else
            warning "Docker installed but daemon not running"
            return 1
        fi
    else
        warning "Docker not installed"
        log "Install from: https://docs.docker.com/engine/install/"
        return 1
    fi
}

check_tailscale() {
    log "Checking Tailscale..."
    if command -v tailscale &>/dev/null; then
        if tailscale status &>/dev/null; then
            success "Tailscale connected"
            return 0
        else
            warning "Tailscale installed but not connected"
            log "Run: sudo tailscale up"
            return 1
        fi
    else
        warning "Tailscale not installed"
        log "Install from: https://tailscale.com/download"
        return 1
    fi
}

create_data_dir() {
    log "Creating data directory: $DATA_DIR"
    mkdir -p "$DATA_DIR"
    chown -R "$SUDO_USER:$SUDO_USER" "$DATA_DIR" 2>/dev/null || true
    chmod 750 "$DATA_DIR"
    success "Data directory ready"
}

install_dependencies() {
    log "Installing Python dependencies..."

    # Upgrade pip
    $PYTHON_CMD -m pip install --upgrade pip -q

    # Install worker in development mode
    WORKER_PATH="$(dirname "$0")/../.."
    log "Installing from $WORKER_PATH"
    $PYTHON_CMD -m pip install -e "$WORKER_PATH[dev]" -q

    success "Dependencies installed"
}

create_config() {
    log "Creating configuration..."

    cat > "$DATA_DIR/config.json" <<EOF
{
    "hub_url": "$HUB_URL",
    "data_dir": "$DATA_DIR",
    "name": "$(hostname)",
    "labels": ["os=$(uname -s | tr '[:upper:]' '[:lower:]')", "arch=$(uname -m)"],
    "docker": {
        "binary": "docker",
        "default_image": "ghcr.io/openhands/openhands:latest",
        "pull_images": true,
        "allow_network_jobs": true
    },
    "allow_unsafe_local_execution": false,
    "keep_workspaces": 5,
    "artifact_max_bytes": 2097152,
    "artifact_inline_max_bytes": 65536,
    "http_timeout_seconds": 30,
    "verify_tls": true,
    "log_level": "INFO"
}
EOF

    chmod 640 "$DATA_DIR/config.json"
    chown "$SUDO_USER:$SUDO_USER" "$DATA_DIR/config.json" 2>/dev/null || true
    success "Configuration created at $DATA_DIR/config.json"
}

enroll_worker() {
    log "Enrolling worker with hub..."

    $PYTHON_CMD -c "
import sys
sys.path.insert(0, '$(dirname "$0")/../..')
from supnum_worker.cli import main
sys.argv = ['supnum-worker', 'enroll', '--hub', '$HUB_URL', '--token', '$ENROLLMENT_TOKEN', '--data-dir', '$DATA_DIR', '--write-config']
sys.exit(main())
"

    if [[ $? -ne 0 ]]; then
        error "Enrollment failed"
    fi

    success "Worker enrolled successfully"
}

install_systemd_service() {
    log "Installing systemd service..."

    SERVICE_FILE="/etc/systemd/system/supnum-worker.service"
    cat > "$SERVICE_FILE" <<EOF
[Unit]
Description=SUPNUM AI COMMAND Worker
After=network-online.target docker.service
Wants=network-online.target docker.service

[Service]
Type=simple
User=$SUDO_USER
WorkingDirectory=$DATA_DIR
ExecStart=$(which $PYTHON_CMD) -m supnum_worker run --data-dir $DATA_DIR
Restart=always
RestartSec=10
StandardOutput=append:$DATA_DIR/worker.log
StandardError=append:$DATA_DIR/worker-error.log
Environment=PYTHONUNBUFFERED=1

# Security hardening
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=$DATA_DIR

[Install]
WantedBy=multi-user.target
EOF

    systemctl daemon-reload
    systemctl enable supnum-worker
    success "Systemd service installed and enabled"
}

start_service() {
    if [[ "$START_SERVICE" == "true" ]]; then
        log "Starting service..."
        systemctl start supnum-worker
        sleep 2
        if systemctl is-active --quiet supnum-worker; then
            success "Service started"
        else
            error "Service failed to start. Check logs: journalctl -u supnum-worker -f"
        fi
    fi
}

verify_installation() {
    log "Verifying installation..."

    # Check config
    if [[ ! -f "$DATA_DIR/config.json" ]]; then
        error "Config file not found"
    fi

    # Check credentials
    if [[ ! -f "$DATA_DIR/credentials.json" ]]; then
        warning "Credentials not found - worker may not be enrolled"
    fi

    # Run doctor
    log "Running doctor check..."
    $PYTHON_CMD -c "
import sys
sys.path.insert(0, '$(dirname "$0")/../..')
from supnum_worker.cli import main
sys.argv = ['supnum-worker', 'doctor', '--data-dir', '$DATA_DIR']
sys.exit(main())
"

    if [[ $? -ne 0 ]]; then
        warning "Doctor check reported issues"
    else
        success "Doctor check passed"
    fi
}

# ========== MAIN ==========

log "========================================"
log "SUPNUM AI COMMAND Worker Installer"
log "========================================"

check_root
check_os

# Check Python
check_python

# Check Docker
DOCKER_OK=0
check_docker && DOCKER_OK=1 || true

# Check Tailscale
TAILSCALE_OK=0
check_tailscale && TAILSCALE_OK=1 || true

if [[ $DOCKER_OK -eq 0 ]]; then
    warning "Docker not fully ready - worker will be ONLINE_NOT_EXECUTION_READY"
fi

if [[ $TAILSCALE_OK -eq 0 ]]; then
    warning "Tailscale not connected - worker may not reach hub"
fi

# Create data directory
create_data_dir

# Install dependencies
install_dependencies

# Create config
create_config

# Enroll worker
enroll_worker

# Install service if requested
if [[ "$INSTALL_AS_SERVICE" == "true" ]]; then
    install_systemd_service
    start_service
fi

# Verify
verify_installation

log "========================================"
success "Installation complete!"
log "========================================"
log ""
log "Data directory: $DATA_DIR"
log "Config: $DATA_DIR/config.json"
log "Credentials: $DATA_DIR/credentials.json"
log ""
if [[ "$INSTALL_AS_SERVICE" == "true" ]]; then
    log "Service: supnum-worker"
    log "Manage: sudo systemctl start/stop/status supnum-worker"
    log "Logs: sudo journalctl -u supnum-worker -f"
else
    log "Run manually: $PYTHON_CMD -m supnum_worker run --data-dir $DATA_DIR"
fi
log ""
log "Check status: $PYTHON_CMD -m supnum_worker status --data-dir $DATA_DIR"
log "View logs: tail -f $DATA_DIR/worker.log"