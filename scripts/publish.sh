#!/usr/bin/env bash
set -Eeuo pipefail

OWNER="ghostfacethegreat"
REPO="my-coustume-editor-setup"
FULL_NAME="$OWNER/$REPO"
DESCRIPTION="A customizable Fresh terminal editor setup with a glyph-rich dark archive UI, AI CLI integrations, TypeScript tooling, and Go diagnostics."
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

say() { printf '\n\033[1;36m◈ %s\033[0m\n' "$1"; }
fail() { printf '\nERROR: %s\n' "$1" >&2; exit 1; }

command -v brew >/dev/null 2>&1 || fail "Homebrew is required to install missing build tools. Install it from https://brew.sh, then rerun this publisher."
for pair in "git:git" "gh:gh" "python3:python" "node:node" "go:go"; do
  tool="${pair%%:*}"
  formula="${pair#*:}"
  if ! command -v "$tool" >/dev/null 2>&1; then
    say "Installing missing prerequisite: $tool"
    brew install "$formula"
  fi
done
command -v npm >/dev/null 2>&1 || fail "npm was not found after Node.js installation. Reinstall Node.js with: brew reinstall node"

[[ -f "$ROOT/README.md" && -f "$ROOT/install.sh" && -f "$ROOT/go.mod" && -f "$ROOT/toolkit/package.json" ]] \
  || fail "This does not look like the project root. Expected README.md, install.sh, go.mod and toolkit/package.json in: $ROOT"

gh auth status >/dev/null 2>&1 || fail "GitHub CLI is not authenticated. Run 'gh auth login' once, then retry."
LOGIN="$(gh api user --jq .login)"
[[ "$LOGIN" == "$OWNER" ]] || fail "GitHub CLI is authenticated as '$LOGIN', but this project is configured for '$OWNER'. Run 'gh auth switch' and retry."

say "Running project tests before publishing"
bash "$ROOT/scripts/test.sh"

cd "$ROOT"
if [[ ! -d .git ]]; then
  git init
fi
git branch -M main

if ! git config user.name >/dev/null 2>&1 || ! git config user.email >/dev/null 2>&1; then
  GH_ID="$(gh api user --jq .id)"
  git config user.name "$LOGIN"
  git config user.email "${GH_ID}+${LOGIN}@users.noreply.github.com"
fi

git add -A
if ! git diff --cached --quiet; then
  git commit -m "Release 0.3.1: reliable standalone editor workspace"
else
  say "No new local changes to commit"
fi

say "Checking the destination repository"
if gh repo view "$FULL_NAME" --json name >/dev/null 2>&1; then
  say "Repository already exists; preparing a safe push"
else
  say "Creating public repository $FULL_NAME"
  gh repo create "$FULL_NAME" --public --description "$DESCRIPTION" \
    || fail "GitHub could not create $FULL_NAME. Check repository-name availability and that this account can create repositories. If it was created despite an error, rerun this script; it will detect it."
fi

# Configure the GitHub CLI credential helper; no token is printed or written into the repository.
gh auth setup-git >/dev/null
EXPECTED_HTTPS="https://github.com/$FULL_NAME.git"
EXPECTED_SSH="git@github.com:$FULL_NAME.git"
if git remote get-url origin >/dev/null 2>&1; then
  ACTUAL="$(git remote get-url origin)"
  case "$ACTUAL" in
    "$EXPECTED_HTTPS"|"$EXPECTED_SSH"|"ssh://git@github.com/$FULL_NAME.git") ;;
    *) fail "The existing 'origin' remote points elsewhere: $ACTUAL. I will not overwrite it. Rename/remove that remote yourself if it is safe to do so." ;;
  esac
else
  git remote add origin "$EXPECTED_HTTPS"
fi

# If a previous attempt or a manual setup created a README on GitHub, merge it safely.
REMOTE_REFS="$(git ls-remote --heads origin)" || fail "Could not read the GitHub remote. Check network access and 'gh auth status'."
if printf '%s\n' "$REMOTE_REFS" | grep -q 'refs/heads/main$'; then
  git fetch origin main
  if ! git merge-base --is-ancestor origin/main main; then
    say "Merging the existing GitHub main branch without force-pushing"
    git merge --no-edit --allow-unrelated-histories origin/main \
      || fail "The remote has conflicting files. No force push was attempted. Resolve the merge conflict in $ROOT and rerun this script."
  fi
fi

say "Pushing main to GitHub"
git push --set-upstream origin main

say "Verifying the published commit"
REMOTE_SHA="$(gh api "repos/$FULL_NAME/commits/main" --jq .sha)"
LOCAL_SHA="$(git rev-parse HEAD)"
[[ "$REMOTE_SHA" == "$LOCAL_SHA" ]] || fail "GitHub main ($REMOTE_SHA) does not match local HEAD ($LOCAL_SHA)."

printf '\n\033[1;32m✓ Published and verified\033[0m\nhttps://github.com/%s\nCommit: %s\n' "$FULL_NAME" "$REMOTE_SHA"
printf 'CI status: https://github.com/%s/actions\n' "$FULL_NAME"
