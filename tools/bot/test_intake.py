import re
import unittest
from pathlib import Path

import common as C
import fixtures as F
import intake as I

PROBLEMS = {F.PID: 1, "other-problem": 2}
ROOT = Path(__file__).resolve().parents[2]


def run(issue, others=(), action="opened", sender=None):
    gh = C.FakeGH([issue] + list(others), quiet=True)
    ev = {"action": action, "issue": gh.issues[issue["number"]], "sender": {"login": sender or issue["user"]["login"]}}
    res = I.handle(ev, gh, PROBLEMS)
    return res, gh, gh.issues[issue["number"]]


def has(gh, n, label):
    return label in C.labels_of(gh.issues[n])


class TestParse(unittest.TestCase):
    def test_sections_and_no_response(self):
        body = F.form({"Problem id": "x", "Who": "", "Planned route": "a\n### Who\nnot a heading we know? yes we do"})
        f = C.parse_form(body, ["Problem id", "Who", "Planned route"])
        self.assertEqual(f["Problem id"], "x")
        self.assertEqual(f["Who"], "")

    def test_unknown_heading_stays_in_textarea(self):
        f = C.parse_form("### Planned route\n\nline\n### Not a field\nmore\n", ["Planned route"])
        self.assertIn("### Not a field", f["Planned route"])

    def test_checkboxes(self):
        self.assertEqual(C.checkboxes("- [x] a\n- [ ] b"), [(True, "a"), (False, "b")])

    def test_spec_labels_match_templates(self):
        for kind in I.SPEC:
            text = (ROOT / ".github/ISSUE_TEMPLATE" / f"{kind}.yml").read_text()
            labels = re.findall(r"^    attributes:\n      label: (.+)$", text, re.M)
            self.assertEqual(sorted(labels), sorted(x[1] for x in I.SPEC[kind]), kind)
            self.assertIn(f'labels: ["{kind}"]', text)


class TestValidate(unittest.TestCase):
    def v(self, kind, body):
        return I.validate(kind, C.parse_form(body, [x[1] for x in I.SPEC[kind]]), PROBLEMS)

    def test_claim_ok(self):
        errs, _, p = self.v("claim", F.claim_body())
        self.assertEqual(errs, [])
        self.assertEqual(p["problem_id"], F.PID)

    def test_unknown_problem_and_missing_fields(self):
        errs, _, _ = self.v("claim", F.claim_body(pid="nope", **{"Planned route": ""}))
        self.assertTrue(any("not a problem id" in e for e in errs))
        self.assertTrue(any("Planned route" in e for e in errs))

    def test_unticked_agreement(self):
        errs, _, _ = self.v("claim", F.claim_body(Agreement="- [x] a\n- [ ] b"))
        self.assertTrue(any("Agreement" in e for e in errs))

    def test_submission_ok_and_contributors(self):
        errs, warns, p = self.v("submission", F.sub_body())
        self.assertEqual(errs, [])
        self.assertEqual([c["kind"] for c in p["contributors"]], ["human", "ai"])
        self.assertEqual(p["evidence_sha256"], "a" * 64)

    def test_submission_bad_fields(self):
        errs, _, _ = self.v("submission", F.sub_body(**{"Contributors": "just a name", "Protocol version": "x",
                                                         "Evidence URL and SHA-256": "no hash"}))
        self.assertGreaterEqual(len(errs), 3)

    def test_lean_needs_statement_hash(self):
        errs, _, _ = self.v("submission", F.sub_body(**{"Certificate type": "Lean proof"}))
        self.assertTrue(any("Statement SHA-256" in e for e in errs))
        errs, _, _ = self.v("submission", F.sub_body(**{"Certificate type": "Lean proof", "Statement SHA-256": "b" * 64}))
        self.assertEqual(errs, [])

    def test_version_mismatch_warns(self):
        _, warns, _ = self.v("submission", F.sub_body(**{"Protocol version": "5"}))
        self.assertTrue(warns)

    def test_release_refs(self):
        for ref, want in (("#12", ("number", 12)), ("https://github.com/o/r/issues/12", ("number", 12)), ("CLM-0003", ("id", "CLM-0003")), ("12", ("number", 12))):
            _, _, p = self.v("release", F.release_body(ref=ref))
            self.assertEqual(p["claim_ref"], want, ref)


class TestHandle(unittest.TestCase):
    def test_claim_gets_id_labels_and_ack(self):
        res, gh, i = run(F.issue(1, "claim", F.claim_body()))
        self.assertEqual(res, "CLM-0001: ok")
        for l in ("id:CLM-0001", "status:received", f"problem:{F.PID}"):
            self.assertTrue(has(gh, 1, l), l)
        self.assertFalse(has(gh, 1, "needs:fields"))
        self.assertIn("/heartbeat", i["comments"][0]["body"])
        self.assertIn("2026-12-08T10:00:00Z", i["comments"][0]["body"])

    def test_never_verified(self):
        for kind, body in (("claim", F.claim_body()), ("submission", F.sub_body())):
            _, gh, _ = run(F.issue(1, kind, body))
            self.assertFalse(any(l.startswith("status:") and l != "status:received" for l in C.labels_of(gh.issues[1])))

    def test_ids_are_sequential_per_kind(self):
        old = F.issue(5, "submission", F.sub_body(), labels=["id:SUB-0007", "status:received"])
        res, _, _ = run(F.issue(9, "submission", F.sub_body(), user="bob"), [old])
        self.assertEqual(res, "SUB-0008: ok")
        res, _, _ = run(F.issue(10, "claim", F.claim_body()), [old])
        self.assertEqual(res, "CLM-0001: ok")

    def test_invalid_needs_fields_then_fixed_on_edit(self):
        bad = F.issue(1, "claim", F.claim_body(**{"Planned route": ""}))
        res, gh, i = run(bad)
        self.assertEqual(res, "CLM-0001: needs fields")
        self.assertTrue(has(gh, 1, "needs:fields"))
        self.assertIn("Planned route", i["comments"][0]["body"])
        i["body"] = F.claim_body()
        res = I.handle({"action": "edited", "issue": i, "sender": {"login": "ada"}}, gh, PROBLEMS)
        self.assertEqual(res, "CLM-0001: ok")
        self.assertFalse(has(gh, 1, "needs:fields"))
        self.assertEqual(len(i["comments"]), 1)  # same comment updated, not a second one

    def test_idempotent_rerun_keeps_id(self):
        res, gh, i = run(F.issue(1, "claim", F.claim_body()))
        res2 = I.handle({"action": "edited", "issue": i, "sender": {"login": "ada"}}, gh, PROBLEMS)
        self.assertEqual(res, res2)
        self.assertEqual([l for l in C.labels_of(i) if l.startswith("id:")], ["id:CLM-0001"])

    def test_duplicate_claim_same_author(self):
        first = F.issue(1, "claim", F.claim_body(), labels=["id:CLM-0001", f"problem:{F.PID}", "status:received"])
        res, gh, i = run(F.issue(2, "claim", F.claim_body()), [first])
        self.assertEqual(res, "CLM-0002: duplicate")
        self.assertTrue(has(gh, 2, "duplicate"))
        self.assertIn("#1", i["comments"][0]["body"])
        # another claimant on the same problem is NOT a duplicate (several leases allowed)
        res, _, _ = run(F.issue(3, "claim", F.claim_body(), user="bob"), [first])
        self.assertEqual(res, "CLM-0002: ok")

    def test_duplicate_submission_same_evidence(self):
        first = F.issue(1, "submission", F.sub_body(), labels=["id:SUB-0001", f"problem:{F.PID}"])
        res, _, _ = run(F.issue(2, "submission", F.sub_body()), [first])
        self.assertTrue(res.endswith("duplicate"))
        res, _, _ = run(F.issue(2, "submission", F.sub_body(**{"Evidence URL and SHA-256": "https://x.org/y " + "c" * 64})), [first])
        self.assertTrue(res.endswith("ok"))

    def test_edit_after_verdict_resets_for_author_only(self):
        sub = F.issue(1, "submission", F.sub_body(), labels=["id:SUB-0001", "status:check_passed", f"problem:{F.PID}"])
        res, gh, i = run(sub, action="edited")
        self.assertTrue(has(gh, 1, "status:under_review"))
        self.assertFalse(has(gh, 1, "status:check_passed"))
        sub = F.issue(1, "submission", F.sub_body(), labels=["id:SUB-0001", "status:check_passed", f"problem:{F.PID}"], assoc="OWNER")
        _, gh, _ = run(sub, action="edited")
        self.assertTrue(has(gh, 1, "status:check_passed"))
        sub = F.issue(1, "submission", F.sub_body(), labels=["id:SUB-0001", "status:check_passed", f"problem:{F.PID}"])
        _, gh, _ = run(sub, action="edited", sender="maintainer")  # a maintainer edited someone else's issue
        self.assertTrue(has(gh, 1, "status:check_passed"))

    def test_ignores_non_forms_and_other_actions(self):
        gh = C.FakeGH([{"number": 1, "title": "hello", "body": "x", "user": {"login": "a"}, "labels": []}], quiet=True)
        self.assertEqual(I.handle({"action": "opened", "issue": gh.issues[1]}, gh, PROBLEMS), "ignored")
        i = F.issue(2, "claim", F.claim_body())
        self.assertEqual(I.handle({"action": "closed", "issue": i}, C.FakeGH([i], quiet=True), PROBLEMS), "ignored")

    def test_title_prefix_fallback(self):
        i = F.issue(1, "claim", F.claim_body())
        i["labels"] = []
        res, gh, _ = run(i)
        self.assertEqual(res, "CLM-0001: ok")
        self.assertTrue(has(gh, 1, "claim"))

    def test_hostile_body_not_echoed(self):
        evil = F.claim_body(**{"Planned route": "@everyone <script>alert(1)</script>", "Who": "@org/team"})
        _, _, i = run(F.issue(1, "claim", evil))
        self.assertNotIn("everyone", i["comments"][0]["body"])
        self.assertNotIn("@org", i["comments"][0]["body"])


if __name__ == "__main__":
    unittest.main()
