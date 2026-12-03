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


BIND = {"kind": "ci-run", "head_sha": "a" * 40}
ADA = [{"name": "Ada Example", "kind": "human", "ref": "@ada"}]


def prob(pid="p1", status="resolved", sub_status=None, **kw):
    subs = [{"id": "S-1", "status": sub_status}] if sub_status else []
    return dict({"id": pid, "status": status, "kind": "open", "protocol_version": 1, "verified_by": "platform", "points": 50, "activity": [],
                 "submissions": subs, "credit": {"person": "Ada Example", "agent": "Claude Code", "model": "Opus", "submission": "SUB-0001"}}, **kw)


def rec(pid="p1", sid="SUB-0001", verdict="pass", **kw):
    return dict({"id": "R-0001", "problem_id": pid, "submission_id": sid, "verdict": verdict, "protocol_version": 1,
                 "contributors": ADA, "binding": BIND}, **kw)


def bsub(pid="p1", sid="SUB-0001", status="check_passed", **kw):
    return dict({"id": sid, "problem": pid, "status": status, "protocol_version": 1}, **kw)


@unittest.skipIf(B is None, "site dependencies not installed")
class TestPoints(unittest.TestCase):
    def pts(self, ps, recs=(), subs=()):
        people, _ = B.leaderboard_data(ps, list(recs), list(subs))
        return people.get("Ada Example", {}).get("pts", 0)

    def score(self, p, recs=(), subs=()):
        return B.scoring.evaluate([p], list(recs), list(subs))[p["id"]]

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
        for v in ("error", "inconclusive"):
            self.assertEqual(self.score(prob(), [rec(verdict=v)], [bsub()])["passes"], 0, v)

    def test_submission_for_other_problem(self):
        self.assertEqual(self.pts([prob()], [rec()], [bsub(pid="p2")]), 0)

    def test_conflicting_status_labels(self):
        self.assertEqual(self.pts([prob()], [rec()], [bsub(status_conflict=True)]), 0)

    def test_revoked_record_awards_nothing(self):
        self.assertEqual(self.pts([prob()], [rec(revoked={"by": "m", "date": "2026-12-01", "reason": "x"})], [bsub()]), 0)

    def test_problem_must_be_resolved(self):
        self.assertEqual(self.pts([prob(status="open")], [rec()], [bsub()]), 0)

    def test_front_matter_submission_also_counts(self):
        self.assertEqual(self.pts([prob(sub_status="check_passed", credit={"person": "Ada Example", "submission": "S-1"})], [rec(sid="S-1")], []), 50)

    # --- points are bound to a submission, a protocol version and a confirmed attribution
    def test_old_protocol_record_does_not_count_for_a_new_protocol(self):
        p = prob(protocol_version=2)
        sc = self.score(p, [rec()], [bsub()])          # record and submission are protocol 1, the problem is at 2
        self.assertEqual((sc["passes"], sc["open_problem_points"]), (0, 0))
        self.assertIn("protocol v1", sc["submissions"][0]["reason"])
        self.assertEqual(self.pts([p], [rec()], [bsub()]), 0)
        # the record is fine but the submission was made under the old protocol
        self.assertEqual(self.score(p, [rec(protocol_version=2)], [bsub()])["passes"], 0)
        self.assertEqual(self.score(p, [rec(protocol_version=2)], [bsub(protocol_version=2)])["passes"], 1)

    def test_credit_must_name_this_submission(self):
        self.assertEqual(self.pts([prob(credit={"person": "Ada Example"})], [rec()], [bsub()]), 0)
        self.assertIn("credit.submission", self.score(prob(credit={"person": "Ada Example"}), [rec()], [bsub()])["points_reason"])
        # two passing submissions: only the one the credit names pays, and only once
        recs = [rec(), rec(sid="SUB-0002", id="R-0002")]
        subs = [bsub(), bsub(sid="SUB-0002")]
        self.assertEqual(self.pts([prob()], recs, subs), 50)
        self.assertEqual(self.pts([prob(credit={"person": "Ada Example", "submission": "SUB-0002"})], recs, subs), 50)
        self.assertEqual(self.pts([prob(credit={"person": "Ada Example", "submission": "SUB-0003"})], recs, subs), 0)
        self.assertEqual(self.score(prob(), recs, subs)["passes"], 2)

    def test_credited_person_must_be_in_the_record(self):
        self.assertEqual(self.pts([prob()], [rec(contributors=[{"name": "Bob", "kind": "human", "ref": "@bob"}])], [bsub()]), 0)
        p = prob(credit={"person": "ada", "submission": "SUB-0001"})
        self.assertEqual(B.leaderboard_data([p], [rec()], [bsub()])[0]["ada"]["pts"], 50)    # matched by handle, case-free
        self.assertEqual(self.pts([prob()], [rec(contributors=[])], [bsub()]), 0)

    def test_platform_points_need_a_ci_bound_record(self):
        reviewed = rec(binding={"kind": "review", "head_sha": "a" * 40, "submission_digest": "d" * 64})
        sc = self.score(prob(verified_by="platform"), [reviewed], [bsub()])
        self.assertEqual((sc["passes"], sc["open_problem_points"]), (1, 0))
        self.assertIn("CI run", sc["points_reason"])

    def test_legacy_record_counts_as_a_pass_but_awards_no_points(self):
        legacy = {k: v for k, v in rec().items() if k != "binding"}
        sc = self.score(prob(), [legacy], [bsub()])
        self.assertEqual((sc["passes"], sc["open_problem_points"]), (1, 0))
        self.assertTrue(sc["submissions"][0]["legacy"])
        self.assertIn("legacy", sc["points_reason"])

    def test_three_numbers_are_separate(self):
        sc = self.score(prob(), [rec()], [bsub()])
        self.assertEqual((sc["problem_status"], sc["passes"], sc["open_problem_points"], sc["points_available"]), ("resolved", 1, 50, 50))
        sc = self.score(prob(status="open"), [rec()], [bsub()])
        self.assertEqual((sc["problem_status"], sc["passes"], sc["open_problem_points"]), ("open", 1, 0))

    def test_every_consumer_uses_the_same_function(self):
        ps, recs, subs = [prob()], [rec()], [bsub()]
        sc = B.scoring.evaluate(ps, recs, subs)["p1"]
        self.assertEqual(B.leaderboard_data(ps, recs, subs)[0]["Ada Example"]["pts"], sc["open_problem_points"])
        api = B.api_problem(dict(ps[0], title="t", field="other", difficulty=10, tags=[], references=[], source={}, contract="c", problem_status="resolved", verification_required="lean",
                                 statement_frozen="2026-01-01", status_note="", prize=None, added="2026-01-01", updated="2026-01-01",
                                 checker_ready=True, checker=None, verification="lean"), score=sc)
        self.assertEqual(api["score"]["open_problem_points"], sc["open_problem_points"])
        self.assertEqual(api["score"]["passes"], sc["passes"])
        html = B.score_facts(ps[0], sc)
        self.assertIn("<b>1</b>", html)
        self.assertIn("<b>50</b>", html)

    def warm(self, recs, subs, kind="warmup", **kw):
        p = dict(prob(pid="w1", status="open"), kind=kind, credit=None, **kw)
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

    def test_warmup_contributors_are_deduped_per_problem_and_per_pass_counted(self):
        # the same person on two passing submissions of one warm-up counts once, under any spelling of the name
        r1 = rec("w1", contributors=[{"name": "Ada Example", "kind": "human", "ref": "@ada"}])
        r2 = rec("w1", sid="SUB-0002", id="R-0002", contributors=[{"name": "A. Example", "kind": "human", "ref": "@Ada"}])
        people, _ = self.warm([r1, r2], [bsub("w1"), bsub("w1", sid="SUB-0002")])
        self.assertEqual(people["Ada Example"]["warm"], 1)
        self.assertNotIn("A. Example", people)
        sc = B.scoring.evaluate([dict(prob(pid="w1", status="open"), kind="warmup", credit=None)], [r1, r2], [bsub("w1"), bsub("w1", sid="SUB-0002")])["w1"]
        self.assertEqual((sc["passes"], len(sc["contributors"]), sc["open_problem_points"], sc["points_available"]), (2, 1, 0, 0))

    def test_warmup_old_protocol_pass_does_not_count(self):
        sc = B.scoring.evaluate([dict(prob(pid="w1", status="open"), kind="warmup", credit=None, protocol_version=2)], [rec("w1")], [bsub("w1")])["w1"]
        self.assertEqual(sc["passes"], 0)

    def test_per_submission_status_lists_every_outcome(self):
        recs = [rec(), rec(sid="SUB-0002", id="R-0002", verdict="fail"), rec(sid="SUB-0003", id="R-0003", revoked={"by": "m", "date": "d", "reason": "r"})]
        subs = [bsub(), bsub(sid="SUB-0002", status="check_failed"), bsub(sid="SUB-0003"), bsub(sid="SUB-0004", status="received")]
        rows = {x["submission_id"]: x for x in self.score(prob(), recs, subs)["submissions"]}
        self.assertTrue(rows["SUB-0001"]["counted"])
        self.assertIn("fail", rows["SUB-0002"]["reason"])
        self.assertIn("revoked", rows["SUB-0003"]["reason"])
        self.assertEqual(rows["SUB-0004"]["reason"], "no verification record yet")

    def test_legacy_marker_and_raw_url_derivation(self):
        ev = {"url": "https://github.com/o/r/blob/" + "a" * 40 + "/verify/x.lean", "sha256": "b" * 64}
        self.assertEqual(B.raw_evidence_url(ev), "https://raw.githubusercontent.com/o/r/" + "a" * 40 + "/verify/x.lean")
        self.assertEqual(B.raw_evidence_url({"url": "https://example.org/e.tar.gz", "sha256": "b" * 64}), "")
        self.assertEqual(B.raw_evidence_url(dict(ev, raw_url="https://raw.example/x")), "https://raw.example/x")
        self.assertTrue(B.api_record({"evidence": ev})["legacy"])
        self.assertTrue(B.api_record({"evidence": ev})["evidence"]["raw_url"].startswith("https://raw.githubusercontent.com/"))
        self.assertFalse(B.api_record({"evidence": ev, "binding": BIND})["legacy"])

    def test_recommended_filter_definition(self):
        base = {"kind": "open", "checker_ready": True, "status": "open"}
        self.assertTrue(B.recommended(base))
        self.assertTrue(B.recommended(dict(base, status="improved")))
        for bad in (dict(base, kind="warmup"), dict(base, checker_ready=False), dict(base, status="resolved"), dict(base, status="disputed")):
            self.assertFalse(B.recommended(bad))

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


@unittest.skipIf(B is None, "site dependencies not installed")
class TestPages(unittest.TestCase):
    EV = {"url": "https://github.com/o/r/blob/" + "a" * 40 + "/verify/x.lean", "sha256": "b" * 64}

    def record(self, rid, verdict, **kw):
        return dict({"id": rid, "problem_id": "p1", "submission_id": "SUB-000" + rid[-1], "date": "2026-12-01", "verdict": verdict,
                     "checker": {"id": "c", "version": "1"}, "evidence": self.EV, "reviewers": [], "log_url": "https://x.org/run"}, **kw)

    def test_records_page_shows_every_outcome_with_filters_and_raw_links(self):
        recs = [self.record("R-0001", "pass"), self.record("R-0002", "fail", binding={"kind": "ci-run", "head_sha": "a" * 40, "pr_number": 7, "job_id": 5, "base_sha": "c" * 40}),
                self.record("R-0003", "error"), self.record("R-0004", "inconclusive"),
                self.record("R-0005", "pass", revoked={"by": "m", "date": "d", "reason": "wrong"}), self.record("R-0006", "fail", superseded_by="R-0007")]
        html = B.page_records(recs, {"p1"})
        for v in ("pass", "fail", "error", "inconclusive", "revoked", "superseded"):
            self.assertIn(f'data-verdict="{v}"', html, v)
            self.assertIn(f'<option value="{v}">', html, v)  # a filter option for each
        self.assertIn('href="r/R-0002.html"', html)              # each row links to its record page
        self.assertIn("legacy", html)
        rp = B.page_record(recs[1], {"id": "p1", "title": "P one", "kind": "open"}, False)
        self.assertIn("Pull request", rp)
        self.assertIn("#7", rp)
        self.assertIn('id="r-problem"', html)
        self.assertNotIn("Public records of every check", html)       # wording matches what the log holds
        self.assertIn("records.js", html)
        js = (B.SRC / "static" / "records.js").read_text()
        self.assertIn("dataset.verdict", js)

    def test_claims_api_has_an_active_flag(self):
        far, past = "2999-01-01T00:00:00Z", "2000-01-01T00:00:00Z"
        cl = [{"id": "CLM-1", "status": "active", "expires": far, "problem": "p"}, {"id": "CLM-2", "status": "active", "expires": past, "problem": "p"},
              {"id": "CLM-3", "status": "released", "expires": far, "problem": "p"}]
        self.assertEqual([c["active"] for c in B.claims_api(cl)], [True, False, False])

    def test_join_txt_lists_owned_steps_quickstart_and_claim_filtering(self):
        ps = [{"id": "p1", "checker_ready": True}]
        txt = B.join_txt(ps, 2, [{"id": "warmup-cauchy-schwarz"}])
        for needle in ("[a maintainer]", "[you]", "[GitHub Actions]", "[the records bot]", "[two maintainers other than you]", "Approve and run workflows",
                       "bash tools/quickstart.sh", "Exit codes:", "CLM-0001: ok", "filter on `active`", "preset=recommended",
                       "open_problem_points", "legacy", "protocol_version"):
            self.assertIn(needle, txt, needle)
        self.assertNotIn("with no waiting for a reviewer", txt)

    def test_connect_page_lists_steps_quickstart_and_recommended(self):
        html = B.page_connect(4)
        for needle in ('class="owners"', "Approve and run workflows", "bash tools/quickstart.sh", "Exit codes", "preset=recommended", "Recommended problems</a> (4 now)"):
            self.assertIn(needle, html, needle)
        self.assertNotIn("without waiting for a reviewer", html)

    def test_assign_pool_skips_held_problems_and_prompt_is_ready(self):
        p = {"id": "a", "title": "A", "field": "other", "tags": [], "status": "open", "verification": "lean", "verified_by": "none", "difficulty": 5,
             "points": 5, "checker_ready": True, "kind": "open", "added": "2026-01-01", "prize": None, "contract": "Prove it."}
        q = dict(p, id="b", title="B")
        held = [{"problem": "a", "status": "active", "expires": "2999-01-01T00:00:00Z", "claimant": "x", "since": "2026-01-01T00:00:00Z", "id": "CLM-0001"}]
        pool = B.assign_pool([p, q], held)
        self.assertEqual([x["id"] for x in pool], ["b"])
        self.assertIn("problems/b.agent.txt", pool[0]["prompt"])
        self.assertIn("join.txt", pool[0]["prompt"])
        # everything held: fall back to all recommended rather than an empty button
        held.append(dict(held[0], problem="b"))
        self.assertEqual(len(B.assign_pool([p, q], held)), 2)
        self.assertIn('id="pool"', B.assign_box(pool))
        self.assertNotIn("</script><", B.assign_box([dict(pool[0], title="</script><b>")]).split('id="pool">')[1].split("</script>")[0])

    def test_list_page_has_the_recommended_preset(self):
        p = {"id": "a", "title": "A", "field": "other", "tags": [], "status": "open", "verification": "lean", "verified_by": "none", "difficulty": 5,
             "points": 5, "checker_ready": True, "kind": "open", "added": "2026-01-01", "prize": None}
        html = B.page_list([p, dict(p, id="b", checker_ready=False)])
        self.assertIn('data-key="scope"', html)
        self.assertIn('data-v="rec" aria-pressed="false">Recommended <span class="n">1</span>', html)
        self.assertIn('data-rec="1"', html)
        self.assertIn('data-rec="0"', html)
        js = (B.SRC / "static" / "list.js").read_text()
        self.assertIn("preset", js)
        self.assertIn("d.rec==='1'", js)

    def test_warmup_card_and_problem_facts_do_not_show_open_points(self):
        p = {"id": "w", "title": "W", "field": "other", "tags": [], "status": "open", "verification": "lean", "verified_by": "none", "difficulty": 5,
             "points": 5, "checker_ready": True, "kind": "warmup", "added": "2026-01-01", "prize": None}
        card = B.card(p)
        self.assertIn("Open-problem points <b>0</b> (warm-up)", card)
        self.assertNotIn("Points <b>5</b>", card)
        sc = B.scoring.evaluate([dict(p, protocol_version=1, activity=[], submissions=[], credit=None)], [], [])["w"]
        facts = B.score_facts(p, sc)
        self.assertIn("Open-problem points", facts)
        self.assertIn("Verified passes", facts)
        self.assertIn("Known result", B.verified_by_text(p))

    def test_validate_requires_credit_submission_for_resolved_open_problems(self):
        import validate as V
        src = (Path(__file__).resolve().parents[2] / "problems" / "warmup-cauchy-schwarz.md").read_text()
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "problems").mkdir()
            for credit, ok in (('{person: Ada, submission: SUB-0001}', True), ('{person: Ada}', False)):
                text = src.replace("kind: warmup", "kind: open").replace("problem_status: open", "problem_status: resolved") \
                          .replace("verified_by: none", "verified_by: platform").replace("credit: null", f"credit: {credit}")
                f = Path(d) / "problems" / "warmup-cauchy-schwarz.md"
                f.write_text(text)
                _, errs = V.validate(f)
                self.assertEqual(any("credit.submission" in e for e in errs), not ok, (credit, errs))


if __name__ == "__main__":
    unittest.main()
