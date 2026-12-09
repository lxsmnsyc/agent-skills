"""Tests for skills/test-strategy/scripts. Run: python3 -m unittest discover tests"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/test-strategy/scripts/audit_tests.py"


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def run(root, *args):
    r = subprocess.run([sys.executable, str(SCRIPT), str(root), "--json", *args], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    report = json.loads(r.stdout)
    return report, {m["path"]: m for m in report["modules"]}


def git(root, *args):
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


PARSER = """export function parseQuery(text: string) {
  return text.split('&');
}
export function stringifyQuery(parts: string[]) {
  return parts.join('&');
}
"""

LRU = """export class LruCache<K, V> {
  private map = new Map<K, V>();
  get(key: K) {
    return this.map.get(key);
  }
}
"""


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_example_only_parser_has_property_and_fuzz_gaps(self):
        write(self.root / "src/query.ts", PARSER)
        write(self.root / "src/query.test.ts",
              "import { parseQuery } from './query';\ntest('splits', () => { expect(parseQuery('a&b')).toEqual(['a', 'b']); });\n")
        _, mods = run(self.root)
        m = mods["src/query.ts"]
        self.assertEqual(m["status"], "gap")
        self.assertEqual(list(m["tests"]), ["example"])
        self.assertIn("round-trip", [s["signal"] for s in m["signals"]])
        self.assertEqual(m["gaps"], ["property", "fuzz"])

    def test_property_test_in_mirrored_folder_closes_the_gaps(self):
        write(self.root / "src/query.ts", PARSER)
        write(self.root / "test/query.test.ts",
              "import { fc, test } from '@fast-check/vitest';\n"
              "test.prop([fc.array(fc.string())])('round-trips', (xs) => {});\n")
        _, mods = run(self.root)
        m = mods["src/query.ts"]
        self.assertEqual(m["status"], "ok")
        self.assertEqual(list(m["tests"]), ["property"])
        self.assertEqual(m["gaps"], [])

    def test_model_test_covers_stateful_class(self):
        write(self.root / "src/lru-cache.ts", LRU)
        write(self.root / "src/lru-cache.test.ts",
              "import fc from 'fast-check';\nimport { LruCache } from './lru-cache.js';\n"
              "test('model', () => { fc.assert(fc.property(fc.commands([]), (c) => fc.modelRun(s, c))); });\n")
        _, mods = run(self.root)
        m = mods["src/lru-cache.ts"]
        self.assertIn("model", m["tests"])
        self.assertEqual(m["gaps"], [])

    def test_oracle_kind_and_reference_signal(self):
        write(self.root / "src/sort.ts", "export function sortStable(xs) {\n  return xs;\n}\n")
        write(self.root / "src/sort-naive.ts", "export function sortNaive(xs) {\n  return xs;\n}\n")
        write(self.root / "src/sort.test.ts",
              "import { sortStable } from './sort';\nimport { sortNaive as reference } from './sort-naive';\n"
              "test.prop([fc.array(fc.nat())])('agrees', (xs) => expect(sortStable(xs)).toEqual(reference(xs)));\n")
        report, mods = run(self.root)
        m = mods["src/sort.ts"]
        self.assertIn("oracle", m["tests"])
        self.assertIn("reference-impl", [s["signal"] for s in m["signals"]])
        self.assertEqual(m["gaps"], [])
        self.assertEqual(report["kinds"]["oracle"], 1)

    def test_names_need_a_word_boundary(self):
        write(self.root / "src/branch.ts",
              "export function mergedInto(a) {\n  return a;\n}\nexport function parseRef(a) {\n  return a;\n}\n"
              "export function printCheck(a) {\n  return a;\n}\n")
        _, mods = run(self.root)
        signals = [s["signal"] for s in mods["src/branch.ts"]["signals"]]
        self.assertNotIn("law", signals)
        self.assertNotIn("round-trip", signals)
        self.assertIn("untrusted-input", signals)

    def test_python_hypothesis_and_go_fuzz(self):
        write(self.root / "pkg/codec.py", "def encode(x):\n    return x\n\ndef decode(x):\n    return x\n")
        write(self.root / "tests/test_codec.py",
              "from hypothesis import given\nfrom pkg.codec import encode, decode\n\n@given(st.text())\n"
              "def test_round_trip(s):\n    assert decode(encode(s)) == s\n")
        write(self.root / "go/lex.go", "package lex\n\nfunc Tokenize(s string) []string { return nil }\n")
        write(self.root / "go/lex_test.go", "package lex\n\nfunc FuzzTokenize(f *testing.F) {}\n")
        _, mods = run(self.root)
        self.assertEqual(list(mods["pkg/codec.py"]["tests"]), ["property"])
        self.assertEqual(mods["pkg/codec.py"]["gaps"], [])
        self.assertEqual(list(mods["go/lex.go"]["tests"]), ["fuzz"])
        self.assertEqual(mods["go/lex.go"]["gaps"], [])

    def test_formal_spec_that_names_module_closes_formal_design(self):
        write(self.root / "src/scheduler.ts", "export function run() {\n  Atomics.wait(buf, 0, 0);\n}\n")
        _, mods = run(self.root)
        self.assertIn("formal-design", mods["src/scheduler.ts"]["gaps"])
        write(self.root / "specs/Scheduler.tla", "---- MODULE Scheduler ----\n====\n")
        report, mods = run(self.root)
        self.assertNotIn("formal-design", mods["src/scheduler.ts"]["gaps"])
        self.assertEqual(report["formal"], [{"path": "specs/Scheduler.tla", "kind": "TLA+"}])

    def test_subprocess_test_maps_by_path_and_small_files_are_skipped(self):
        write(self.root / "skills/a/scripts/tool.py", "\n".join(f"x{i} = {i}" for i in range(40)) + "\n")
        write(self.root / "skills/b/scripts/tool.py", "\n".join(f"y{i} = {i}" for i in range(40)) + "\n")
        write(self.root / "skills/c/scripts/tiny.py", "x = 1\n")
        write(self.root / "tests/test_a.py",
              "SKILL = ROOT / 'skills/a'\ndef test_run():\n    run(SKILL / 'scripts/tool.py')\n")
        report, mods = run(self.root)
        self.assertEqual(mods["skills/a/scripts/tool.py"]["status"], "ok")
        self.assertEqual(mods["skills/b/scripts/tool.py"]["status"], "untested")
        self.assertNotIn("skills/c/scripts/tiny.py", mods)
        self.assertEqual(report["unmapped_tests"], [])

    def test_generators_are_listed(self):
        write(self.root / "packages/core/package.json", json.dumps({"devDependencies": {"fast-check": "^4"}}))
        write(self.root / "pyproject.toml", "[project]\ndependencies = [\"hypothesis>=6\"]\n")
        report, _ = run(self.root)
        self.assertEqual(report["generators"], {"fast-check": ["packages/core"], "hypothesis": ["."]})

    def test_changed_limits_to_branch(self):
        write(self.root / "src/query.ts", PARSER)
        write(self.root / "src/lru-cache.ts", LRU)
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "-c", "user.email=t@t", "-c", "user.name=t", "add", ".")
        git(self.root, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init")
        git(self.root, "switch", "-qc", "feat")
        write(self.root / "src/query.ts", PARSER + "export const x = 1;\n")
        _, mods = run(self.root, "--changed", "main")
        self.assertEqual(list(mods), ["src/query.ts"])


if __name__ == "__main__":
    unittest.main()
