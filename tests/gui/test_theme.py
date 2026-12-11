from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication, QLabel, QLineEdit, QPushButton

from farm_merge_valet.gui.components.action_button import ActionButton
from farm_merge_valet.gui.theme import apply_theme, warning_color


@pytest.mark.parametrize(
    ("theme", "handle_color"),
    (
        ("system", None),
        ("dark", "#2e3238"),
        ("light", "#c4bcac"),
    ),
)
def test_themes_apply_consistent_modern_scrollbars(theme: str, handle_color: str | None) -> None:
    app = QApplication.instance() or QApplication([])

    apply_theme(app, theme)

    stylesheet = app.styleSheet()
    assert "QScrollBar:vertical" in stylesheet
    assert "width: 12px" in stylesheet
    assert "QScrollBar:horizontal" in stylesheet
    assert "height: 12px" in stylesheet
    assert "min-height: 28px" in stylesheet
    assert "background: palette(dark)" in stylesheet
    if handle_color is not None:
        assert app.palette().color(QPalette.ColorRole.Dark).name() == handle_color

    app.setStyleSheet("")


@pytest.mark.parametrize(
    ("theme", "window", "text", "base"),
    (
        ("light", "#f3f0e8", "#28251f", "#ffffff"),
        ("dark", "#121417", "#dcdfe4", "#24272c"),
    ),
)
def test_owned_themes_use_semantic_palettes_without_child_backplates(
    theme: str, window: str, text: str, base: str
) -> None:
    app = QApplication.instance() or QApplication([])

    apply_theme(app, theme)

    palette = app.palette()
    label = QLabel("Point-sized theme text")
    label.ensurePolished()
    assert palette.color(QPalette.ColorRole.Window).name() == window
    assert palette.color(QPalette.ColorRole.Text).name() == text
    assert palette.color(QPalette.ColorRole.Base).name() == base
    assert label.font().pointSizeF() > 0
    assert label.font().pixelSize() == -1
    assert "QWidget { background:" not in app.styleSheet()
    assert "QWidget#appPage { background:" not in app.styleSheet()

    app.setStyleSheet("")


def test_form_controls_share_application_owned_affordances() -> None:
    app = QApplication.instance() or QApplication([])
    apply_theme(app, "light")

    stylesheet = app.styleSheet()
    assert "QComboBox::drop-down" in stylesheet
    assert "QComboBox::down-arrow { image: none" in stylesheet
    assert "QSlider::groove:horizontal" in stylesheet
    assert "QSlider::handle:horizontal" in stylesheet
    assert "border: 1px solid palette(light)" in stylesheet
    assert app.palette().color(QPalette.ColorRole.Light).name() == "#a39a89"
    assert ":focus" not in stylesheet
    assert 'QPushButton[keyboardFocus="true"]' in stylesheet

    app.setStyleSheet("")


def test_focus_indicator_tracks_input_modality_for_standard_controls() -> None:
    app = QApplication.instance() or QApplication([])
    apply_theme(app, "light")

    for control in (QPushButton("Action"), QLineEdit()):
        control.show()
        app.processEvents()
        control.clearFocus()

        control.setFocus(Qt.FocusReason.MouseFocusReason)
        app.processEvents()
        assert control.property("keyboardFocus") is False

        control.clearFocus()
        control.setFocus(Qt.FocusReason.TabFocusReason)
        app.processEvents()
        assert control.property("keyboardFocus") is True

        control.clearFocus()
        app.processEvents()
        assert control.property("keyboardFocus") is False
        control.close()


def test_theme_switches_reuse_one_palette_driven_stylesheet() -> None:
    app = QApplication.instance() or QApplication([])
    apply_theme(app, "light")
    stylesheet = app.styleSheet()

    apply_theme(app, "dark")

    assert app.styleSheet() == stylesheet
    assert "palette(window)" in stylesheet
    assert app.palette().color(QPalette.ColorRole.Window).name() == "#121417"

    app.setStyleSheet("")


def test_warning_accent_follows_owned_theme() -> None:
    app = QApplication.instance() or QApplication([])
    apply_theme(app, "light")
    assert warning_color(app.palette()).name() == "#8a5d12"
    apply_theme(app, "dark")
    assert warning_color(app.palette()).name() == "#d4a24c"
    app.setStyleSheet("")


def test_system_theme_replaces_all_owned_palette_roles_after_custom_theme() -> None:
    app = QApplication.instance() or QApplication([])
    apply_theme(app, "dark")

    apply_theme(app, "system")

    palette = app.palette()
    is_dark = app.styleHints().colorScheme() == Qt.ColorScheme.Dark
    expected = ("#121417", "#201f1b", "#dcdfe4") if is_dark else ("#f3f0e8", "#ebe6db", "#28251f")
    assert palette.color(QPalette.ColorRole.Window).name() == expected[0]
    assert palette.color(QPalette.ColorRole.AlternateBase).name() == expected[1]
    assert palette.color(QPalette.ColorRole.Text).name() == expected[2]

    app.setStyleSheet("")


@pytest.mark.parametrize(
    ("theme", "text", "muted", "disabled"),
    (
        ("light", "#28251f", "#6b6457", "#6b6457"),
        ("dark", "#dcdfe4", "#8a9099", "#8a9099"),
    ),
)
def test_action_button_labels_preserve_state_contrast(
    theme: str, text: str, muted: str, disabled: str
) -> None:
    app = QApplication.instance() or QApplication([])
    apply_theme(app, theme)
    primary = ActionButton("Start")
    primary.set_action("Start", "f8")
    secondary = ActionButton("Pause", secondary=True)
    secondary.set_action("Pause", "f9")
    unavailable = ActionButton("Pause", secondary=True)
    unavailable.set_action("Pause", "f9")
    unavailable.setEnabled(False)
    for button in (primary, secondary, unavailable):
        button.show()
    app.processEvents()

    assert primary.action_label.palette().color(QPalette.ColorRole.WindowText).name() == "#ffffff"
    assert primary.shortcut_label.palette().color(QPalette.ColorRole.WindowText).name() == muted
    assert secondary.action_label.palette().color(QPalette.ColorRole.WindowText).name() == text
    assert secondary.shortcut_label.palette().color(QPalette.ColorRole.WindowText).name() == muted
    keycap_margins = []
    for keycap in (primary.shortcut_label, secondary.shortcut_label):
        margins = keycap.contentsMargins()
        keycap_margins.append((margins.left(), margins.top(), margins.right(), margins.bottom()))
        assert margins.left() == margins.right()
        assert margins.top() == margins.bottom()
        assert keycap.minimumHeight() == 20
    assert keycap_margins[0] == keycap_margins[1]
    assert (
        unavailable.action_label.palette().color(QPalette.ColorRole.WindowText).name() == disabled
    )

    for button in (primary, secondary, unavailable):
        button.close()
    app.setStyleSheet("")
