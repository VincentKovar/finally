#!/usr/bin/env bash
# Build (if needed) and run the FinAlly Docker container (PLAN.md §11).
# Idempotent: safe to run multiple times. Pass --build to force a rebuild.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

IMAGE_NAME="finally"
CONTAINER_NAME="finally"
PORT=8000
FORCE_BUILD=false
NO_BROWSER=false

for arg in "$@"; do
  case "$arg" in
    --build) FORCE_BUILD=true ;;
    --no-browser) NO_BROWSER=true ;;
  esac
done

if [ ! -f .env ]; then
  echo "Warning: .env not found. Copy .env.example to .env and set OPENROUTER_API_KEY." >&2
fi

mkdir -p db

if [ "$FORCE_BUILD" = true ] || ! docker image inspect "$IMAGE_NAME" >/dev/null 2>&1; then
  echo "Building $IMAGE_NAME image..."
  docker build -t "$IMAGE_NAME" .
fi

# Remove any existing container with the same name so this is idempotent.
if docker ps -a --format '{{.Names}}' | grep -qx "$CONTAINER_NAME"; then
  echo "Removing existing '$CONTAINER_NAME' container..."
  docker rm -f "$CONTAINER_NAME" >/dev/null
fi

echo "Starting $CONTAINER_NAME..."
docker run -d \
  --name "$CONTAINER_NAME" \
  -p "${PORT}:8000" \
  -v "$(pwd)/db:/app/db" \
  --env-file .env \
  "$IMAGE_NAME"

echo "FinAlly is starting at http://localhost:${PORT}"

if [ "$NO_BROWSER" = false ]; then
  sleep 1
  open "http://localhost:${PORT}" 2>/dev/null || true
fi
