#!/usr/bin/env python3
"""Reconcile data/submissions.json and data/claims.json from the repository's issues.

Everything is derived from issues + labels + comments on every run, so a dropped workflow event is repaired by
the next run. Also (1) replays intake for labelled issues that still have no ID and (2) applies lease labels.
Status comes from `status:*` labels, which only maintainers can set; the bot never sets check_passed.
Usage: sync.py [--write] [--dry-run --issues fixtures.json]   (without --write: print, change nothing)"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import claims as L  # noqa: E402
import intake as I  # noqa: E402


def recover_ids(gh, problems):
    """Replay intake for issues that carry a kind label but no id: label (a dropped or superseded run)."""
    for kind in I.SPEC:
        for i in gh.list_issues(label=kind):
            if not C.issue_id(i):
                I.handle({"action": "opened", "issue": i, "sender": {"login": i["user"]["login"]}}, gh, problems)


def submissions(gh, problems):
    from intake import SPEC, validate
    out = []
    for i in sorted(gh.list_issues(label="submission"), key=lambda x: x["number"]):
        ls = C.labels_of(i)
        if "duplicate" in ls or "needs:fields" in ls or not C.issue_id(i):
            continue
        f = C.parse_form(i.get("body"), [x[1] for x in SPEC["submission"]])
        errs, _, p = validate("submission", f, problems)
        if errs:
            continue
        st, conflict = C.status_of(i)
        rec = {"id": C.issue_id(i), "problem": p["problem_id"], "issue": i["number"], "url": i.get("html_url", ""),
               "status": st, "date": (i.get("created_at") or "")[:10], "author": i["user"]["login"],
               "result_type": p.get("result_type", ""), "claim_id": p.get("claim_id", ""),
               "protocol_version": int(p["protocol_version"]), "certificate_type": p.get("certificate_type", ""),
               "statement_sha256": p.get("statement_sha256", ""), "commit": p.get("commit", ""),
               "evidence_url": p.get("evidence_url", ""), "evidence_sha256": p.get("evidence_sha256", ""),
               "contributors": p.get("contributors", [])}
        if conflict:
            rec["status_conflict"] = True
        out.append(rec)
    return out


def run(gh, problems, now):
    recover_ids(gh, problems)
    leases, changed = L.run_all(gh, now)
    claims = [c for c in leases if c["problem"] in problems]
    return {"submissions": submissions(gh, problems)}, {"lease_days": C.LEASE_DAYS, "claims": claims}, changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--issues")
    ap.add_argument("--now")
    ap.add_argument("--data-dir", default=str(C.ROOT / "data"))
    a = ap.parse_args()
    gh = C.make_gh(a.dry_run, a.issues)
    now = C.parse_ts(a.now) if a.now else C.now_utc()
    subs, claims, changed = run(gh, C.known_problems(), now)
    if a.write and not a.dry_run:
        C.write_json(Path(a.data_dir) / "submissions.json", subs)
        C.write_json(Path(a.data_dir) / "claims.json", claims)
    else:
        print(json.dumps({"submissions": subs, "claims": claims}, indent=1))
    print(f"{len(subs['submissions'])} submissions, {len(claims['claims'])} claims; label changes: {changed}")


if __name__ == "__main__":
    main()
