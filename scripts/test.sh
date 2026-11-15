#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
printf '\n== Python unit tests ==\n'
python3 -m unittest discover -s tests -v
printf '\n== TypeScript toolkit tests ==\n'
npm --prefix toolkit install --include=dev
npm --prefix toolkit test
printf '\n== Go tests and vet ==\n'
go test ./...
go vet ./...
printf '\n== Shell syntax ==\n'
bash -n install.sh uninstall.sh scripts/test.sh scripts/publish.sh
printf '\nAll local checks passed.\n'
