# =============================================================================
# k8s-pulse — Fast Demo Cleanup Script (Windows PowerShell)
# Removes all demo Kubernetes resources cleanly in ~2 seconds so you can
# reset between rehearsals (keeps Minikube running and images cached!).
# =============================================================================
$ErrorActionPreference = "Stop"

Write-Host "[INFO]  Cleaning up k8s-pulse demo resources in default namespace..." -ForegroundColor Cyan

& kubectl delete hpa k8s-pulse-hpa --ignore-not-found=true
& kubectl delete service k8s-pulse-svc --ignore-not-found=true
& kubectl delete deployment k8s-pulse --ignore-not-found=true
& kubectl delete configmap k8s-pulse-config --ignore-not-found=true

Write-Host "[INFO]  Waiting for Pods to terminate..." -ForegroundColor Cyan
& kubectl wait --for=delete pod -l app=k8s-pulse --timeout=30s 2>$null

Write-Host "[OK]    Demo cluster is completely clean! Minikube & images remain warm." -ForegroundColor Green
& kubectl get pods
