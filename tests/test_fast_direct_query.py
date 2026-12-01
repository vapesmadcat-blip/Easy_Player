#!/usr/bin/env python3
"""Regressions for index-backed direct-child queries on large catalogs."""
from __future__ import annotations

import importlib.util
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEXER = ROOT / "eazy-index.py"
SPEC = importlib.util.spec_from_file_location("eazy_index", INDEXER)
assert SPEC is not None and SPEC.loader is not None
INDEXER_MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(INDEXER_MODULE)


class FastDirectQueryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="eazy-fast-query-")
        self.root = Path(self.temp.name)
        self.db_path = self.root / "index.sqlite3"
        self.db = INDEXER_MODULE.db_open(str(self.db_path))

    def tearDown(self) -> None:
        self.db.close()
        self.temp.cleanup()

    def test_scope_probe_uses_parent_and_path_indexes_not_catalog_scan(self) -> None:
        target = str(self.root / "target")
        rows = [
            (f"/synthetic/dir-{number}/file-{item}.mkv", f"file-{item}.mkv", f"/synthetic/dir-{number}")
            for number in range(150)
            for item in range(20)
        ]
        self.db.executemany("INSERT INTO files(path,name,parent) VALUES(?,?,?)", rows)
        self.db.commit()

        self.assertFalse(INDEXER_MODULE.direct_scope_has_indexed_rows(self.db, target))
        plan = self.db.execute(
            "EXPLAIN QUERY PLAN SELECT 1 FROM files WHERE (path=? OR parent=?) LIMIT 1",
            (target, target),
        ).fetchall()
        plan_text = " ".join(row[3] for row in plan)
        self.assertIn("idx_files_parent", plan_text)
        self.assertNotIn("SCAN FILES", plan_text.upper())

        child = f"{target}/song.mp3"
        self.db.execute("INSERT INTO files(path,name,parent) VALUES(?,?,?)", (child, "song.mp3", target))
        self.db.commit()
        self.assertTrue(INDEXER_MODULE.direct_scope_has_indexed_rows(self.db, target))

    def test_excluded_child_does_not_count_as_an_indexed_direct_result(self) -> None:
        target = str(self.root / "target")
        excluded = f"{target}/private"
        self.db.execute(
            "INSERT INTO files(path,name,parent) VALUES(?,?,?)",
            (excluded, "private", target),
        )
        self.db.commit()
        self.assertFalse(
            INDEXER_MODULE.direct_scope_has_indexed_rows(
                self.db, target, excluded, excluded.rstrip("/") + "/"
            )
        )

    def test_empty_existing_directory_is_success_and_missing_path_is_unavailable(self) -> None:
        empty = self.root / "empty"
        empty.mkdir()
        command = [
            sys.executable,
            str(INDEXER),
            "--db",
            str(self.db_path),
            "--query",
            "--root",
            str(empty),
            "--direct",
            "--include-dirs",
            "--ext",
            "TODAS",
        ]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        command[command.index("--root") + 1] = str(self.root / "missing")
        missing = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(missing.returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
