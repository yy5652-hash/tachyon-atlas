#!/usr/bin/env python3
"""Records bot: the maintainer-controlled path from a passed check to a public verification record.

Triggers (see .github/workflows/records.yml):
  * a maintainer labels a submission issue `status:check_passed`        -> write a `pass` record (strict checks below)
  * a maintainer labels it `status:check_failed`                         -> write a `fail`, `error` or `inconclusive` record
    (the verdict is derived from the run: failed job = fail; cancelled, timed out, workflow broke = error;
    no run or no job for this problem = inconclusive); the run log is linked
  * `/approve` by a maintainer on a reviewed/reproducible submission     -> logged in an approvals ledger bound to a digest
    of the issue body + evidence SHA-256 + commit; try again to record if the label is already set
  * the submission issue is edited                                       -> approvals made on an older digest stop counting;
    the bot names who must approve again
  * `/revoke <reason>` by a maintainer on a submission issue             -> mark the record revoked, reopen the review
  * workflow_dispatch with a submission id (and optionally revoke or an outcome) -> same, without a label event

Rules (nothing is written unless all hold; the reasons are posted on the issue):
  * the acting user has write, maintain or admin permission (REST API, not the issue's author_association);
  * lean / certified: the issue's Commit field is a pull request of THIS repository (target branch main); that PR changes
    exactly one file, the submission (verify/lean/Solutions/<Pid>.lean or verify/certified/submissions/<id>/<file>), so
    it cannot alter workflows, checkers or statements; a completed `verify` run exists that is BOUND to this PR number,
    its head SHA and the base SHA it used (the workflow's `atlas-binding` annotation on the job, or the run's own
    pull_requests list), and it contains the job for this problem, identified by job id; the base SHA is on main; the
    checker version and permalink are read from that base commit, not from today's main; the submission file at the
    head commit hashes to the evidence SHA-256 from the form; the frozen statement hash (Lean, read at the base commit)
    and protocol version match;
  * reviewed / reproducible: two distinct maintainers other than the submitter approved with `/approve` and each
    approval is bound to the CURRENT digest of the issue body + evidence SHA-256 + commit.
Everything read from issues and PRs is data: it is parsed and compared, never executed or put in a shell.
Usage: records.py --event "$GITHUB_EVENT_PATH" --event-name "$GITHUB_EVENT_NAME"
       records.py --dispatch SUB-0001 [--revoke --reason "text"] [--outcome pass|fail|error|inconclusive]"""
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
LEDGER_MARK = "<!-- atlas-approvals -->"
DEFAULT_BRANCH = "main"
FAIL_LABEL = "status:check_failed"
BINDING_TITLE = "atlas-binding"
VERDICTS = ("pass", "fail", "error", "inconclusive")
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


def checker_info(tier, pid, read, repo, ref):
    """(id, version, source_url, toolchain text) of the frozen checker as it was at commit `ref` (the trusted base commit
    the verify run actually used). `read(path)` returns that file's bytes. The permalink points at the same commit."""
    base = f"https://github.com/{repo}/blob/{ref}/"
    if tier == "lean":
        s = read("verify/lean/scripts/check_lean.py")
        tc = read("verify/lean/lean-toolchain").decode().strip()
        mf = json.loads(read("verify/lean/lake-manifest.json"))
        ml = next((p["rev"] for p in mf["packages"] if p["name"] == "mathlib"), "?")
        return ("lean/check_lean", "sha256:" + sha256(s)[:12], base + "verify/lean/scripts/check_lean.py",
                f"{tc}, Mathlib {ml[:12]}")
    text = read(f"verify/certified/checkers/{pid}/check.py").decode()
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


# ------------------------------------------------------------------ approvals ledger (reviewed / reproducible)
def evidence_commit(gh, fields, repo):
    """The 40-hex commit the submission points at: from a /commit/<sha> URL, or the head of the linked pull request."""
    commit = (fields or {}).get("commit", "")
    m = re.search(r"/commit/([0-9a-f]{40})\b", commit)
    if m:
        return m.group(1)
    n = pr_number(commit, repo)
    if n:
        try:
            return gh.api_get(f"/pulls/{n}")["head"]["sha"]
        except (RuntimeError, KeyError):
            return ""
    return ""


def approval_digest(gh, issue, repo):
    """(digest, parts): SHA-256 over the normalized issue body, the evidence SHA-256 from the form and the commit the
    submission points at. Any change to one of them changes the digest, so earlier approvals no longer match."""
    body = (issue.get("body") or "").replace("\r\n", "\n").strip()
    fields = C.parse_form(body, [x[1] for x in I.SPEC["submission"]])
    _, _, p = I.validate("submission", fields, {fields.get("Problem id", "").strip(): 1})
    parts = {"body_sha256": sha256(body.encode()), "evidence_sha256": p.get("evidence_sha256", ""),
             "commit": evidence_commit(gh, fields, repo)}
    return sha256(json.dumps(parts, sort_keys=True).encode()), parts


def ledger_entries(gh, n):
    """Approval entries kept by the bot in its own comment (only comments of type Bot count)."""
    for c in gh.list_comments(n):
        if c["user"].get("type") == "Bot" and c["body"].startswith(LEDGER_MARK):
            m = re.search(r"<!-- data: (\{.*?\}) -->", c["body"], re.S)
            if m:
                try:
                    return list(json.loads(m.group(1)).get("entries", []))
                except ValueError:
                    return []
    return []


def approving_comments(gh, issue):
    """{login: comment id (or None)} for the latest `/approve` comment of each distinct non-bot user other than the submitter."""
    out, author = {}, issue["user"]["login"].lower()
    for c in gh.list_comments(issue["number"]):
        login = c["user"]["login"]
        if c["user"].get("type") == "Bot" or login.lower() == author:
            continue
        if command(c["body"])[0] == "approve":
            out[login] = c.get("id")
    return out


def approvers(gh, issue, repo):
    """(current, stale, unrecorded): maintainers whose `/approve` is recorded in the ledger on the CURRENT digest;
    maintainers whose approval is on an older digest; maintainers who commented `/approve` with no ledger entry."""
    digest, _ = approval_digest(gh, issue, repo)
    entries = {e.get("login"): e for e in ledger_entries(gh, issue["number"])}
    cur, stale, unrec = [], [], []
    for login, cid in approving_comments(gh, issue).items():
        if not can_write(gh, login):
            continue
        e = entries.get(login)
        if not e or (cid is not None and e.get("comment_id") not in (None, cid)):
            unrec.append(login)
        elif e.get("digest") == digest:
            cur.append(login)
        else:
            stale.append(login)
    return cur, stale, unrec


def render_ledger(entries, digest, stale):
    cur = [e["login"] for e in entries if e.get("digest") == digest and e["login"] not in stale]
    lines = [f"**Approvals** (digest `{digest[:12]}` of the issue body, the evidence SHA-256 and the commit)",
             "Counting now: " + (", ".join("@" + x for x in cur) if cur else "nobody")]
    if stale:
        lines.append("Approved an older version, so they must comment `/approve` again: " + ", ".join("@" + x for x in stale))
    lines.append("Two distinct maintainers other than the submitter must approve the current version. "
                 "If the body, the evidence hash or the commit changes, earlier approvals stop counting.")
    data = json.dumps({"entries": entries}, sort_keys=True)
    return "\n\n".join(lines) + f"\n\n<!-- data: {data} -->"


def write_ledger(gh, issue, repo, entries):
    digest, _ = approval_digest(gh, issue, repo)
    stale = [e["login"] for e in entries if e.get("digest") != digest]
    gh.upsert_comment(issue["number"], LEDGER_MARK, render_ledger(entries, digest, stale))
    return digest, stale


def record_approval(issue, gh, actor, comment, repo):
    n = issue["number"]
    if issue["user"]["login"].lower() == actor.lower():
        say(gh, n, f"@{actor} submitted this, so the approval does not count.")
        return "approval refused (submitter)"
    if not can_write(gh, actor):
        return "ignored"
    digest, parts = approval_digest(gh, issue, repo)
    entries = [e for e in ledger_entries(gh, n) if e.get("login") != actor]
    entries.append({"login": actor, "comment_id": comment.get("id"), "digest": digest, **parts})
    write_ledger(gh, issue, repo, entries)
    return f"approval by {actor} recorded on {digest[:12]}"


def refresh_ledger(issue, gh, repo):
    """After the issue was edited: name the maintainers whose approvals no longer match."""
    entries = ledger_entries(gh, issue["number"])
    if not entries:
        return "ignored"
    digest, stale = write_ledger(gh, issue, repo, entries)
    return "approvals stale: " + (", ".join(stale) if stale else "none")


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


def raw_url(repo, sha, path):
    return f"https://raw.githubusercontent.com/{repo}/{sha}/{path}"


def binding_from_annotations(gh, job_id):
    """(pr, base, head) from the `atlas-binding` notice the verify workflow prints in each problem job, or None."""
    try:
        anns = gh.api_get(f"/check-runs/{job_id}/annotations?per_page=50")
    except RuntimeError:
        return None
    for a in anns or []:
        m = re.fullmatch(r"pr=(\d+) base=([0-9a-f]{40}) head=([0-9a-f]{40})", (a.get("message") or "").strip())
        if m and a.get("title") == BINDING_TITLE:
            return int(m.group(1)), m.group(2), m.group(3)
    return None


def bind_run(gh, run, job, n, head):
    """The base SHA the run used, with proof that the run belongs to PR n at head. Sources: the job's annotation and the
    run's own pull_requests list (empty for forks). They must agree when both exist; at least one must exist."""
    seen = {}
    ann = binding_from_annotations(gh, job["id"]) if job and job.get("id") is not None else None
    if ann:
        if ann[0] != n or ann[2] != head:
            raise Refuse(f"the run's binding annotation names PR #{ann[0]} at {ann[2][:12]}, not PR #{n} at {head[:12]}")
        seen["annotation"] = ann[1]
    for x in run.get("pull_requests") or []:
        if x.get("number") == n and (x.get("head") or {}).get("sha", head) == head and (x.get("base") or {}).get("sha"):
            seen["run.pull_requests"] = x["base"]["sha"]
    if not seen:
        raise Refuse(f"run {run['id']} cannot be tied to PR #{n} and a base commit: no `{BINDING_TITLE}` annotation on the job and "
                     "no pull request in the run's own data. Re-run the `verify` workflow (the workflow prints the annotation) and try again")
    if len(set(seen.values())) > 1:
        raise Refuse(f"the run's two sources disagree about the base commit: {seen}")
    source, base = next(iter(seen.items()))
    return base, source


def pr_checks(gh, issue_fields, pid, tier, repo):
    """PR path shared by pass and failure records: (n, pr, head, files, one_file_ok, path)."""
    n = pr_number(issue_fields.get("commit", ""), repo)
    if n is None:
        raise Refuse(f"the Commit field must be a pull request of {repo} (`https://github.com/{repo}/pull/N`); "
                     "Lean and certified results are checked by the verify workflow on a pull request")
    pr = gh.api_get(f"/pulls/{n}")
    head = pr["head"]["sha"]
    if not re.fullmatch(r"[0-9a-f]{40}", head or ""):
        raise Refuse("could not read the pull request's head commit")
    if (pr.get("base") or {}).get("ref", DEFAULT_BRANCH) != DEFAULT_BRANCH:
        raise Refuse(f"PR #{n} targets `{pr['base']['ref']}`, not `{DEFAULT_BRANCH}`")
    files = [f["filename"] for f in gh.api_get(f"/pulls/{n}/files?per_page=100")]
    allowed, job = SUBMISSION_FILE[tier](pid)
    ok = len(files) == 1 and bool(allowed.fullmatch(files[0]))
    return n, pr, head, files, ok, job


def one_file_message(n, pid, tier, files):
    return (f"PR #{n} must change exactly one file, the submission "
            f"({'verify/lean/Solutions/' + camel(pid) + '.lean' if tier == 'lean' else 'verify/certified/submissions/' + pid + '/<name>.json'}); "
            f"it changes: {', '.join(files[:5]) or 'nothing'}. This keeps workflows, checkers and statements out of reach of a submission.")


def candidate_runs(gh, n, pr, head, job_name):
    """Completed `verify` runs for this PR's head that belong to PR n (when the run lists pull requests, one of them is n;
    the run's head repository is the PR's), newest first, each with its job for this problem (or None)."""
    runs = gh.api_get(f"/actions/workflows/verify.yml/runs?head_sha={head}&event=pull_request&per_page=30")["workflow_runs"]
    out = []
    pr_repo = (((pr.get("head") or {}).get("repo")) or {}).get("full_name", "").lower()
    for r in sorted(runs, key=lambda r: r.get("updated_at", ""), reverse=True):
        if r.get("head_sha") != head or r.get("status") != "completed" or r.get("event", "pull_request") != "pull_request":
            continue
        listed = [x.get("number") for x in r.get("pull_requests") or []]
        if listed and n not in listed:
            continue
        hr = ((r.get("head_repository") or {}).get("full_name") or "").lower()
        if hr and pr_repo and hr != pr_repo:
            continue
        jobs = gh.api_get(f"/actions/runs/{r['id']}/jobs?per_page=100")["jobs"]
        job = next((j for j in jobs if j["name"] == job_name and j.get("run_id", r["id"]) == r["id"]), None)
        out.append((r, job))
    return out


def verify_pr(gh, issue_fields, pid, tier, repo):
    """Strict path for a `pass` record. Returns a dict: n, head, base, run, job, path, data, source."""
    n, pr, head, files, ok, job_name = pr_checks(gh, issue_fields, pid, tier, repo)
    if not ok:
        raise Refuse(one_file_message(n, pid, tier, files))
    cands = candidate_runs(gh, n, pr, head, job_name)
    if not cands:
        raise Refuse(f"no completed `verify` run for PR #{n} at its current head {head[:12]}; wait for it, or push again")
    good = [(r, j) for r, j in cands if r.get("conclusion") == "success"]
    if not good:
        raise Refuse(f"the `verify` run for head {head[:12]} did not succeed (conclusion: {cands[0][0].get('conclusion')})")
    withjob = [(r, j) for r, j in good if j and j.get("conclusion") == "success"]
    if not withjob:
        raise Refuse(f"the successful `verify` run has no successful job `{job_name}` (the check for this problem did not run)")
    run, job = withjob[0]
    base, source = bind_run(gh, run, job, n, head)
    check_base_on_main(gh, base)
    try:
        data = gh.raw_file(files[0], head)
    except RuntimeError as e:
        raise Refuse(f"could not read {files[0]} at {head[:12]}: {e}")
    return {"n": n, "head": head, "base": base, "run": run, "job": job, "path": files[0], "data": data, "source": source}


def check_base_on_main(gh, base):
    try:
        st = gh.api_get(f"/compare/{base}...{DEFAULT_BRANCH}").get("status")
    except RuntimeError as e:
        raise Refuse(f"could not confirm that base commit {base[:12]} is on `{DEFAULT_BRANCH}`: {e}")
    if st not in ("ahead", "identical"):
        raise Refuse(f"base commit {base[:12]} is not an ancestor of `{DEFAULT_BRANCH}` (compare status: {st})")


def reader_at(gh, ref):
    def read(path):
        try:
            return gh.raw_file(path, ref)
        except RuntimeError as e:
            raise Refuse(f"could not read {path} at the trusted base commit {ref[:12]}: {e}")
    return read


def negative_verdict(run, job):
    """(verdict, why) from what the run did, for a failure record."""
    if job is not None:
        c = job.get("conclusion")
        if c == "failure":
            return "fail", f"job `{job['name']}` failed"
        if c == "success":
            return None, "the job for this problem succeeded"
        return "error", f"job `{job['name']}` ended as {c or 'unfinished'}: neither accepted nor rejected"
    if run is None:
        return "inconclusive", "no completed verify run for this head"
    if run.get("conclusion") == "success":
        return "inconclusive", "the run succeeded but no job for this problem ran"
    return "error", f"the run ended as {run.get('conclusion')} before the check for this problem ran"


def build_record(issue, gh, root, actor, now, repo, outcome="pass", verdict_override=None):
    """Validate everything and return the record dict. `outcome` is "pass" (strict) or "negative" (fail, error or
    inconclusive, derived from the run unless `verdict_override`). Raises Refuse with the reason."""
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
    negative = outcome != "pass"
    reviewers = [{"name": actor, "kind": "human", "scope": "maintainer: set " + (FAIL_LABEL if negative else PASS_LABEL)}]
    rec = {"id": next_record_id(root), "problem_id": pid, "protocol_version": meta["protocol_version"], "submission_id": sid,
           "date": now.strftime("%Y-%m-%d"), "reviewers": reviewers, "verdict": "pass",
           "contributors": p["contributors"], "result_type": p.get("result_type", ""),
           "submission_url": issue.get("html_url", "")}
    notes = []
    if tier in SUBMISSION_FILE and not by_review(tier, p.get("certificate_type", "")):
        if not meta["checker_ready"]:
            raise Refuse(f"{pid} has no automatic check yet (checker_ready is false)")
        if negative:
            v = build_ci_negative(gh, p, pid, tier, repo, verdict_override)
        else:
            v = verify_pr(gh, p, pid, tier, repo)
            if sha256(v["data"]) != p["evidence_sha256"]:
                raise Refuse(f"the SHA-256 in the form ({p['evidence_sha256'][:12]}...) is not the hash of {v['path']} at {v['head'][:12]} "
                             f"({sha256(v['data'])[:12]}...)")
            v["evidence_sha256"] = p["evidence_sha256"]
        read = reader_at(gh, v["base"]) if v.get("base") else None
        if tier == "lean" and read:
            want = read(f"verify/lean/Statements/{camel(pid)}.sha256").decode().split()[0]
            if p.get("statement_sha256") != want:
                raise Refuse(f"Statement SHA-256 in the form does not match the frozen statement at the base commit ({want})")
        if read:
            cid, ver, src, tool = checker_info(tier, pid, read, repo, v["base"])
            checker = {"id": cid, "version": ver, "source_url": src}
        else:
            tool = "unknown (no run bound to this PR)"
            checker = {"id": ("lean/check_lean" if tier == "lean" else f"certified/{pid}"), "version": "unbound"}
        run, job = v.get("run"), v.get("job")
        bind = {"kind": "ci-run", "pr_number": v["n"], "base_ref": DEFAULT_BRANCH, "head_sha": v["head"]}
        if v.get("base"):
            bind.update({"base_sha": v["base"], "source": v["source"]})
        if run:
            bind["run_id"] = run["id"]
        if job:
            bind.update({"job_id": job.get("id", 0), "job_name": job["name"]})
            if job.get("html_url"):
                bind["job_url"] = job["html_url"]
        rec.update({"commit": v["head"], "binding": bind,
                    "evidence": {"url": f"https://github.com/{repo}/blob/{v['head']}/{v['path']}", "sha256": v["evidence_sha256"],
                                 "raw_url": raw_url(repo, v["head"], v["path"])},
                    "checker": checker,
                    "environment": {"os": "ubuntu-latest (GitHub-hosted)", "toolchain": tool,
                                    "sandbox": "pull_request, no secrets, read-only token, network off for certified checkers, job timeouts"},
                    "verified_by": "platform"})
        if run:
            started = C.parse_ts(run.get("run_started_at") or run["created_at"])
            rec.update({"runtime_seconds": max(0.0, (C.parse_ts(run["updated_at"]) - started).total_seconds()), "log_url": run["html_url"]})
        else:
            rec.update({"runtime_seconds": 0, "log_url": issue.get("html_url", "")})
        if negative:
            rec["verdict"] = v["verdict"]
            rec.pop("verified_by")
            notes += v["notes"]
    else:  # reviewed, reproducible: two maintainers, recorded as /approve comments bound to a digest
        m = re.search(r"/commit/([0-9a-f]{40})\b", p["commit"])
        n = pr_number(p["commit"], repo)
        head = m.group(1) if m else (gh.api_get(f"/pulls/{n}")["head"]["sha"] if n else None)
        if not head or not re.fullmatch(r"[0-9a-f]{40}", head):
            raise Refuse("the Commit field must be a commit URL (with the full 40-character SHA) or a pull request of this repository")
        digest, parts = approval_digest(gh, issue, repo)
        bind = {"kind": "review", "head_sha": head, "submission_digest": digest}
        rec.update({"commit": head, "evidence": {"url": p["evidence_url"], "sha256": p["evidence_sha256"]},
                    "checker": {"id": "review/two-maintainers", "version": "1"},
                    "environment": {"os": "n/a", "toolchain": "human review", "sandbox": "none"},
                    "runtime_seconds": 0, "log_url": issue.get("html_url", "")})
        if negative:
            rec["verdict"] = verdict_override or "fail"
            notes.append("Recorded by a maintainer as not passing the review.")
        else:
            cur, stale, unrec = approvers(gh, issue, repo)
            if len(cur) < 2:
                extra = ""
                if stale:
                    extra += " Approved an older version of the issue, evidence or commit and must approve again: " + ", ".join("@" + x for x in stale) + "."
                if unrec:
                    extra += " Commented `/approve` but the bot has no record of it (comment `/approve` again): " + ", ".join("@" + x for x in unrec) + "."
                raise Refuse(f"tier `{tier}` needs two distinct maintainers other than the submitter to comment `/approve` on the current "
                             f"version of this issue; found {len(cur)}" + (f" ({', '.join(cur)})" if cur else "") + "." + extra +
                             " Approve first, then set the label.")
            entries = {e["login"]: e for e in ledger_entries(gh, issue["number"])}
            bind["approvals"] = [{"login": w, "comment_id": entries[w].get("comment_id") or 0, "digest": digest} for w in cur]
            reviewers += [{"name": w, "kind": "human", "scope": f"approved with /approve (digest {digest[:12]})"} for w in cur if w != actor]
            notes.append("Reviewed or reproduced by people; no automatic checker. verified_by is not set: a reviewed tier "
                         "counts as resolved only when literature-confirmed." + (" Written argument on a certified problem: outside the checker's coverage." if tier == "certified" else ""))
        rec["binding"] = bind
    if notes:
        rec["notes"] = " ".join(notes)
    return rec


def build_ci_negative(gh, p, pid, tier, repo, override):
    """The facts for a fail/error/inconclusive record of a lean or certified submission. No strict refusal: the point is
    to log what happened. The base commit is bound only when the run proves it."""
    notes = []
    n, pr, head, files, ok, job_name = pr_checks(gh, p, pid, tier, repo)
    cands = candidate_runs(gh, n, pr, head, job_name)
    pick = next(((r, j) for r, j in cands if j is not None), cands[0] if cands else (None, None))
    run, job = pick
    verdict, why = negative_verdict(run, job)
    if not ok:
        verdict, why = "error", "the PR changes more than the one allowed submission file, so it cannot be checked or recorded as a pass"
        notes.append(one_file_message(n, pid, tier, files))
    if verdict is None:
        if not override:
            raise Refuse(f"the check for this problem succeeded (job `{job['name']}`); label `{PASS_LABEL}` to record a pass instead")
        verdict = override
    elif override:
        verdict, why = override, f"set by the maintainer (the run said: {why})"
    base = source = None
    if run:
        try:
            base, source = bind_run(gh, run, job, n, head)
            check_base_on_main(gh, base)
        except Refuse as e:
            base = None
            notes.append(f"Base commit not bound: {e}")
    data = None
    if ok:
        try:
            data = gh.raw_file(files[0], head)
        except RuntimeError:
            notes.append(f"{files[0]} could not be read at {head[:12]}.")
    path = files[0] if files else ""
    ev = sha256(data) if data is not None else p["evidence_sha256"]
    if data is not None and ev != p["evidence_sha256"]:
        notes.append(f"The SHA-256 in the form ({p['evidence_sha256'][:12]}...) differs from the file at the head commit ({ev[:12]}...).")
    notes.insert(0, f"Verdict {verdict}: {why}.")
    return {"n": n, "head": head, "base": base, "source": source, "run": run, "job": job, "path": path,
            "evidence_sha256": ev, "verdict": verdict, "notes": notes}


# ------------------------------------------------------------------ actions
def say(gh, n, text):
    gh.upsert_comment(n, MARK, text + "\n\nThis is an automated message from the records bot.")


def active_record(root, sid):
    for f, r in existing_records(root):
        if r.get("submission_id") == sid and not r.get("revoked") and not r.get("superseded_by"):
            return f, r
    return None, None


def do_record(issue, gh, root, actor, now, repo, revert_label, outcome="pass", verdict_override=None):
    n, sid = issue["number"], C.issue_id(issue)
    label = FAIL_LABEL if outcome != "pass" else PASS_LABEL
    try:
        if C.issue_kind(issue) != "submission" or not sid:
            raise Refuse("this is not a submission issue with a SUB id")
        if not can_write(gh, actor):
            raise Refuse(f"@{actor} does not have write access; only maintainers can create records")
        f, old = active_record(root, sid)
        if old and old.get("verdict") == "pass":
            if outcome == "pass":
                say(gh, n, f"{sid} already has the record **{old['id']}** (`records/{f.name}`). Nothing changed.")
                return f"{sid}: already recorded"
            raise Refuse(f"{sid} already has the passing record {old['id']}. Use `/revoke <reason>` first if it was wrong")
        rec = build_record(issue, gh, root, actor, now, repo, outcome, verdict_override)
        if old and old["verdict"] == rec["verdict"] and (old.get("binding") or {}).get("job_id") == rec.get("binding", {}).get("job_id") \
                and old.get("commit") == rec["commit"]:
            say(gh, n, f"{sid} already has the record **{old['id']}** (`records/{f.name}`) with the same outcome for this commit and job. Nothing changed.")
            return f"{sid}: already recorded"
    except Refuse as e:
        if revert_label and label in C.labels_of(issue):
            gh.remove_label(n, label)
            gh.add_labels(n, ["status:under_review"])
        say(gh, n, f"No record was written. {e}" + ("\n\nThe label was reverted to `status:under_review`." if revert_label else ""))
        return f"{sid}: refused ({e})"
    prior = [(f, r) for f, r in existing_records(root) if r.get("submission_id") == sid]
    name = f"{sid}.json" if not prior else f"{sid}-{len(prior) + 1}.json"
    if prior:
        rec["supersedes"] = prior[-1][1]["id"]
        for pf, pr_ in prior:
            if pr_["id"] == rec["supersedes"] and not pr_.get("superseded_by") and not pr_.get("revoked"):
                pr_["superseded_by"] = rec["id"]
                C.write_json(pf, pr_)
    C.write_json(root / "records" / name, rec)
    log = f" Run log: {rec['log_url']}." if rec.get("log_url") else ""
    if rec["verdict"] == "pass":
        say(gh, n, f"Record **{rec['id']}** written to `records/{name}`: verdict `pass`, commit `{rec['commit'][:12]}`, checker "
                   f"`{rec['checker']['id']}` {rec['checker']['version']}, recorded by @{actor}. The site rebuilds from it; "
                   "points for an open problem follow only when a maintainer marks the problem resolved with credit "
                   "and names this submission in `credit.submission`.")
    else:
        say(gh, n, f"Record **{rec['id']}** written to `records/{name}`: verdict `{rec['verdict']}`, commit `{rec['commit'][:12]}`, recorded by @{actor}."
                   f"{log} {rec.get('notes', '')} A fail, error or inconclusive record earns nothing and stays in the public log; "
                   "fix the work and submit again, or ask a maintainer to record it again after a new run.")
    return f"{sid}: recorded {rec['id']} ({rec['verdict']})"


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


REVIEW_CERT = "Written argument (expert review)"


def by_review(tier, cert_type):
    """True when a submission is decided by two maintainers rather than a checker: reviewed/reproducible tiers, and a
    written argument on a certified problem (e.g. a proof that no object exists, which the frozen checker cannot test)."""
    return tier in ("reviewed", "reproducible") or (tier == "certified" and cert_type == REVIEW_CERT)


def review_route(issue, root):
    f = C.parse_form(issue.get("body"), [x[1] for x in I.SPEC["submission"]])
    return by_review(tier_of(issue, root), f.get("Certificate type", "").strip())


def tier_of(issue, root):
    """Verification tier of the problem a submission issue names (from its form), or None."""
    f = C.parse_form(issue.get("body"), [x[1] for x in I.SPEC["submission"]])
    pid = f.get("Problem id", "").strip()
    try:
        return problem_meta(pid, root)["tier"] if C.ID_RE.match(pid) else None
    except OSError:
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
        outcome = dispatch.get("outcome") or "pass"
        if outcome not in VERDICTS:
            return f"{dispatch['submission']}: unknown outcome {outcome!r}"
        return do_record(issue, gh, root, actor, now, repo, revert_label=False,
                         outcome="pass" if outcome == "pass" else "negative", verdict_override=None if outcome == "pass" else outcome)
    issue = event.get("issue") or {}
    if "pull_request" in issue or C.issue_kind(issue) != "submission":
        return "ignored"
    if event_name == "issues" and event.get("action") == "labeled":
        name = (event.get("label") or {}).get("name")
        if name == PASS_LABEL:
            return do_record(issue, gh, root, event["sender"]["login"], now, repo, revert_label=True)
        if name == FAIL_LABEL:
            return do_record(issue, gh, root, event["sender"]["login"], now, repo, revert_label=True, outcome="negative")
    if event_name == "issues" and event.get("action") == "edited":
        return refresh_ledger(issue, gh, repo)
    if event_name == "issue_comment" and event.get("action") == "created":
        cmd, arg = command(event["comment"]["body"])
        actor = event["comment"]["user"]["login"]
        if event["comment"]["user"].get("type") == "Bot":
            return "ignored"
        if cmd == "revoke":
            return do_revoke(issue, gh, root, actor, now, arg)
        if cmd == "approve" and review_route(issue, root):
            res = record_approval(issue, gh, actor, event["comment"], repo)
            if (PASS_LABEL in C.labels_of(issue) and can_write(gh, actor) and not active_record(root, C.issue_id(issue))[1]
                    and len(approvers(gh, issue, repo)[0]) >= 2):
                return do_record(issue, gh, root, actor, now, repo, revert_label=False)
            return res
    return "ignored"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--event")
    ap.add_argument("--event-name", default="")
    ap.add_argument("--dispatch", help="submission id, for workflow_dispatch")
    ap.add_argument("--actor", default=C.os.environ.get("GITHUB_ACTOR", ""))
    ap.add_argument("--revoke", action="store_true")
    ap.add_argument("--reason", default="")
    ap.add_argument("--outcome", default="pass", choices=VERDICTS,
                    help="pass (strict, same as the label); fail, error or inconclusive record a non-passing outcome")
    a = ap.parse_args()
    gh = C.make_gh(False)
    if a.dispatch:
        print(handle("workflow_dispatch", {}, gh, dispatch={"submission": a.dispatch, "actor": a.actor, "revoke": a.revoke, "reason": a.reason, "outcome": a.outcome}))
    else:
        print(handle(a.event_name, json.loads(Path(a.event).read_text(encoding="utf-8")), gh))


if __name__ == "__main__":
    main()
