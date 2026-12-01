#!/usr/bin/env python3
"""Regression tests for the tree-local sort modes."""
import os
import re
import shlex
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EAZY = ROOT / "eazy"
SOURCE = EAZY.read_text(encoding="utf-8")


def source_function(name):
    match = re.search(rf"(?ms)^{re.escape(name)}\(\) \{{\n.*?^\}}", SOURCE)
    if match is None:
        raise AssertionError(f"function {name} was not found")
    return match.group(0)


def sorted_paths(mode, paths):
    function = source_function("_eazy_tree_sort_paths")
    command = function + "\n_eazy_tree_sort_paths \"$@\"\n"
    result = subprocess.run(
        ["bash", "-c", command, "tree-sort-test", mode, *paths],
        capture_output=True, check=True,
    )
    return [os.fsdecode(item) for item in result.stdout.split(b"\0") if item]


def filtered_paths(root, query, show_files, paths):
    function = source_function("_eazy_tree_filter_indexes")
    all_paths = [str(root), *paths]
    kinds = ["dir"]
    names = [str(root).lower()]
    parent_indices = ["0"]
    path_indices = {path: index for index, path in enumerate(all_paths)}
    for path in paths:
        p = Path(path)
        kinds.append("dir" if p.is_dir() else "file")
        names.append(p.name.lower())
        parent_indices.append(str(path_indices.get(str(p.parent), 0)))
    command = function + "\n"
    command += f"tree_filter={shlex.quote(query)}\nshow_files={int(show_files)}\n"
    for var, values in [
        ("tree_all_paths", all_paths),
        ("tree_all_kinds", kinds),
        ("tree_all_names", names),
        ("tree_all_parent_indices", parent_indices),
    ]:
        command += f"{var}=({' '.join(shlex.quote(value) for value in values)})\n"
    command += '_eazy_tree_filter_indexes\nprintf \'%s\\0\' "${tree_keep[@]}"\n'
    result = subprocess.run(
        ["bash", "-c", command], capture_output=True, check=True,
    )
    return [all_paths[int(item)] for item in result.stdout.split(b"\0") if item]


class TreeSortingTests(unittest.TestCase):
    def test_size_mode_orders_largest_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            small = Path(tmp) / "small.bin"
            large = Path(tmp) / "large.bin"
            small.write_bytes(b"x")
            large.write_bytes(b"x" * 50)
            self.assertEqual(sorted_paths("tamanho", [str(small), str(large)]), [str(large), str(small)])

    def test_name_mode_orders_by_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            zed = Path(tmp) / "zed.txt"
            alpha = Path(tmp) / "alpha.txt"
            zed.touch()
            alpha.touch()
            self.assertEqual(sorted_paths("nome", [str(zed), str(alpha)]), [str(alpha), str(zed)])

    def test_inherited_data_mode_uses_modification_time(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = Path(tmp) / "old.txt"
            new = Path(tmp) / "new.txt"
            old.touch()
            new.touch()
            os.utime(old, (100, 100))
            os.utime(new, (200, 200))
            self.assertEqual(sorted_paths("data", [str(old), str(new)]), [str(new), str(old)])

    def test_tree_ctrl_t_uses_access_time_only_in_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            recent = Path(tmp) / "recent-access.txt"
            older = Path(tmp) / "older-access.txt"
            recent.touch()
            older.touch()
            os.utime(recent, (200, 100))
            os.utime(older, (100, 200))
            self.assertEqual(sorted_paths("acesso", [str(older), str(recent)]), [str(recent), str(older)])

        begin = SOURCE.index("_eazy_tree_nav() {")
        end = SOURCE.index("\neazy_navegar_para_dir_arvore() {", begin)
        tree_function = SOURCE[begin:end]
        self.assertIn('local tree_sort="${MODO_ATUAL:-tamanho}"', tree_function)
        self.assertIn('f2) tree_sort="nome"', tree_function)
        self.assertIn('ctrl-t|$\'\\024\') tree_sort="acesso"', tree_function)
        self.assertNotRegex(tree_function, r"(?m)^\s*MODO_ATUAL\s*=")


class TreeFilterTests(unittest.TestCase):
    def test_filter_without_f4_matches_only_directory_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            album = root / "Album"
            album.mkdir()
            track = album / "Track.mp3"
            track.touch()
            paths = [str(album), str(track)]
            self.assertEqual(filtered_paths(root, "track", False, paths), [])
            self.assertEqual(filtered_paths(root, "ALB", False, paths), [str(album)])

    def test_filter_with_f4_matches_files_and_keeps_matching_ancestors(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            album = root / "Album"
            album.mkdir()
            track = album / "Track.mp3"
            track.touch()
            other = root / "Other"
            other.mkdir()
            (other / "unrelated.txt").touch()
            paths = [str(album), str(track), str(other), str(other / "unrelated.txt")]
            self.assertEqual(filtered_paths(root, "TRACK", True, paths), [str(album), str(track)])

    def test_filter_treats_glob_characters_as_literal_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            literal = root / "part[1].txt"
            literal.touch()
            paths = [str(literal)]
            self.assertEqual(filtered_paths(root, "[", True, paths), [str(literal)])

    def test_filter_state_is_local_to_tree_panel(self):
        tree_function = source_function("_eazy_tree_nav")
        self.assertIn('local tree_filter=""', tree_function)
        self.assertNotRegex(tree_function, r"(?m)^\s*FZF_QUERY\s*=")

    def test_filtering_uses_cached_paths_without_filesystem_calls(self):
        filter_function = source_function("_eazy_tree_filter_indexes")
        self.assertNotIn("stat", filter_function)
        self.assertNotIn("dirname", filter_function)
        self.assertNotRegex(filter_function, r"(?m)\[\[.*-d")

        tree_function = source_function("_eazy_tree_nav")
        self.assertIn('tree_all_paths=("$root")', tree_function)
        self.assertIn('tree_filter+="$key"', tree_function)
        typed_filter = tree_function[tree_function.index('tree_filter+="$key"'):]
        self.assertIn("_eazy_tree_apply_filter", typed_filter)
        self.assertNotIn("_eazy_tree_build", typed_filter)


if __name__ == "__main__":
    unittest.main()
