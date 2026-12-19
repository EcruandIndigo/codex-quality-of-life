"""Read the packaged workflows and test using disposable local state only."""
from html.parser import HTMLParser
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = spec_from_file_location("qol_timer", ROOT / "scripts/timing.py")
TIMER = module_from_spec(SPEC)
SPEC.loader.exec_module(TIMER)


class Bundle(unittest.TestCase):
    def test_skill_entry_and_all_modules(self):
        self.assertEqual(list(ROOT.rglob("SKILL.md")), [ROOT / "SKILL.md"])
        self.assertEqual({p.stem for p in (ROOT / "references").glob("*.md")}, {
            "timing", "desktop", "explanation", "visualization", "plan", "statusline", "companions"})
        for p in ROOT.rglob("*.md"):
            for target in re.findall(r"\]\(([^() ]+)\)", p.read_text()):
                if not target.startswith(("https://", "#")):
                    self.assertTrue((p.parent / target).is_file(), (p, target))

    def test_export_excludes_state(self):
        for p in ROOT.rglob("*"):
            if p.is_file():
                self.assertNotIn(p.suffix, {".db", ".sqlite", ".sqlite3", ".pyc"})
                self.assertNotEqual(p.name, ".env")

    def test_timer_isolated_default_path_and_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            env = dict(os.environ, XDG_STATE_HOME=directory)
            script = str(ROOT / "scripts/timing.py")
            def run(*args):
                out = subprocess.check_output([sys.executable, "-B", script, *args], env=env, text=True)
                return json.loads(out)
            ident = ["--id", "verification:sample"]
            self.assertEqual(run("start", *ident, "--kind", "skill", "--size", "small", "--minutes", "1")["state"], "running")
            self.assertTrue((Path(directory) / "codex-quality-of-life/timings.sqlite3").is_file())
            for command, expected in [("pause", "paused"), ("resume", "running"), ("complete", "completed"), ("status", "completed")]:
                self.assertEqual(run(command, *ident)["state"], expected)

    def test_calibration_learns_and_excludes_scope_change(self):
        with tempfile.TemporaryDirectory() as directory:
            t = 1700000000
            ledger = TIMER.Ledger(Path(directory) / "timing.db", lambda: t)
            for ix in range(3):
                ledger.start(f"sample:{ix}", "proof", "small", 60)
                t += 120
                ledger.finish(f"sample:{ix}")
            forecast = ledger.start("sample:active", "proof", "small", 60)
            self.assertEqual(forecast["comparable_samples"], 3)
            self.assertEqual(forecast["remaining_seconds"], 120)
            ledger.checkpoint("sample:active", 60, scope_changed=True)
            t += 30
            self.assertFalse(ledger.finish("sample:active")["calibration_eligible"])
            self.assertEqual(ledger.start("sample:next", "proof", "small", 60)["comparable_samples"], 3)

    def test_visual_structure_and_javascript_interaction(self):
        html = (ROOT / "assets/comparison.html").read_text()
        self.assertIn("connect-src 'none'", html)
        self.assertIn("JavaScript is off", html)
        class IDs(HTMLParser):
            def __init__(self):
                super().__init__()
                self.values = set()
            def handle_starttag(self, tag, attrs):
                if ident := dict(attrs).get("id"):
                    self.values.add(ident)
        ids = IDs()
        ids.feed(html)
        script = re.search(r"<script>([\s\S]+)</script>", html).group(1)
        for ident in re.findall(r'getElementById\("([^"]+)"\)', script):
            self.assertIn(ident, ids.values)
        if shutil.which("node") is None:
            self.skipTest("Node not available for JavaScript smoke")
        harness = '''
const assert = require("node:assert/strict");
let handler;
const e = { minutes: { valueAsNumber: 45, disabled: true,
  addEventListener(name, fn) { assert.equal(name, "input"); handler = fn; } },
  "value-b": {}, "meter-b": {}, difference: {} };
globalThis.document = { getElementById: name => e[name] };
'''
        checks = '''
assert.equal(e.minutes.disabled, false);
assert.equal(e.difference.textContent, "Option B is 15 minutes shorter.");
e.minutes.valueAsNumber = 60; handler();
assert.equal(e.difference.textContent, "Both estimates are equal.");
e.minutes.valueAsNumber = 61; handler();
assert.equal(e["value-b"].textContent, "61");
assert.equal(e["meter-b"].value, 61);
assert.equal(e.difference.textContent, "Option B is 1 minute longer.");
'''
        subprocess.run(["node", "-"], input=harness + script + checks, text=True, check=True)


if __name__ == "__main__":
    unittest.main()
