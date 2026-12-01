"""Tests for the certified checkers and the sandbox runner: python3 -m unittest discover -s verify/certified
Exit codes are asserted exactly: 0 accept, 1 reject, 2 error (a crash is never a rejection)."""
import subprocess, sys, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
CK = HERE / "checkers"
RUN = HERE.parent / "run_checker.py"


def run(args):
    return subprocess.run([sys.executable] + [str(a) for a in args], capture_output=True, text=True, timeout=120)


def runner(cid, f):
    # the runner needs a network namespace; fall back to the documented local-test flag where there is none
    import importlib.util
    spec = importlib.util.spec_from_file_location("rc", RUN); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    extra = [] if m.net_prefix() else ["--allow-no-netisolation"]
    return run([RUN, cid, f] + extra)


def local(cid, params, f):
    return run(["-I", CK / cid / "check.py", "--params", params, f])


class Q733(unittest.TestCase):
    cid = "qubit-code-7-3-3-existence"
    fx = CK / "qubit-code-7-3-3-existence" / "fixtures"

    def test_toy_code_accepted_with_override(self):
        r = local(self.cid, "5,2,2,3", self.fx / "toy_5_1_3_good.json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(r.stdout.strip().splitlines()[-1].startswith("accept"))

    def test_toy_code_fails_the_real_target(self):
        for f in sorted(self.fx.glob("neg_*.json")) + [self.fx / "toy_5_1_3_good.json"]:
            r = runner(self.cid, f)
            self.assertEqual(r.returncode, 1, f"{f.name}: {r.stdout}{r.stderr}")

    def test_override_distance_is_enforced(self):
        # the [[4,2,2]] code detects single errors but not weight-2 errors
        f = CK / "seven-qubit-distance-two-code-dimension" / "fixtures" / "toy_4_2_2_good.json"
        self.assertEqual(local(self.cid, "4,4,4,2", f).returncode, 0)
        self.assertEqual(local(self.cid, "4,4,4,3", f).returncode, 1)


class Seven2(unittest.TestCase):
    cid = "seven-qubit-distance-two-code-dimension"
    fx = CK / "seven-qubit-distance-two-code-dimension" / "fixtures"

    def test_toy_accepted_with_override(self):
        self.assertEqual(local(self.cid, "4,4,4,2", self.fx / "toy_4_2_2_good.json").returncode, 0)

    def test_negatives_rejected_by_runner(self):
        for f in sorted(self.fx.glob("neg_*.json")) + [self.fx / "toy_4_2_2_good.json"]:
            r = runner(self.cid, f)
            self.assertEqual(r.returncode, 1, f"{f.name}: {r.stdout}{r.stderr}")


class Iso(unittest.TestCase):
    cid = "isoentangled-mub-two-qutrits"
    fx = CK / "isoentangled-mub-two-qutrits" / "fixtures"

    def nb(self, n, f):
        return run(["-I", CK / self.cid / "check.py", "--num-bases", n, f])

    def test_toys_accepted_with_override(self):
        r = self.nb(2, self.fx / "toy_two_product_bases_good.json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(r.stdout.strip().splitlines()[-1].startswith("accept"))
        self.assertEqual(self.nb(1, self.fx / "toy_one_entangled_basis_good.json").returncode, 0)

    def test_spectrum_comparison_is_exact(self):
        # three bases, each orthonormal and pairwise unbiased, but the spectra (1,0,0) and (1/3,1/3,1/3) differ
        r = self.nb(3, self.fx / "neg_spectrum_differs.json")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("spectrum", r.stdout)

    def test_negatives_and_toys_fail_the_real_target(self):
        for f in sorted(self.fx.glob("neg_*.json")) + sorted(self.fx.glob("toy_*.json")):
            r = runner(self.cid, f)
            self.assertEqual(r.returncode, 1, f"{f.name}: {r.stdout}{r.stderr}")

    def test_ten_basis_negatives_hit_their_own_test(self):
        r = runner(self.cid, self.fx / "neg10_not_orthonormal.json")
        self.assertEqual(r.returncode, 1); self.assertIn("orthonormal", r.stdout)
        r = runner(self.cid, self.fx / "neg10_biased.json")
        self.assertEqual(r.returncode, 1); self.assertIn("unbiased", r.stdout)

    def test_unreadable_input_never_crashes_into_a_verdict(self):
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            deep = Path(t) / "deep.json"; deep.write_text("[" * 100000)
            r = self.nb(10, deep)
            self.assertEqual(r.returncode, 1); self.assertTrue(r.stdout.strip().splitlines()[-1].startswith("reject"))
            r = self.nb(10, Path(t) / "missing.json")
            self.assertEqual(r.returncode, 2)       # a runner error, not a rejection
            big = Path(t) / "p.json"; big.write_text('{"order": 59, "bases": []}')
            self.assertEqual(self.nb(0, big).returncode, 1)

    def test_specific_rejections(self):
        self.assertIn("orthonormal", self.nb(2, self.fx / "neg_not_orthonormal.json").stdout)
        self.assertIn("unbiased", self.nb(2, self.fx / "neg_biased.json").stdout)


class Runner(unittest.TestCase):
    ex = CK / "example-sum-of-squares"

    def test_exit_codes(self):
        for cid, f, want in (("example-sum-of-squares", self.ex / "example_good.json", 0),
                             ("example-sum-of-squares", self.ex / "example_bad.json", 1),
                             ("selftest-crash", self.ex / "example_good.json", 2),
                             ("selftest-fork", self.ex / "example_good.json", 2),
                             ("no-such-checker", self.ex / "example_good.json", 2),
                             ("_lib", self.ex / "example_good.json", 2)):
            self.assertEqual(runner(cid, f).returncode, want, cid)


if __name__ == "__main__":
    unittest.main()
