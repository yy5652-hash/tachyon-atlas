#!/usr/bin/env bash
# Commit data/ and records/ if they changed (as the Actions bot), then ask the site workflow to rebuild so Pages shows it.
# Needs contents: write and actions: write. GITHUB_TOKEN pushes do not trigger push workflows, hence the dispatch.
# data/ is fully derived from issues, so if the push races another run we reset to origin and regenerate.
# Usage: commit_data.sh <label> [regenerate command...]
set -euo pipefail
label="${1:-sync}"; shift || true
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
for i in 1 2 3; do
  git add data records
  if git diff --cached --quiet; then echo "data unchanged"; exit 0; fi
  git commit -q -m "bot: sync data ($label)"
  if git pull -q --rebase origin main && git push -q origin HEAD:main; then
    gh workflow run site.yml --ref main
    exit 0
  fi
  git rebase --abort 2>/dev/null || true
  git fetch -q origin main && git reset -q --hard origin/main
  if [ "$#" -gt 0 ]; then "$@"; fi
  sleep $((i * 3))
done
echo "could not push data after 3 tries" >&2
exit 1
