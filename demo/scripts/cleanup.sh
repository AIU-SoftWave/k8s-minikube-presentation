#!/usr/bin/env bash
# =============================================================================
# k8s-pulse — Fast Demo Cleanup Script (Linux / macOS / WSL)
# Removes all demo Kubernetes resources cleanly in ~2 seconds so you can
# reset between rehearsals (keeps Minikube running and images cached!).
# =============================================================================
set -euo pipefail

GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}[INFO]${NC} Cleaning up k8s-pulse demo resources in default namespace..."

kubectl delete hpa k8s-pulse-hpa --ignore-not-found=true
kubectl delete service k8s-pulse-svc --ignore-not-found=true
kubectl delete deployment k8s-pulse --ignore-not-found=true
kubectl delete configmap k8s-pulse-config --ignore-not-found=true

echo -e "${BLUE}[INFO]${NC} Waiting for Pods to terminate..."
kubectl wait --for=delete pod -l app=k8s-pulse --timeout=30s 2>/dev/null || true

echo -e "${GREEN}[OK]${NC}   Demo cluster is completely clean! Minikube & images remain warm."
kubectl get pods
