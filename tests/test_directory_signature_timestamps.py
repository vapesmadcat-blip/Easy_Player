#!/usr/bin/env python3
"""Regressions for timestamp/count guards around shallow directory MD5 signatures."""
from __future__ import annotations

import importlib.util
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
INDEXER_PATH = ROOT / "eazy-index.py"
SPEC = importlib.util.spec_from_file_location("eazy_index_timestamp_test", INDEXER_PATH)
assert SPEC and SPEC.loader
indexer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(indexer)


class DirectorySignatureTimestampTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="eazy-signature-time-")
        self.root = Path(self.temp.name)
        self.tree = self.root / "tree"
        self.tree.mkdir()
        self.db = indexer.db_open(str(self.root / "index.sqlite3"))

    def tearDown(self) -> None:
        self.db.close()
        self.temp.cleanup()

    def scan(self):
        return indexer.scan_tree(self.db, str(self.tree))

    def test_unchanged_tree_with_same_counts_skips_signature_hashing(self) -> None:
        child = self.tree / "subdir"
        child.mkdir()
        (child / "item.txt").write_text("original", encoding="utf-8")
        first = self.scan()
        self.assertEqual(first["updated_signatures"], 2)
        rows = self.db.execute(
            "SELECT path,scanned_at_ns FROM directory_signatures ORDER BY path"
        ).fetchall()
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(stamp > 0 for _path, stamp in rows))

        with mock.patch.object(
            indexer, "_finish_directory_signature", wraps=indexer._finish_directory_signature
        ) as finish:
            second = self.scan()
        finish.assert_not_called()
        self.assertEqual(second["updated_signatures"], 0)
        self.assertEqual(second["unchanged_directories"], 2)

    def test_modified_file_newer_than_signature_rebuilds_its_directory_hash(self) -> None:
        item = self.tree / "item.txt"
        item.write_text("before", encoding="utf-8")
        self.scan()
        item.write_text("after with more bytes", encoding="utf-8")
        result = self.scan()
        self.assertEqual(result["updated_signatures"], 1)
        indexed = self.db.execute("SELECT size FROM files WHERE path=?", (str(item),)).fetchone()
        self.assertEqual(indexed[0], item.stat().st_size)

    def test_new_file_with_old_preserved_mtime_is_detected_by_count_and_parent_time(self) -> None:
        existing = self.tree / "old.txt"
        existing.write_text("old", encoding="utf-8")
        self.scan()
        cutoff = self.db.execute(
            "SELECT scanned_at_ns FROM directory_signatures WHERE path=?", (str(self.tree),)
        ).fetchone()[0]
        new_item = self.tree / "copied-with-preserved-date.txt"
        new_item.write_text("new", encoding="utf-8")
        old_ns = max(1, cutoff - 10_000_000_000)
        new_item.touch()
        import os
        os.utime(new_item, ns=(old_ns, old_ns))

        result = self.scan()
        self.assertEqual(result["updated_signatures"], 1)
        self.assertIsNotNone(self.db.execute("SELECT 1 FROM files WHERE path=?", (str(new_item),)).fetchone())

    def test_rename_with_same_file_count_is_detected_and_marks_removed_path(self) -> None:
        old_item = self.tree / "old-name.txt"
        old_item.write_text("same content", encoding="utf-8")
        self.scan()
        new_item = self.tree / "new-name.txt"
        old_item.rename(new_item)
        result = self.scan()
        self.assertEqual(result["updated_signatures"], 1)
        old_row = self.db.execute("SELECT deleted FROM files WHERE path=?", (str(old_item),)).fetchone()
        new_row = self.db.execute("SELECT deleted FROM files WHERE path=?", (str(new_item),)).fetchone()
        self.assertEqual(old_row[0], 1)
        self.assertEqual(new_row[0], 0)

    def test_nested_file_change_updates_only_the_child_directory_signature(self) -> None:
        child = self.tree / "nested"
        child.mkdir()
        item = child / "item.txt"
        item.write_text("before", encoding="utf-8")
        self.scan()
        item.write_text("after nested modification", encoding="utf-8")

        result = self.scan()
        self.assertEqual(result["updated_signatures"], 1)
        self.assertEqual(
            self.db.execute("SELECT size FROM files WHERE path=?", (str(item),)).fetchone()[0],
            item.stat().st_size,
        )

    def test_unchanged_sync_directory_skips_signature_hashing(self) -> None:
        item = self.tree / "item.txt"
        item.write_text("unchanged", encoding="utf-8")
        first = indexer.sync_directory(self.db, str(self.tree))
        self.assertEqual(first["changed"], 2)

        with mock.patch.object(
            indexer, "_finish_directory_signature", wraps=indexer._finish_directory_signature
        ) as finish:
            second = indexer.sync_directory(self.db, str(self.tree))
        finish.assert_not_called()
        self.assertEqual(second["changed"], 0)

    def test_existing_database_gets_nanosecond_cutoff_column(self) -> None:
        legacy_path = self.root / "legacy.sqlite3"
        legacy_schema = indexer.SCHEMA.replace(
            ",\n    scanned_at_ns INTEGER NOT NULL DEFAULT 0", ""
        )
        legacy = sqlite3.connect(legacy_path)
        legacy.executescript(legacy_schema)
        legacy.execute("PRAGMA user_version=1")
        legacy.commit()
        legacy.close()

        migrated = indexer.db_open(str(legacy_path))
        try:
            columns = {row[1] for row in migrated.execute("PRAGMA table_info(directory_signatures)")}
            self.assertIn("scanned_at_ns", columns)
            self.assertEqual(migrated.execute("PRAGMA user_version").fetchone()[0], 2)
        finally:
            migrated.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
