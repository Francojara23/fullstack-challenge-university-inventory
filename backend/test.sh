#!/usr/bin/env bash
# Prepare whatever is missing (virtual environment, dependencies, test database) and run the
# full suite with minimum coverage. Extra arguments are passed to pytest.
# Requires Docker running, Python 3.14+ and .env.test (see README.md).
set -euo pipefail
cd "$(dirname "$0")"

fail() {
  echo "Error: $1" >&2
  exit 1
}

venv_python() {
  local path
  for path in .venv/bin/python .venv/Scripts/python.exe; do
    if [ -x "$path" ]; then
      echo "$path"
      return
    fi
  done
}

create_venv() {
  local candidate
  for candidate in "python3.14" "python3" "python" "py -3.14"; do
    # Unquoted on purpose: "py -3.14" is a command with an argument.
    if $candidate -c "import sys; sys.exit(sys.version_info < (3, 14))" >/dev/null 2>&1; then
      echo "Creating the virtual environment..."
      $candidate -m venv .venv
      return
    fi
  done
  fail "Python 3.14 or later is required."
}

docker info >/dev/null 2>&1 || fail "Docker is not installed or not running."

[ -f .env.test ] || fail "backend/.env.test is missing. Create it as explained in README.md."

[ -n "$(venv_python)" ] || create_venv
PYTHON="$(venv_python)"

# Reinstall only when pyproject.toml has changed since the last successful install.
INSTALLED=.venv/.dependencies-installed
if [ ! -f "$INSTALLED" ] || [ pyproject.toml -nt "$INSTALLED" ]; then
  echo "Installing dependencies..."
  "$PYTHON" -m pip install --quiet --disable-pip-version-check -e ".[dev]"
  touch "$INSTALLED"
fi

docker compose up -d --wait postgres_test
"$PYTHON" -m pytest --cov --cov-report=term-missing "$@"
