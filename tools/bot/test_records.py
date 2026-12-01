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
LEAN_PID, CERT_PID, REV_PID = "warmup-cauchy-schwarz", "qubit-code-7-3-3-existence", "arrow-of-time"
STMT_SHA = "b" * 64
SUBMISSION = b"theorem warmupCauchySchwarz_solved : WarmupCauchySchwarz.Claim := by sorry_free\n"
CERT_FILE = b'{"vectors": []}'
NOW = C.parse_ts("2026-12-01T12:00:00Z")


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

    def __init__(self, tmp, pid=LEAN_PID, files=None, runs=None, jobs=None, evidence=None, **form):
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
            "/pulls/7": {"head": {"sha": HEAD}},
            "/pulls/7/files?per_page=100": [{"filename": x} for x in (files if files is not None else [path])],
            f"/actions/workflows/verify.yml/runs?head_sha={HEAD}&event=pull_request&per_page=30": {"workflow_runs": runs if runs is not None else [
                {"id": 99, "head_sha": HEAD, "status": "completed", "conclusion": "success", "created_at": "2026-12-01T10:00:00Z",
                 "run_started_at": "2026-12-01T10:00:00Z", "updated_at": "2026-12-01T10:03:30Z", "html_url": f"https://github.com/{REPO}/actions/runs/99"}]},
            "/actions/runs/99/jobs?per_page=100": {"jobs": jobs if jobs is not None else [{"name": job, "conclusion": "success"}, {"name": "plan", "conclusion": "success"}]},
        }
        self.gh = C.FakeGH([iss], quiet=True, data=data, files={(path, HEAD): data_bytes} if path else {})
        self.issue = self.gh.issues[5]

    def label_event(self, actor="maint"):
        return {"action": "labeled", "label": {"name": "status:check_passed"}, "issue": self.issue, "sender": {"login": actor}}

    def run(self, event=None, name="issues", **kw):
        return R.handle(name, event or self.label_event(), self.gh, root=self.root, repo=REPO, now=NOW, **kw)

    def records(self):
        return [json.loads(f.read_text()) for f in sorted((self.root / "records").glob("*.json"))]

    def last_comment(self):
        return self.issue["comments"][-1]["body"] if self.issue["comments"] else ""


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


class TestCertified(unittest.TestCase):
    def test_certified_record(self):
        with tempfile.TemporaryDirectory() as t:
            e = Env(t, pid=CERT_PID)
            self.assertIn("recorded", e.run())
            (r,) = e.records()
            self.assertEqual(schema_problems(r), [])
            self.assertEqual(r["checker"]["id"], f"certified/{CERT_PID}")
            self.assertTrue(r["checker"]["version"].startswith("1.0.0+sha256:"))
            self.assertEqual(r["evidence"]["sha256"], sha(CERT_FILE))

    def test_certified_needs_its_own_job(self):
        with tempfile.TemporaryDirectory() as t:
            e = Env(t, pid=CERT_PID, jobs=[{"name": "certified (other-problem)", "conclusion": "success"}])
            self.assertIn("refused", e.run())


class TestReviewed(unittest.TestCase):
    def env(self, t, approvals):
        e = Env(t, pid=REV_PID, Commit="https://github.com/o/r/commit/" + "f" * 40,
                **{"Evidence URL and SHA-256": "https://example.org/proof.pdf " + "9" * 64})
        for who in approvals:
            e.issue["comments"].append(F.comment(who, "/approve looks right", "2026-12-01T11:00:00Z"))
        return e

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

    def test_approve_comment_triggers_when_label_is_already_set(self):
        with tempfile.TemporaryDirectory() as t:
            e = self.env(t, ["maint"])
            c = F.comment("maint2", "/approve", "2026-12-01T11:05:00Z")
            e.issue["comments"].append(c)
            ev = {"action": "created", "issue": e.issue, "comment": {**c, "user": {"login": "maint2", "type": "User"}}}
            self.assertIn("recorded", e.run(ev, name="issue_comment"))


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


if __name__ == "__main__":
    unittest.main()
