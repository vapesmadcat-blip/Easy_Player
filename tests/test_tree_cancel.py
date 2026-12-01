#!/usr/bin/env python3
"""Regression tests for cancelling the directory tree while it is being scanned."""
import fcntl
import os
import pty
import re
import select
import struct
import subprocess
import tempfile
import termios
import textwrap
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "eazy").read_text(encoding="utf-8")


def top_level_function(name: str) -> str:
    match = re.search(rf"(?ms)^{re.escape(name)}\(\) \{{\n.*?^\}}", SOURCE)
    if match is None:
        raise AssertionError(f"Bash function {name} was not found")
    return match.group(0)


def tree_nav_harness() -> str:
    start = SOURCE.index("_eazy_tree_nav() {")
    end = SOURCE.index("\neazy_navegar_para_dir_arvore() {", start)
    nav = SOURCE[start:end]
    child = re.search(r"(?ms)^    _eazy_tree_children\(\) \{\n.*?^    \}", nav)
    if child is None:
        raise AssertionError("nested tree scanner was not found")
    nav = nav[: child.start()] + textwrap.dedent(child.group(0)) + "\n" + nav[child.end() :]
    return "\n".join(
        [
            top_level_function("_eazy_tree_sort_paths"),
            top_level_function("_eazy_tree_build_worker"),
            "eazy_verbose_box_event() { :; }",
            "MODO_ATUAL=tamanho",
            nav,
            'EAZY_TREE_SELECTED=""; _eazy_tree_nav "$TREE_ROOT"; rc=$?; printf "\\nTREE_EXIT=%s:%s\\n" "$rc" "$EAZY_TREE_SELECTED"',
        ]
    )


class TreeCancelTests(unittest.TestCase):
    def test_escape_interrupts_a_slow_scan_and_returns_promptly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "root"
            root.mkdir()
            for i in range(14):
                (root / f"directory-{i:02d}").mkdir()

            fake_bin = Path(tmp) / "bin"
            fake_bin.mkdir()
            fake_stat = fake_bin / "stat"
            stat_marker = Path(tmp) / "stat-started"
            fake_stat.write_text(
                "#!/bin/sh\nprintf x >> \"$STAT_MARKER\"\nsleep 0.2\nexec /usr/bin/stat \"$@\"\n",
                encoding="utf-8",
            )
            fake_stat.chmod(0o755)
            script = tree_nav_harness()
            env = os.environ.copy()
            env.update(
                TREE_ROOT=str(root),
                STAT_MARKER=str(stat_marker),
                PATH=f"{fake_bin}:/usr/bin:/bin",
                TERM="xterm-256color",
            )

            pid, master = pty.fork()
            if pid == 0:
                os.execvpe("bash", ["bash", "-c", script], env)

            fcntl.ioctl(master, termios.TIOCSWINSZ, struct.pack("HHHH", 30, 100, 0, 0))
            output = bytearray()
            try:
                deadline = time.monotonic() + 4
                while (b"Lendo diret" not in output or not stat_marker.exists()) and time.monotonic() < deadline:
                    ready, _, _ = select.select([master], [], [], 0.1)
                    if ready:
                        try:
                            output.extend(os.read(master, 8192))
                        except OSError:
                            break
                    finished, _ = os.waitpid(pid, os.WNOHANG)
                    if finished:
                        self.fail("tree process exited before displaying its loading/cancel state")

                self.assertIn(b"Lendo diret", output, "loading panel was never displayed")
                started = time.monotonic()
                os.write(master, b"\x1b")
                deadline = started + 2
                finished = 0
                while not finished and time.monotonic() < deadline:
                    ready, _, _ = select.select([master], [], [], 0.05)
                    if ready:
                        try:
                            output.extend(os.read(master, 8192))
                        except OSError:
                            pass
                    finished, _ = os.waitpid(pid, os.WNOHANG)
                elapsed = time.monotonic() - started
                self.assertTrue(finished, "Esc did not stop the scan promptly")
                self.assertLess(elapsed, 2.0)
                self.assertIn(b"TREE_EXIT=", output)
            finally:
                try:
                    os.close(master)
                except OSError:
                    pass
                try:
                    os.kill(pid, 9)
                except ProcessLookupError:
                    pass
                try:
                    os.waitpid(pid, 0)
                except ChildProcessError:
                    pass

    def test_completed_worker_loads_tree_items_for_navigation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "root"
            root.mkdir()
            child = root / "alpha"
            child.mkdir()
            env = os.environ.copy()
            env.update(TREE_ROOT=str(root), TERM="xterm-256color")
            script = tree_nav_harness()
            pid, master = pty.fork()
            if pid == 0:
                os.execvpe("bash", ["bash", "-c", script], env)

            fcntl.ioctl(master, termios.TIOCSWINSZ, struct.pack("HHHH", 30, 100, 0, 0))
            output = bytearray()
            try:
                deadline = time.monotonic() + 3
                while b"alpha/" not in output and time.monotonic() < deadline:
                    ready, _, _ = select.select([master], [], [], 0.1)
                    if ready:
                        try:
                            output.extend(os.read(master, 8192))
                        except OSError:
                            break
                    finished, _ = os.waitpid(pid, os.WNOHANG)
                    if finished:
                        self.fail("tree process exited before displaying the scanned child")
                self.assertIn(b"alpha/", output, "successful background scan did not load its tree rows")
                os.write(master, b"\x1b[B\r")
                deadline = time.monotonic() + 2
                finished = 0
                while not finished and time.monotonic() < deadline:
                    ready, _, _ = select.select([master], [], [], 0.05)
                    if ready:
                        try:
                            output.extend(os.read(master, 8192))
                        except OSError:
                            pass
                    finished, _ = os.waitpid(pid, os.WNOHANG)
                self.assertTrue(finished, "navigating a completed tree did not return")
                self.assertIn(b"TREE_EXIT=0:", output)
                self.assertIn(os.fsencode(str(child.resolve())), output)
            finally:
                try:
                    os.close(master)
                except OSError:
                    pass
                try:
                    os.kill(pid, 9)
                except ProcessLookupError:
                    pass
                try:
                    os.waitpid(pid, 0)
                except ChildProcessError:
                    pass

    def test_scan_is_isolated_and_loading_state_mentions_escape(self):
        start = SOURCE.index("_eazy_tree_nav() {")
        end = SOURCE.index("\neazy_navegar_para_dir_arvore() {", start)
        nav = SOURCE[start:end]
        self.assertIn("exec setsid bash -c", nav)
        self.assertIn('kill -TERM -- "-$build_pid"', nav)
        self.assertIn("Lendo diretórios... Esc cancela imediatamente", nav)
        self.assertIn('IFS= read -r -s -N 1 -t 0.1 key </dev/tty', nav)


if __name__ == "__main__":
    unittest.main()
