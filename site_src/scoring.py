"""The one scoring rule, shared by the problem pages, api/problems.json and the leaderboard (stdlib only).

For every problem it reports three separate things:
  * problem status       - what the catalog says (open, improved, resolved, ...), unchanged by scoring;
  * verified passes      - how many distinct SUBMISSIONS are backed by a valid passing record;
  * open-problem points  - the problem's points, awarded at most once, only for an open (not warm-up) problem.

A submission counts as a verified pass only if ALL of these hold:
  * it has a record with verdict `pass` that is not revoked and not superseded, for the same problem;
  * the submission itself is `check_passed` (no conflicting status labels);
  * the record's protocol_version (and the submission's, when known) equals the problem's CURRENT protocol_version,
    so a pass under an old protocol never counts for a new one;
and open-problem points are additionally awarded only if
  * the problem is `open` kind, resolved or disproved, with verified_by platform or literature and a `credit`;
  * `credit.submission` names that very submission (points are bound to one submission, not to the problem id);
  * the credited person is one of the record's contributors (attribution is confirmed by the record, not by the
    problem file alone);
  * the record is not legacy (a record without `binding` predates run binding: it still counts as a verified pass but
    never awards open-problem points).
Warm-ups are known results: they can have verified passes but never points.
"""


def ident(s):
    """Identity key of a contributor name or handle: case-insensitive, no leading @."""
    return str(s or "").strip().lstrip("@").strip().lower()


def contributor_key(c):
    return (c.get("kind", "human"), ident(c.get("ref")) or ident(c.get("name")))


def dedupe(contributors):
    """Distinct contributors (by kind and handle, else name), first spelling kept, order kept."""
    seen, out = set(), []
    for c in contributors:
        k = contributor_key(c)
        if k[1] and k not in seen:
            seen.add(k)
            out.append(c)
    return out


def is_legacy(rec):
    """Records written before run binding (no `binding` object): R-0001 and R-0002."""
    return "binding" not in rec


def record_usable(rec):
    return not rec.get("superseded_by") and not rec.get("revoked")


def attribution_confirmed(credit, rec):
    """The credited person appears among the record's contributors (by name or handle)."""
    person = ident((credit or {}).get("person"))
    return bool(person) and any(person in (ident(c.get("name")), ident(c.get("ref"))) for c in rec.get("contributors") or [])


def evaluate(ps, recs=(), subs=()):
    """{problem id: score}. `ps` are loaded problems, `recs` records, `subs` the bot-maintained submissions
    (data/submissions.json); the problem files' own `submissions` list also counts for status."""
    recs_by_sid = {}
    for r in recs:
        recs_by_sid.setdefault(r.get("submission_id"), []).append(r)
    out = {}
    for p in ps:
        pid, pv = p["id"], p.get("protocol_version", 1)
        kind = p.get("kind", "open")
        rows, seen = [], set()
        sources = [dict(x, source="problem file", problem=pid) for x in p.get("submissions", [])] + \
                  [dict(x, source="intake bot") for x in subs if x.get("problem") == pid]
        for s in sources:
            sid = s["id"]
            if sid in seen:
                continue
            seen.add(sid)
            status = "under_review" if s.get("status_conflict") else s.get("status")
            mine = [r for r in recs_by_sid.get(sid, []) if r.get("problem_id") == pid]
            live = [r for r in mine if record_usable(r)]
            rec = live[-1] if live else (mine[-1] if mine else None)
            row = {"submission_id": sid, "status": status, "protocol_version": s.get("protocol_version"), "record_id": None,
                   "verdict": None, "counted": False, "legacy": False, "reason": "", "contributors": []}
            if rec:
                row.update(record_id=rec.get("id"), verdict=rec.get("verdict"), legacy=is_legacy(rec),
                           contributors=rec.get("contributors") or s.get("contributors") or [])
            if rec is None:
                row["reason"] = "no verification record yet"
            elif rec.get("revoked"):
                row["reason"] = f"record {rec['id']} was revoked"
            elif rec.get("superseded_by"):
                row["reason"] = f"record {rec['id']} was superseded by {rec['superseded_by']}"
            elif rec.get("verdict") != "pass":
                row["reason"] = f"record {rec['id']}: {rec.get('verdict')}, not a pass"
            elif status != "check_passed":
                row["reason"] = "the submission is not check_passed" + (" (conflicting status labels)" if s.get("status_conflict") else "")
            elif rec.get("protocol_version") != pv or (s.get("protocol_version") not in (None, pv)):
                row["reason"] = (f"checked under protocol v{rec.get('protocol_version')}; {pid} is now at v{pv}, "
                                 "so this pass does not count for it")
            else:
                row["counted"] = True
            row["_rec"] = rec
            rows.append(row)
        for r in recs:      # a record whose submission is unknown to both sources is shown, never counted
            if r.get("problem_id") == pid and r.get("submission_id") not in seen:
                seen.add(r.get("submission_id"))
                rows.append({"submission_id": r.get("submission_id"), "status": None, "protocol_version": None, "record_id": r.get("id"),
                             "verdict": r.get("verdict"), "counted": False, "legacy": is_legacy(r), "contributors": r.get("contributors") or [],
                             "reason": "no matching submission", "_rec": r})
        counted = [x for x in rows if x["counted"]]
        credit = p.get("credit")
        points, why, credited = 0, "", None
        if kind != "open":
            why = "a warm-up is a known result and earns no open-problem points"
        elif p.get("status") not in ("resolved", "disproved") or p.get("verified_by", "none") == "none":
            why = "the problem is not resolved or disproved with a verification"
        elif not credit:
            why = "no credit is set on the problem"
        else:
            hit = next((x for x in counted if x["submission_id"] == credit.get("submission")), None)
            if not credit.get("submission"):
                why = "credit does not name the submission (credit.submission)"
            elif not hit:
                why = f"credit names {credit['submission']}, which is not a verified pass under protocol v{pv}"
            elif hit["legacy"]:
                why = "the record predates run binding (legacy), so it awards no open-problem points"
            elif p.get("verified_by") == "platform" and (hit["_rec"].get("binding") or {}).get("kind") != "ci-run":
                why = "platform verification needs a record bound to a CI run; a human-reviewed record counts only when literature-confirmed"
            elif not attribution_confirmed(credit, hit["_rec"]):
                why = "the credited person is not among the record's contributors"
            else:
                points, credited = p.get("points", 0), dict(credit)
        out[pid] = {
            "problem_status": p.get("status"), "kind": kind, "protocol_version": pv,
            "points_available": p.get("points", 0) if kind == "open" else 0,
            "passes": len(counted), "open_problem_points": points, "points_reason": why, "credited": credited,
            "contributors": dedupe([c for x in counted for c in x["contributors"]]),
            "submissions": [{k: v for k, v in x.items() if not k.startswith("_")} for x in rows],
        }
    return out


def public(score):
    """The part of one problem's score that goes into the API (no contributor lists, which live in records)."""
    keys = ("problem_status", "kind", "protocol_version", "points_available", "passes", "open_problem_points", "points_reason")
    d = {k: score[k] for k in keys}
    d["submissions"] = [{k: x[k] for k in ("submission_id", "status", "record_id", "verdict", "counted", "legacy", "reason")}
                        for x in score["submissions"]]
    return d


def leaderboard(ps, scores):
    """(people, agents) from the shared scores: open-problem points and credited problems only from `evaluate`, verified
    warm-ups once per problem and person (deduped), and log entries separately."""
    people, agents = {}, {}
    new_p = lambda: {"pts": 0, "n": 0, "acts": 0, "warm": 0}
    for p in ps:
        sc = scores.get(p["id"], {})
        c = sc.get("credited")
        if c and sc.get("open_problem_points"):
            pe = people.setdefault(c.get("person", "?"), new_p())
            pe["pts"] += sc["open_problem_points"]; pe["n"] += 1
            ag = agents.setdefault((c.get("agent") or "-", c.get("model") or "-"), {"pts": 0, "n": 0, "warm": 0})
            ag["pts"] += sc["open_problem_points"]; ag["n"] += 1
        for a in p.get("activity", []):
            if a.get("who"):
                people.setdefault(a["who"], new_p())["acts"] += 1
        if sc.get("kind") == "warmup":
            for x in sc.get("contributors", []):
                name = str(x.get("name") or x.get("ref") or "?")
                if x.get("kind") == "ai":
                    agents.setdefault((name, str(x.get("ref") or "-")), {"pts": 0, "n": 0, "warm": 0})["warm"] += 1
                else:
                    people.setdefault(name, new_p())["warm"] += 1
    return people, agents
