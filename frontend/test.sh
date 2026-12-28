#!/usr/bin/env bash
# Install the dependencies if needed and run the full suite with minimum coverage.
# Extra arguments are passed to Vitest. Requires Node.js 22.13+; the backend is not needed.
set -euo pipefail
# The absolute path avoids a lowercase drive letter on Windows, which breaks Vitest.
cd "$(cd "$(dirname "$0")" && pwd)"

fail() {
  echo "Error: $1" >&2
  exit 1
}

node -e "const [major, minor] = process.versions.node.split('.').map(Number);
process.exit(major > 22 || (major === 22 && minor >= 13) ? 0 : 1)" >/dev/null 2>&1 ||
  fail "Node.js 22.13 or later is required."

# Reinstall only when package-lock.json has changed since the last successful install.
INSTALLED=node_modules/.dependencies-installed
if [ ! -f "$INSTALLED" ] || [ package-lock.json -nt "$INSTALLED" ]; then
  echo "Installing dependencies..."
  npm ci
  touch "$INSTALLED"
fi

npm run test:coverage -- "$@"
