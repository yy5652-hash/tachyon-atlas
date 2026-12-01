# Verification record format

Every check that runs on a submission gets one public record: `records/<id>.json`, listed on the
[Verification log](../records.html). Failed and inconclusive checks are recorded too. Records are never
deleted; a wrong one is marked superseded (`supersedes`/`superseded_by`) or revoked (`revoked`) and the reason is logged.
They are written by the records bot (`.github/workflows/records.yml`, `tools/bot/records.py`) only when a maintainer labels the submission `status:check_passed`
and a successful `verify` run and the evidence hash back it; see `MAINTAINERS.md`.

Machine-readable schema: [`record.schema.json`](record.schema.json) (JSON Schema, draft 2020-12).

| Field | Type | Meaning |
|---|---|---|
| `id` | string | Unique, e.g. `R-0001`. |
| `problem_id` | string | The problem's `id`. |
| `protocol_version` | integer | The problem's `protocol_version` when the check ran. |
| `submission_id` | string | The submission this checks (`submissions[].id`). |
| `date` | `YYYY-MM-DD` | Day the check finished. |
| `commit` | string | Git commit SHA of the repository state that was checked (40 hex chars). |
| `evidence` | object | `{url, sha256}`: where the evidence artifact lives and its SHA-256 (64 hex chars). The hash is of the exact bytes checked. |
| `checker` | object | `{id, version, source_url}`: frozen checker or `lean` / reviewer procedure, with its pinned version. |
| `environment` | object | `{os, toolchain, sandbox}`: for example OS image, Lean and Mathlib versions or Python version, and the sandbox limits (network off, memory, CPU). |
| `runtime_seconds` | number | Wall-clock time of the check. |
| `log_url` | string | Public URL of the full log (for example a CI run). |
| `verdict` | string | `pass`, `fail`, `error` or `inconclusive`. |
| `reviewers` | array | `{name, kind: human\|ai, scope}` for each reviewer; empty for pure machine checks. An AI reviewer is always `kind: ai` and is displayed as an AI check, never as peer review. |
| `verified_by` | string | Optional. `platform` or `literature`; set only on a passing record. |
| `statement_fidelity_review` | object | Optional. `{reviewer, date, outcome}`: required before a problem is marked resolved. |
| `contributors` | array | Optional. `{name, kind: human\|ai, ref, role}`, copied from the submission; used for warm-up credit. |
| `result_type`, `submission_url` | string | Optional. Copied from the submission. |
| `supersedes`, `superseded_by` | string | Optional record ids. |
| `revoked` | object | Optional. `{by, date, reason}`: a maintainer revoked the record with `/revoke reason`. The record stays in the log; its points are removed. |
| `notes` | string | Optional. What was and was not checked. |

Example (illustrative values only):

```json
{
  "id": "R-0001",
  "problem_id": "example-problem",
  "protocol_version": 1,
  "submission_id": "S-0001",
  "date": "2026-12-01",
  "commit": "0123456789abcdef0123456789abcdef01234567",
  "evidence": {"url": "https://example.org/evidence.tar.gz", "sha256": "0000000000000000000000000000000000000000000000000000000000000000"},
  "checker": {"id": "certified/example-sum-of-squares", "version": "1.0.0", "source_url": "https://example.org/check.py"},
  "environment": {"os": "ubuntu-24.04", "toolchain": "python 3.12", "sandbox": "network off, 512 MB, 60 s"},
  "runtime_seconds": 1.8,
  "log_url": "https://example.org/run/1",
  "verdict": "pass",
  "reviewers": []
}
```
