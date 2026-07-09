# SIGNVERSE — Kubernetes Deployment (Option 2)

Deploy SIGNVERSE to any Kubernetes cluster (GKE, EKS, AKS, DigitalOcean, minikube).

## Prerequisites

| Requirement | Notes |
|-------------|--------|
| Kubernetes 1.27+ | 4 GB+ RAM per node recommended |
| `kubectl` configured | `kubectl cluster-info` works |
| NGINX Ingress Controller | [Install guide](https://kubernetes.github.io/ingress-nginx/deploy/) |
| GHCR images public OR pull secret | Packages at `ghcr.io/deekshashetty7/singnverse/*` |
| Domain (optional) | Point DNS A record to ingress external IP |

**Minimum cluster size:** 2 nodes, 4 vCPU, 8 GB RAM total.

---

## Step 1 — Configure secrets

Edit `k8s/secrets.yaml` **before** applying:

```yaml
POSTGRES_PASSWORD: "your-strong-db-password"
DATABASE_URL: "postgresql+asyncpg://signtalk:your-strong-db-password@postgres:5432/signtalk"
SECRET_KEY: "your-long-random-secret"
OPENAI_API_KEY: "sk-..."
```

Password in `POSTGRES_PASSWORD` and `DATABASE_URL` must match.

---

## Step 2 — Configure domain & CORS

1. **`k8s/ingress.yaml`** — replace `signtalk.example.com` with your domain.
2. **`k8s/configmap.yaml`** — set `CORS_ORIGINS` to `https://your-domain.com`.

For TLS with cert-manager, uncomment the `tls:` block and `cert-manager.io/cluster-issuer` annotation in `ingress.yaml`.

---

## Step 3 — GHCR image access (if packages are private)

```bash
kubectl create namespace signtalk --dry-run=client -o yaml | kubectl apply -f -

kubectl create secret docker-registry ghcr-secret \
  --namespace=signtalk \
  --docker-server=ghcr.io \
  --docker-username=deekshashetty7 \
  --docker-password=YOUR_GITHUB_PAT \
  --docker-email=deekshashetty7@users.noreply.github.com
```

Add to each Deployment `spec.template.spec`:

```yaml
imagePullSecrets:
  - name: ghcr-secret
```

Or make packages public: **GitHub → Packages → singnverse → Package settings → Change visibility**.

---

## Step 4 — Deploy

```bash
chmod +x scripts/k8s-apply.sh
./scripts/k8s-apply.sh
```

Or manually:

```bash
kubectl apply -k k8s/
```

Watch rollout:

```bash
kubectl get pods -n signtalk -w
```

Recognition service downloads the HF model on first start (~1–3 min).

---

## Step 5 — Get your URL

```bash
kubectl get ingress -n signtalk
```

Note the `ADDRESS` (ingress external IP). Point your domain's A record to it.

Test:

```bash
curl -s https://your-domain.com/api/health
# or without TLS:
curl -s http://INGRESS_IP/ -H "Host: your-domain.com"
```

---

## Step 6 — Auto-deploy from GitHub Actions

1. **Settings → Secrets and variables → Actions → Variables**
   - Name: `DEPLOY_MODE`
   - Value: `k8s`

2. **Settings → Secrets and variables → Actions → Secrets**
   - Name: `KUBE_CONFIG`
   - Value: base64-encoded kubeconfig:

```bash
# Linux/macOS
cat ~/.kube/config | base64 -w 0

# Windows PowerShell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("$env:USERPROFILE\.kube\config"))
```

3. Push to `main` — CI builds images, then runs `kubectl apply -k k8s/` with image tag = commit SHA.

---

## Architecture in cluster

```
Ingress (nginx)
  ├── /        → frontend:80
  ├── /api     → backend:8000
  └── /ws      → backend:8000 (WebSocket)

backend → vision, recognition, llm, tts, translation, postgres
recognition → PVC (HF model cache)
postgres    → StatefulSet + schema init ConfigMap
```

---

## Useful commands

```bash
# Logs
kubectl logs -n signtalk deployment/backend -f
kubectl logs -n signtalk deployment/recognition-service -f

# Restart after secret change
kubectl rollout restart deployment/backend -n signtalk

# Delete everything
kubectl delete -k k8s/

# Scale frontend
kubectl scale deployment/frontend -n signtalk --replicas=3
```

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `ImagePullBackOff` | Make GHCR public or add `ghcr-secret` |
| `recognition-service` not ready | Wait for HF download; check logs |
| `backend` CrashLoop | Check `DATABASE_URL` matches postgres password |
| CORS errors in browser | Update `CORS_ORIGINS` in configmap, restart backend |
| WebSocket fails | Ensure ingress has `websocket-services: backend` annotation |
| Postgres empty tables | Delete PVC and redeploy (only on fresh install) |

---

## Files reference

| File | Purpose |
|------|---------|
| `k8s/kustomization.yaml` | Bundles all manifests + DB schema |
| `k8s/secrets.yaml` | DB, API keys (edit before deploy) |
| `k8s/configmap.yaml` | Service URLs, CORS, LLM settings |
| `k8s/ingress.yaml` | External HTTP routing |
| `k8s/recognition-pvc.yaml` | Model cache storage |
| `scripts/k8s-apply.sh` | One-command deploy |
