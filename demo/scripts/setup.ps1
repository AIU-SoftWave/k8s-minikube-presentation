# =============================================================================
# k8s-pulse — Pre-Flight Setup Script (Windows PowerShell)
# Checks prerequisites, starts Minikube if needed, and builds both
# k8s-pulse:v1.0 and k8s-pulse:v2.0 inside Minikube's image store.
# =============================================================================
$ErrorActionPreference = "Stop"

function Write-Info($msg)    { Write-Host "[INFO]  $msg" -ForegroundColor Cyan }
function Write-Ok($msg)      { Write-Host "[OK]    $msg" -ForegroundColor Green }
function Write-WarnMsg($msg) { Write-Host "[WARN]  $msg" -ForegroundColor Yellow }
function Write-Err($msg)     { Write-Host "[ERROR] $msg" -ForegroundColor Red }

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$DemoDir   = Split-Path -Parent $ScriptDir
$AppDir    = Join-Path $DemoDir "app"

Write-Host "==============================================================" -ForegroundColor Cyan
Write-Host "   k8s-pulse — Kubernetes (Minikube) Live Demo Setup          " -ForegroundColor Cyan
Write-Host "==============================================================" -ForegroundColor Cyan

# 1. Check prerequisites
foreach ($cmd in @("docker", "minikube", "kubectl")) {
    $found = Get-Command $cmd -ErrorAction SilentlyContinue
    if (-not $found) {
        Write-Err "Required command '$cmd' is not installed or not in PATH."
        Write-Host "Please check demo/DEMO_GUIDE.md for installation instructions."
        exit 1
    }
    Write-Ok "Found $cmd ($($found.Source))"
}

# Ensure Docker Desktop is running
docker info *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Err "Docker daemon is not running. Please start Docker Desktop first."
    exit 1
}
Write-Ok "Docker Desktop is running"

# 2. Start Minikube if not running
$mkHost = & minikube status --format='{{.Host}}' 2>$null
if ($mkHost -match "Running") {
    Write-Ok "Minikube is already running"
} else {
    Write-Info "Starting Minikube cluster (driver=docker)..."
    & minikube start --driver=docker
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Write-Ok "Minikube started successfully"
}

& kubectl config use-context minikube *> $null
Write-Ok "kubectl context set to 'minikube'"

# 3. Build v1.0 and v2.0 images inside Minikube
Write-Info "Building k8s-pulse:v1.0 and k8s-pulse:v2.0 from '$AppDir'..."

$usedDockerEnv = $false
try {
    $envScript = & minikube -p minikube docker-env --shell powershell 2>$null
    if ($LASTEXITCODE -eq 0 -and $envScript) {
        Write-Info "Pointing Docker CLI to Minikube's internal Docker daemon..."
        $envScript | Invoke-Expression
        $usedDockerEnv = $true
    }
} catch {
    $usedDockerEnv = $false
}

if ($usedDockerEnv) {
    Write-Info "Building k8s-pulse:v1.0 (Blue UI)..."
    & docker build --build-arg APP_VERSION=v1.0 -t k8s-pulse:v1.0 "$AppDir"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Write-Ok "Built k8s-pulse:v1.0 inside Minikube"

    Write-Info "Building k8s-pulse:v2.0 (Emerald Rolling-Update UI)..."
    & docker build --build-arg APP_VERSION=v2.0 -t k8s-pulse:v2.0 "$AppDir"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Write-Ok "Built k8s-pulse:v2.0 inside Minikube"
} else {
    Write-WarnMsg "minikube docker-env unavailable. Using local build + 'minikube image load' fallback..."
    & docker build --build-arg APP_VERSION=v1.0 -t k8s-pulse:v1.0 "$AppDir"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & docker build --build-arg APP_VERSION=v2.0 -t k8s-pulse:v2.0 "$AppDir"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Info "Loading k8s-pulse:v1.0 into Minikube..."
    & minikube image load k8s-pulse:v1.0
    Write-Info "Loading k8s-pulse:v2.0 into Minikube..."
    & minikube image load k8s-pulse:v2.0
    Write-Ok "Loaded both images into Minikube"
}

Write-Info "Verifying images in Minikube:"
& minikube image ls | Select-String "k8s-pulse"

Write-Host ""
Write-Host "==============================================================" -ForegroundColor Green
Write-Host "   PRE-FLIGHT COMPLETE — READY FOR LIVE 4-MINUTE DEMO!        " -ForegroundColor Green
Write-Host "==============================================================" -ForegroundColor Green
Write-Host "Next step when presenting:"
Write-Host "  kubectl apply -f demo/k8s/configmap.yaml -f demo/k8s/deployment-v1.yaml -f demo/k8s/service.yaml"
Write-Host "  minikube service k8s-pulse-svc --url"
