#!/usr/bin/env bash
# One records-bot run (called by records.yml, and again by commit_data.sh if a push race forces a regeneration).
# Inputs arrive in environment variables (never interpolated into the command line by the workflow):
#   EVENT_NAME, GITHUB_EVENT_PATH, and for workflow_dispatch SUBMISSION, REVOKE, REASON, OUTCOME.
set -euo pipefail
cd "$(dirname "$0")/../.."
if [ "${EVENT_NAME:-}" = "workflow_dispatch" ]; then
  if [ "${REVOKE:-}" = "true" ]; then python tools/bot/records.py --dispatch "$SUBMISSION" --revoke --reason "${REASON:-}"
  else python tools/bot/records.py --dispatch "$SUBMISSION" --outcome "${OUTCOME:-pass}"; fi
else
  python tools/bot/records.py --event "$GITHUB_EVENT_PATH" --event-name "$EVENT_NAME"
fi
python tools/bot/sync.py --write
