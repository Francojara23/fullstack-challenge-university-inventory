#!/usr/bin/env bash
# Full suite with minimum coverage. Requires the virtual environment activated and .env.test.
set -euo pipefail
cd "$(dirname "$0")"

docker compose up -d --wait postgres_test
python -m pytest --cov --cov-report=term-missing "$@"
