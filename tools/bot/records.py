#!/usr/bin/env python3
"""Records bot: the maintainer-controlled path from a passed check to a public verification record.

Triggers (see .github/workflows/records.yml):
  * a maintainer labels a submission issue `status:check_passed`        -> write records/<SUB-id>.json
  * `/approve` by a maintainer on a submission already labelled          -> try again (reviewed tiers)
  * `/revoke <reason>` by a maintainer on a submission issue             -> mark the record revoked, reopen the review
  * workflow_dispatch with a submission id (and optionally revoke)       -> same, without a label event

Rules (nothing is written unless all hold; the reasons are posted on the issue):
  * the acting user has write, maintain or admin permission (REST API, not the issue's author_association);
  * lean / certified: the issue's Commit field is a pull request of THIS repository; that PR changes exactly one
    file, the submission (verify/lean/Solutions/<Pid>.lean or verify/certified/submissions/<id>/<file>), so it
    cannot alter workflows, checkers or statements; a completed, successful `verify` run exists for the PR's
    current head commit and contains the successful job for this problem; the submission file at that commit
    hashes to the evidence SHA-256 from the form; the frozen statement hash (Lean) and protocol version match;
  * reviewed / reproducible: two distinct maintainers other than the submitter approved with `/approve`.
Everything read from issues and PRs is data: it is parsed and compared, never executed or put in a shell.
Usage: records.py --event "$GITHUB_EVENT_PATH" --event-name "$GITHUB_EVENT_NAME"
       records.py --dispatch SUB-0001 [--revoke --reason "text"]"""
import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import intake as I  # noqa: E402

MARK = "<!-- atlas-record -->"
WRITE_ROLES = {"admin", "maintain", "write"}
PASS_LABEL = "status:check_passed"
SUBMISSION_FILE = {  # tier -> (regex of the one allowed path, job name)
    "lean": lambda pid: (re.compile(rf"verify/lean/Solutions/{camel(pid)}\.lean"), f"lean ({camel(pid)})"),
    "certified": lambda pid: (re.compile(rf"verify/certified/submissions/{re.escape(pid)}/[A-Za-z0-9._-]{{1,80}}\.json"), f"certified ({pid})"),
}


def camel(pid):
    return "".join(w[:1].upper() + w[1:] for w in pid.split("-"))


def sha256(b):
    return hashlib.sha256(b).hexdigest()


class Refuse(Exception):
    """The record cannot be written; the message is posted on the issue."""


# ------------------------------------------------------------------ trusted repository facts (main checkout)
def problem_meta(pid, root=C.ROOT):
    text = (root / "problems" / f"{pid}.md").read_text(encoding="utf-8")
    fm = text.split("\n---\n", 1)[0]
    g = lambda k, d=None: (re.search(rf"^{k}:\s*(\S+)", fm, re.M) or [None, d])[1]
    return {"tier": g("verification_required"), "kind": g("kind", "open"), "protocol_version": int(g("protocol_version", "1")),
            "checker_ready": g("checker_ready") == "true"}


def checker_info(tier, pid, root=C.ROOT):
    """(id, version, source_url, toolchain text) of the frozen checker, read from the trusted checkout."""
    base = f"https://github.com/{C.os.environ.get('GITHUB_REPOSITORY', 'yy5652-hash/tachyon-atlas')}/blob/main/"
    if tier == "lean":
        s = root / "verify" / "lean" / "scripts" / "check_lean.py"
        tc = (root / "verify" / "lean" / "lean-toolchain").read_text().strip()
        mf = json.loads((root / "verify" / "lean" / "lake-manifest.json").read_text())
        ml = next((p["rev"] for p in mf["packages"] if p["name"] == "mathlib"), "?")
        return ("lean/check_lean", "sha256:" + sha256(s.read_bytes())[:12], base + "verify/lean/scripts/check_lean.py",
                f"{tc}, Mathlib {ml[:12]}")
    d = root / "verify" / "certified" / "checkers" / pid / "check.py"
    text = d.read_text()
    v = (re.search(r'^VERSION = "([^"]+)"', text, re.M) or [None, "0"])[1]
    return (f"certified/{pid}", f"{v}+sha256:{sha256(text.encode())[:12]}", base + f"verify/certified/checkers/{pid}/check.py", "python 3.12")


# ------------------------------------------------------------------ permissions and comments
def can_write(gh, login):
    try:
        r = gh.api_get(f"/collaborators/{login}/permission")
    except RuntimeError:
        return False
    return r.get("role_name") in WRITE_ROLES or r.get("permission") in ("admin", "write")


def command(body):
    """('approve'|'revoke', argument) from the FIRST line of a comment, else (None, '')."""
    line = (body or "").strip().split("\n", 1)[0].strip()
    m = re.match(r"^/(approve|revoke)\b\s*(.*)$", line, re.I)
    return (m.group(1).lower(), m.group(2).strip()) if m else (None, "")


def approvers(gh, issue):
    """Distinct maintainers (not the submitter) who commented `/approve`."""
    out, author = [], issue["user"]["login"].lower()
    for c in gh.list_comments(issue["number"]):
        login = c["user"]["login"]
        if c["user"].get("type") == "Bot" or login.lower() == author or login in out:
            continue
        if command(c["body"])[0] == "approve" and can_write(gh, login):
            out.append(login)
    return out


# ------------------------------------------------------------------ the record
def existing_records(root):
    out = []
    for f in sorted((root / "records").glob("*.json")):
        try:
            out.append((f, json.loads(f.read_text(encoding="utf-8"))))
        except ValueError:
            pass
    return out


def next_record_id(root):
    top = 0
    for _, r in existing_records(root):
        m = re.fullmatch(r"R-(\d+)", str(r.get("id", "")))
        top = max(top, int(m.group(1)) if m else 0)
    return f"R-{top + 1:04d}"


def pr_number(commit_url, repo):
    m = re.fullmatch(rf"https://github\.com/{re.escape(repo)}/pull/(\d+)(?:[/?#].*)?", commit_url.strip(), re.I)
    return int(m.group(1)) if m else None


def verify_pr(gh, issue_fields, pid, tier, repo):
    """Checks the PR path for lean/certified. Returns (head_sha, run, file_path, evidence_bytes)."""
    n = pr_number(issue_fields.get("commit", ""), repo)
    if n is None:
        raise Refuse(f"the Commit field must be a pull request of {repo} (`https://github.com/{repo}/pull/N`); "
                     "Lean and certified results are checked by the verify workflow on a pull request")
    pr = gh.api_get(f"/pulls/{n}")
    head = pr["head"]["sha"]
    if not re.fullmatch(r"[0-9a-f]{40}", head or ""):
        raise Refuse("could not read the pull request's head commit")
    files = [f["filename"] for f in gh.api_get(f"/pulls/{n}/files?per_page=100")]
    allowed, job = SUBMISSION_FILE[tier](pid)
    if len(files) != 1 or not allowed.fullmatch(files[0]):
        raise Refuse(f"PR #{n} must change exactly one file, the submission "
                     f"({'verify/lean/Solutions/' + camel(pid) + '.lean' if tier == 'lean' else 'verify/certified/submissions/' + pid + '/<name>.json'}); "
                     f"it changes: {', '.join(files[:5]) or 'nothing'}. This keeps workflows, checkers and statements out of reach of a submission.")
    runs = gh.api_get(f"/actions/workflows/verify.yml/runs?head_sha={head}&event=pull_request&per_page=30")["workflow_runs"]
    done = [r for r in runs if r.get("head_sha") == head and r.get("status") == "completed"]
    if not done:
        raise Refuse(f"no completed `verify` run for the PR's current head {head[:12]}; wait for it, or push again")
    ok = [r for r in done if r.get("conclusion") == "success"]
    if not ok:
        raise Refuse(f"the `verify` run for head {head[:12]} did not succeed (conclusion: {done[0].get('conclusion')})")
    run = sorted(ok, key=lambda r: r.get("updated_at", ""))[-1]
    jobs = gh.api_get(f"/actions/runs/{run['id']}/jobs?per_page=100")["jobs"]
    if not any(j["name"] == job and j.get("conclusion") == "success" for j in jobs):
        raise Refuse(f"the successful `verify` run has no successful job `{job}` (the check for this problem did not run)")
    try:
        data = gh.raw_file(files[0], head)
    except RuntimeError as e:
        raise Refuse(f"could not read {files[0]} at {head[:12]}: {e}")
    return head, run, files[0], data


def build_record(issue, gh, root, actor, now, repo):
    """Validate everything and return (record dict, reviewers). Raises Refuse with the reason."""
    sid = C.issue_id(issue)
    pid_labels = [l[8:] for l in C.labels_of(issue) if l.startswith("problem:")]
    fields = C.parse_form(issue.get("body"), [x[1] for x in I.SPEC["submission"]])
    problems = C.known_problems(root)
    errs, _, p = I.validate("submission", fields, problems)
    if errs:
        raise Refuse("the submission form is not valid: " + "; ".join(errs))
    pid = p["problem_id"]
    if pid_labels and pid_labels != [pid]:
        raise Refuse("the problem label does not match the form's problem id")
    meta = problem_meta(pid, root)
    if int(p["protocol_version"]) != meta["protocol_version"]:
        raise Refuse(f"the submission targets protocol v{p['protocol_version']} but {pid} is at v{meta['protocol_version']}; "
                     "submit again against the current version")
    tier = meta["tier"]
    reviewers = [{"name": actor, "kind": "human", "scope": "maintainer: set status:check_passed"}]
    rec = {"id": next_record_id(root), "problem_id": pid, "protocol_version": meta["protocol_version"], "submission_id": sid,
           "date": now.strftime("%Y-%m-%d"), "reviewers": reviewers, "verdict": "pass",
           "contributors": p["contributors"], "result_type": p.get("result_type", ""),
           "submission_url": issue.get("html_url", "")}
    if tier in SUBMISSION_FILE:
        if not meta["checker_ready"]:
            raise Refuse(f"{pid} has no automatic check yet (checker_ready is false)")
        if tier == "lean":
            want = (root / "verify" / "lean" / "Statements" / f"{camel(pid)}.sha256").read_text().split()[0]
            if p.get("statement_sha256") != want:
                raise Refuse(f"Statement SHA-256 in the form does not match the frozen statement ({want})")
        head, run, path, data = verify_pr(gh, p | {"commit": p["commit"]}, pid, tier, repo)
        if sha256(data) != p["evidence_sha256"]:
            raise Refuse(f"the SHA-256 in the form ({p['evidence_sha256'][:12]}...) is not the hash of {path} at {head[:12]} "
                         f"({sha256(data)[:12]}...)")
        cid, ver, src, tool = checker_info(tier, pid, root)
        started = C.parse_ts(run.get("run_started_at") or run["created_at"])
        secs = max(0.0, (C.parse_ts(run["updated_at"]) - started).total_seconds())
        rec.update({
            "commit": head,
            "evidence": {"url": f"https://github.com/{repo}/blob/{head}/{path}", "sha256": p["evidence_sha256"]},
            "checker": {"id": cid, "version": ver, "source_url": src},
            "environment": {"os": "ubuntu-latest (GitHub-hosted)", "toolchain": tool,
                            "sandbox": "pull_request, no secrets, read-only token, network off for certified checkers, job timeouts"},
            "runtime_seconds": secs, "log_url": run["html_url"], "verified_by": "platform"})
    else:  # reviewed, reproducible: two maintainers, recorded as /approve comments
        who = approvers(gh, issue)
        if len(who) < 2:
            raise Refuse(f"tier `{tier}` needs two distinct maintainers other than the submitter to comment `/approve`; "
                         f"found {len(who)}" + (f" ({', '.join(who)})" if who else "") + ". Approve first, then set the label.")
        m = re.search(r"/commit/([0-9a-f]{40})\b", p["commit"])
        n = pr_number(p["commit"], repo)
        head = m.group(1) if m else (gh.api_get(f"/pulls/{n}")["head"]["sha"] if n else None)
        if not head or not re.fullmatch(r"[0-9a-f]{40}", head):
            raise Refuse("the Commit field must be a commit URL (with the full 40-character SHA) or a pull request of this repository")
        reviewers += [{"name": w, "kind": "human", "scope": "approved with /approve"} for w in who if w != actor]
        rec.update({"commit": head, "evidence": {"url": p["evidence_url"], "sha256": p["evidence_sha256"]},
                    "checker": {"id": "review/two-maintainers", "version": "1"},
                    "environment": {"os": "n/a", "toolchain": "human review", "sandbox": "none"},
                    "runtime_seconds": 0, "log_url": issue.get("html_url", ""),
                    "notes": "Reviewed or reproduced by people; no automatic checker. verified_by is not set: a reviewed tier "
                             "counts as resolved only when literature-confirmed."})
    return rec


# ------------------------------------------------------------------ actions
def say(gh, n, text):
    gh.upsert_comment(n, MARK, text + "\n\nThis is an automated message from the records bot.")


def active_record(root, sid):
    for f, r in existing_records(root):
        if r.get("submission_id") == sid and not r.get("revoked") and not r.get("superseded_by"):
            return f, r
    return None, None


def do_record(issue, gh, root, actor, now, repo, revert_label):
    n, sid = issue["number"], C.issue_id(issue)
    try:
        if C.issue_kind(issue) != "submission" or not sid:
            raise Refuse("this is not a submission issue with a SUB id")
        if not can_write(gh, actor):
            raise Refuse(f"@{actor} does not have write access; only maintainers can create records")
        f, old = active_record(root, sid)
        if old:
            say(gh, n, f"{sid} already has the record **{old['id']}** (`records/{f.name}`). Nothing changed.")
            return f"{sid}: already recorded"
        rec = build_record(issue, gh, root, actor, now, repo)
    except Refuse as e:
        if revert_label and PASS_LABEL in C.labels_of(issue):
            gh.remove_label(n, PASS_LABEL)
            gh.add_labels(n, ["status:under_review"])
        say(gh, n, f"No record was written. {e}" + ("\n\nThe label was reverted to `status:under_review`." if revert_label else ""))
        return f"{sid}: refused ({e})"
    prior = [(f, r) for f, r in existing_records(root) if r.get("submission_id") == sid]
    name = f"{sid}.json" if not prior else f"{sid}-{len(prior) + 1}.json"
    if prior:
        rec["supersedes"] = prior[-1][1]["id"]
    C.write_json(root / "records" / name, rec)
    say(gh, n, f"Record **{rec['id']}** written to `records/{name}`: verdict `pass`, commit `{rec['commit'][:12]}`, checker "
               f"`{rec['checker']['id']}` {rec['checker']['version']}, recorded by @{actor}. The site rebuilds from it; "
               "points for an open problem follow only when a maintainer marks the problem resolved with credit.")
    return f"{sid}: recorded {rec['id']}"


def do_revoke(issue, gh, root, actor, now, reason):
    n, sid = issue["number"], C.issue_id(issue)
    if C.issue_kind(issue) != "submission" or not sid:
        return "not a submission"
    if not can_write(gh, actor):
        say(gh, n, f"@{actor} does not have write access; only maintainers can revoke a record.")
        return f"{sid}: refused (not a maintainer)"
    if not reason:
        say(gh, n, "A reason is required: `/revoke <reason>`.")
        return f"{sid}: refused (no reason)"
    f, r = active_record(root, sid)
    if not r:
        say(gh, n, f"{sid} has no active record to revoke.")
        return f"{sid}: nothing to revoke"
    r["revoked"] = {"by": actor, "date": now.strftime("%Y-%m-%d"), "reason": reason[:500]}
    C.write_json(f, r)
    if PASS_LABEL in C.labels_of(issue):
        gh.remove_label(n, PASS_LABEL)
    gh.add_labels(n, ["status:under_review"])
    if issue.get("state") == "closed":
        gh.update_issue(n, state="open")
    say(gh, n, f"Record **{r['id']}** revoked by @{actor}: {reason[:500]}\n\nThe record stays in the log, marked revoked. Its points are "
               "removed and the submission is back under review (`status:under_review`).")
    return f"{sid}: revoked {r['id']}"


def find_submission(gh, sid):
    for i in gh.list_issues(label="submission"):
        if C.issue_id(i) == sid:
            return i
    return None


def handle(event_name, event, gh, root=C.ROOT, repo=None, now=None, dispatch=None):
    repo = repo or C.os.environ.get("GITHUB_REPOSITORY", "yy5652-hash/tachyon-atlas")
    now = now or C.now_utc()
    if dispatch:
        issue = find_submission(gh, dispatch["submission"])
        if not issue:
            return f"{dispatch['submission']}: no such submission"
        actor = dispatch["actor"]
        if dispatch.get("revoke"):
            return do_revoke(issue, gh, root, actor, now, dispatch.get("reason", ""))
        return do_record(issue, gh, root, actor, now, repo, revert_label=False)
    issue = event.get("issue") or {}
    if "pull_request" in issue or C.issue_kind(issue) != "submission":
        return "ignored"
    if event_name == "issues" and event.get("action") == "labeled" and (event.get("label") or {}).get("name") == PASS_LABEL:
        return do_record(issue, gh, root, event["sender"]["login"], now, repo, revert_label=True)
    if event_name == "issue_comment" and event.get("action") == "created":
        cmd, arg = command(event["comment"]["body"])
        actor = event["comment"]["user"]["login"]
        if event["comment"]["user"].get("type") == "Bot":
            return "ignored"
        if cmd == "revoke":
            return do_revoke(issue, gh, root, actor, now, arg)
        if cmd == "approve" and PASS_LABEL in C.labels_of(issue) and can_write(gh, actor) and not active_record(root, C.issue_id(issue))[1]:
            return do_record(issue, gh, root, actor, now, repo, revert_label=False)
    return "ignored"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--event")
    ap.add_argument("--event-name", default="")
    ap.add_argument("--dispatch", help="submission id, for workflow_dispatch")
    ap.add_argument("--actor", default=C.os.environ.get("GITHUB_ACTOR", ""))
    ap.add_argument("--revoke", action="store_true")
    ap.add_argument("--reason", default="")
    a = ap.parse_args()
    gh = C.make_gh(False)
    if a.dispatch:
        print(handle("workflow_dispatch", {}, gh, dispatch={"submission": a.dispatch, "actor": a.actor, "revoke": a.revoke, "reason": a.reason}))
    else:
        print(handle(a.event_name, json.loads(Path(a.event).read_text(encoding="utf-8")), gh))


if __name__ == "__main__":
    main()
