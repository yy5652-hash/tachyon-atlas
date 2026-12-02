#!/usr/bin/env python3
"""Claim leases. A claim issue opens a 7-day lease; the claimant renews it with a `/heartbeat` comment and ends it
with `/release` (notes after the command are kept) or a release form. A daily run expires stale leases.
Several leases per problem are allowed; they are only displayed.

Lease state is DERIVED from the issue and its comments (see lease_state), so a dropped or reordered event can
never corrupt it. Run:
  claims.py --event "$GITHUB_EVENT_PATH"   (issue_comment / issues events)
  claims.py --schedule                     (daily expiry)
  add --dry-run [--issues fixtures.json] to use fixtures and print actions instead of calling the API."""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
from intake import SPEC, validate  # noqa: E402  (same form parser as the intake bot)

LEASE = dt.timedelta(days=C.LEASE_DAYS)
HB_RE = re.compile(r"\A\s*/?heartbeat\s*\Z", re.I)
REL_RE = re.compile(r"\A\s*/release\b(.*)\Z", re.I | re.S)


def command(body):
    """('heartbeat', note) / ('release', notes) / (None, '') for a claimant comment. Only a comment that STARTS
    with the command counts (a quote or mention further down does not)."""
    text = (body or "").strip()
    first, _, rest = text.partition("\n")
    if HB_RE.match(first):
        return "heartbeat", rest.strip()
    m = REL_RE.match(text)
    if m:
        return "release", m.group(1).strip()
    return None, ""


def lease_state(issue, comments, release_forms, now):
    """Pure function. `release_forms`: list of {author, created_at, failed_routes, reason} for release issues
    that reference this claim. Returns the public lease record (without problem/ID metadata)."""
    claimant = issue["user"]["login"]
    start = C.parse_ts(issue["created_at"])
    exp = start + LEASE
    last_hb, lapsed_at = start, None
    released_at = reason = notes = None
    events = []
    for c in comments:
        if c["user"]["login"] != claimant:
            continue
        if c.get("updated_at") and C.parse_ts(c["updated_at"]) - C.parse_ts(c["created_at"]) > dt.timedelta(seconds=2):
            continue   # edited later: an edit must not back-date a heartbeat or a release
        cmd, text = command(c["body"])
        if cmd:
            events.append((C.parse_ts(c["created_at"]), cmd, text, "comment", None))
    for r in release_forms:
        if r["author"] == claimant:
            events.append((C.parse_ts(r["created_at"]), "release", r["failed_routes"], "form:" + r.get("reason", ""), r.get("number")))
    form_no = None
    for t, cmd, text, src, fnum in sorted(events, key=lambda e: e[0]):
        if released_at or lapsed_at:
            break
        if cmd == "heartbeat":
            if t <= exp:
                last_hb, exp = t, t + LEASE
            else:
                lapsed_at = exp
        else:  # release
            if t <= exp:
                released_at, notes, form_no = t, text, fnum
                reason = src[5:] if src.startswith("form:") and len(src) > 5 else "released by claimant"
            else:
                lapsed_at = exp
    if not released_at and issue.get("state") == "closed" and issue.get("closed_at"):
        closed = C.parse_ts(issue["closed_at"])
        if closed < exp and "lease:expired" not in C.labels_of(issue):
            released_at, reason, notes = closed, "issue closed by claimant", ""
    if released_at:
        status = "released"
    elif now >= exp:
        status = "expired"
    else:
        status = "active"
    out = {"claimant": claimant, "since": C.iso(start), "last_heartbeat": C.iso(last_hb), "expires": C.iso(exp), "status": status}
    if released_at:
        out.update({"released_at": C.iso(released_at), "release_reason": reason or "", "failed_routes": (notes or "")[:4000]})
        if form_no:
            out["release_form"] = form_no
    return out


def release_forms_for(gh, claims_by_num, claims_by_id):
    """Release issues (valid ones) grouped by the claim issue number they reference."""
    out = {}
    for r in gh.list_issues(label="release"):
        f = C.parse_form(r.get("body"), [x[1] for x in SPEC["release"]])
        errs, _, p = validate("release", f, {f.get("Problem id", "").strip(): 1})
        ref = p.get("claim_ref")
        if errs or not ref or "needs:fields" in C.labels_of(r):
            continue
        num = ref[1] if ref[0] == "number" else claims_by_id.get(ref[1])
        if num in claims_by_num:
            out.setdefault(num, []).append({"author": r["user"]["login"], "created_at": r["created_at"],
                                            "failed_routes": f.get("Failed routes", ""), "reason": f.get("Reason", ""),
                                            "number": r["number"], "problem": f.get("Problem id", "").strip()})
    return out


def passed_records(root=None):
    """(submitter login lowercased, problem) -> [(record time, SUB id)] for pass records that are not revoked and not
    superseded. Records are immutable files, so the release time they give a claim never moves."""
    root = Path(root or C.ROOT)
    recs = []
    for f in sorted((root / "records").glob("*.json")):
        try:
            recs.append(json.loads(f.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    newest = {}
    for r in recs:      # the latest record per submission decides (a revocation or new outcome supersedes)
        sid = r.get("submission_id")
        if sid and (sid not in newest or str(r.get("id", "")) > str(newest[sid].get("id", ""))):
            newest[sid] = r
    out = {}
    for sid, r in newest.items():
        if r.get("verdict") != "pass" or r.get("revoked"):
            continue
        t = C.parse_ts(str(r.get("date"))[:10] + "T00:00:00Z")
        for c in r.get("contributors") or []:
            if c.get("kind") == "human" and c.get("ref"):
                out.setdefault((c["ref"].lstrip("@").lower(), r.get("problem_id")), []).append((t, sid))
    return out


def all_leases(gh, now):
    """Every claim issue (not duplicates/unlabelled-invalid) -> list of public claim records."""
    cl = [i for i in gh.list_issues(label="claim") if "duplicate" not in C.labels_of(i) and "needs:fields" not in C.labels_of(i)]
    by_num = {i["number"]: i for i in cl}
    by_id = {C.issue_id(i): i["number"] for i in cl if C.issue_id(i)}
    rels = release_forms_for(gh, by_num, by_id)
    verified = passed_records()   # (author, problem) -> [(time, SUB id)] from pass records in records/
    out = []
    for i in sorted(cl, key=lambda x: x["number"]):
        f = C.parse_form(i.get("body"), [x[1] for x in SPEC["claim"]])
        pid = f.get("Problem id", "").strip()
        comments = gh.list_comments(i["number"])
        forms = [x for x in rels.get(i["number"], []) if x.get("problem") == pid]
        rec = lease_state(i, comments, forms, now)
        if rec["status"] == "active":
            day = C.parse_ts(rec["since"][:10] + "T00:00:00Z")
            done = [v for v in verified.get((rec["claimant"].lower(), pid), []) if v[0] >= day]
            if done:
                t, sid = min(done)
                rec.update({"status": "released", "released_at": C.iso(max(t, C.parse_ts(rec["since"]))),
                            "release_reason": f"result verified ({sid})", "failed_routes": ""})
        if "lease:rejected" in C.labels_of(i):
            rec["_rejected"] = True
        rec.update({"id": C.issue_id(i) or "", "issue": i["number"], "url": i.get("html_url", ""), "problem": pid,
                    "who": f.get("Who", "").strip()[:80], "agent_model": f.get("Agent and model", "").strip()[:80]})
        out.append(rec)
    return apply_limit(out)


def _lease_end(rec):
    return C.parse_ts(rec.get("released_at") or rec["expires"])


def apply_limit(recs):
    """At most C.MAX_ACTIVE_CLAIMS leases per account at once. In issue order, a claim opened while its claimant
    already held that many leases (counting only leases not themselves rejected) is `rejected`: it never had a lease.
    Pure and deterministic, like lease_state."""
    kept = []
    for rec in sorted(recs, key=lambda r: r["issue"]):
        if rec.pop("_rejected", False):     # once rejected, always rejected: later history cannot re-admit it
            rec.update({"status": "rejected", "release_reason": f"over the limit of {C.MAX_ACTIVE_CLAIMS} active claims per account"})
            rec.pop("released_at", None)
            continue
        t = C.parse_ts(rec["since"])
        held = [k for k in kept if k["claimant"] == rec["claimant"] and C.parse_ts(k["since"]) <= t < _lease_end(k)]
        if len(held) >= C.MAX_ACTIVE_CLAIMS:
            rec.update({"status": "rejected", "release_reason": f"over the limit of {C.MAX_ACTIVE_CLAIMS} active claims per account"})
            rec.pop("released_at", None)
            continue
        kept.append(rec)
    return sorted(recs, key=lambda r: r["issue"])


def apply_state(gh, issue, rec):
    """Make labels match the derived lease state; close ended claims. Idempotent."""
    n, have = issue["number"], C.labels_of(issue)
    want = f"lease:{rec['status']}"
    for l in ("lease:active", "lease:expired", "lease:released", "lease:rejected"):
        if l != want and l in have:
            gh.remove_label(n, l)
    if want not in have:
        gh.add_labels(n, [want])
    return want


def handle_comment(event, gh, now):
    issue, c = event["issue"], event["comment"]
    if "pull_request" in issue or event.get("action") != "created" or C.issue_kind(issue) != "claim":
        return "ignored"
    if c["user"].get("type") == "Bot":
        return "ignored"
    cmd, text = command(c["body"])
    if not cmd:
        return "ignored"
    n, claimant = issue["number"], issue["user"]["login"]
    if c["user"]["login"] != claimant:
        gh.comment(n, f"@{c['user']['login']} only the claimant (@{claimant}) can `/{cmd}` this claim. "
                      "Open your own claim if you want to work on this problem too; several leases are allowed.")
        return "denied"
    cur = gh.get_issue(n)
    recs = [r for r in all_leases(gh, now) if r["issue"] == n]
    rec = recs[0] if recs else None
    if rec is None:
        gh.comment(n, "This claim is not valid yet (missing fields or marked duplicate), so it has no lease.")
        return "no lease"
    t = C.parse_ts(c["created_at"])
    if cmd == "heartbeat":
        if rec["status"] == "active" and C.parse_ts(rec["last_heartbeat"]) >= t - dt.timedelta(seconds=1):
            gh.comment(n, f"Lease renewed. It now expires **{rec['expires']}**. Comment `/heartbeat` again before then.")
            return "renewed"
        gh.comment(n, "This lease has ended, so the heartbeat was not counted. Open a new claim if you are still working on it.")
        return "ended"
    if rec["status"] == "released":
        gh.comment(n, "Released. Your failed-route notes are kept in `data/claims.json` and on the problem page.")
        gh.close(n, "completed")
        apply_state(gh, cur, rec)
        return "released"
    gh.comment(n, "This lease had already ended; the release was not applied.")
    return "ended"


def run_all(gh, now):
    """Expire stale leases (comment + label + close), end released ones, label everything consistently."""
    recs = all_leases(gh, now)
    done = []
    for rec in recs:
        issue = gh.get_issue(rec["issue"])
        have = C.labels_of(issue)
        if rec["status"] == "expired" and "lease:expired" not in have:
            gh.comment(rec["issue"], f"Lease expired {rec['expires']} with no `/heartbeat`. The problem is open to others. "
                                     "Open a new claim to continue; if you hold failed-route notes, add them to a release form.")
            done.append((rec["id"], "expired"))
        if rec["status"] == "rejected" and "lease:rejected" not in have:
            gh.comment(rec["issue"], f"No lease: you already hold {C.MAX_ACTIVE_CLAIMS} active claims, the most one account may hold at once. "
                                     "Finish one (submit it) or release one with `/release`, then open a new claim.")
            done.append((rec["id"], "rejected"))
        if rec["status"] == "released" and "lease:released" not in have:
            nr = f" Notes kept: {rec['failed_routes'][:300]}" if rec.get("failed_routes") else ""
            if issue["state"] == "open":
                gh.comment(rec["issue"], f"Released ({rec.get('release_reason', '')}).{nr}")
            done.append((rec["id"], "released"))
        apply_state(gh, issue, rec)
        if rec["status"] in ("expired", "released", "rejected") and issue["state"] == "open":
            gh.close(rec["issue"], "completed" if rec["status"] == "released" else "not_planned")
    # close release forms that were applied
    for n, forms in release_forms_for(gh, {r["issue"]: 1 for r in recs}, {r["id"]: r["issue"] for r in recs}).items():
        for f in forms:
            iss = gh.get_issue(f["number"])
            rec = next(r for r in recs if r["issue"] == n)
            if iss["state"] == "open" and rec["status"] == "released" and rec.get("release_form") == f["number"]:
                gh.comment(f["number"], f"Applied: claim #{n} is released and your notes are kept.")
                gh.close(f["number"], "completed")
    return recs, done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--event")
    ap.add_argument("--schedule", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--issues")
    ap.add_argument("--now", help="ISO time override for dry runs")
    a = ap.parse_args()
    gh = C.make_gh(a.dry_run, a.issues)
    now = C.parse_ts(a.now) if a.now else C.now_utc()
    if a.event:
        event = json.loads(Path(a.event).read_text(encoding="utf-8"))
        if a.dry_run:
            gh.issues.setdefault(event["issue"]["number"], {**event["issue"], "comments": []})
            if "comment" in event:
                gh.issues[event["issue"]["number"]]["comments"].append(event["comment"])
        if "comment" in event:
            print(handle_comment(event, gh, now))
    recs, done = run_all(gh, now)
    print(json.dumps({"leases": len(recs), "changed": done}))


if __name__ == "__main__":
    main()
