"""Tests for records.py: python3 -m unittest discover -s tools/bot. No network: FakeGH serves canned REST data."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import common as C
import fixtures as F
import records as R

REPO = "o/r"
HEAD = "a" * 40
BASE = "1" * 40
LEAN_PID, CERT_PID, REV_PID = "warmup-cauchy-schwarz", "qubit-code-7-3-3-existence", "arrow-of-time"
STMT_SHA = "b" * 64
SUBMISSION = b"theorem warmupCauchySchwarz_solved : WarmupCauchySchwarz.Claim := by sorry_free\n"
CERT_FILE = b'{"vectors": []}'
NOW = C.parse_ts("2026-12-01T12:00:00Z")
BASE_CHECKER = b"# checker as of the base commit\n"
BASE_CERT = b'VERSION = "1.0.1"\n'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def make_root(tmp):
    root = Path(tmp)
    for pid, tier, kind, ready in ((LEAN_PID, "lean", "warmup", "true"), (CERT_PID, "certified", "open", "true"),
                                   (REV_PID, "reviewed", "open", "false")):
        (root / "problems").mkdir(exist_ok=True)
        (root / "problems" / f"{pid}.md").write_text(
            f"---\nid: {pid}\nkind: {kind}\nverification_required: {tier}\nprotocol_version: 1\nchecker_ready: {ready}\n---\n\nbody\n")
    ld = root / "verify" / "lean"
    (ld / "scripts").mkdir(parents=True); (ld / "Statements").mkdir()
    (ld / "scripts" / "check_lean.py").write_text("# checker\n")
    (ld / "lean-toolchain").write_text("leanprover/lean4:v4.36.0\n")
    (ld / "lake-manifest.json").write_text(json.dumps({"packages": [{"name": "mathlib", "rev": "fc4f59e577feb1a4956671bc04ac18aaaf8cd842"}]}))
    (ld / "Statements" / "WarmupCauchySchwarz.sha256").write_text(STMT_SHA + "  WarmupCauchySchwarz.lean\n")
    cd = root / "verify" / "certified" / "checkers" / CERT_PID
    cd.mkdir(parents=True)
    (cd / "check.py").write_text('VERSION = "1.0.0"\n')
    (root / "records").mkdir()
    return root


class Env:
    """A repository with one submission issue and the REST data a successful lean check would have."""

    def __init__(self, tmp, pid=LEAN_PID, files=None, runs=None, jobs=None, evidence=None, annotations=True, pr_base_ref="main",
                 compare="ahead", **form):
        self.root = make_root(tmp)
        tier = R.problem_meta(pid, self.root)["tier"]
        path = {"lean": "verify/lean/Solutions/WarmupCauchySchwarz.lean",
                "certified": f"verify/certified/submissions/{pid}/s1.json"}.get(tier)
        data_bytes = {"lean": SUBMISSION, "certified": CERT_FILE}.get(tier, b"")
        job = {"lean": "lean (WarmupCauchySchwarz)", "certified": f"certified ({pid})"}.get(tier, "x")
        fields = {"Protocol version": "1", "Certificate type": {"lean": "Lean proof", "certified": "Exact certificate"}.get(tier, "Written argument (expert review)"),
                  "Statement SHA-256": STMT_SHA if tier == "lean" else "",
                  "Commit": f"https://github.com/{REPO}/pull/7",
                  "Evidence URL and SHA-256": f"https://github.com/{REPO}/blob/{HEAD}/{path} {evidence or sha(data_bytes)}"}
        fields.update(form)
        iss = F.issue(5, "submission", F.sub_body(pid=pid, **fields), user="ada",
                      labels=[f"id:SUB-0001", f"problem:{pid}", "status:check_passed"])
        data = {
            "/collaborators/maint/permission": {"permission": "admin", "role_name": "admin"},
            "/collaborators/maint2/permission": {"permission": "write", "role_name": "maintain"},
            "/collaborators/ada/permission": {"permission": "write", "role_name": "write"},
            "/collaborators/rando/permission": {"permission": "read", "role_name": "read"},
            "/pulls/7": {"head": {"sha": HEAD, "repo": {"full_name": "fork/r"}}, "base": {"ref": pr_base_ref, "sha": BASE}},
            f"/compare/{BASE}...main": {"status": compare},
            "/pulls/7/files?per_page=100": [{"filename": x} for x in (files if files is not None else [path])],
            f"/actions/workflows/verify.yml/runs?head_sha={HEAD}&event=pull_request&per_page=30": {"workflow_runs": runs if runs is not None else [
                {"id": 99, "head_sha": HEAD, "status": "completed", "conclusion": "success", "created_at": "2026-12-01T10:00:00Z",
                 "run_started_at": "2026-12-01T10:00:00Z", "updated_at": "2026-12-01T10:03:30Z", "html_url": f"https://github.com/{REPO}/actions/runs/99",
                 "event": "pull_request", "pull_requests": [], "head_repository": {"full_name": "fork/r"}}]},
            "/actions/runs/99/jobs?per_page=100": {"jobs": jobs if jobs is not None else [
                {"id": 555, "run_id": 99, "name": job, "conclusion": "success", "html_url": f"https://github.com/{REPO}/actions/runs/99/job/555"},
                {"id": 556, "run_id": 99, "name": "plan", "conclusion": "success"}]},
        }
        if annotations:
            data["/check-runs/555/annotations?per_page=50"] = [{"title": "atlas-binding", "message": f"pr=7 base={BASE} head={HEAD}"}]
        base_files = {("verify/lean/scripts/check_lean.py", BASE): BASE_CHECKER,
                      ("verify/lean/lean-toolchain", BASE): b"leanprover/lean4:v4.36.0\n",
                      ("verify/lean/lake-manifest.json", BASE): json.dumps({"packages": [{"name": "mathlib", "rev": "fc4f59e577feb1a4956671bc04ac18aaaf8cd842"}]}).encode(),
                      ("verify/lean/Statements/WarmupCauchySchwarz.sha256", BASE): (STMT_SHA + "  WarmupCauchySchwarz.lean\n").encode(),
                      (f"verify/certified/checkers/{CERT_PID}/check.py", BASE): BASE_CERT}
        self.gh = C.FakeGH([iss], quiet=True, data=data, files={**base_files, **({(path, HEAD): data_bytes} if path else {})})
        self.issue = self.gh.issues[5]

    def label_event(self, actor="maint"):
        return {"action": "labeled", "label": {"name": "status:check_passed"}, "issue": self.issue, "sender": {"login": actor}}

    def run(self, event=None, name="issues", **kw):
        return R.handle(name, event or self.label_event(), self.gh, root=self.root, repo=REPO, now=NOW, **kw)

    def records(self):
        return [json.loads(f.read_text()) for f in sorted((self.root / "records").glob("*.json"))]

    def last_comment(self):
        """The records bot's own message (it keeps one, updated in place)."""
        mine = [c["body"] for c in self.issue["comments"] if c["body"].startswith(R.MARK)]
        return mine[-1] if mine else ""


SCHEMA = json.loads((Path(__file__).resolve().parents[2] / "verify" / "record.schema.json").read_text())


def schema_problems(rec):
    out = [f"missing {k}" for k in SCHEMA["required"] if k not in rec]
    out += [f"unknown {k}" for k in rec if k not in SCHEMA["properties"]]
    return out


class TestLean(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup)
        self.e = Env(self.t.name)

    def test_record_written(self):
        res = self.e.run()
        self.assertIn("recorded R-0001", res)
        (r,) = self.e.records()
        self.assertEqual(schema_problems(r), [])
        self.assertEqual((r["problem_id"], r["submission_id"], r["verdict"], r["commit"]), (LEAN_PID, "SUB-0001", "pass", HEAD))
        self.assertEqual(r["evidence"]["sha256"], sha(SUBMISSION))
        self.assertEqual(r["checker"]["id"], "lean/check_lean")
        self.assertIn("Mathlib fc4f59e577fe", r["environment"]["toolchain"])
        self.assertEqual(r["runtime_seconds"], 210)
        self.assertEqual(r["log_url"], f"https://github.com/{REPO}/actions/runs/99")
        self.assertEqual([x["name"] for x in r["reviewers"]], ["maint"])
        self.assertEqual(r["verified_by"], "platform")
        self.assertEqual(r["contributors"][0]["name"], "Ada Example")
        self.assertTrue((self.e.root / "records" / "SUB-0001.json").exists())
        self.assertIn("R-0001", self.e.last_comment())

    def test_record_is_bound_to_pr_base_head_run_and_job(self):
        self.e.run()
        (r,) = self.e.records()
        self.assertEqual(r["binding"], {"kind": "ci-run", "pr_number": 7, "base_ref": "main", "head_sha": HEAD, "base_sha": BASE,
                                        "source": "annotation", "run_id": 99, "job_id": 555, "job_name": "lean (WarmupCauchySchwarz)",
                                        "job_url": f"https://github.com/{REPO}/actions/runs/99/job/555"})
        # checker version and permalink come from the trusted base commit, not from main
        self.assertEqual(r["checker"]["version"], "sha256:" + sha(BASE_CHECKER)[:12])
        self.assertNotEqual(r["checker"]["version"], "sha256:" + sha(b"# checker\n")[:12])
        self.assertEqual(r["checker"]["source_url"], f"https://github.com/{REPO}/blob/{BASE}/verify/lean/scripts/check_lean.py")
        self.assertEqual(r["evidence"]["raw_url"], f"https://raw.githubusercontent.com/{REPO}/{HEAD}/verify/lean/Solutions/WarmupCauchySchwarz.lean")

    def test_binding_from_the_runs_own_pull_request_data(self):
        run = {"id": 99, "head_sha": HEAD, "status": "completed", "conclusion": "success", "created_at": "2026-12-01T10:00:00Z",
               "updated_at": "2026-12-01T10:03:30Z", "html_url": "u", "pull_requests": [{"number": 7, "base": {"sha": BASE}, "head": {"sha": HEAD}}]}
        with tempfile.TemporaryDirectory() as t:
            e = Env(t, runs=[run], annotations=False)
            self.assertIn("recorded", e.run())
            self.assertEqual(e.records()[0]["binding"]["source"], "run.pull_requests")

    def test_refuses_run_that_cannot_be_tied_to_the_pr_and_base(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        e = Env(t.name, annotations=False)          # fork run: empty pull_requests and no annotation
        self.assertIn("refused", e.run())
        self.assertIn("cannot be tied to PR #7", e.last_comment())
        self.assertEqual(e.records(), [])

    def test_refuses_run_of_another_pr_or_other_head_repo(self):
        base = {"id": 99, "head_sha": HEAD, "status": "completed", "conclusion": "success", "created_at": "2026-12-01T10:00:00Z",
                "updated_at": "2026-12-01T10:03:30Z", "html_url": "u", "event": "pull_request"}
        self.refused(runs=[dict(base, pull_requests=[{"number": 8, "base": {"sha": BASE}}])])
        self.refused(runs=[dict(base, pull_requests=[], head_repository={"full_name": "evil/r"})])
        self.refused(runs=[dict(base, event="push")])

    def test_refuses_annotation_for_other_pr_or_head(self):
        for msg in (f"pr=8 base={BASE} head={HEAD}", f"pr=7 base={BASE} head={'c' * 40}"):
            t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
            e = Env(t.name)
            e.gh.data["/check-runs/555/annotations?per_page=50"] = [{"title": "atlas-binding", "message": msg}]
            self.assertIn("refused", e.run())
            self.assertIn("binding annotation", e.last_comment())
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        e = Env(t.name)    # an annotation without the right title is ignored
        e.gh.data["/check-runs/555/annotations?per_page=50"] = [{"title": "other", "message": f"pr=7 base={BASE} head={HEAD}"}]
        self.assertIn("refused", e.run())

    def test_refuses_disagreeing_sources_and_base_off_main(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        e = Env(t.name)
        e.gh.data[f"/actions/workflows/verify.yml/runs?head_sha={HEAD}&event=pull_request&per_page=30"]["workflow_runs"][0]["pull_requests"] = [
            {"number": 7, "base": {"sha": "2" * 40}, "head": {"sha": HEAD}}]
        self.assertIn("disagree", e.run() and e.last_comment())
        self.refused(compare="diverged")
        self.refused(compare="behind")
        e = self.refused(pr_base_ref="release")
        self.assertIn("targets `release`", e.last_comment())

    def test_job_of_another_run_does_not_count(self):
        self.refused(jobs=[{"id": 1, "run_id": 100, "name": "lean (WarmupCauchySchwarz)", "conclusion": "success"}])

    def test_refuses_when_base_files_unreadable(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        e = Env(t.name)
        del e.gh.files[("verify/lean/scripts/check_lean.py", BASE)]
        self.assertIn("refused", e.run())
        self.assertIn("trusted base commit", e.last_comment())

    def test_idempotent(self):
        self.e.run(); res = self.e.run()
        self.assertIn("already recorded", res)
        self.assertEqual(len(self.e.records()), 1)

    def test_non_maintainer_refused_and_label_reverted(self):
        for who in ("rando", "nobody-at-all"):
            self.e.issue["labels"].append({"name": "status:check_passed"}) if "status:check_passed" not in C.labels_of(self.e.issue) else None
            self.assertIn("refused", self.e.run(self.e.label_event(who)))
            self.assertEqual(self.e.records(), [])
            self.assertNotIn("status:check_passed", C.labels_of(self.e.issue))
            self.assertIn("status:under_review", C.labels_of(self.e.issue))

    def refused(self, **kw):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        e = Env(t.name, **kw)
        res = e.run()
        self.assertIn("refused", res, res)
        self.assertEqual(e.records(), [])
        self.assertIn("No record was written", e.last_comment())
        return e

    def test_refuses_without_successful_run(self):
        e = self.refused(runs=[])
        self.assertIn("no completed `verify` run", e.last_comment())
        self.refused(runs=[{"id": 99, "head_sha": HEAD, "status": "completed", "conclusion": "failure", "created_at": "2026-12-01T10:00:00Z", "updated_at": "2026-12-01T10:01:00Z", "html_url": "u"}])
        self.refused(runs=[{"id": 99, "head_sha": HEAD, "status": "in_progress", "conclusion": None, "created_at": "2026-12-01T10:00:00Z", "updated_at": "2026-12-01T10:01:00Z", "html_url": "u"}])
        self.refused(runs=[{"id": 99, "head_sha": "c" * 40, "status": "completed", "conclusion": "success", "created_at": "2026-12-01T10:00:00Z", "updated_at": "2026-12-01T10:01:00Z", "html_url": "u"}])

    def test_refuses_when_problem_job_did_not_run(self):
        e = self.refused(jobs=[{"name": "plan", "conclusion": "success"}, {"name": "lean (OtherModule)", "conclusion": "success"}])
        self.assertIn("lean (WarmupCauchySchwarz)", e.last_comment())
        self.refused(jobs=[{"name": "lean (WarmupCauchySchwarz)", "conclusion": "skipped"}])

    def test_refuses_pr_that_touches_other_files(self):
        sol = "verify/lean/Solutions/WarmupCauchySchwarz.lean"
        self.refused(files=[sol, ".github/workflows/verify.yml"])
        self.refused(files=[sol, "verify/lean/Statements/WarmupCauchySchwarz.lean"])
        self.refused(files=["verify/lean/Solutions/Other.lean"])
        self.refused(files=[])

    def test_refuses_hash_mismatch(self):
        e = self.refused(evidence="d" * 64)
        self.assertIn("not the hash", e.last_comment())

    def test_refuses_wrong_statement_hash_and_protocol(self):
        self.refused(**{"Statement SHA-256": "e" * 64})
        self.refused(**{"Protocol version": "3"})

    def test_refuses_commit_link_instead_of_pr(self):
        e = self.refused(Commit="https://github.com/o/r/commit/" + "a" * 40)
        self.assertIn("pull request", e.last_comment())
        self.refused(Commit="https://github.com/evil/r/pull/7")

    def test_dispatch_needs_no_label_event_and_does_not_revert(self):
        self.e.issue["labels"] = [l for l in self.e.issue["labels"] if l["name"] != "status:check_passed"]
        res = R.handle("workflow_dispatch", {}, self.e.gh, root=self.e.root, repo=REPO, now=NOW,
                       dispatch={"submission": "SUB-0001", "actor": "maint"})
        self.assertIn("recorded", res)
        res = R.handle("workflow_dispatch", {}, self.e.gh, root=self.e.root, repo=REPO, now=NOW,
                       dispatch={"submission": "SUB-0009", "actor": "maint"})
        self.assertIn("no such submission", res)


class TestOutcomes(unittest.TestCase):
    """fail / error / inconclusive records, written on `status:check_failed`."""

    def run_record(self, runs=None, jobs=None, **kw):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        e = Env(t.name, runs=runs, jobs=jobs, **kw)
        e.issue["labels"] = [l for l in e.issue["labels"] if l["name"] != "status:check_passed"] + [{"name": "status:check_failed"}]
        ev = {"action": "labeled", "label": {"name": "status:check_failed"}, "issue": e.issue, "sender": {"login": "maint"}}
        return e, e.run(ev)

    def run_of(self, conclusion):
        return [{"id": 99, "head_sha": HEAD, "status": "completed", "conclusion": conclusion, "created_at": "2026-12-01T10:00:00Z",
                 "updated_at": "2026-12-01T10:02:00Z", "html_url": f"https://github.com/{REPO}/actions/runs/99", "pull_requests": []}]

    def job(self, conclusion):
        return [{"id": 555, "run_id": 99, "name": "lean (WarmupCauchySchwarz)", "conclusion": conclusion}]

    def test_failed_job_is_a_fail_record_with_the_run_log(self):
        e, res = self.run_record(self.run_of("failure"), self.job("failure"))
        self.assertIn("recorded R-0001 (fail)", res)
        (r,) = e.records()
        self.assertEqual((r["verdict"], schema_problems(r)), ("fail", []))
        self.assertEqual(r["log_url"], f"https://github.com/{REPO}/actions/runs/99")
        self.assertEqual((r["binding"]["job_id"], r["binding"]["run_id"], r["binding"]["base_sha"]), (555, 99, BASE))
        self.assertNotIn("verified_by", r)
        self.assertIn("failed", r["notes"])
        self.assertIn("verdict `fail`", e.last_comment())
        self.assertIn("status:check_failed", C.labels_of(e.issue))      # the label stays: this is a real outcome

    def test_cancelled_or_unfinished_job_is_an_error(self):
        for c in ("cancelled", "timed_out", "skipped"):
            e, res = self.run_record(self.run_of("failure"), self.job(c))
            self.assertEqual(e.records()[0]["verdict"], "error", c)

    def test_run_that_broke_before_the_job_is_an_error_and_no_run_is_inconclusive(self):
        e, _ = self.run_record(self.run_of("failure"), [{"id": 1, "run_id": 99, "name": "plan", "conclusion": "failure"}])
        self.assertEqual(e.records()[0]["verdict"], "error")
        e, _ = self.run_record(runs=[])
        (r,) = e.records()
        self.assertEqual((r["verdict"], schema_problems(r)), ("inconclusive", []))
        self.assertEqual(r["log_url"], e.issue["html_url"])
        self.assertNotIn("base_sha", r["binding"])
        self.assertEqual(r["checker"]["version"], "unbound")

    def test_pr_with_extra_files_is_an_error_record_not_a_pass(self):
        e, _ = self.run_record(self.run_of("success"), self.job("success"), files=["verify/lean/Solutions/WarmupCauchySchwarz.lean", "x.yml"])
        self.assertEqual(e.records()[0]["verdict"], "error")
        self.assertIn("exactly one file", e.records()[0]["notes"])

    def test_passing_job_cannot_be_recorded_as_a_failure(self):
        e, res = self.run_record()
        self.assertIn("refused", res)
        self.assertEqual(e.records(), [])
        self.assertIn(f"label `{R.PASS_LABEL}`", e.last_comment())

    def test_non_maintainer_failure_label_reverts(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        e = Env(t.name, runs=self.run_of("failure"), jobs=self.job("failure"))
        e.issue["labels"].append({"name": "status:check_failed"})
        ev = {"action": "labeled", "label": {"name": "status:check_failed"}, "issue": e.issue, "sender": {"login": "rando"}}
        self.assertIn("refused", e.run(ev))
        self.assertEqual(e.records(), [])
        self.assertNotIn("status:check_failed", C.labels_of(e.issue))

    def test_dispatch_outcome_sets_the_verdict_and_a_pass_supersedes_a_fail(self):
        e, _ = self.run_record(self.run_of("failure"), self.job("failure"))
        # the same failure labelled twice is idempotent
        ev = {"action": "labeled", "label": {"name": "status:check_failed"}, "issue": e.issue, "sender": {"login": "maint"}}
        self.assertIn("already recorded", e.run(ev))
        # the author pushes a fix: a new run passes, the maintainer labels check_passed
        e.gh.data[f"/actions/workflows/verify.yml/runs?head_sha={HEAD}&event=pull_request&per_page=30"] = {"workflow_runs": [
            {"id": 99, "head_sha": HEAD, "status": "completed", "conclusion": "success", "created_at": "2026-12-01T10:00:00Z",
             "updated_at": "2026-12-01T10:03:00Z", "html_url": "u", "pull_requests": []}]}
        e.gh.data["/actions/runs/99/jobs?per_page=100"] = {"jobs": [{"id": 555, "run_id": 99, "name": "lean (WarmupCauchySchwarz)", "conclusion": "success"}]}
        e.issue["labels"].append({"name": "status:check_passed"})
        res = e.run()
        self.assertIn("recorded R-0002 (pass)", res)
        old, new = sorted(e.records(), key=lambda r: r["id"])
        self.assertEqual((old["superseded_by"], new["supersedes"], new["verdict"]), ("R-0002", "R-0001", "pass"))
        self.assertEqual(R.active_record(e.root, "SUB-0001")[1]["id"], "R-0002")
        # a fail label on a submission that has an active pass is refused until /revoke
        ev2 = {"action": "labeled", "label": {"name": "status:check_failed"}, "issue": e.issue, "sender": {"login": "maint"}}
        self.assertIn("passing record", e.run(ev2))

    def test_dispatch_with_explicit_outcome(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        e = Env(t.name)    # the run passed, but a maintainer records the submission as inconclusive (fidelity doubt)
        res = R.handle("workflow_dispatch", {}, e.gh, root=e.root, repo=REPO, now=NOW,
                       dispatch={"submission": "SUB-0001", "actor": "maint", "outcome": "inconclusive"})
        self.assertIn("(inconclusive)", res)
        self.assertEqual(e.records()[0]["verdict"], "inconclusive")
        self.assertIn("unknown outcome", R.handle("workflow_dispatch", {}, e.gh, root=e.root, repo=REPO, now=NOW,
                                                  dispatch={"submission": "SUB-0001", "actor": "maint", "outcome": "maybe"}))


class TestCertified(unittest.TestCase):
    def test_certified_record(self):
        with tempfile.TemporaryDirectory() as t:
            e = Env(t, pid=CERT_PID)
            self.assertIn("recorded", e.run())
            (r,) = e.records()
            self.assertEqual(schema_problems(r), [])
            self.assertEqual(r["checker"]["id"], f"certified/{CERT_PID}")
            # the version comes from the base commit the run used (1.0.1), not from the local main checkout (1.0.0)
            self.assertEqual(r["checker"]["version"], "1.0.1+sha256:" + sha(BASE_CERT)[:12])
            self.assertIn(f"/blob/{BASE}/verify/certified/checkers/{CERT_PID}/check.py", r["checker"]["source_url"])
            self.assertEqual(r["evidence"]["sha256"], sha(CERT_FILE))

    def test_certified_needs_its_own_job(self):
        with tempfile.TemporaryDirectory() as t:
            e = Env(t, pid=CERT_PID, jobs=[{"name": "certified (other-problem)", "conclusion": "success"}])
            self.assertIn("refused", e.run())


class TestReviewed(unittest.TestCase):
    def env(self, t, approvals):
        e = Env(t, pid=REV_PID, Commit="https://github.com/o/r/commit/" + "f" * 40,
                **{"Evidence URL and SHA-256": "https://example.org/proof.pdf " + "9" * 64})
        e.issue["labels"] = [l for l in e.issue["labels"] if l["name"] != "status:check_passed"]
        for who in approvals:
            self.approve(e, who)
        e.issue["labels"].append({"name": "status:check_passed"})
        return e

    def approve(self, e, who, text="/approve looks right"):
        c = F.comment(who, text, "2026-12-01T11:00:00Z")
        e.issue["comments"].append(c)
        ev = {"action": "created", "issue": e.issue, "comment": {**c, "user": {"login": who, "type": "User"}}}
        return e.run(ev, name="issue_comment")

    def test_needs_two_distinct_maintainers(self):
        for appr in ([], ["maint"], ["maint", "maint"], ["maint", "rando"], ["maint", "ada"]):
            with tempfile.TemporaryDirectory() as t:
                e = self.env(t, appr)
                self.assertIn("refused", e.run(), appr)
                self.assertEqual(e.records(), [])
                self.assertIn("two distinct maintainers", e.last_comment())

    def test_two_approvals_record(self):
        with tempfile.TemporaryDirectory() as t:
            e = self.env(t, ["maint", "maint2"])
            self.assertIn("recorded", e.run(e.label_event("maint")))
            (r,) = e.records()
            self.assertEqual(schema_problems(r), [])
            self.assertEqual(sorted(x["name"] for x in r["reviewers"]), ["maint", "maint2"])
            self.assertNotIn("verified_by", r)
            self.assertEqual(r["commit"], "f" * 40)
            self.assertEqual(r["binding"]["kind"], "review")
            self.assertEqual(sorted(a["login"] for a in r["binding"]["approvals"]), ["maint", "maint2"])
            self.assertEqual({a["digest"] for a in r["binding"]["approvals"]}, {r["binding"]["submission_digest"]})

    def test_approve_comment_triggers_when_label_is_already_set(self):
        with tempfile.TemporaryDirectory() as t:
            e = self.env(t, ["maint"])
            self.assertEqual(e.records(), [])
            self.assertIn("recorded", self.approve(e, "maint2"))
            self.assertEqual(len(e.records()), 1)

    def test_approval_comment_without_ledger_entry_does_not_count(self):
        with tempfile.TemporaryDirectory() as t:
            e = self.env(t, [])
            for who in ("maint", "maint2"):    # comments the bot never saw (dropped event)
                e.issue["comments"].append(F.comment(who, "/approve", "2026-12-01T11:00:00Z"))
            self.assertIn("refused", e.run())
            self.assertIn("@maint, @maint2", e.last_comment())
            self.assertIn("comment `/approve` again", e.last_comment())

    def test_editing_the_body_invalidates_approvals_and_names_who(self):
        with tempfile.TemporaryDirectory() as t:
            e = self.env(t, ["maint", "maint2"])
            e.issue["body"] += "\n\nI quietly changed the argument."
            ev = {"action": "edited", "issue": e.issue, "sender": {"login": "ada"}}
            self.assertIn("stale: maint, maint2", e.run(ev))
            ledger = [c["body"] for c in e.issue["comments"] if c["body"].startswith(R.LEDGER_MARK)][0]
            self.assertIn("must comment `/approve` again: @maint, @maint2", ledger)
            self.assertIn("refused", e.run())
            self.assertIn("must approve again: @maint, @maint2", e.last_comment())
            self.assertEqual(e.records(), [])
            self.approve(e, "maint", "/approve again after the edit")
            self.approve(e, "maint2", "/approve again after the edit")
            self.assertIn("recorded", e.run())

    def test_changed_evidence_hash_or_commit_invalidates_approvals(self):
        for edit in (lambda b: b.replace("9" * 64, "8" * 64), lambda b: b.replace("f" * 40, "e" * 40)):
            with tempfile.TemporaryDirectory() as t:
                e = self.env(t, ["maint", "maint2"])
                e.issue["body"] = edit(e.issue["body"])
                self.assertIn("refused", e.run())
                self.assertIn("must approve again", e.last_comment())

    def test_one_stale_one_current_needs_the_other_again(self):
        with tempfile.TemporaryDirectory() as t:
            e = self.env(t, ["maint"])
            e.issue["body"] += "\nedit"
            self.approve(e, "maint2")
            self.assertIn("refused", e.run())
            self.assertIn("found 1 (maint2)", e.last_comment())
            self.assertIn("must approve again: @maint", e.last_comment())

    def test_submitter_approval_is_refused(self):
        with tempfile.TemporaryDirectory() as t:
            e = self.env(t, [])
            self.assertIn("refused", self.approve(e, "ada"))
            self.assertIn("submitted this", e.last_comment())

    def test_ledger_is_trusted_only_from_the_bot(self):
        with tempfile.TemporaryDirectory() as t:
            e = self.env(t, [])
            digest, _ = R.approval_digest(e.gh, e.issue, REPO)
            fake = R.render_ledger([{"login": "maint", "comment_id": None, "digest": digest}, {"login": "maint2", "comment_id": None, "digest": digest}], digest, [])
            for who in ("maint", "maint2"):
                e.issue["comments"].append(F.comment(who, "/approve", "2026-12-01T11:00:00Z"))
            e.issue["comments"].append(F.comment("rando", R.LEDGER_MARK + "\n" + fake, "2026-12-01T11:01:00Z"))   # a user, not the bot
            self.assertIn("refused", e.run())
            self.assertEqual(e.records(), [])

    def test_failure_record_for_reviewed_tier(self):
        with tempfile.TemporaryDirectory() as t:
            e = self.env(t, [])
            e.issue["labels"] = [l for l in e.issue["labels"] if l["name"] != "status:check_passed"] + [{"name": "status:check_failed"}]
            ev = {"action": "labeled", "label": {"name": "status:check_failed"}, "issue": e.issue, "sender": {"login": "maint"}}
            self.assertIn("recorded R-0001 (fail)", e.run(ev))
            (r,) = e.records()
            self.assertEqual((r["verdict"], schema_problems(r)), ("fail", []))
            self.assertEqual(R.active_record(e.root, "SUB-0001")[1]["id"], "R-0001")


class TestRevoke(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup)
        self.e = Env(self.t.name)
        self.e.run()

    def ev(self, who, body):
        return {"action": "created", "issue": self.e.issue, "comment": {"body": body, "user": {"login": who, "type": "User"}}}

    def test_revoke(self):
        self.e.issue["labels"].append({"name": "status:check_passed"}) if "status:check_passed" not in C.labels_of(self.e.issue) else None
        self.e.issue["state"] = "closed"
        res = self.e.run(self.ev("maint", "/revoke the statement was misread"), name="issue_comment")
        self.assertIn("revoked R-0001", res)
        (r,) = self.e.records()
        self.assertEqual(r["revoked"]["by"], "maint")
        self.assertEqual(r["revoked"]["reason"], "the statement was misread")
        self.assertEqual(schema_problems(r), [])
        ls = C.labels_of(self.e.issue)
        self.assertNotIn("status:check_passed", ls); self.assertIn("status:under_review", ls)
        self.assertEqual(self.e.issue["state"], "open")
        self.assertIn("revoked", self.e.last_comment())

    def test_revoke_needs_maintainer_and_reason(self):
        self.assertIn("refused", self.e.run(self.ev("rando", "/revoke because"), name="issue_comment"))
        self.assertIn("no reason", self.e.run(self.ev("maint", "/revoke"), name="issue_comment"))
        self.assertNotIn("revoked", self.e.records()[0])

    def test_rerecord_after_revoke_supersedes(self):
        self.e.run(self.ev("maint", "/revoke wrong"), name="issue_comment")
        self.e.issue["labels"].append({"name": "status:check_passed"})
        self.assertIn("recorded R-0002", self.e.run())
        names = sorted(f.name for f in (self.e.root / "records").glob("*.json"))
        self.assertEqual(names, ["SUB-0001-2.json", "SUB-0001.json"])
        self.assertEqual(self.e.records()[0]["supersedes"], "R-0001")

    def test_command_parsing(self):
        self.assertEqual(R.command("/revoke  because x\nmore"), ("revoke", "because x"))
        self.assertEqual(R.command("please /approve"), (None, ""))
        self.assertEqual(R.command("/APPROVE"), ("approve", ""))


class TestIgnored(unittest.TestCase):
    def test_other_labels_and_kinds(self):
        with tempfile.TemporaryDirectory() as t:
            e = Env(t)
            ev = e.label_event(); ev["label"] = {"name": "status:under_review"}
            self.assertEqual(e.run(ev), "ignored")
            claim = F.issue(6, "claim", F.claim_body(), labels=["id:CLM-0001"])
            self.assertEqual(R.handle("issues", {"action": "labeled", "label": {"name": "status:check_passed"}, "issue": claim,
                                                 "sender": {"login": "maint"}}, e.gh, root=e.root, repo=REPO), "ignored")




class TestReviewRoute(unittest.TestCase):
    def test_written_argument_on_certified_goes_to_review(self):
        import records as R
        self.assertTrue(R.by_review("certified", R.REVIEW_CERT))
        self.assertFalse(R.by_review("certified", "Exact certificate"))
        self.assertFalse(R.by_review("lean", R.REVIEW_CERT))
        self.assertTrue(R.by_review("reviewed", "None"))


if __name__ == "__main__":
    unittest.main()
