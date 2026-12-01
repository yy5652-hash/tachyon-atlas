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

    def test_revoked_record_awards_nothing(self):
        self.assertEqual(self.pts([prob()], [rec(revoked={"by": "m", "date": "2026-12-01", "reason": "x"})], [bsub()]), 0)

    def test_problem_must_be_resolved(self):
        self.assertEqual(self.pts([prob(status="open")], [rec()], [bsub()]), 0)

    def test_front_matter_submission_also_counts(self):
        self.assertEqual(self.pts([prob(sub_status="check_passed")], [rec(sid="S-1")], []), 50)

    def warm(self, recs, subs, kind="warmup"):
        p = dict(prob(pid="w1", status="open"), kind=kind, credit=None)
        return B.leaderboard_data([p], recs, subs)

    def test_warmup_credit_is_separate_from_points(self):
        who = [{"name": "Ada Example", "kind": "human", "ref": "@ada"}, {"name": "Claude Code", "kind": "ai", "ref": "claude-opus"}]
        people, agents = self.warm([rec("w1", contributors=who)], [bsub("w1")])
        self.assertEqual((people["Ada Example"]["warm"], people["Ada Example"]["pts"], people["Ada Example"]["n"]), (1, 0, 0))
        self.assertEqual(agents[("Claude Code", "claude-opus")]["warm"], 1)
        self.assertEqual(agents[("Claude Code", "claude-opus")]["pts"], 0)

    def test_warmup_credit_needs_passed_unrevoked_record(self):
        who = [{"name": "Ada Example", "kind": "human"}]
        for r, s in ((rec("w1", verdict="fail", contributors=who), bsub("w1")),
                     (rec("w1", contributors=who, revoked={"by": "m", "date": "d", "reason": "r"}), bsub("w1")),
                     (rec("w1", contributors=who), bsub("w1", status="under_review"))):
            people, _ = self.warm([r], [s])
            self.assertNotIn("Ada Example", people)

    def test_open_kind_gets_no_warmup_credit(self):
        people, _ = self.warm([rec("w1", contributors=[{"name": "Ada Example", "kind": "human"}])], [bsub("w1")], kind="open")
        self.assertNotIn("Ada Example", people)

    def test_weekly_activity_buckets(self):
        import datetime as dt
        today = dt.date(2026, 12, 2)    # a Wednesday: the week starts 2026-11-30
        ev = [("submissions", dt.date(2026, 11, 30)), ("submissions", dt.date(2026, 12, 2)), ("records", dt.date(2026, 11, 29)),
              ("claims", dt.date(2020, 1, 1))]
        weeks, s = B.weekly_activity(ev, n=12, today=today)
        self.assertEqual(weeks[-1], dt.date(2026, 11, 30))
        self.assertEqual((s["submissions"][-1], s["records"][-2], sum(s["claims"])), (2, 1, 0))
        self.assertIn("<svg", B.chart_svg(weeks, s))

    def test_schema_validation_of_records(self):
        good = {"id": "R-0001", "problem_id": "a-b", "protocol_version": 1, "submission_id": "SUB-0001", "date": "2026-12-01",
                "commit": "a" * 40, "evidence": {"url": "https://x.org/e", "sha256": "b" * 64},
                "checker": {"id": "c", "version": "1"}, "environment": {"os": "o", "toolchain": "t"},
                "runtime_seconds": 1.5, "log_url": "https://x.org/l", "verdict": "pass", "reviewers": []}
        self.assertEqual(B.schema_errors(good, B.RECORD_SCHEMA), [])
        for bad in (dict(good, commit="abc"), dict(good, verdict="maybe"), dict(good, extra=1), dict(good, protocol_version=0),
                    {k: v for k, v in good.items() if k != "evidence"}, dict(good, evidence={"url": "u", "sha256": "z"})):
            self.assertTrue(B.schema_errors(bad, B.RECORD_SCHEMA), bad)

    def test_active_claims_use_the_clock(self):
        far, past = "2999-01-01T00:00:00Z", "2000-01-01T00:00:00Z"
        cl = [{"status": "active", "expires": far, "problem": "p1"}, {"status": "active", "expires": past, "problem": "p1"},
              {"status": "released", "expires": far, "problem": "p1"}, {"status": "active", "expires": far, "problem": "p2"}]
        self.assertEqual(len(B.active_claims(cl, "p1")), 1)
        self.assertEqual(len(B.active_claims(cl)), 2)


if __name__ == "__main__":
    unittest.main()
