#!/usr/bin/env python3
"""UI wiring checks for targeted SQL list maintenance from Ctrl-P."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "eazy").read_text(encoding="utf-8")


def shell_function(name: str) -> str:
    match = re.search(rf"(?ms)^{re.escape(name)}\(\) \{{\n.*?^\}}", SOURCE)
    if match is None:
        raise AssertionError(f"function {name} was not found in eazy")
    return match.group(0)


class ListManagementUITests(unittest.TestCase):
    def test_ctrlp_routes_to_management_menu(self) -> None:
        ctrlp = shell_function("eazy_menu_listas_ctrlp")
        action = '"manage-sql" "Zerar/apagar uma lista SQL"'
        self.assertIn(action, ctrlp)
        self.assertLess(ctrlp.index(action), ctrlp.index('"dir"'))
        history_label = '"hist" "Historico  ($nh itens)"'
        last_search_item = 'menu_args+=("c:eazy_internal_last_search"'
        duplicates_item = 'menu_args+=("dup" "Duplicados  ($nd itens)")'
        custom_lists = 'menu_args+=("${custom_args[@]}")'
        self.assertLess(ctrlp.index(history_label), ctrlp.index(last_search_item))
        self.assertLess(ctrlp.index(last_search_item), ctrlp.index(duplicates_item))
        self.assertLess(ctrlp.index(duplicates_item), ctrlp.index(custom_lists))
        self.assertIn('whiptail --notags --title "Ctrl-P — Listas e filas" --menu', ctrlp)
        self.assertIn('"dir"  "Diretório atual"', ctrlp)
        self.assertNotIn('"Diretorio atual  ($(pwd -P))"', ctrlp)
        self.assertIn('"Escolha uma lista ou ação:" 20 68 12', ctrlp)
        self.assertIn("manage-sql)", ctrlp)
        self.assertIn("eazy_sql_list_manage_ctrlp || return 1", ctrlp)

    def test_manager_confirms_clear_and_drop_and_explains_scope(self) -> None:
        manager = shell_function("eazy_sql_list_manage_ctrlp")
        self.assertIn('"--list-clear=$table"', manager)
        self.assertIn('"--list-drop=$table"', manager)
        self.assertGreaterEqual(manager.count("--yesno"), 2)
        self.assertIn("Nenhum arquivo do disco foi apagado", manager)
        self.assertIn("listas migradas de arquivos legados são protegidas", manager)


if __name__ == "__main__":
    unittest.main(verbosity=2)
