"""Russian interface translation tests."""

import ast
from pathlib import Path

from farm_merge_valet.gui import i18n_ru
from farm_merge_valet.gui.i18n_ru import EXACT, TEMPLATES, translate

GUI_ROOT = Path(i18n_ru.__file__).parent


def test_exact_phrases_are_translated() -> None:
    assert translate("Start bot") == "Запустить бота"
    assert translate("Visit other farms automatically") == "Автоматически ездить на другие фермы"
    assert translate("Force lucky") == "Удачное объединение"


def test_unknown_text_and_russian_text_are_left_alone() -> None:
    assert translate("Golden Wheat") == "Golden Wheat"
    assert translate("Запустить бота") == "Запустить бота"
    assert translate("") == ""


def test_templates_keep_their_variable_parts() -> None:
    assert translate("Tier 3") == "Уровень 3"
    assert translate("Chicken: remove for all tiers") == "Chicken: удалять на всех уровнях"
    assert translate("Chrome ready · game frame available") == ("Chrome готов · окно игры доступно")
    assert translate("2h 15m") == "2 ч 15 мин"


def test_surrounding_whitespace_and_lines_are_preserved() -> None:
    assert translate("  Saved ") == "  Сохранено "
    assert translate("Saved\nPaused") == "Сохранено\nНа паузе"


def test_every_template_has_matching_placeholder_counts() -> None:
    for english, russian in TEMPLATES.items():
        count = english.count("{}")
        for index in range(count):
            assert f"{{{index}}}" in russian, english
        assert f"{{{count}}}" not in russian, english


def _gui_literals() -> set[str]:
    literals: set[str] = set()
    for path in GUI_ROOT.rglob("*.py"):
        if path.name == "i18n_ru.py":
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                literals.add(node.value)
    return literals


def test_main_navigation_and_settings_labels_exist_in_the_gui() -> None:
    """Guard against upstream renames silently leaving English labels behind."""
    literals = _gui_literals()
    for english in (
        "Dashboard",
        "Settings",
        "Visit other farms automatically",
        "Expand farm land automatically",
        "Maximum crystals per expansion",
        "Force lucky",
    ):
        assert english in literals, english
        assert english in EXACT
