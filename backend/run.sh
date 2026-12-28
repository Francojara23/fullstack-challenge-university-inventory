#!/usr/bin/env bash
# Start the API with its database, migrations and initial sessions.
# Requires Docker running, .env and .env.test (see README.md).
set -euo pipefail
cd "$(dirname "$0")"

fail() {
  echo "Error: $1" >&2
  exit 1
}

api_is_ready() {
  docker compose exec -T backend python -c \
    "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=2)" \
    >/dev/null 2>&1
}

docker info >/dev/null 2>&1 || fail "Docker is not installed or not running."

# Docker Compose needs .env.test to read its configuration, even though only the API is started.
for env_file in .env .env.test; do
  [ -f "$env_file" ] || fail "backend/$env_file is missing. Create it as explained in README.md."
done

docker compose up --build -d backend

echo "Waiting for the API..."
for _ in {1..30}; do
  if api_is_ready; then
    echo "API ready: http://localhost:8000"
    echo "Swagger:   http://localhost:8000/docs"
    echo "Logs:      docker compose logs -f backend"
    echo "Stop:      docker compose down"
    exit 0
  fi
  sleep 1
done

docker compose logs --tail 30 backend >&2
fail "The API did not start."
