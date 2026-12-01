#!/usr/bin/env python3
"""Regressão isolada para listas temporárias armazenadas em tabelas SQLite."""
from __future__ import annotations

import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEXER = ROOT / "eazy-index.py"


class SQLiteTempListsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="eazy-lists-test-")
        self.root = Path(self.temp.name)
        self.db = self.root / "index.sqlite3"
        self.legacy = self.root / "legacy"
        self.legacy.mkdir()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def run_indexer(self, *args: str, data: bytes = b"", ok: bool = True) -> subprocess.CompletedProcess:
        result = subprocess.run(
            [sys.executable, str(INDEXER), "--db", str(self.db), *args],
            input=data,
            capture_output=True,
        )
        if ok and result.returncode != 0:
            self.fail(result.stderr.decode("utf-8", "replace"))
        return result

    def test_create_append_remove_replace_clear_and_export(self) -> None:
        self.run_indexer("--list-init", "--legacy-dir", str(self.legacy))
        self.run_indexer("--list-create", "Favorites")
        path_a = "/mnt/media/ação vídeo.mkv".encode()
        path_b = b"/mnt/media/another file.mp4"
        appended = self.run_indexer("--list-append0", "Favorites", data=path_a + b"\0" + path_b + b"\0" + path_a + b"\0")
        self.assertEqual(appended.stdout, b"2\n")
        self.assertEqual(self.run_indexer("--list-count", "Favorites").stdout, b"2\n")
        self.assertEqual(self.run_indexer("--list-export", "Favorites").stdout, path_a + b"\n" + path_b + b"\n")

        removed = self.run_indexer("--list-remove0", "Favorites", data=path_a + b"\0")
        self.assertEqual(removed.stdout, b"1\n")
        self.assertEqual(self.run_indexer("--list-export", "Favorites").stdout, path_b + b"\n")

        # A restauração substitutiva preserva ordem e duplicatas como registradas.
        self.run_indexer("--list-replace0", "Favorites", data=path_b + b"\0" + path_a + b"\0" + path_b + b"\0")
        self.assertEqual(self.run_indexer("--list-export", "Favorites").stdout, path_b + b"\n" + path_a + b"\n" + path_b + b"\n")
        self.assertEqual(self.run_indexer("--list-clear", "Favorites").stdout, b"3\n")
        self.assertEqual(self.run_indexer("--list-count", "Favorites").stdout, b"0\n")

        raw = self.run_indexer("--list-menu0").stdout
        entries = raw.split(b"\0")[:-1]
        pairs = list(zip(entries[::2], entries[1::2]))
        self.assertIn((b"temp_playlist_1", b"0"), pairs)
        self.assertIn((b"Favorites", b"0"), pairs)

        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_reserved_identifiers_and_unknown_lists_are_rejected(self) -> None:
        self.run_indexer("--list-init", "--legacy-dir", str(self.legacy))
        rejected = self.run_indexer("--list-create", "sqlite_sequence", ok=False)
        self.assertIn(b"reservado", rejected.stderr)
        rejected = self.run_indexer("--list-append0", "not-a-list", data=b"/x\0", ok=False)
        self.assertIn("não está registrada".encode(), rejected.stderr)

    def test_legacy_files_are_not_silently_imported_or_modified(self) -> None:
        legacy_file = self.legacy / "temp_playlist_custom_ArquivoAntigo"
        original = b"/keep/this\n"
        legacy_file.write_bytes(original)
        result = self.run_indexer("--list-init", "--legacy-dir", str(self.legacy), ok=False)
        self.assertIn(b"migrate_eazy_lists.py --apply", result.stderr)
        self.assertEqual(legacy_file.read_bytes(), original)

    def test_drop_removes_only_app_created_custom_list(self) -> None:
        self.run_indexer("--list-init", "--legacy-dir", str(self.legacy))
        self.run_indexer("--list-create", "Favorites")
        self.run_indexer("--list-create", "Other list")
        media = self.root / "media.mkv"
        media.write_bytes(b"keep media")
        path = str(media).encode() + b"\0"
        self.run_indexer("--list-append0", "Favorites", data=path)
        self.run_indexer("--list-append0", "Other list", data=path)

        dropped = self.run_indexer("--list-drop", "Favorites")
        self.assertEqual(dropped.stdout, b"1\n")
        self.assertTrue(media.is_file(), "dropping a list must never delete its media files")
        missing = self.run_indexer("--list-count", "Favorites", ok=False)
        self.assertIn("não está registrada".encode(), missing.stderr)
        self.assertEqual(self.run_indexer("--list-export", "Other list").stdout, path.rstrip(b"\0") + b"\n")

    def test_drop_protects_fixed_queues_and_allows_internal_last_search_to_recreate(self) -> None:
        self.run_indexer("--list-init", "--legacy-dir", str(self.legacy))
        fixed = self.run_indexer("--list-drop", "temp_playlist_1", ok=False)
        self.assertIn(b"filas fixas n\xc3\xa3o podem ser exclu\xc3\xaddas", fixed.stderr)
        self.assertEqual(self.run_indexer("--list-count", "temp_playlist_1").stdout, b"0\n")

        self.run_indexer("--list-last-search-replace0", data=b"/tmp/old-result\0")
        self.assertEqual(self.run_indexer("--list-drop", "eazy_internal_last_search").stdout, b"1\n")
        self.run_indexer("--list-last-search-replace0", data=b"/tmp/new-result\0")
        self.assertEqual(self.run_indexer("--list-export", "eazy_internal_last_search").stdout, b"/tmp/new-result\n")

    def test_drop_refuses_legacy_source_and_preserves_it(self) -> None:
        self.run_indexer("--list-init", "--legacy-dir", str(self.legacy))
        source = self.legacy / "temp_playlist_custom_LegacyList"
        original = b"/legacy/media.mkv\n"
        source.write_bytes(original)
        self.run_indexer("--list-create", "LegacyList")
        with sqlite3.connect(self.db) as db:
            db.execute(
                "UPDATE eazy_list_migrations SET source_file=? WHERE table_name=?",
                (str(source), "LegacyList"),
            )
        dropped = self.run_indexer("--list-drop", "LegacyList", ok=False)
        self.assertIn(b"arquivo legado", dropped.stderr)
        self.assertEqual(source.read_bytes(), original)
        self.assertEqual(self.run_indexer("--list-count", "LegacyList").stdout, b"0\n")


if __name__ == "__main__":
    unittest.main(verbosity=2)
