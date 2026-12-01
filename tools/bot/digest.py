#!/usr/bin/env python3
"""Weekly digest for maintainers. Writes data/digest/YYYY-WW.md and creates or updates one pinned issue titled
"Weekly digest". Lists, for the ISO week: new submissions, claims, releases, disputes, new-problem proposals,
and what needs maintainer review. Usage: digest.py [--week 2026-W48] [--dry-run --issues fixtures.json]"""
import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import claims as L  # noqa: E402

TITLE = "Weekly digest"
MARK = "<!-- atlas-digest -->"


def week_bounds(now, week=None):
    if week:
        y, w = week.split("-W")
        start = dt.datetime.combine(dt.date.fromisocalendar(int(y), int(w), 1), dt.time(), tzinfo=dt.timezone.utc)
    else:
        d = now - dt.timedelta(days=now.weekday())
        start = d.replace(hour=0, minute=0, second=0, microsecond=0)
    return start, start + dt.timedelta(days=7)


def week_key(start):
    y, w, _ = start.isocalendar()
    return f"{y}-{w:02d}"


def row(i):
    title = i["title"][:80].replace("[", "(").replace("]", ")").replace("@", "@ ")
    return f"- #{i['number']} {C.issue_id(i) or ''} [{title}]({i.get('html_url', '')}) by `{i['user']['login']}`"


def build(gh, now, week=None):
    start, end = week_bounds(now, week)
    issues = gh.list_issues()
    in_week = lambda i, kind: C.issue_kind(i) == kind and start <= C.parse_ts(i["created_at"]) < end
    sec = {k: [i for i in issues if in_week(i, k)] for k in C.KINDS}
    review = []
    for i in issues:
        k, ls = C.issue_kind(i), C.labels_of(i)
        if i["state"] != "open" or k is None or "duplicate" in ls:
            continue
        st, conflict = C.status_of(i)
        if k == "submission" and (st in ("received", "under_review") or conflict):
            review.append(f"{row(i)}: submission {st}" + (" (conflicting status labels)" if conflict else ""))
        elif k in ("dispute", "new-problem"):
            review.append(f"{row(i)}: {k} open")
        elif "needs:fields" in ls:
            review.append(f"{row(i)}: needs fields (author notified)")
    soon = [c for c in L.all_leases(gh, now) if c["status"] == "active" and C.parse_ts(c["expires"]) - now < dt.timedelta(days=2)]
    for c in soon:
        review.append(f"- {c['id']} on `{c['problem']}` expires {c['expires']} (claimant @{c['claimant']})")
    names = [("submission", "New submissions"), ("claim", "Claims"), ("release", "Releases"),
             ("dispute", "Disputes"), ("new-problem", "New-problem proposals")]
    out = [f"# Weekly digest {week_key(start)} ({start:%Y-%m-%d} to {(end - dt.timedelta(days=1)):%Y-%m-%d})", "",
           "Maintainers' summary, generated from issues. Nothing here is a verification result.", ""]
    for k, title in names:
        out += [f"## {title} ({len(sec[k])})", ""] + ([row(i) for i in sec[k]] or ["None."]) + [""]
    out += [f"## Needs maintainer review ({len(review)})", ""] + (review or ["Nothing waiting."]) + [""]
    return week_key(start), "\n".join(out)


def publish(gh, key, text):
    existing = [i for i in gh.list_issues(label="digest", state="open") if i["title"] == TITLE]
    body = f"{MARK}\n{text}"
    if existing:
        gh.update_issue(existing[0]["number"], body=body)
    else:
        new = gh.create_issue(TITLE, body, ["digest"])
        gh.pin(new.get("node_id", ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--week")
    ap.add_argument("--previous", action="store_true", help="the week before the current one (for the Monday schedule)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--issues")
    ap.add_argument("--now")
    ap.add_argument("--data-dir", default=str(C.ROOT / "data" / "digest"))
    a = ap.parse_args()
    gh = C.make_gh(a.dry_run, a.issues)
    now = C.parse_ts(a.now) if a.now else C.now_utc()
    key, text = build(gh, now - dt.timedelta(days=7) if a.previous else now, a.week)
    if a.dry_run:
        print(text)
        return
    Path(a.data_dir).mkdir(parents=True, exist_ok=True)
    (Path(a.data_dir) / f"{key}.md").write_text(text + "\n", encoding="utf-8")
    publish(gh, key, text)
    print("digest", key)


if __name__ == "__main__":
    main()
