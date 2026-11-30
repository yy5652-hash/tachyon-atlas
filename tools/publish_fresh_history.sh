#!/usr/bin/env bash
# Publish the current tree as ONE fresh commit, so the existing local history (whose author
# lines hold a personal name and a local hostname) never leaves this machine.
#
#   tools/publish_fresh_history.sh --name NAME --email EMAIL            # dry run: prints commands only
#   tools/publish_fresh_history.sh --name NAME --email EMAIL --push     # creates branch, adds remote, pushes
#
# Needs the owner's explicit approval before --push. The GitHub repo must already exist and be empty.
set -euo pipefail
REMOTE_URL="https://github.com/yy5652-hash/tachyon-atlas.git"
BRANCH="publish-fresh"
NAME=""; EMAIL=""; PUSH=0
while [ $# -gt 0 ]; do
  case "$1" in
    --name) NAME="${2:-}"; shift 2;;
    --email) EMAIL="${2:-}"; shift 2;;
    --push) PUSH=1; shift;;
    *) echo "unknown argument: $1" >&2; exit 2;;
  esac
done
[ -n "$NAME" ] && [ -n "$EMAIL" ] || { echo "usage: $0 --name NAME --email EMAIL [--push]" >&2; exit 2; }
cd "$(git rev-parse --show-toplevel)"
[ -z "$(git status --porcelain --untracked-files=no)" ] || { echo "tracked files have uncommitted changes; commit first" >&2; exit 1; }
git rev-parse --verify -q "refs/heads/$BRANCH" >/dev/null && { echo "branch $BRANCH already exists; delete it first" >&2; exit 1; }
if git remote | grep -qx origin; then echo "a remote named origin already exists; refusing" >&2; exit 1; fi

# Refuse if tracked files still carry local paths.
if git grep -nI -E '/Users/|\.local\b' -- . ':!tools/publish_fresh_history.sh' >/dev/null; then
  echo "tracked files contain local paths or hostnames:" >&2
  git grep -nI -E '/Users/|\.local\b' -- . ':!tools/publish_fresh_history.sh' >&2; exit 1
fi

MSG="Tachyon Atlas: initial public release"
CMDS=(
  "git commit-tree <current tree> -m '$MSG'   # author and committer = $NAME <$EMAIL>"
  "git branch $BRANCH <that commit>"
  "git remote add origin $REMOTE_URL"
  "git push origin $BRANCH:main"
)
if [ "$PUSH" -ne 1 ]; then
  echo "Dry run. With --push this would run:"; printf '  %s\n' "${CMDS[@]}"
  echo "Nothing was changed."; exit 0
fi

export GIT_AUTHOR_NAME="$NAME" GIT_AUTHOR_EMAIL="$EMAIL" GIT_COMMITTER_NAME="$NAME" GIT_COMMITTER_EMAIL="$EMAIL"
TREE=$(git rev-parse 'HEAD^{tree}')
COMMIT=$(git commit-tree "$TREE" -m "$MSG")
git branch "$BRANCH" "$COMMIT"
git remote add origin "$REMOTE_URL"
git push origin "$BRANCH:main"
echo "Pushed $COMMIT (single commit, author $NAME <$EMAIL>). The local history was not published."
