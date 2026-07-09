# SIGNVERSE Deployment Guide

## Option 1 — VPS (recommended for demo)

### One-time server setup

1. Provision Ubuntu 22.04+ VPS (2 GB RAM minimum, 4 GB recommended).
2. Install Docker and Docker Compose plugin.
3. Clone the repo:

```bash
sudo mkdir -p /opt/singnverse
sudo chown $USER:$USER /opt/singnverse
git clone https://github.com/deekshashetty7/SINGNVERSE.git /opt/singnverse
cd /opt/singnverse
```

4. Configure environment:

```bash
cp .env.production.example .env
nano .env   # set POSTGRES_PASSWORD, SECRET_KEY, CORS_ORIGINS, OPENAI_API_KEY
```

5. Make GHCR images public (or `docker login ghcr.io` on the VPS).

6. Deploy:

```bash
chmod +x scripts/deploy-vps.sh
./scripts/deploy-vps.sh
```

App is available at `http://YOUR_SERVER_IP` (port 80).

### Auto-deploy from GitHub Actions

1. **Settings → Secrets and variables → Actions → Variables**
   - `DEPLOY_MODE` = `vps`

2. **Secrets**
   - `VPS_HOST` — server IP or hostname
   - `VPS_USER` — SSH user (e.g. `ubuntu`)
   - `VPS_SSH_KEY` — private SSH key
   - `VPS_REPO_DIR` — optional, default `/opt/singnverse`

3. Push to `main` — CI builds images, then SSH deploys.

---

## Option 2 — Kubernetes

**Full guide:** [k8s/K8S_SETUP.md](../k8s/K8S_SETUP.md)

Quick start:

```bash
# 1. Edit k8s/secrets.yaml and k8s/ingress.yaml (domain)
# 2. Deploy
./scripts/k8s-apply.sh
```

GitHub Actions CD: set variable `DEPLOY_MODE=k8s` and secret `KUBE_CONFIG` (base64 kubeconfig).

---

## Vocabulary alignment

Camera recognition uses **35 signs** (A–Z + 9 words). Voice→sign adds **CALL** and **ME** as voice-only glosses. Shared source: `shared/isl_vocabulary.json`.

---

## Images

All production images:

```
ghcr.io/deekshashetty7/singnverse/<service>:latest
ghcr.io/deekshashetty7/singnverse/<service>:<git-sha>
```

Services: `backend`, `frontend`, `vision-service`, `recognition-service`, `llm-service`, `tts-service`, `translation-service`.
