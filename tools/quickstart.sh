#!/usr/bin/env bash
# Offline warm-up quickstart for Tachyon Atlas. No GitHub account, no network, no Lean install, no writes outside a temp dir.
# It rehearses the first half of the real loop on the warm-up problem (a known result, so it earns no open-problem points):
#   1. fill in the claim form      -> the intake bot's own validator must say "CLM-0001: ok"
#   2. fill in the submission form -> "SUB-0001: ok" (needs the evidence SHA-256 and the frozen statement hash)
#   3. static Lean check of the sample proof (forbidden tokens, imports, theorem name, statement hash)
# The Lean build and axiom check, the pull request, the maintainer's label and the public record happen only on GitHub.
#
# Usage:   bash tools/quickstart.sh      (run from anywhere; it finds the repository root)
# Needs:   bash, python3 >= 3.9 (standard library only), a checkout of this repository.
# Exit:    0 both forms valid and the static check passed
#          1 a form needs fields (intake said so) or the static check failed: the printed lines say what to fix
#          2 cannot run: python3 missing or too old, or this is not a checkout of the repository
# Expected output (abridged; the three result lines are the contract):
#   [1/3] claim form       CLM-0001: ok
#   [2/3] submission form  SUB-0001: ok
#   [3/3] static Lean check  checks passed (static only; lake build and axioms run with --lean)
#   quickstart OK: 3 of 3 steps passed
set -u
cd "$(dirname "$0")/.." || exit 2
PID=warmup-cauchy-schwarz
MOD=WarmupCauchySchwarz
SAMPLE=verify/lean/tests/solutions/$MOD.lean
command -v python3 >/dev/null 2>&1 || { echo "error: python3 not found (need 3.9 or newer)" >&2; exit 2; }
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' || { echo "error: python3 is older than 3.9" >&2; exit 2; }
for f in tools/bot/intake.py verify/lean/scripts/check_lean.py "$SAMPLE" verify/lean/Statements/$MOD.sha256; do
  [ -f "$f" ] || { echo "error: $f not found: run this inside a checkout of the repository" >&2; exit 2; }
done
tmp=$(mktemp -d "${TMPDIR:-/tmp}/atlas-quickstart.XXXXXX") || exit 2
trap 'rm -rf "$tmp"' EXIT
evidence=$(python3 -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$SAMPLE")
statement=$(cut -d' ' -f1 verify/lean/Statements/$MOD.sha256)
cat > "$tmp/claim.md" <<FORM
### Problem id

$PID

### Who

Your Name

### Agent and model

none (by hand)

### Planned route

Reuse the reference proof to rehearse the pipeline.

### Agreement

- [x] I understand the lease expires after 7 days without a \`/heartbeat\` comment.
- [x] I will deliver what the problem's contract asks, or release it with failed-route notes.
FORM
cat > "$tmp/submission.md" <<FORM
### Problem id

$PID

### Claim ID

CLM-0001

### Protocol version

1

### Statement SHA-256

$statement

### Certificate type

Lean proof

### Result type

Formalization of a known result

### Contributors

Your Name | human | @your-github-handle | rehearsal

### Commit

https://github.com/yy5652-hash/tachyon-atlas/pull/3

### Evidence URL and SHA-256

https://example.org/WarmupCauchySchwarz.lean $evidence

### Method and how to re-run it

bash tools/quickstart.sh, then the verify workflow on a real pull request.

### What this does not show

Nothing beyond the known Cauchy-Schwarz inequality; this is a rehearsal.

### Disclosure

- [x] I disclosed all AI assistance. AI review is not presented as human peer review.
FORM
fail=0
step() {  # step "label" command...
  label=$1; shift
  out=$("$@" 2>&1); code=$?
  printf '%s  %s\n' "$label" "$(printf '%s\n' "$out" | tail -n 1)"
  if [ "$code" -ne 0 ]; then printf '%s\n' "$out" | sed 's/^/    /'; fail=$((fail + 1)); fi
}
step "[1/3] claim form      " python3 tools/bot/intake.py --dry-run --strict --kind claim --form "$tmp/claim.md"
step "[2/3] submission form " python3 tools/bot/intake.py --dry-run --strict --kind submission --form "$tmp/submission.md"
mkdir -p "$tmp/pr/verify/lean/Solutions"
cp "$SAMPLE" "$tmp/pr/verify/lean/Solutions/$MOD.lean"
step "[3/3] static Lean check" python3 verify/lean/scripts/check_lean.py --trusted . --pr "$tmp/pr" "$MOD"
if [ "$fail" -eq 0 ]; then echo "quickstart OK: 3 of 3 steps passed"; exit 0; fi
echo "quickstart FAILED: $fail of 3 steps" >&2
exit 1
