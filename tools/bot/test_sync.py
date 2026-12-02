import unittest

import common as C
import digest as D
import fixtures as F
import sync as S

T = C.parse_ts
PROBLEMS = {F.PID: 1}


def sub(n=1, status="status:received", extra=(), **kw):
    return F.issue(n, "submission", F.sub_body(), labels=[f"id:SUB-{n:04d}", status, f"problem:{F.PID}", *extra], **kw)


class TestSync(unittest.TestCase):
    def data(self, *issues, now="2026-12-02T00:00:00Z"):
        gh = C.FakeGH(list(issues), quiet=True)
        subs, claims, _ = S.run(gh, PROBLEMS, T(now))
        return gh, subs["submissions"], claims["claims"]

    def test_unlabelled_issue_with_kind_title_is_recovered(self):
        bare = F.issue(5, "submission", F.sub_body())
        bare["labels"] = []          # filed without the form: no kind label, and the opened event was dropped
        gh, subs, _ = self.data(bare)
        self.assertIn("submission", C.labels_of(gh.issues[5]))
        self.assertTrue(any(l.startswith("id:SUB-") for l in C.labels_of(gh.issues[5])))
        self.assertEqual([x["issue"] for x in subs], [5])

    def test_submission_record_fields(self):
        _, subs, _ = self.data(sub())
        s = subs[0]
        self.assertEqual((s["id"], s["problem"], s["status"], s["issue"], s["claim_id"]), ("SUB-0001", F.PID, "received", 1, "CLM-0001"))
        self.assertEqual(s["evidence_sha256"], "a" * 64)
        self.assertEqual(len(s["contributors"]), 2)

    def test_status_from_single_label_only(self):
        _, subs, _ = self.data(sub(status="status:check_passed"))
        self.assertEqual(subs[0]["status"], "check_passed")

    def test_conflicting_status_labels_never_pass(self):
        _, subs, _ = self.data(sub(status="status:check_passed", extra=["status:check_failed"]))
        self.assertEqual((subs[0]["status"], subs[0].get("status_conflict")), ("under_review", True))

    def test_no_status_label_is_received_and_bot_never_sets_pass(self):
        gh, subs, _ = self.data(F.issue(1, "submission", F.sub_body()))   # intake never ran: sync replays it
        self.assertEqual(subs[0]["status"], "received")
        self.assertNotIn("status:check_passed", C.labels_of(gh.issues[1]))

    def test_invalid_and_duplicate_excluded(self):
        bad = F.issue(2, "submission", F.sub_body(**{"Contributors": ""}), labels=["id:SUB-0002", "needs:fields"])
        dup = sub(3, extra=["duplicate"])
        _, subs, _ = self.data(sub(), bad, dup)
        self.assertEqual([s["id"] for s in subs], ["SUB-0001"])

    def test_claims_in_data(self):
        c = F.issue(5, "claim", F.claim_body(), labels=["id:CLM-0001"], created="2026-12-01T10:00:00Z")
        _, _, claims = self.data(c)
        self.assertEqual((claims[0]["id"], claims[0]["status"], claims[0]["problem"]), ("CLM-0001", "active", F.PID))
        self.assertEqual(claims[0]["who"], "ada")


class TestDigest(unittest.TestCase):
    def test_sections_and_review_queue(self):
        issues = [sub(1, created="2026-12-02T10:00:00Z"),
                  F.issue(2, "claim", F.claim_body(), labels=["id:CLM-0001"], created="2026-12-02T11:00:00Z"),
                  F.issue(3, "dispute", F.form({"Problem id": F.PID}), labels=["id:DSP-0001"], created="2026-12-03T00:00:00Z"),
                  F.issue(4, "submission", F.sub_body(), created="2026-11-01T00:00:00Z", labels=["id:SUB-0004", "status:check_passed"])]
        gh = C.FakeGH(issues, quiet=True)
        key, text = D.build(gh, T("2026-12-03T12:00:00Z"))
        self.assertEqual(key, "2026-49")
        self.assertIn("## New submissions (1)", text)
        self.assertIn("## Claims (1)", text)
        self.assertIn("## Disputes (1)", text)
        self.assertIn("dispute open", text)
        self.assertIn("submission received", text)
        self.assertNotIn("#4 ", text.split("Needs maintainer review")[1])

    def test_publish_creates_then_updates_one_issue(self):
        gh = C.FakeGH([], quiet=True)
        D.publish(gh, "2026-49", "a")
        D.publish(gh, "2026-50", "b")
        self.assertEqual(len(gh.issues), 1)
        self.assertIn("b", gh.issues[1]["body"])
        self.assertEqual(sum(1 for l in gh.log if l[0] == "pin"), 1)  # pinned once, on creation

    def test_week_argument(self):
        s, e = D.week_bounds(T("2026-12-03T00:00:00Z"), "2026-W48")
        self.assertEqual(s.strftime("%Y-%m-%d"), "2026-11-23")


if __name__ == "__main__":
    unittest.main()


class TestQueues(unittest.TestCase):
    def test_disputes_and_proposals(self):
        import fixtures as F
        d = F.issue(3, "dispute", F.form({"Problem id": F.PID, "What is disputed": "the statement", "Submission or record id": "", "Evidence": "x"}),
                    labels=["id:DSP-0001"])
        n = F.issue(4, "new-problem", F.form({"Title": "A new one", "Check required": "lean"}), labels=["id:NEW-0001"], state="closed")
        n["title"] = "[new-problem] A new one"
        gh = C.FakeGH([d, n], quiet=True)
        q = S.queues(gh, {F.PID: 1})
        self.assertEqual([(x["id"], x["problem"], x["status"]) for x in q["disputes"]], [("DSP-0001", F.PID, "open")])
        self.assertEqual([(x["id"], x["title"], x["status"]) for x in q["proposals"]], [("NEW-0001", "A new one", "closed")])
