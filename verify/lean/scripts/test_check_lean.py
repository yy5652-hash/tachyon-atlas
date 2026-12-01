"""Unit tests for check_lean.py (no Lean needed): python3 -m unittest discover -s verify/lean/scripts"""
import hashlib, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_lean as K

STMT = "namespace Toy\ndef Claim : Prop := 1 + 1 = 2\nend Toy\n"
GOOD = "import Statements.Toy\n\ntheorem toy_solved : Toy.Claim := by decide\n"


def tree(root, stmt=STMT, sol=GOOD, pr_stmt=None):
    for r, st, so in (("trusted", stmt, None), ("pr", pr_stmt, sol)):
        d = Path(root) / r / "verify" / "lean"
        (d / "Statements").mkdir(parents=True); (d / "Solutions").mkdir(parents=True)
        if st is not None:
            (d / "Statements" / "Toy.lean").write_text(st)
            if r == "trusted":
                (d / "Statements" / "Toy.sha256").write_text(hashlib.sha256(st.encode()).hexdigest() + "  Toy.lean\n")
            else:
                (d / "Statements" / "Toy.lean").write_text(st)
        if so is not None:
            (d / "Solutions" / "Toy.lean").write_text(so)
    return Path(root) / "trusted", Path(root) / "pr"


class T(unittest.TestCase):
    def check(self, sol=GOOD, pr_stmt=None):
        with tempfile.TemporaryDirectory() as d:
            t, p = tree(d, sol=sol, pr_stmt=pr_stmt)
            return K.static_check("Toy", t, p)

    def test_good(self):
        self.assertEqual(self.check(), [])

    def test_comment_strip_no_dotall_overreach(self):
        # `--` must end at the newline; the old re.S regex swallowed the code after it.
        src = "a -- c1\nsorry\n/- x -/ b"
        self.assertIn("sorry", K.strip_comments(src))
        self.assertNotIn("c1", K.strip_comments(src))

    def test_nested_block_and_doc_comments(self):
        s = K.strip_comments("/- a /- b -/ sorry -/ keep /-- doc sorry -/ end")
        self.assertNotIn("sorry", s); self.assertIn("keep", s); self.assertIn("end", s)

    def test_markers_in_strings(self):
        s = K.strip_comments('def x := "-- not a comment /-"\nsorry')
        self.assertIn("sorry", s)

    def test_unterminated(self):
        with self.assertRaises(ValueError):
            K.strip_comments("/- open")

    def test_sorry_hidden_after_line_comment_text_is_still_found(self):
        errs = self.check(GOOD + "-- fine\ntheorem x : True := sorry\n")
        self.assertTrue(any("sorry" in e for e in errs))

    def test_sorry_in_comment_is_ignored(self):
        self.assertEqual(self.check(GOOD + "-- sorry\n/- admit -/\n"), [])

    def test_forbidden_tokens(self):
        for bad in ("axiom foo : False", "#eval 1", "macro \"x\" : tactic => `(tactic| rfl)", "set_option pp.all true",
                    "theorem y : True := by native_decide"):
            self.assertTrue(self.check(GOOD + bad + "\n"), bad)
        self.assertEqual(self.check(GOOD + "set_option maxHeartbeats 400000 in\ntheorem z : True := trivial\n"), [])

    def test_pr_cannot_change_statement(self):
        errs = self.check(pr_stmt=STMT.replace("1 + 1 = 2", "True"))
        self.assertTrue(any("changes frozen" in e for e in errs))

    def test_statement_comes_from_trusted_base(self):
        # hash file edited together with the statement in the PR: still compared with the trusted copy
        with tempfile.TemporaryDirectory() as d:
            t, p = tree(d, pr_stmt=STMT.replace("1 + 1 = 2", "True"))
            (p / "verify/lean/Statements/Toy.sha256").write_text("0" * 64)
            self.assertTrue(any("changes frozen" in e for e in K.static_check("Toy", t, p)))

    def test_missing_theorem_and_import(self):
        self.assertTrue(self.check("theorem toy_solved : Toy.Claim := by decide\n"))
        self.assertTrue(self.check("import Statements.Toy\ntheorem other : Toy.Claim := by decide\n"))
        self.assertTrue(self.check("import Statements.Toy\nimport Lean\ntheorem toy_solved : Toy.Claim := by decide\n"))

    def test_parse_axioms(self):
        self.assertEqual(K.parse_axioms("'t' depends on axioms: [propext, Classical.choice, Quot.sound]", "t"),
                         {"propext", "Classical.choice", "Quot.sound"})
        self.assertEqual(K.parse_axioms("'t' does not depend on any axioms", "t"), set())
        self.assertIn("sorryAx", K.parse_axioms("'t' depends on axioms: [propext, sorryAx]", "t"))
        self.assertIsNone(K.parse_axioms("nothing", "t"))
        self.assertTrue(K.parse_axioms("'t' depends on axioms: [propext, sorryAx]", "t") - K.ALLOWED_AXIOMS)


if __name__ == "__main__":
    unittest.main()
