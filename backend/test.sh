#!/usr/bin/env bash
# Suite completa con cobertura mínima. Requiere el entorno virtual activado y .env.test.
set -euo pipefail
cd "$(dirname "$0")"

docker compose up -d --wait postgres_test
python -m pytest --cov --cov-report=term-missing "$@"
