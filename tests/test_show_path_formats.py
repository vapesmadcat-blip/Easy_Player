#!/usr/bin/env python3
"""Regression tests for the Unix and Windows paths shown by “Mostrar caminho”."""
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EAZY = ROOT / "eazy"


def shell_function(name: str) -> str:
    source = EAZY.read_text(encoding="utf-8")
    match = re.search(rf"(?ms)^{re.escape(name)}\(\) \{{\n.*?^\}}", source)
    if match is None:
        raise AssertionError(f"function {name} was not found in eazy")
    return match.group(0)


class ShowPathFormatsTests(unittest.TestCase):
    def run_bash(self, script: str, *, path: str | None = None, env=None) -> subprocess.CompletedProcess:
        child_env = os.environ.copy()
        if env:
            child_env.update(env)
        if path is not None:
            child_env["PATH"] = path
        return subprocess.run(
            ["/bin/bash", "-c", script], env=child_env, capture_output=True, text=True, check=True
        )

    def test_fallback_converts_mnt_drive_paths_and_drive_root(self):
        with tempfile.TemporaryDirectory() as empty_path:
            helper = shell_function("eazy_path_to_windows")
            script = helper + "\nprintf '%s\\n' \"$(eazy_path_to_windows '/mnt/c/Users/Jim/Film test.mkv')\"\nprintf '%s\\n' \"$(eazy_path_to_windows '/mnt/d')\"\n"
            result = self.run_bash(script, path=empty_path)
        self.assertEqual(result.stdout.splitlines(), [r"C:\Users\Jim\Film test.mkv", "D:" + chr(92)])

    def test_prefers_wslpath_when_available(self):
        helper = shell_function("eazy_path_to_windows")
        script = "wslpath() { printf 'C:\\\\Users\\\\Jim\\\\Film.mkv\\n'; }\n" + helper
        script += "\neazy_path_to_windows '/mnt/c/Users/Jim/Film.mkv'\n"
        result = self.run_bash(script)
        self.assertEqual(result.stdout.strip(), r"C:\Users\Jim\Film.mkv")

    def test_show_path_dialog_contains_unix_and_windows_values(self):
        helper = shell_function("eazy_path_to_windows")
        action = shell_function("eazy_abrir_arquivo_enter")
        with tempfile.TemporaryDirectory() as temporary:
            capture = Path(temporary) / "dialog.txt"
            script = f"""caminho_absoluto() {{ printf '%s' "$1"; }}
eh_playlist_m3u() {{ return 1; }}
whiptail() {{
    if [[ " $* " == *" --menu "* ]]; then printf '3' >&2; return 0; fi
    printf '%s' "$4" > "$PATH_DIALOG_CAPTURE"
}}
""" + helper + "\n" + action + "\neazy_abrir_arquivo_enter '/mnt/c/Media/scene.mp4'\n"
            self.run_bash(script, env={"PATH_DIALOG_CAPTURE": str(capture)})
            message = capture.read_text(encoding="utf-8")
        self.assertIn("Formato Unix/Linux:\n/mnt/c/Media/scene.mp4", message)
        self.assertIn("Formato Windows:\nC:\\Media\\scene.mp4", message)

    def test_non_windows_linux_path_has_clear_windows_field(self):
        with tempfile.TemporaryDirectory() as empty_path:
            helper = shell_function("eazy_path_to_windows")
            result = self.run_bash(helper + "\neazy_path_to_windows '/home/jim/video.mp4'\n", path=empty_path)
        self.assertEqual(result.stdout.strip(), "Indisponível (fora de uma unidade Windows montada)")


if __name__ == "__main__":
    unittest.main()
