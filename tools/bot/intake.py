#!/usr/bin/env python3
"""Intake bot: parse an issue-form submission, validate it, give it an ID, detect duplicates, acknowledge it
and label it. It NEVER marks anything verified: only a maintainer can set status:check_passed.

Usage (Actions):  intake.py --event "$GITHUB_EVENT_PATH"
Dry run:          intake.py --dry-run --event tools/bot/dryrun/event_claim_opened.json \
                            [--issues tools/bot/dryrun/issues.json]
Dry run, form only: intake.py --dry-run --strict --kind submission --form my_form.md [--user NAME]
                  (my_form.md is the issue body as `### Label` sections, see join.txt; no GitHub, no network)
--strict: exit 1 when the result is `needs fields` or `duplicate` (default: always 0 after a parsed event). Exit 2: usage or
unreadable input. Required checkboxes and dropdown values are checked against .github/ISSUE_TEMPLATE/<kind>.yml.
The issue body is read from a file, never from a shell argument."""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

MARK = "<!-- atlas-intake -->"
SHA_RE = re.compile(r"\b[0-9a-f]{64}\b")
URL_RE = re.compile(r"https?://[^\s<>)\"]+")
TEMPLATE_DIR = ".github/ISSUE_TEMPLATE"
_TEMPLATES = {}


def norm_text(t):
    return re.sub(r"\s+", " ", (t or "").replace("`", "")).strip().lower()


def template_spec(kind, root=None):
    """{label: {"type", "options", "required"}} read from .github/ISSUE_TEMPLATE/<kind>.yml (stdlib parse of the few shapes
    the templates use): dropdown options, and checkbox options with the ones marked `required: true`."""
    root = root or C.ROOT
    key = (str(root), kind)
    if key in _TEMPLATES:
        return _TEMPLATES[key]
    out = {}
    try:
        text = (root / TEMPLATE_DIR / f"{kind}.yml").read_text(encoding="utf-8")
    except OSError:
        text = ""
    for chunk in re.split(r"(?m)^  - type: ", text)[1:]:
        typ = chunk.split("\n", 1)[0].strip()
        m = re.search(r"(?m)^      label: (.+)$", chunk)
        if not m or typ not in ("dropdown", "checkboxes"):
            continue
        unq = lambda x: x.strip().strip("\"'")
        label, opts, req = unq(m.group(1)), [], []
        if typ == "dropdown":
            om = re.search(r"(?m)^      options:\n((?:        - .+\n?)+)", chunk)
            opts = [unq(x[10:]) for x in (om.group(1).splitlines() if om else [])]
        else:
            for item in re.finditer(r"(?m)^        - label: (.+)\n(?:          required: (true|false))?", chunk):
                opts.append(unq(item.group(1)))
                if item.group(2) == "true":
                    req.append(unq(item.group(1)))
        out[label] = {"type": typ, "options": opts, "required": req}
    _TEMPLATES[key] = out
    return out

# (key, form label, required, validator). Labels MUST equal the labels in .github/ISSUE_TEMPLATE/*.yml
# (tests/test_intake.py checks this).
SPEC = {
    "claim": [("problem_id", "Problem id", True, "problem"), ("who", "Who", True, None),
              ("agent_model", "Agent and model", True, None), ("plan", "Planned route", True, None),
              ("terms", "Agreement", True, "checks")],
    "submission": [("problem_id", "Problem id", True, "problem"), ("claim_id", "Claim ID", False, "claim_id"),
                   ("protocol_version", "Protocol version", True, "int"),
                   ("statement_sha256", "Statement SHA-256", False, "sha"),
                   ("certificate_type", "Certificate type", True, "enum"),
                   ("result_type", "Result type", True, "enum"), ("contributors", "Contributors", True, "contributors"),
                   ("commit", "Commit", True, "url"), ("evidence", "Evidence URL and SHA-256", True, "evidence"),
                   ("method", "Method and how to re-run it", True, None),
                   ("limits", "What this does not show", True, None), ("honesty", "Disclosure", True, "checks")],
    "release": [("problem_id", "Problem id", True, "problem"), ("claim_issue", "Claim issue", True, "claim_ref"),
                ("reason", "Reason", True, "enum"), ("failed_routes", "Failed routes", True, None)],
    "dispute": [("problem_id", "Problem id", True, "problem"), ("target", "What is disputed", True, "enum"),
                ("ref", "Submission or record id", False, None), ("evidence", "Evidence", True, None)],
    "new-problem": [("title", "Title", True, None), ("source", "Source link and license", True, None),
                    ("statement", "Precise statement", True, None), ("method", "Check required", True, None),
                    ("contract", "Contract", True, None), ("known", "Known results and references", True, None),
                    ("terms", "Checks", True, "checks")],
}
NEXT_STEPS = {
    "claim": "Your lease is open for 7 days from when you opened this issue. Renew it by commenting `/heartbeat` "
             "before it ends. Hand the problem back with `/release` (add your failed routes after it) or the release form. "
             "Deliver what the problem's contract asks with the submission form.",
    "submission": "This is logged as `status:received`. A checker or named reviewers decide. Nothing is verified "
                  "until a maintainer sets `status:check_passed` and a record is added under `records/`. "
                  "Keep your evidence at the linked URL unchanged; editing this issue after a verdict resets it to review.",
    "release": "The linked claim will be closed with your failed-route notes kept. Thank you for writing them down.",
    "dispute": "While a dispute is open the problem may show *Disputed*. A maintainer will review it.",
    "new-problem": "A maintainer will check the statement, the source and the license before it enters the catalog.",
}


def validate(kind, fields, problems):
    """Return (errors, warnings, parsed). `parsed` holds normalized values (problem id, contributors, ...)."""
    errs, warns, parsed = [], [], {}
    tmpl = template_spec(kind)
    for key, label, required, vtype in SPEC[kind]:
        v = fields.get(label, "").strip()
        if not required and v.lower() in ("none", "n/a", "na", "-", "_no response_"):
            v = ""  # optional field left empty on purpose
        if vtype == "checks":
            boxes = C.checkboxes(fields.get(label, ""))
            ticked = {norm_text(t) for ok, t in boxes if ok}
            need = (tmpl.get(label) or {}).get("required") or []
            if required and need:
                for opt in need:
                    if norm_text(opt) not in ticked:
                        errs.append(f"{label}: tick the box \"{opt[:70]}\"")
            elif required and (not boxes or not all(ok for ok, _ in boxes)):
                errs.append(f"{label}: every box must be ticked")
            continue
        if not v:
            if required:
                errs.append(f"{label}: required")
            continue
        parsed[key] = v
        if vtype == "problem":
            if not C.ID_RE.match(v) or v not in problems:
                errs.append(f"{label}: `{v[:60]}` is not a problem id in the catalog (see problems.json)")
                parsed.pop(key)
        elif vtype == "claim_id" and not re.fullmatch(r"CLM-\d{4,}", v):
            errs.append(f"{label}: expected the form CLM-0001")
        elif vtype == "int" and not re.fullmatch(r"\d{1,4}", v):
            errs.append(f"{label}: expected a whole number")
        elif vtype == "sha" and not re.fullmatch(r"[0-9a-f]{64}", v):
            errs.append(f"{label}: expected 64 lowercase hex characters")
        elif vtype == "enum" and (tmpl.get(label) or {}).get("options") and v not in tmpl[label]["options"]:
            errs.append(f"{label}: `{v[:60]}` is not one of: " + "; ".join(tmpl[label]["options"]))
        elif vtype == "url" and not re.fullmatch(r"https?://\S+", v):
            errs.append(f"{label}: expected an http(s) URL")
        elif vtype == "evidence":
            u, h = URL_RE.search(v), SHA_RE.search(v)
            if not (u and h):
                errs.append(f"{label}: needs both a URL and a 64-hex SHA-256")
            else:
                parsed["evidence_url"], parsed["evidence_sha256"] = u.group(0), h.group(0)
        elif vtype == "contributors":
            rows = []
            for ln in v.splitlines():
                ln = ln.strip().lstrip("-* ").strip()
                if not ln:
                    continue
                parts = [x.strip() for x in ln.split("|")]
                if len(parts) < 3 or parts[1].lower() not in ("human", "ai"):
                    errs.append(f"{label}: line `{ln[:50]}` should be `name | human or ai | GitHub handle or model | role`")
                else:
                    rows.append({"name": parts[0], "kind": parts[1].lower(), "ref": parts[2],
                                 "role": parts[3] if len(parts) > 3 else ""})
            parsed["contributors"] = rows
            if not rows and not any(label in e for e in errs):
                errs.append(f"{label}: list at least one contributor")
        elif vtype == "claim_ref":
            m = re.search(r"(?:issues/|#|CLM-)(\d+)\s*$", v) or re.fullmatch(r"(\d+)", v)
            url = re.search(r"https?://\S+", v)
            if url and not re.match(r"https://github\.com/" + re.escape(C.REPO) + r"/issues/\d+\s*$", url.group(0)):
                errs.append(f"{label}: the link must be a claim issue of {C.REPO}")
            elif not m:
                errs.append(f"{label}: give the claim issue number, link or CLM id")
            else:
                parsed["claim_ref"] = ("id", f"CLM-{int(m.group(1)):04d}") if v.upper().startswith("CLM-") else ("number", int(m.group(1)))
    if kind == "submission":
        if parsed.get("certificate_type") == "Lean proof" and "statement_sha256" not in parsed:
            errs.append("Statement SHA-256: required for a Lean proof")
        pv = problems.get(parsed.get("problem_id"))
        if pv and parsed.get("protocol_version", "").isdigit() and int(parsed["protocol_version"]) != pv:
            warns.append(f"Protocol version {parsed['protocol_version']} is not the problem's current version ({pv}); "
                         "a maintainer will check which version you worked against.")
    return errs, warns, parsed


def find_duplicate(gh, issue, kind, parsed):
    """Same problem, same author, still open: a later claim (or a submission with the same evidence hash)."""
    me, author, pid = issue["number"], issue["user"]["login"], parsed.get("problem_id")
    if kind not in ("claim", "submission") or not pid:
        return None
    for o in gh.list_issues(label=kind, state="open"):
        if o["number"] >= me or o["user"]["login"] != author or "duplicate" in C.labels_of(o):
            continue
        if f"problem:{pid}" not in C.labels_of(o):
            continue
        if kind == "submission":
            f = C.parse_form(o.get("body"), [x[1] for x in SPEC[kind]])
            _, _, p2 = validate(kind, f, {pid: 1})
            if not parsed.get("evidence_sha256") or p2.get("evidence_sha256") != parsed["evidence_sha256"]:
                continue
        return o["number"]
    return None


def handle(event, gh, problems, now=None):
    """Process one `issues` event. Returns a short result string (used by tests and the dry run)."""
    now = now or C.now_utc()
    issue, action = event["issue"], event.get("action", "")
    if "pull_request" in issue or action not in ("opened", "edited", "reopened"):
        return "ignored"
    kind = C.issue_kind(issue)
    if not kind:
        return "ignored"
    n = issue["number"]
    fields = C.parse_form(issue.get("body"), [x[1] for x in SPEC[kind]])
    errs, warns, parsed = validate(kind, fields, problems)
    iid = C.ensure_id(gh, issue, kind)
    have = C.labels_of(issue)
    want = {kind}
    if parsed.get("problem_id"):
        want.add(f"problem:{parsed['problem_id']}")
    if not any(l.startswith("status:") for l in have):
        want.add("status:received")
    dup = find_duplicate(gh, issue, kind, parsed) if not errs else None
    if dup:
        want.add("duplicate")
    new = sorted(want - have)
    if new:
        gh.add_labels(n, new)
    for stale in [l for l in have if l.startswith("problem:") and l not in want]:
        gh.remove_label(n, stale)
    if errs:
        if "needs:fields" not in have:
            gh.add_labels(n, ["needs:fields"])
    elif "needs:fields" in have:
        gh.remove_label(n, "needs:fields")
    if not dup and "duplicate" in have:
        gh.remove_label(n, "duplicate")
    # An edit after a verdict must not carry the verdict: send it back to review (maintainers excepted).
    # The author's own edit (sender == author, not a maintainer) is the only untrusted case; others need write access.
    by_author = (event.get("sender") or {}).get("login") == issue["user"]["login"]
    if action == "edited" and kind == "submission" and by_author and not C.is_maintainer(issue.get("author_association", "")):
        done = [l for l in have if l in ("status:check_passed", "status:check_failed")]
        for l in done:
            gh.remove_label(n, l)
        if done:
            gh.add_labels(n, ["status:under_review"])
            gh.comment(n, "This submission was edited after a verdict. The verdict is withdrawn and it is back "
                          "under review; a maintainer will re-check it.")
    lines = [f"**{iid}** received." + (f" Problem: `{parsed['problem_id']}`." if parsed.get("problem_id") else "")]
    if dup:
        lines.append(f"This looks like a duplicate of #{dup} (same problem, same author, still open), so it is not counted. "
                     "If it is not a duplicate, close #" + str(dup) + " first or tell a maintainer.")
    if errs:
        lines.append("Fields to fix (edit the issue; this comment updates itself):\n" + "\n".join(f"- {e}" for e in errs))
    for w in warns:
        lines.append(f"Note: {w}")
    if kind == "claim" and not errs and not dup:
        exp = C.iso(C.parse_ts(issue["created_at"]) + C.dt.timedelta(days=C.LEASE_DAYS)) if issue.get("created_at") else "7 days from now"
        lines.append(f"Your lease starts when the lease bot confirms it with the label `lease:active` (usually within a minute; wait for it before you start). "
                     f"It then lasts until {exp} unless renewed. One account may hold at most {C.MAX_ACTIVE_CLAIMS} active claims at once; "
                     "a claim over the limit gets `lease:rejected` instead.")
    if not errs and not dup:
        lines.append(NEXT_STEPS[kind])
    if iid:
        lines.append(f"Track it: {C.SITE}status.html?id={iid}")
    lines.append("This is an automated acknowledgement. It does not verify or endorse anything.")
    gh.upsert_comment(n, MARK, "\n\n".join(lines))
    return f"{iid}: " + ("duplicate" if dup else "needs fields" if errs else "ok")


def form_event(kind, body, user="you", number=1):
    """A synthetic `issues: opened` event for a form body (dry runs only)."""
    return {"action": "opened", "sender": {"login": user},
            "issue": {"number": number, "title": f"{C.KINDS[kind][1]} dry run", "body": body, "user": {"login": user, "type": "User"},
                      "created_at": C.iso(C.now_utc()), "state": "open", "author_association": "NONE", "labels": [{"name": kind}],
                      "html_url": f"https://example.invalid/issues/{number}", "node_id": f"N{number}"}}


def exit_code(result, strict):
    """0 normally; with --strict, 1 when the form needs fields or is a duplicate."""
    return 1 if strict and (result.endswith(": needs fields") or result.endswith(": duplicate")) else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--event", help="event JSON (as GitHub sends it)")
    ap.add_argument("--dry-run", action="store_true", help="use fixture issues instead of the GitHub API; print actions")
    ap.add_argument("--issues", help="fixture issues JSON for --dry-run")
    ap.add_argument("--form", help="with --dry-run: a file holding the issue body (### Label sections) instead of --event")
    ap.add_argument("--kind", choices=sorted(C.KINDS), help="with --form: the form kind")
    ap.add_argument("--user", default="you", help="with --form: the issue author's login")
    ap.add_argument("--strict", action="store_true", help="exit 1 on `needs fields` or `duplicate`")
    a = ap.parse_args()
    try:
        if a.form:
            if not (a.dry_run and a.kind):
                ap.error("--form needs --dry-run and --kind")
            event = form_event(a.kind, Path(a.form).read_text(encoding="utf-8"), a.user)
        elif a.event:
            event = json.loads(Path(a.event).read_text(encoding="utf-8"))
        else:
            ap.error("give --event or --form")
    except (OSError, ValueError) as e:
        print(f"error: cannot read the input: {e}", file=sys.stderr)
        sys.exit(2)
    gh = C.make_gh(a.dry_run, a.issues)
    if a.dry_run:  # make the event's issue visible to the fake API
        gh.issues.setdefault(event["issue"]["number"], {**event["issue"], "comments": []})
        gh.issues[event["issue"]["number"]].setdefault("comments", [])
    res = handle(event, gh, C.known_problems())
    print(res)
    sys.exit(exit_code(res, a.strict))


if __name__ == "__main__":
    main()
