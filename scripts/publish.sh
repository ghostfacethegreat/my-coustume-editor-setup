#!/usr/bin/env bash
set -euo pipefail

OWNER="ghostfacethegreat"
REPO="my-coustume-editor-setup"
FULL_NAME="$OWNER/$REPO"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

for tool in git gh python3 node npm go; do
  command -v "$tool" >/dev/null 2>&1 || { echo "Missing required command: $tool" >&2; exit 1; }
done
gh auth status >/dev/null 2>&1 || { echo "Run 'gh auth login' first." >&2; exit 1; }

printf '\n◈ Running the complete release test suite…\n'
"$ROOT/scripts/test.sh"

cd "$ROOT"
if [[ ! -d .git ]]; then
  git init -b main
fi
branch="$(git branch --show-current)"
if [[ "$branch" != "main" ]]; then
  git branch -M main
fi
if ! git config user.name >/dev/null 2>&1 || ! git config user.email >/dev/null 2>&1; then
  login="$(gh api user --jq .login)"
  id="$(gh api user --jq .id)"
  git config user.name "$login"
  git config user.email "${id}+${login}@users.noreply.github.com"
fi

git add -A
if ! git diff --cached --quiet; then
  git commit -m "Release 0.3.0: standalone Fresh editor environment"
fi

if gh repo view "$FULL_NAME" >/dev/null 2>&1; then
  expected="https://github.com/$FULL_NAME.git"
  if git remote get-url origin >/dev/null 2>&1; then
    actual="$(git remote get-url origin)"
    if [[ "$actual" != "$expected" && "$actual" != "git@github.com:$FULL_NAME.git" ]]; then
      echo "origin already points to another repository: $actual" >&2
      exit 1
    fi
  else
    git remote add origin "$expected"
  fi
  git push -u origin main
else
  echo "Creating the new public repository $FULL_NAME…"
  gh repo create "$FULL_NAME" --public \
    --description "A customizable Fresh terminal editor setup with a glyph-rich dark archive UI, AI CLI integrations, TypeScript tools, and Go diagnostics." \
    --source "$ROOT" --remote origin --push
fi

printf '\nPublished successfully: https://github.com/%s/%s\n' "$OWNER" "$REPO"
