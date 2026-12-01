"""Static checks on .github/workflows: pinned actions, minimal permissions, safe triggers, job-name contract."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WF = sorted((ROOT / ".github" / "workflows").glob("*.yml"))


class TestWorkflows(unittest.TestCase):
    def test_all_actions_pinned_to_full_sha(self):
        for f in WF:
            for m in re.finditer(r"^\s*-?\s*uses:\s*(\S+)", f.read_text(), re.M):
                self.assertRegex(m.group(1), r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$", f"{f.name}: {m.group(1)}")

    def test_permissions_declared_and_no_dangerous_trigger(self):
        for f in WF:
            t = f.read_text()
            self.assertRegex(t, r"(?m)^permissions:", f.name)
            self.assertNotIn("pull_request_target", t.replace("never pull_request_target", ""), f.name)
            self.assertNotRegex(t, r"(?m)^\s*secrets:", f.name)

    def test_every_job_has_a_timeout(self):
        for f in WF:
            t = f.read_text()
            jobs = re.split(r"(?m)^jobs:\n", t)[1]
            names = re.findall(r"(?m)^  ([\w-]+):\s*$", jobs)
            self.assertEqual(len(re.findall(r"(?m)^    timeout-minutes:", jobs)), len(names), f"{f.name}: {names}")

    def test_verify_is_readonly_and_fork_safe(self):
        t = (ROOT / ".github/workflows/verify.yml").read_text()
        self.assertRegex(t, r"(?m)^permissions:\n  contents: read\n")
        self.assertEqual(t.count("persist-credentials: false"), t.count("actions/checkout@"))

    def test_job_names_match_the_records_bot_contract(self):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import records as R
        t = (ROOT / ".github/workflows/verify.yml").read_text()
        self.assertIn("name: lean (${{ matrix.mod }})", t)
        self.assertIn("name: certified (${{ matrix.id }})", t)
        self.assertEqual(R.SUBMISSION_FILE["lean"]("a-b")[1], "lean (AB)")
        self.assertEqual(R.SUBMISSION_FILE["certified"]("a-b")[1], "certified (a-b)")

    def test_records_workflow_is_serialized_and_trusted(self):
        t = (ROOT / ".github/workflows/records.yml").read_text()
        self.assertIn("group: atlas-records", t)
        self.assertIn("ref: main", t)
        self.assertIn("status:check_passed", t)
        self.assertIn("status:check_failed", t)       # failure records
        self.assertRegex(t, r"types: \[labeled, edited\]")   # edits re-check the approvals ledger
        self.assertIn("checks: read", t)              # to read the binding annotation
        self.assertIn("OUTCOME", t)

    def test_every_problem_job_prints_the_binding_notice_the_bot_parses(self):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import records as R
        t = (ROOT / ".github/workflows/verify.yml").read_text()
        self.assertEqual(t.count(f"::notice title={R.BINDING_TITLE}::pr=$PR base=$BASE head=$HEAD"), 2)   # lean and certified
        for job in ("lean", "certified"):
            body = t.split(f"\n  {job}:\n")[1].split("\n    steps:\n")[1]
            self.assertIn("atlas-binding", body.split("uses:")[0], job)    # first step, before any checkout


if __name__ == "__main__":
    unittest.main()
