#!/usr/bin/env bash
set -euo pipefail

ZSHRC="$HOME/.zshrc"
if [[ -f "$ZSHRC" ]]; then
  python3 - "$ZSHRC" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
start, end = "# >>> my-coustume-editor-setup >>>", "# <<< my-coustume-editor-setup <<<"
if start in text and end in text:
    before, tail = text.split(start, 1)
    _, after = tail.split(end, 1)
    path.write_text(before.rstrip() + ("\n" if before.strip() and after else "") + after.lstrip("\n"), encoding="utf-8")
    print("Removed the editor setup's marked zsh block.")
else:
    print("No editor setup block found in .zshrc.")
PY
fi

rm -f "$HOME/.local/bin/desk" "$HOME/.local/bin/editor-tools" "$HOME/.local/bin/editor-doctor"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
rm -rf "$DATA_HOME/my-coustume-editor-setup"
echo "Removed launchers and the installed app copy."
echo "User config, Fresh settings/themes, OpenCode instructions, and timestamped backups were retained."
