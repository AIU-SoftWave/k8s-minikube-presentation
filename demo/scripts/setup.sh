#!/usr/bin/env bash
# =============================================================================
# k8s-pulse — Pre-Flight Setup Script (Linux / macOS / WSL)
# Checks prerequisites, starts Minikube if needed, and builds both
# k8s-pulse:v1.0 and k8s-pulse:v2.0 inside Minikube's image store.
# =============================================================================
set -euo pipefail

GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

info()    { echo -e "${BLUE}[INFO]${NC}  $*"; }
success() { echo -e "${GREEN}[OK]${NC}    $*"; }
warn()    { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error()   { echo -e "${RED}[ERROR]${NC} $*" >&2; }

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEMO_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
APP_DIR="${DEMO_DIR}/app"

echo -e "${BLUE}==============================================================${NC}"
echo -e "${BLUE}   k8s-pulse — Kubernetes (Minikube) Live Demo Setup          ${NC}"
echo -e "${BLUE}==============================================================${NC}"

# 1. Check prerequisites
for cmd in docker minikube kubectl; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    error "Required command '$cmd' is not installed or not in PATH."
    echo "Please check demo/DEMO_GUIDE.md for installation instructions."
    exit 1
  fi
  success "Found $cmd ($(command -v "$cmd"))"
done

# Ensure Docker daemon is reachable
if ! docker info >/dev/null 2>&1; then
  error "Docker daemon is not running. Please start Docker / Docker Desktop first."
  exit 1
fi
success "Docker daemon is running"

# 2. Start Minikube if not already running
if minikube status --format='{{.Host}}' 2>/dev/null | grep -qi "Running"; then
  success "Minikube is already running"
else
  info "Starting Minikube cluster (driver=docker)..."
  minikube start --driver=docker
  success "Minikube started successfully"
fi

# Verify kubectl context points to minikube
kubectl config use-context minikube >/dev/null 2>&1 || true
success "kubectl context set to 'minikube'"

# 3. Build v1.0 and v2.0 images inside Minikube
info "Building k8s-pulse:v1.0 and k8s-pulse:v2.0 from ${APP_DIR}..."

if DOCKER_ENV_OUT="$(minikube -p minikube docker-env 2>/dev/null)"; then
  info "Pointing Docker CLI to Minikube's internal Docker daemon..."
  eval "${DOCKER_ENV_OUT}"

  info "Building k8s-pulse:v1.0 (Blue UI)..."
  docker build --build-arg APP_VERSION=v1.0 -t k8s-pulse:v1.0 "${APP_DIR}"
  success "Built k8s-pulse:v1.0 inside Minikube"

  info "Building k8s-pulse:v2.0 (Emerald Rolling-Update UI)..."
  docker build --build-arg APP_VERSION=v2.0 -t k8s-pulse:v2.0 "${APP_DIR}"
  success "Built k8s-pulse:v2.0 inside Minikube"
else
  warn "minikube docker-env unavailable (e.g., containerd runtime). Using local build + 'minikube image load' fallback..."

  docker build --build-arg APP_VERSION=v1.0 -t k8s-pulse:v1.0 "${APP_DIR}"
  docker build --build-arg APP_VERSION=v2.0 -t k8s-pulse:v2.0 "${APP_DIR}"

  info "Loading k8s-pulse:v1.0 into Minikube..."
  minikube image load k8s-pulse:v1.0
  info "Loading k8s-pulse:v2.0 into Minikube..."
  minikube image load k8s-pulse:v2.0
  success "Loaded both images into Minikube"
fi

# 4. Verify images are visible inside Minikube
info "Verifying images in Minikube:"
minikube image ls | grep "k8s-pulse" || docker images | grep "k8s-pulse" || true

echo ""
echo -e "${GREEN}==============================================================${NC}"
echo -e "${GREEN}   PRE-FLIGHT COMPLETE — READY FOR LIVE 4-MINUTE DEMO!        ${NC}"
echo -e "${GREEN}==============================================================${NC}"
echo "Next step when presenting:"
echo "  kubectl apply -f demo/k8s/configmap.yaml -f demo/k8s/deployment-v1.yaml -f demo/k8s/service.yaml"
echo "  minikube service k8s-pulse-svc --url"
