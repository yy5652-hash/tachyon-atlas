"""Site side of the bot data: points only from passing records backed by check_passed submissions.
Needs the site dependencies (markdown, pyyaml); skipped when they are not installed."""
import sys
import unittest
from pathlib import Path

try:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "site_src"))
    import build as B
except ImportError:  # pragma: no cover
    B = None


def prob(pid="p1", status="resolved", sub_status=None):
    subs = [{"id": "S-1", "status": sub_status}] if sub_status else []
    return {"id": pid, "status": status, "verified_by": "platform", "points": 50, "activity": [], "submissions": subs,
            "credit": {"person": "Ada", "agent": "Claude Code", "model": "Opus"}}


def rec(pid="p1", sid="SUB-0001", verdict="pass", **kw):
    return dict({"problem_id": pid, "submission_id": sid, "verdict": verdict}, **kw)


def bsub(pid="p1", sid="SUB-0001", status="check_passed", **kw):
    return dict({"id": sid, "problem": pid, "status": status}, **kw)


@unittest.skipIf(B is None, "site dependencies not installed")
class TestPoints(unittest.TestCase):
    def pts(self, ps, recs=(), subs=()):
        people, _ = B.leaderboard_data(ps, list(recs), list(subs))
        return people.get("Ada", {}).get("pts", 0)

    def test_credit_field_alone_awards_nothing(self):
        self.assertEqual(self.pts([prob()]), 0)

    def test_pass_record_and_check_passed_submission(self):
        self.assertEqual(self.pts([prob()], [rec()], [bsub()]), 50)

    def test_record_without_passed_submission(self):
        self.assertEqual(self.pts([prob()], [rec()], [bsub(status="under_review")]), 0)
        self.assertEqual(self.pts([prob()], [rec()], []), 0)

    def test_failed_or_superseded_record(self):
        self.assertEqual(self.pts([prob()], [rec(verdict="fail")], [bsub()]), 0)
        self.assertEqual(self.pts([prob()], [rec(superseded_by="R-0002")], [bsub()]), 0)

    def test_submission_for_other_problem(self):
        self.assertEqual(self.pts([prob()], [rec()], [bsub(pid="p2")]), 0)

    def test_conflicting_status_labels(self):
        self.assertEqual(self.pts([prob()], [rec()], [bsub(status_conflict=True)]), 0)

    def test_problem_must_be_resolved(self):
        self.assertEqual(self.pts([prob(status="open")], [rec()], [bsub()]), 0)

    def test_front_matter_submission_also_counts(self):
        self.assertEqual(self.pts([prob(sub_status="check_passed")], [rec(sid="S-1")], []), 50)

    def test_active_claims_use_the_clock(self):
        far, past = "2999-01-01T00:00:00Z", "2000-01-01T00:00:00Z"
        cl = [{"status": "active", "expires": far, "problem": "p1"}, {"status": "active", "expires": past, "problem": "p1"},
              {"status": "released", "expires": far, "problem": "p1"}, {"status": "active", "expires": far, "problem": "p2"}]
        self.assertEqual(len(B.active_claims(cl, "p1")), 1)
        self.assertEqual(len(B.active_claims(cl)), 2)


if __name__ == "__main__":
    unittest.main()
