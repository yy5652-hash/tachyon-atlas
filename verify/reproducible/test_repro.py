"""Tests for the reproducibility harness: python3 -m unittest discover -s verify/reproducible
Exit codes: 0 reproduced, 1 not reproduced, 2 harness error. (A crash or timeout is never a verdict.)"""
import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOY = HERE / "examples" / "toy"
PY = f"{sys.version_info.major}.{sys.version_info.minor}"


def repro(*args):
    return subprocess.run([sys.executable, "-I", str(HERE / "repro.py")] + [str(a) for a in args], capture_output=True, text=True, timeout=120)


class Repro(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.d = self.tmp / "sub"
        shutil.copytree(TOY, self.d)
        self.edit(lambda m: m["environment"].__setitem__("python", PY))   # the committed toy pins 3.12

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def edit(self, fn):
        p = self.d / "manifest.json"
        m = json.loads(p.read_text()); fn(m); p.write_text(json.dumps(m))

    def test_committed_manifest_hashes_are_those_of_the_toy(self):
        r = repro("check", self.d, "--runs", 2)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(r.stdout.startswith("reproduced:"))
        self.assertIn("not that its result is correct", r.stdout)

    def test_wrong_output_hash_is_not_reproduced(self):
        self.edit(lambda m: m["outputs"][0].__setitem__("sha256", "0" * 64))
        self.assertEqual(repro("check", self.d).returncode, 1)

    def test_changed_seed_is_not_reproduced(self):
        self.edit(lambda m: m.__setitem__("seed", 999))
        self.assertEqual(repro("check", self.d).returncode, 1)

    def test_changed_script_is_not_reproduced(self):
        (self.d / "run.py").write_text((self.d / "run.py").read_text().replace("1103515245", "1103515246"))
        self.assertEqual(repro("check", self.d).returncode, 1)

    def test_environment_hash_and_pins(self):
        (self.d / "requirements.lock").write_text("numpy>=1.0\n")
        self.assertEqual(repro("check", self.d).returncode, 1)          # file hash differs
        self.edit(lambda m: m["environment"].__setitem__("sha256", __import__("hashlib").sha256(b"numpy>=1.0\n").hexdigest()))
        r = repro("check", self.d)
        self.assertEqual(r.returncode, 1, r.stdout)                      # hash ok, but not pinned with ==
        self.assertIn("not pinned", r.stdout)

    def test_missing_output_and_crash_and_bad_manifest(self):
        self.edit(lambda m: m["outputs"].append({"path": "out/nothing.json", "sha256": "1" * 64}))
        self.assertEqual(repro("check", self.d).returncode, 1)
        (self.d / "run.py").write_text("raise SystemExit(3)\n")
        self.edit(lambda m: m.__setitem__("outputs", m["outputs"][:1]))
        self.assertEqual(repro("check", self.d).returncode, 2)          # a crash is an error, not a verdict
        (self.d / "manifest.json").write_text("{not json")
        self.assertEqual(repro("check", self.d).returncode, 2)

    def test_path_escape_is_an_error_and_wrong_python_is_an_error(self):
        self.edit(lambda m: m["outputs"].__setitem__(0, {"path": "../x", "sha256": "1" * 64}))
        self.assertEqual(repro("check", self.d).returncode, 2)
        self.edit(lambda m: m["environment"].__setitem__("python", "2.7"))
        self.assertEqual(repro("check", self.d).returncode, 2)

    def test_freeze_then_check(self):
        self.edit(lambda m: m.__setitem__("seed", 7))
        self.assertEqual(repro("freeze", self.d).returncode, 0)
        self.assertEqual(repro("check", self.d, "--runs", 2).returncode, 0)

    def test_nondeterministic_run_is_not_reproduced(self):
        (self.d / "run.py").write_text("import os, json\nos.makedirs('out', exist_ok=True)\njson.dump({'r': os.urandom(8).hex()}, open('out/result.json','w'))\n")
        self.assertEqual(repro("check", self.d, "--runs", 2).returncode, 1)


if __name__ == "__main__":
    unittest.main()
