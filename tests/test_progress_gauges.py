#!/usr/bin/env python3
"""Regression tests for per-stage and whole-operation progress gauges."""
import os
import re
import subprocess
import sys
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


class ProgressGaugeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.helpers = "\n".join(
            shell_function(name)
            for name in (
                "eazy_progress_percent",
                "eazy_progress_overall_percent",
                "eazy_progress_gauge",
                "eazy_progress_activity_gauge",
            )
        )

    def run_shell(self, command: str) -> list[str]:
        result = subprocess.run(
            ["/bin/bash", "-c", self.helpers + "\n" + command],
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.splitlines()

    def test_phase_gauge_is_quantized_to_five_percent_steps(self):
        output = self.run_shell("eazy_progress_gauge 49 0 20; printf '\\n'; eazy_progress_gauge 100 0 20; printf '\\n'")
        self.assertTrue(output[0].endswith("45%"))
        self.assertTrue(output[1].endswith("100%"))
        self.assertEqual(len(output[0].split("]")[0]), len(output[1].split("]")[0]))

    def test_indeterminate_gauge_moves_but_keeps_fixed_width(self):
        output = self.run_shell("eazy_progress_gauge -1 0 20; printf '\\n'; eazy_progress_gauge -1 1 20; printf '\\n'")
        self.assertNotEqual(output[0], output[1])
        self.assertTrue(all(line.endswith("--") for line in output))
        self.assertEqual(len(output[0]), len(output[1]))

    def test_activity_gauge_bounces_across_a_fixed_width_track(self):
        output = self.run_shell(
            "eazy_progress_activity_gauge 0 20; printf '\\n'; "
            "eazy_progress_activity_gauge 14 20; printf '\\n'; "
            "eazy_progress_activity_gauge 28 20; printf '\\n'"
        )
        self.assertEqual(output[0], "[######--------------]")
        self.assertEqual(output[1], "[--------------######]")
        self.assertEqual(output[2], output[0])
        self.assertEqual(len({len(line) for line in output}), 1)

    def test_whole_operation_advances_by_equal_stage_segments(self):
        output = self.run_shell(
            "printf '%s\\n' "
            "\"$(eazy_progress_overall_percent 1 4 100)\" "
            "\"$(eazy_progress_overall_percent 2 4 0)\" "
            "\"$(eazy_progress_overall_percent 2 4 100)\" "
            "\"$(eazy_progress_overall_percent 4 4 100)\""
        )
        self.assertEqual(output, ["25", "25", "50", "100"])

    def test_percent_helper_handles_empty_and_known_stages(self):
        self.assertEqual(self.run_shell("eazy_progress_percent 3 4"), ["75"])
        self.assertEqual(self.run_shell("eazy_progress_percent 0 0"), ["100"])

    def test_sqlite_scan_tree_reports_four_phases_for_changes_and_two_when_cached(self):
        indexer = ROOT / "eazy-index.py"
        with tempfile.TemporaryDirectory(prefix="eazy-gauge-sqlite-") as temporary:
            root = Path(temporary)
            tree = root / "tree"
            tree.mkdir()
            (tree / "one.txt").write_text("indexed once", encoding="utf-8")
            database = root / "index.sqlite"
            progress = root / "progress.tsv"

            def scan_tree():
                result = subprocess.run(
                    [
                        sys.executable,
                        str(indexer),
                        "--db",
                        str(database),
                        "--scan-tree",
                        str(tree),
                        "--progress-file",
                        str(progress),
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                fields = progress.read_text(encoding="utf-8").rstrip("\n").split("\t")
                self.assertEqual(fields[0], "concluido")
                self.assertEqual(len(fields), 5)
                return int(fields[4])

            self.assertEqual(scan_tree(), 4)
            self.assertEqual(scan_tree(), 2)

    def test_both_long_operations_render_three_indicators_and_keep_existing_activity_text(self):
        source = EAZY.read_text(encoding="utf-8")
        index_ui = shell_function("eazy_index_progress_screen")
        dup_ui = shell_function("eazy_dup_progresso")
        for renderer in (index_ui, dup_ui):
            self.assertIn("Etapa:%s %s/%s", renderer)
            self.assertIn("Pulso:", renderer)
            self.assertIn("Progresso da etapa:", renderer)
            self.assertIn("Progresso geral:", renderer)
        self.assertNotIn('percent" -gt 99', index_ui)
        self.assertIn("Etapa:", index_ui)
        self.assertIn("Atividade:", index_ui)
        self.assertIn("sleep 0.2", shell_function("encontrar_duplicados"))
        self.assertIn("EAZY_DUP_PROGRESS_TICKER", shell_function("encontrar_duplicados"))
        self.assertIn("Tipos escolhidos:", dup_ui)
        self.assertIn("Confirmados:", dup_ui)
        self.assertIn("eazy_progress_overall_percent", source)

    def test_duplicate_scan_runs_all_stages_and_preserves_duplicate_results(self):
        names = (
            "eazy_progress_percent",
            "eazy_progress_overall_percent",
            "eazy_progress_gauge",
            "eazy_progress_activity_gauge",
            "eazy_dup_progresso",
            "eazy_dup_progresso_limpar",
            "encontrar_duplicados",
        )
        functions = "\n".join(shell_function(name) for name in names)
        with tempfile.TemporaryDirectory(prefix="eazy-gauge-dup-") as temporary:
            root = Path(temporary)
            tree = root / "tree"
            tree.mkdir()
            (tree / "first.mp4").write_bytes(b"same video content")
            (tree / "second.mp4").write_bytes(b"same video content")
            (tree / "other.mp4").write_bytes(b"different")
            output = root / "duplicates.tsv"
            script = functions + r'''
construir_iname_array() { local -n target="$1"; target=(-iname '*'); }
eazy_selection_scope_roots0() { printf '%s\0' "$TEST_TREE"; }
eazy_caminho_config_real() { printf '%s' "$TEST_CONFIG"; }
eazy_caminho_dentro_config() { return 1; }
EAZY_TMP_DIR="$TEST_TMP"
CONFIG_DIR="$TEST_TMP/config"
mkdir -p "$EAZY_TMP_DIR" "$CONFIG_DIR"
encontrar_duplicados "$TEST_OUTPUT" '*'
cat "$TEST_OUTPUT"
'''
            env = {
                "TEST_TREE": str(tree),
                "TEST_CONFIG": str(root / "config-outside-tree"),
                "TEST_TMP": str(root / "tmp"),
                "TEST_OUTPUT": str(output),
            }
            result = subprocess.run(
                ["/bin/bash", "-c", script],
                env={**os.environ, **env},
                capture_output=True,
                text=True,
                check=True,
                start_new_session=True,
            )
        self.assertEqual(len(result.stdout.splitlines()), 2)
        self.assertIn("first.mp4", result.stdout)
        self.assertIn("second.mp4", result.stdout)
        self.assertEqual(list((root / "tmp").glob("dup_progress_*")), [])


if __name__ == "__main__":
    unittest.main()
