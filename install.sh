#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[[ "$(uname -s)" == "Darwin" ]] || { echo "This installer currently supports macOS only." >&2; exit 1; }

require() { command -v "$1" >/dev/null 2>&1 || { printf 'Missing prerequisite: %s\n' "$1" >&2; exit 1; }; }
require python3
require node
require npm
require go
python3 -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' || { echo "Python 3.10+ required." >&2; exit 1; }
node -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 20 ? 0 : 1)' || { echo "Node.js 20+ required." >&2; exit 1; }
go version | grep -Eq 'go1\.(2[2-9]|[3-9][0-9])\.' || { echo "Go 1.22+ required." >&2; exit 1; }

DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_HOME="$DATA_HOME/my-coustume-editor-setup"
BIN_DIR="$HOME/.local/bin"
mkdir -p "$APP_HOME/src" "$APP_HOME/toolkit" "$BIN_DIR"
cp "$ROOT/src/desk.py" "$APP_HOME/src/desk.py"
cp "$ROOT/bin/desk" "$BIN_DIR/desk"
cp "$ROOT/bin/editor-tools" "$BIN_DIR/editor-tools"
rm -rf "$APP_HOME/toolkit/dist"
mkdir -p "$APP_HOME/toolkit"
chmod 755 "$APP_HOME/src/desk.py" "$BIN_DIR/desk" "$BIN_DIR/editor-tools"

echo "Building TypeScript toolkit…"
npm --prefix "$ROOT/toolkit" install --include=dev --no-audit --no-fund --progress=false
npm --prefix "$ROOT/toolkit" run build
rm -rf "$APP_HOME/toolkit/dist"
cp -R "$ROOT/toolkit/dist" "$APP_HOME/toolkit/dist"

echo "Building Go diagnostics…"
go build -C "$ROOT" -o "$BIN_DIR/editor-doctor" ./cmd/editor-doctor
chmod 755 "$BIN_DIR/editor-doctor"

if ! command -v fresh >/dev/null 2>&1; then
  echo "Fresh was not found. Install it from https://getfresh.dev/ and rerun ./install.sh."
fi
if [[ ! -f "${XDG_CONFIG_HOME:-$HOME/.config}/my-coustume-editor-setup/config.json" ]]; then
  python3 "$APP_HOME/src/desk.py" setup
else
  python3 "$APP_HOME/src/desk.py" install
fi

cat <<'EOF'

◈ Installed My coustume editor setup.

Next:
  1. Restart Terminal or run: source ~/.zshrc
  2. Select JetBrainsMono Nerd Font Mono in Terminal > Settings > Profiles > Text
  3. Open Fresh in a project: fresh .
  4. Launch the archive desk: desk
  5. Check your toolchain: editor-tools doctor
  6. Validate config: editor-tools config validate

Install and authenticate your selected AI provider separately.
EOF
