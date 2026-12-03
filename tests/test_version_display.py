#!/usr/bin/env python3
"""Regression checks for the Eazy 5.3.0 rev.22 version label."""
import os
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EAZY = ROOT / "eazy"


def shell_function(name):
    source = EAZY.read_text(encoding="utf-8")
    match = re.search(rf"(?ms)^{re.escape(name)}\(\) \{{\n.*?^\}}", source)
    if match is None:
        raise AssertionError(f"function {name} was not found in eazy")
    return match.group(0)


class VersionDisplayTests(unittest.TestCase):
    def test_command_line_reports_rev22(self):
        result = subprocess.run(["bash", str(EAZY), "--version"], capture_output=True, text=True, check=True)
        self.assertIn("eazy 5.3.0 rev.22", result.stdout)

    def test_help_reports_rev22(self):
        result = subprocess.run(["bash", str(EAZY), "--help"], capture_output=True, text=True, check=True)
        self.assertIn("eazy 5.3.0 rev.22", result.stdout)

    def test_footer_keeps_focused_path_and_includes_version(self):
        script = """eazy_sync_cursor() { :; }
eazy_path_from_row() { printf '%s\\n' '/tmp/focused-item'; }
""" + shell_function("eazy_focus_update") + "\neazy_focus_update 1 item\n"
        env = os.environ.copy()
        env.update(EAZY_VERSION_LABEL="eazy 5.3.0 rev.22", EAZY_VERBOSE="0")
        result = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True, check=True)
        self.assertIn("eazy 5.3.0 rev.22", result.stdout)
        self.assertIn("/tmp/focused-item", result.stdout)

    def test_old_fzf_preview_fallback_includes_version(self):
        script = """eazy_sync_cursor() { :; }
eazy_preview() { printf 'focused preview\\n'; }
""" + shell_function("eazy_focus_preview") + "\neazy_focus_preview 1 item\n"
        env = os.environ.copy()
        env["EAZY_VERSION_LABEL"] = "eazy 5.3.0 rev.22"
        result = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True, check=True)
        self.assertIn("eazy 5.3.0 rev.22", result.stdout)
        self.assertIn("focused preview", result.stdout)

    def test_local_distribution_metadata_identifies_rev22(self):
        self.assertIn('EAZY_REVISION="22"', EAZY.read_text(encoding="utf-8"))
        self.assertIn("REVISION = 22", (ROOT / "Makefile").read_text(encoding="utf-8"))
        self.assertIn("REVISION = 22", (ROOT / "eazy-win.py").read_text(encoding="utf-8"))
        self.assertIn("rev.22", (ROOT / "full.c").read_text(encoding="utf-8"))
        for path in [
            "eazy.1",
            "docs/eazy-help-5.3.0.txt",
            "docs/eazy-help-5.3.0.html",
            "CHANGELOG.md",
            "README.md",
        ]:
            with self.subTest(path=path):
                self.assertIn("rev.22", (ROOT / path).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
