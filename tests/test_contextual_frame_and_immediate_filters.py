#!/usr/bin/env python3
"""Regression checks for rev.18 contextual frames and immediate filters."""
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


def run_bash(script: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", "-c", script, "--", *args],
        capture_output=True,
        text=True,
        check=False,
    )


class ContextualFrameAndImmediateFilterTests(unittest.TestCase):
    def test_frame_is_double_gold_only_for_lists_and_playlists(self):
        fn = shell_function("eazy_fzf_frame_style")
        normal = run_bash(fn + '\nMODO_PLAYLIST=0; eazy_fzf_frame_style')
        playlist = run_bash(fn + '\nMODO_PLAYLIST=1; eazy_fzf_frame_style')
        self.assertEqual(normal.returncode, 0, normal.stderr)
        self.assertEqual(playlist.returncode, 0, playlist.stderr)
        self.assertEqual(normal.stdout, "rounded\t#5eacd3\n")
        self.assertEqual(playlist.stdout, "double\t#e5c07b\n")

    def test_search_tsv_filter_categories_and_preserves_raw_cache_file(self):
        fn = shell_function("eazy_lista_filtrar_tsv_tipo")
        rows = [
            "1\t1\tf\tFilm.MKV\t/media/Film.MKV",
            "2\t2\tf\tTransport.M2TS\t/media/Transport.M2TS",
            "3\t3\tf\tTrack.AAC\t/media/Track.AAC",
            "4\t4\tf\tCover.TIFF\t/media/Cover.TIFF",
            "5\t5\tf\tLogo.SVG\t/media/Logo.SVG",
            "6\t6\tf\tArchive.TGZ\t/media/Archive.TGZ",
            "7\t7\tf\tPhoto.JPG\t/media/Photo.JPG",
            "8\t8\td\tFolder.MKV\t/media/Folder.MKV",
        ]
        expected = {
            "videos": {"Film.MKV", "Transport.M2TS"},
            "audios": {"Track.AAC"},
            "imgs": {"Cover.TIFF", "Logo.SVG", "Photo.JPG"},
            "compactados": {"Archive.TGZ"},
        }
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.tsv"
            raw.write_text("\n".join(rows) + "\n", encoding="utf-8")
            before = raw.read_bytes()
            for category, names in expected.items():
                with self.subTest(category=category):
                    shown = Path(directory) / f"{category}.tsv"
                    result = run_bash(
                        fn + '\neazy_lista_filtrar_tsv_tipo "$1" "$2" "$3"',
                        str(raw),
                        str(shown),
                        category,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    filtered_names = {
                        line.split("\t")[3]
                        for line in shown.read_text(encoding="utf-8").splitlines()
                    }
                    self.assertEqual(filtered_names, names)
                    self.assertEqual(raw.read_bytes(), before)

    def test_playlist_and_history_renderer_uses_the_same_type_matcher(self):
        renderer = shell_function("obter_lista_rapida")
        self.assertIn('case "${FILTRO_ATUAL:-ambos}" in', renderer)
        self.assertIn('eazy_lista_tipo_match_extension "$ext" "$FILTRO_ATUAL" || continue', renderer)
        matcher = shell_function("eazy_lista_tipo_match_extension")
        for category, extension in (
            ("videos", "jpeg"),
            ("audios", "mkv"),
            ("imgs", "mp3"),
            ("compactados", "jpg"),
        ):
            with self.subTest(category=category, extension=extension):
                result = run_bash(matcher + '\neazy_lista_tipo_match_extension "$1" "$2"', extension, category)
                self.assertNotEqual(result.returncode, 0)
        for category, extension in (
            ("videos", "mp4"),
            ("audios", "aac"),
            ("imgs", "tiff"),
            ("compactados", "tgz"),
        ):
            with self.subTest(category=category, extension=extension):
                result = run_bash(matcher + '\neazy_lista_tipo_match_extension "$1" "$2"', extension, category)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_search_filters_a_display_copy_after_raw_search_save(self):
        renderer = shell_function("obter_lista_rapida")
        self.assertIn('eazy_sql_list_save_last_search "$tmp_busca"', renderer)
        self.assertIn('tmp_busca_exib="${tmp_busca}.tipo-filtrado"', renderer)
        self.assertIn('eazy_lista_filtrar_tsv_tipo "$tmp_busca" "$tmp_busca_exib" "$FILTRO_ATUAL"', renderer)
        self.assertIn("}' \"$tmp_busca_exib\"", renderer)
        self.assertIn('rm -f "$tmp_busca_exib" "$tmp_busca"', renderer)

    def test_f6_is_an_image_filter_not_a_select_all_binding(self):
        self.assertIn('FZF_EXPECT="f1,f2,f3,f4,f5,f6,f7,f8', SOURCE)
        self.assertNotIn('f6:execute-silent(touch -- $EAZY_ALT_ENTER_FILE)', SOURCE)
        self.assertIn('elif [ "$tecla" = "f6" ]; then\n        FILTRO_ATUAL="imgs"', SOURCE)
        self.assertIn("F4/F5/F6/F7", (ROOT / "docs/eazy-help-5.3.0.txt").read_text(encoding="utf-8"))
        self.assertNotIn("Ctrl+Espaço / F6", SOURCE)


if __name__ == "__main__":
    unittest.main()
