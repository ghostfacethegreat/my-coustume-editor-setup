#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

printf '\n== Python unit tests ==\n'
python3 -m unittest discover -s tests -v

printf '\n== TypeScript toolkit dependencies ==\n'
if [[ ! -x "$ROOT/toolkit/node_modules/.bin/tsc" || ! -d "$ROOT/toolkit/node_modules/@types/node" ]]; then
  echo "Installing the TypeScript development dependencies (internet access required)…"
  if ! npm --prefix "$ROOT/toolkit" install --include=dev --no-audit --no-fund --progress=false --fetch-retries=1 --fetch-timeout=45000; then
    echo "Could not download TypeScript development dependencies from npm." >&2
    echo "Check your internet connection, then run: npm --prefix toolkit install --include=dev --no-audit --no-fund" >&2
    exit 1
  fi
fi

printf '\n== TypeScript toolkit tests ==\n'
npm --prefix "$ROOT/toolkit" test

printf '\n== Go tests and vet ==\n'
go test ./...
go vet ./...

printf '\n== Shell syntax ==\n'
bash -n install.sh uninstall.sh scripts/test.sh scripts/publish.sh

printf '\nAll local checks passed.\n'
