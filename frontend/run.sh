#!/usr/bin/env bash
# Build and start the application with nginx.
# Requires Docker running and, to use the application, the backend (see README.md).
set -euo pipefail
cd "$(dirname "$0")"

fail() {
  echo "Error: $1" >&2
  exit 1
}

responds() {
  docker compose exec -T frontend wget -q --spider -T 5 "http://127.0.0.1$1" >/dev/null 2>&1
}

docker info >/dev/null 2>&1 || fail "Docker is not installed or not running."

docker compose up --build -d frontend

echo "Waiting for the application..."
for _ in {1..30}; do
  if responds /; then
    echo "Application ready: http://localhost:3000"
    echo "Logs:              docker compose logs -f frontend"
    echo "Stop:              docker compose down"
    responds /api/health || echo "Warning: the API does not respond. Start it with backend/run.sh." >&2
    exit 0
  fi
  sleep 1
done

docker compose logs --tail 30 frontend >&2
fail "The application did not start."
