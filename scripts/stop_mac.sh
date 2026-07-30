#!/usr/bin/env bash
# Stop and remove the FinAlly container (PLAN.md §11). Does NOT remove the
# `db/` volume mount, so data persists across restarts. Idempotent.
set -euo pipefail

CONTAINER_NAME="finally"

if docker ps -a --format '{{.Names}}' | grep -qx "$CONTAINER_NAME"; then
  echo "Stopping and removing '$CONTAINER_NAME'..."
  docker rm -f "$CONTAINER_NAME" >/dev/null
  echo "Stopped."
else
  echo "'$CONTAINER_NAME' is not running."
fi
