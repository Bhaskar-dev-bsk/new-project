#!/usr/bin/env bash
# Deploy SIGNVERSE on a VPS using GHCR images.
# Run ON the server after cloning the repo, or via CI SSH.
set -euo pipefail

REPO_DIR="${REPO_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
cd "$REPO_DIR"

if [[ ! -f .env ]]; then
  echo "Missing .env — copy .env.production.example and edit secrets."
  exit 1
fi

# shellcheck disable=SC1091
source .env

IMAGE_TAG="${IMAGE_TAG:-latest}"
GHCR_IMAGE_PREFIX="${GHCR_IMAGE_PREFIX:-ghcr.io/deekshashetty7/singnverse}"

echo "==> Pulling images (${GHCR_IMAGE_PREFIX}/*:${IMAGE_TAG})"
export GHCR_IMAGE_PREFIX IMAGE_TAG
docker compose -f docker-compose.prod.yml pull

echo "==> Starting stack"
docker compose -f docker-compose.prod.yml up -d --remove-orphans

echo "==> Health check"
sleep 5
curl -fsS "http://127.0.0.1:${HTTP_PORT:-80}/" >/dev/null

echo "==> Deploy complete"
docker compose -f docker-compose.prod.yml ps
