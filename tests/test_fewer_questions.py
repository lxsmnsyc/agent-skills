"""Tests for skills/fewer-questions/scripts. Run: python3 -m unittest discover tests"""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / "skills/fewer-questions/scripts/hook.py"


def ask(text, options, mode="block", multi=False, tool="AskUserQuestion"):
    question = {"question": text, "header": "Q", "multiSelect": multi,
                "options": [{"label": o, "description": ""} for o in options]}
    event = json.dumps({"tool_name": tool, "tool_input": {"questions": [question]}})
    env = {**os.environ, "FEWER_QUESTIONS_HOOK": mode}
    return subprocess.run([sys.executable, str(HOOK)], input=event, capture_output=True,
                          text=True, env=env).returncode


class HookTest(unittest.TestCase):
    def test_blocks_proceed_question(self):
        self.assertEqual(ask("Should I proceed with the refactor?", ["Refactor now", "Refactor later in a PR"]), 2)
        self.assertEqual(ask("Is the plan ready?", ["Looks good", "Needs changes"]), 2)

    def test_blocks_yes_no(self):
        self.assertEqual(ask("Add tests for the parser?", ["Yes (Recommended)", "No"]), 2)
        self.assertEqual(ask("Use pnpm here?", ["Use pnpm", "Cancel"]), 2)

    def test_allows_real_choice(self):
        self.assertEqual(ask("Which store backs the cache?", ["SQLite (Recommended)", "Redis", "In memory"]), 0)

    def test_allows_consent_for_outward_actions(self):
        self.assertEqual(ask("Push feat/x to origin? It starts billed CI.", ["Push", "Keep local"]), 0)
        self.assertEqual(ask("Should I proceed?", ["Delete the 4 stale branches", "Keep them"]), 0)

    def test_multi_select_skips_option_test(self):
        self.assertEqual(ask("Which checks to add?", ["Lint", "None"], multi=True), 0)

    def test_off_and_warn(self):
        self.assertEqual(ask("Should I proceed?", ["Yes", "No"], mode=""), 0)
        self.assertEqual(ask("Should I proceed?", ["Yes", "No"], mode="warn"), 0)

    def test_ignores_other_tools(self):
        self.assertEqual(ask("Should I proceed?", ["Yes", "No"], tool="Bash"), 0)


if __name__ == "__main__":
    unittest.main()
