#!/usr/bin/env python3
"""Regressões do modo rápido que não inicializa filas/listas SQL."""
from __future__ import annotations

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EAZY = ROOT / "eazy"
SOURCE = EAZY.read_text(encoding="utf-8")


def shell_function(name: str) -> str:
    match = re.search(rf"(?ms)^{re.escape(name)}\(\) \{{\n.*?^\}}", SOURCE)
    if match is None:
        raise AssertionError(f"function {name} was not found in eazy")
    return match.group(0)


class NoListsModeTests(unittest.TestCase):
    def test_argument_is_accepted_and_help_explains_mode(self):
        result = subprocess.run(
            ["bash", str(EAZY), "--no-lists", "--help"],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("--no-lists", result.stdout)
        self.assertIn("filas e listas SQL", result.stdout)

    def test_bootstrap_skips_sql_and_creates_only_empty_session_snapshots(self):
        with tempfile.TemporaryDirectory(prefix="eazy-no-lists-") as tmp:
            root = Path(tmp)
            marker = root / "indexer-called"
            script = "\n".join(
                [
                    "declare -gA EAZY_SQL_LIST_VIEW_TABLE=()",
                    "eazy_sql_list_indexer() { printf called >> \"$EAZY_NO_LISTS_MARKER\"; return 90; }",
                    "eazy_sql_list_view_path() { printf called >> \"$EAZY_NO_LISTS_MARKER\"; return 91; }",
                    "eazy_startup_notice() { :; }",
                    shell_function("eazy_sql_lists_bootstrap"),
                    f"EAZY_TMP_DIR={str(root)!r}",
                    "EAZY_NO_LISTS=1",
                    "EAZY_IGNORE=0",
                    "EAZY_SQL_LISTS_READY=0",
                    'EAZY_SQL_LISTS_ERROR=""',
                    'EAZY_SQL_VIEW_DIR=""',
                    "eazy_sql_lists_bootstrap",
                    '[[ "$EAZY_SQL_LISTS_READY" == 0 ]]',
                    '[[ "$EAZY_SQL_LISTS_ERROR" == *--no-lists* ]]',
                    '[[ -f "$PLAYLIST_1" && -f "$PLAYLIST_2" && -f "$PLAYLIST_3" ]]',
                    '[[ ! -s "$PLAYLIST_1" && ! -s "$PLAYLIST_2" && ! -s "$PLAYLIST_3" ]]',
                    'printf "%s\\n" "$PLAYLIST_1" "$PLAYLIST_2" "$PLAYLIST_3"',
                ]
            )
            env = os.environ.copy()
            env["EAZY_NO_LISTS_MARKER"] = str(marker)
            result = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(marker.exists(), "SQL list indexer/view builder ran in --no-lists mode")
            paths = [Path(line) for line in result.stdout.splitlines()]
            self.assertEqual(len(paths), 3)
            self.assertTrue(all(path.parent == root and path.stat().st_size == 0 for path in paths))

    def test_no_lists_keeps_persistent_selection_without_initializing_queues(self):
        with tempfile.TemporaryDirectory(prefix="eazy-no-lists-selection-") as tmp:
            marker = Path(tmp) / "indexer-called"
            match = re.search(r"(?ms)^# A seleção SQLite não depende.*?(?=^FILA_ATUAL=)", SOURCE)
            self.assertIsNotNone(match, "selection setup should remain separate from list bootstrap")
            script = "\n".join(
                [
                    "eazy_sql_list_indexer() { printf called >> \"$EAZY_NO_LISTS_MARKER\"; }",
                    match.group(0),
                    'printf "%s\\n" "$EAZY_SQL_SELECTION"',
                ]
            )
            env = os.environ.copy()
            env.update(
                EAZY_NO_LISTS_MARKER=str(marker),
                EAZY_SELECTION_LEGACY_FILE="/legacy/selected_paths",
                EAZY_SQL_LISTS_READY="0",
                EAZY_NO_LISTS="1",
                EAZY_UNSELECT="0",
                EAZY_SQL_SELECTION="0",
            )
            result = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "1")
            self.assertFalse(marker.exists(), "selection setup must not initialize SQL queues")

    def test_no_lists_does_not_save_last_search(self):
        with tempfile.TemporaryDirectory(prefix="eazy-no-lists-search-") as tmp:
            marker = Path(tmp) / "indexer-called"
            script = "\n".join(
                [
                    "eazy_sql_list_indexer() { printf called >> \"$EAZY_NO_LISTS_MARKER\"; return 90; }",
                    shell_function("eazy_sql_list_save_last_search"),
                    "EAZY_NO_LISTS=1",
                    "EAZY_IGNORE=0",
                    "EAZY_SQL_LISTS_READY=1",
                    'eazy_sql_list_save_last_search "/nonexistent/search-results"',
                ]
            )
            env = os.environ.copy()
            env["EAZY_NO_LISTS_MARKER"] = str(marker)
            result = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(marker.exists(), "last-search SQL write ran in --no-lists mode")

    def test_ctrlp_and_insert_actions_use_the_disabled_lists_guard(self):
        ctrlp = shell_function("eazy_menu_listas_ctrlp")
        self.assertIn("eazy_sql_lists_require || return 1", ctrlp)
        self.assertIn("eazy_sql_lists_require || continue", SOURCE)

    def test_list_actions_explain_that_no_lists_were_loaded(self):
        with tempfile.TemporaryDirectory(prefix="eazy-no-lists-message-") as tmp:
            message_file = Path(tmp) / "message.txt"
            script = "\n".join(
                [
                    "whiptail() { printf '%s\\n' \"$*\" > \"$EAZY_NO_LISTS_MESSAGE\"; return 0; }",
                    shell_function("eazy_sql_lists_require"),
                    "EAZY_NO_LISTS=1",
                    "EAZY_IGNORE=0",
                    "EAZY_SQL_LISTS_READY=0",
                    "eazy_sql_lists_require; rc=$?",
                    '[[ "$rc" == 1 ]]',
                ]
            )
            env = os.environ.copy()
            env["EAZY_NO_LISTS_MESSAGE"] = str(message_file)
            result = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("--no-lists", message_file.read_text(encoding="utf-8"))
            self.assertIn("Ctrl+P", message_file.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
