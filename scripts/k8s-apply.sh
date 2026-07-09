#!/usr/bin/env bash
# Apply SIGNVERSE manifests to the current kubectl context.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_DIR"

if ! command -v kubectl >/dev/null 2>&1; then
  echo "kubectl not found. Install kubectl and configure cluster access."
  exit 1
fi

if command -v kustomize >/dev/null 2>&1; then
  echo "==> kubectl apply -k k8s/"
  kubectl apply -k k8s/
elif kubectl version --client 2>/dev/null | grep -q kustomize; then
  echo "==> kubectl apply -k k8s/ (built-in kustomize)"
  kubectl apply -k k8s/
else
  echo "==> kustomize build | kubectl apply -f -"
  kubectl kustomize k8s/ | kubectl apply -f -
fi

echo "==> Waiting for core deployments"
kubectl rollout status deployment/backend -n signtalk --timeout=300s || true
kubectl rollout status deployment/frontend -n signtalk --timeout=180s || true
kubectl rollout status deployment/recognition-service -n signtalk --timeout=300s || true

echo ""
echo "==> Pods"
kubectl get pods -n signtalk
echo ""
echo "==> Ingress"
kubectl get ingress -n signtalk
