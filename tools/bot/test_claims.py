import unittest

import claims as L
import common as C
import fixtures as F

T = C.parse_ts
DAY = "2026-12-0{}T10:00:00Z"
PROBLEMS = {F.PID: 1}


def claim(number=1, user="ada", created=DAY.format(1), extra=(), **kw):
    return F.issue(number, "claim", F.claim_body(), user=user, created=created,
                   labels=[f"id:CLM-{number:04d}", "status:received", f"problem:{F.PID}", *extra], **kw)


class TestLease(unittest.TestCase):
    def st(self, comments=(), now=DAY.format(3), forms=(), **kw):
        return L.lease_state(claim(**kw), list(comments), list(forms), T(now))

    def test_opens_seven_days(self):
        r = self.st()
        self.assertEqual((r["status"], r["since"], r["expires"]), ("active", "2026-12-01T10:00:00Z", "2026-12-08T10:00:00Z"))

    def test_expires(self):
        self.assertEqual(self.st(now="2026-12-08T10:00:00Z")["status"], "expired")
        self.assertEqual(self.st(now="2026-12-08T09:59:59Z")["status"], "active")

    def test_heartbeat_renews_from_comment_time(self):
        hb = F.comment("ada", "/heartbeat", "2026-12-06T12:00:00Z")
        r = self.st([hb], now="2026-12-10T00:00:00Z")
        self.assertEqual((r["status"], r["expires"], r["last_heartbeat"]), ("active", "2026-12-13T12:00:00Z", "2026-12-06T12:00:00Z"))

    def test_bare_heartbeat_word_and_note_accepted(self):
        for body in ("heartbeat", "/heartbeat\nstill trying n=9"):
            r = self.st([F.comment("ada", body, "2026-12-06T12:00:00Z")], now="2026-12-10T00:00:00Z")
            self.assertEqual(r["status"], "active", body)

    def test_heartbeat_by_other_user_or_quoted_is_ignored(self):
        cs = [F.comment("bob", "/heartbeat", "2026-12-06T12:00:00Z"),
              F.comment("ada", "I will not say /heartbeat now", "2026-12-06T13:00:00Z"),
              F.comment("ada", "> /heartbeat", "2026-12-06T14:00:00Z")]
        self.assertEqual(self.st(cs, now="2026-12-09T00:00:00Z")["status"], "expired")

    def test_late_heartbeat_does_not_revive(self):
        r = self.st([F.comment("ada", "/heartbeat", "2026-12-09T00:00:00Z")], now="2026-12-09T01:00:00Z")
        self.assertEqual(r["status"], "expired")

    def test_chain_of_heartbeats(self):
        cs = [F.comment("ada", "/heartbeat", t) for t in ("2026-12-05T10:00:00Z", "2026-12-09T10:00:00Z", "2026-12-14T10:00:00Z")]
        r = self.st(cs, now="2026-12-20T00:00:00Z")
        self.assertEqual((r["status"], r["expires"]), ("active", "2026-12-21T10:00:00Z"))

    def test_release_comment_keeps_notes(self):
        r = self.st([F.comment("ada", "/release SAT failed at n=9; try ILP", "2026-12-02T10:00:00Z")])
        self.assertEqual((r["status"], r["failed_routes"]), ("released", "SAT failed at n=9; try ILP"))

    def test_release_form_by_claimant_only(self):
        form = {"author": "ada", "created_at": "2026-12-03T00:00:00Z", "failed_routes": "route A died", "reason": "Gave up (route failed)"}
        r = self.st(forms=[form])
        self.assertEqual((r["status"], r["failed_routes"], r["release_reason"]), ("released", "route A died", "Gave up (route failed)"))
        r = self.st(forms=[dict(form, author="mallory")])
        self.assertEqual(r["status"], "active")

    def test_closed_by_claimant_is_release_but_closed_by_bot_is_expiry(self):
        r = self.st(state="closed", closed_at="2026-12-02T00:00:00Z")
        self.assertEqual(r["status"], "released")
        r = self.st(now="2026-12-20T00:00:00Z", state="closed", closed_at="2026-12-20T00:00:00Z",
                    extra=["lease:expired"])
        self.assertEqual(r["status"], "expired")

    def test_heartbeat_after_release_ignored(self):
        cs = [F.comment("ada", "/release", "2026-12-02T10:00:00Z"), F.comment("ada", "/heartbeat", "2026-12-03T10:00:00Z")]
        self.assertEqual(self.st(cs)["status"], "released")


class TestBot(unittest.TestCase):
    def gh(self, *issues):
        return C.FakeGH(list(issues), quiet=True)

    def test_run_all_expires_with_comment_and_label_and_closes(self):
        gh = self.gh(claim())
        recs, done = L.run_all(gh, T("2026-12-09T00:00:00Z"))
        self.assertEqual(recs[0]["status"], "expired")
        self.assertIn("lease:expired", C.labels_of(gh.issues[1]))
        self.assertEqual(gh.issues[1]["state"], "closed")
        self.assertIn("expired", gh.issues[1]["comments"][-1]["body"])
        n = len(gh.issues[1]["comments"])
        L.run_all(gh, T("2026-12-10T00:00:00Z"))   # idempotent: no second comment
        self.assertEqual(len(gh.issues[1]["comments"]), n)

    def test_active_gets_label_and_no_comment(self):
        gh = self.gh(claim())
        L.run_all(gh, T("2026-12-02T00:00:00Z"))
        self.assertIn("lease:active", C.labels_of(gh.issues[1]))
        self.assertEqual(gh.issues[1]["comments"], [])

    def test_heartbeat_event_replies_and_denies_others(self):
        i = claim()
        gh = self.gh(i)
        hb = F.comment("ada", "/heartbeat", "2026-12-04T10:00:00Z")
        gh.issues[1]["comments"].append(hb)
        res = L.handle_comment({"action": "created", "issue": gh.issues[1], "comment": hb}, gh, T("2026-12-04T10:00:01Z"))
        self.assertEqual(res, "renewed")
        self.assertIn("2026-12-11T10:00:00Z", gh.issues[1]["comments"][-1]["body"])
        bad = F.comment("bob", "/heartbeat", "2026-12-04T11:00:00Z")
        gh.issues[1]["comments"].append(bad)
        self.assertEqual(L.handle_comment({"action": "created", "issue": gh.issues[1], "comment": bad}, gh, T("2026-12-04T11:00:01Z")), "denied")

    def test_release_event_closes_and_keeps_notes(self):
        gh = self.gh(claim())
        rc = F.comment("ada", "/release dead end: LP bound", "2026-12-04T10:00:00Z")
        gh.issues[1]["comments"].append(rc)
        res = L.handle_comment({"action": "created", "issue": gh.issues[1], "comment": rc}, gh, T("2026-12-04T10:00:01Z"))
        self.assertEqual(res, "released")
        self.assertEqual(gh.issues[1]["state"], "closed")
        recs = L.all_leases(gh, T("2026-12-05T00:00:00Z"))
        self.assertEqual(recs[0]["failed_routes"], "dead end: LP bound")

    def test_late_heartbeat_event_says_ended(self):
        gh = self.gh(claim())
        hb = F.comment("ada", "/heartbeat", "2026-12-09T10:00:00Z")
        gh.issues[1]["comments"].append(hb)
        res = L.handle_comment({"action": "created", "issue": gh.issues[1], "comment": hb}, gh, T("2026-12-09T10:00:01Z"))
        self.assertEqual(res, "ended")

    def test_release_form_closes_claim_and_form(self):
        c = claim()
        rel = F.issue(2, "release", F.release_body(ref="#1"), user="ada", created="2026-12-03T00:00:00Z",
                      labels=["id:REL-0001", f"problem:{F.PID}"])
        gh = self.gh(c, rel)
        recs, _ = L.run_all(gh, T("2026-12-04T00:00:00Z"))
        self.assertEqual(recs[0]["status"], "released")
        self.assertEqual(gh.issues[1]["state"], "closed")
        self.assertEqual(gh.issues[2]["state"], "closed")
        self.assertIn("SAT: timed out", recs[0]["failed_routes"])

    def test_several_leases_per_problem_and_duplicates_skipped(self):
        a, b = claim(1, "ada"), claim(2, "bob")
        d = claim(3, "ada")
        d["labels"].append({"name": "duplicate"})
        recs = L.all_leases(self.gh(a, b, d), T("2026-12-02T00:00:00Z"))
        self.assertEqual([r["claimant"] for r in recs], ["ada", "bob"])

    def test_eleventh_active_claim_is_rejected_then_allowed_after_release(self):
        cs = [claim(i, "ada", created=f"2026-12-01T10:{i:02d}:00Z") for i in range(1, 12)]
        gh = self.gh(*cs)
        recs, done = L.run_all(gh, T("2026-12-02T00:00:00Z"))
        self.assertEqual([r["status"] for r in recs].count("active"), 10)
        self.assertEqual(recs[10]["status"], "rejected")
        self.assertEqual(gh.issues[11]["state"], "closed")
        self.assertIn(("CLM-0011", "rejected"), done)
        self.assertTrue(any("10 active claims" in c["body"] for c in gh.issues[11]["comments"]))
        # another account is not affected
        self.assertEqual(L.apply_limit([dict(recs[0], claimant="bob", issue=99)])[0]["status"], "active")
        # after one release, a new claim gets a lease
        rc = F.comment("ada", "/release done", "2026-12-02T10:00:00Z")
        gh.issues[1]["comments"].append(rc)
        gh.issues[12] = claim(12, "ada", created="2026-12-02T11:00:00Z")
        gh.issues[12].setdefault("comments", [])
        recs, _ = L.run_all(gh, T("2026-12-02T12:00:00Z"))
        st = {r["issue"]: r["status"] for r in recs}
        self.assertEqual((st[1], st[11], st[12]), ("released", "rejected", "active"))

    def test_verified_record_releases_the_claim_and_frees_a_slot(self):
        orig = L.passed_records
        try:
            L.passed_records = lambda root=None: {("ada", F.PID): [(T("2026-12-03T00:00:00Z"), "SUB-0001")]}
            gh = self.gh(claim())
            recs, done = L.run_all(gh, T("2026-12-04T00:00:00Z"))
            self.assertEqual((recs[0]["status"], recs[0]["release_reason"], recs[0]["released_at"]),
                             ("released", "result verified (SUB-0001)", "2026-12-03T00:00:00Z"))
            self.assertEqual(gh.issues[1]["state"], "closed")
            # someone else's pass, or one from before the claim day, does not end it
            L.passed_records = lambda root=None: {("bob", F.PID): [(T("2026-12-03T00:00:00Z"), "SUB-0001")], ("ada", F.PID): [(T("2026-11-20T00:00:00Z"), "SUB-0002")]}
            self.assertEqual(L.all_leases(self.gh(claim()), T("2026-12-04T00:00:00Z"))[0]["status"], "active")
        finally:
            L.passed_records = orig

    def test_passed_records_skip_revoked_and_superseded(self):
        import json, tempfile, pathlib
        d = pathlib.Path(tempfile.mkdtemp()); (d / "records").mkdir()
        base = {"problem_id": F.PID, "verdict": "pass", "date": "2026-12-03", "contributors": [{"name": "A", "kind": "human", "ref": "@Ada"}]}
        (d / "records" / "SUB-0001.json").write_text(json.dumps(dict(base, id="R-0001", submission_id="SUB-0001")))
        (d / "records" / "SUB-0002.json").write_text(json.dumps(dict(base, id="R-0002", submission_id="SUB-0002")))
        (d / "records" / "SUB-0002-2.json").write_text(json.dumps(dict(base, id="R-0003", submission_id="SUB-0002", revoked={"by": "m", "date": "2026-12-04", "reason": "x"})))
        got = L.passed_records(d)
        self.assertEqual([sid for _, sid in got[("ada", F.PID)]], ["SUB-0001"])

    def test_release_form_closed_only_when_it_did_the_release(self):
        c = claim()
        rc = F.comment("ada", "/release done", "2026-12-02T10:00:00Z")
        c["comments"].append(rc)
        late = F.issue(2, "release", F.release_body(ref="#1"), user="ada", created="2026-12-03T00:00:00Z", labels=["id:REL-0001", f"problem:{F.PID}"])
        gh = self.gh(c, late)
        L.run_all(gh, T("2026-12-04T00:00:00Z"))
        self.assertEqual(gh.issues[2]["state"], "open")

    def test_invalid_or_other_problem_release_form_is_ignored(self):
        bad = F.issue(2, "release", F.release_body(ref="#1", pid="some-other-problem"), user="ada", created="2026-12-03T00:00:00Z", labels=["id:REL-0001"])
        self.assertEqual(L.all_leases(self.gh(claim(), bad), T("2026-12-04T00:00:00Z"))[0]["status"], "active")
        nf = F.issue(2, "release", F.release_body(ref="#1"), user="ada", created="2026-12-03T00:00:00Z", labels=["id:REL-0001", "needs:fields"])
        self.assertEqual(L.all_leases(self.gh(claim(), nf), T("2026-12-04T00:00:00Z"))[0]["status"], "active")

    def test_edited_comment_does_not_backdate_a_heartbeat(self):
        hb = dict(F.comment("ada", "/heartbeat", "2026-12-06T12:00:00Z"), updated_at="2026-12-09T12:00:00Z")
        self.assertEqual(TestLease.st(self, [hb], now="2026-12-10T00:00:00Z")["status"], "expired")

    def test_rejected_claim_stays_rejected(self):
        c = claim(1, extra=["lease:rejected"])
        self.assertEqual(L.all_leases(self.gh(c), T("2026-12-02T00:00:00Z"))[0]["status"], "rejected")


if __name__ == "__main__":
    unittest.main()
