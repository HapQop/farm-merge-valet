"""Application-owned semantic Qt themes."""
# ruff: noqa: E501

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QColor, QFocusEvent, QPalette
from PySide6.QtWidgets import QApplication, QWidget


@dataclass(frozen=True)
class _Colors:
    window: str
    surface: str
    surface_subtle: str
    input: str
    text: str
    muted: str
    border: str
    control_border: str
    primary: str
    primary_hover: str
    danger: str
    danger_hover: str
    selected: str
    disabled: str
    disabled_text: str
    scroll: str
    scroll_hover: str
    scroll_pressed: str


# Graphite surfaces with one blue accent: the sidebar is the darkest layer,
# cards sit a step above the page, and inputs a step above the cards.
_DARK = _Colors(
    window="#1b1e23",
    surface="#22252b",
    surface_subtle="#16181c",
    input="#2a2d33",
    text="#dcdfe4",
    muted="#8a9099",
    border="#2e3238",
    control_border="#3d424a",
    primary="#2f78b7",
    primary_hover="#3a86c6",
    danger="#b9483a",
    danger_hover="#cc5a4a",
    selected="#4fa3e0",
    disabled="#2a2d33",
    disabled_text="#6f757e",
    scroll="#33373e",
    scroll_hover="#434850",
    scroll_pressed="#565c66",
)

_LIGHT = _Colors(
    window="#f3f0e8",
    surface="#fbfaf6",
    surface_subtle="#ebe6db",
    input="#ffffff",
    text="#28251f",
    muted="#6b6457",
    border="#dcd5c6",
    control_border="#a39a89",
    primary="#3d6a37",
    primary_hover="#335a2e",
    danger="#a93d2c",
    danger_hover="#8d3123",
    selected="#4a7a43",
    disabled="#ddd6c8",
    disabled_text="#7a7366",
    scroll="#c4bcac",
    scroll_hover="#a39a89",
    scroll_pressed="#857c6c",
)


def warning_color(palette: QPalette) -> QColor:
    """Return a legible warning accent for the active light or dark palette."""
    dark = palette.color(QPalette.ColorRole.Window).lightness() < 128
    return QColor("#d4a24c" if dark else "#8a5d12")


_PALETTE_COLORS = _Colors(
    window="palette(window)",
    surface="palette(button)",
    surface_subtle="palette(alternate-base)",
    input="palette(base)",
    text="palette(text)",
    muted="palette(placeholder-text)",
    border="palette(mid)",
    control_border="palette(light)",
    primary="palette(link)",
    primary_hover="palette(link-visited)",
    danger="#b9483a",
    danger_hover="#a93d2c",
    selected="palette(highlight)",
    disabled="palette(midlight)",
    disabled_text="palette(placeholder-text)",
    scroll="palette(dark)",
    scroll_hover="palette(shadow)",
    scroll_pressed="palette(highlight)",
)

_VISIBLE_FOCUS_REASONS = {
    Qt.FocusReason.TabFocusReason,
    Qt.FocusReason.BacktabFocusReason,
    Qt.FocusReason.ShortcutFocusReason,
    Qt.FocusReason.OtherFocusReason,
}


class _KeyboardFocusFilter(QObject):
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if not isinstance(watched, QWidget):
            return False
        if event.type() == QEvent.Type.FocusIn and isinstance(event, QFocusEvent):
            self._set_visible_focus(watched, event.reason() in _VISIBLE_FOCUS_REASONS)
        elif event.type() == QEvent.Type.FocusOut:
            self._set_visible_focus(watched, False)
        return False

    @staticmethod
    def _set_visible_focus(widget: QWidget, visible: bool) -> None:
        if widget.property("keyboardFocus") is visible:
            return
        widget.setProperty("keyboardFocus", visible)
        widget.style().unpolish(widget)
        widget.style().polish(widget)
        widget.update()


_keyboard_focus_filter: _KeyboardFocusFilter | None = None


_CHECK_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16">'
    '<path d="M3.5 8.2 6.6 11.2 12.5 4.9" fill="none" stroke="#ffffff" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
)


def _check_icon_url() -> str:
    """Write the checkbox tick once and return it as a stylesheet URL.

    Qt style sheets draw a checked box only from an image file, and the packaged
    executable has no writable asset folder, so the tick lives in the temp folder.
    """
    path = Path(tempfile.gettempdir()) / "farm-merge-valet" / "check.svg"
    try:
        if not path.is_file() or path.read_text(encoding="utf-8") != _CHECK_SVG:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(_CHECK_SVG, encoding="utf-8")
    except OSError:
        return ""
    return path.as_posix()


def _scrollbars(colors: _Colors) -> str:
    return f"""
QScrollBar:vertical {{ background: transparent; border: none; width: 12px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {colors.scroll}; border-radius: 4px; min-height: 28px; margin: 2px; }}
QScrollBar::handle:vertical:hover {{ background: {colors.scroll_hover}; }}
QScrollBar::handle:vertical:pressed {{ background: {colors.scroll_pressed}; }}
QScrollBar:horizontal {{ background: transparent; border: none; height: 12px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: {colors.scroll}; border-radius: 4px; min-width: 28px; margin: 2px; }}
QScrollBar::handle:horizontal:hover {{ background: {colors.scroll_hover}; }}
QScrollBar::handle:horizontal:pressed {{ background: {colors.scroll_pressed}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; border: none; background: none; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QAbstractScrollArea::corner {{ background: transparent; border: none; }}
"""


def _stylesheet(colors: _Colors) -> str:
    check_icon = _check_icon_url()
    return f"""
QWidget {{ color: {colors.text}; font-size: 10pt; }}
QMainWindow, QDialog {{ background: {colors.window}; }}
QLabel#pageTitle {{ font-size: 18pt; font-weight: 600; }}
QLabel#pageSubtitle, QLabel#metricLabel, QLabel#settingsHint,
QLabel#dashboardVersion {{ color: {colors.muted}; }}
QLabel#metricValue, QLabel#overlayStatus {{ font-size: 14pt; font-weight: 600; }}
QLabel#metricLabel {{ font-size: 9pt; }}
QLabel#metricValue[state="running"], QLabel#metricValue[state="idle"] {{
    color: {colors.selected};
}}
QLabel#metricValue[state="starting"], QLabel#metricValue[state="resuming"],
QLabel#metricValue[state="paused"] {{ color: #b07d2a; }}
QLabel#metricValue[state="error"] {{ color: {colors.danger}; }}
QLabel#metricValue[state="stopping"] {{ color: {colors.muted}; }}
QFrame#card, QFrame#metricCard, QFrame#catalogOnboarding {{
    background: {colors.surface}; border: 1px solid {colors.border}; border-radius: 6px;
}}
QFrame#metricCard {{ min-height: 62px; }}
QFrame#updateBanner {{
    background: {colors.surface}; border: 1px solid {colors.selected}; border-radius: 6px;
}}
QLabel#updateBannerText {{ font-weight: 600; }}
QFrame#catalogOnboarding {{ min-height: 210px; }}
QLabel#onboardingTitle {{ font-size: 14pt; font-weight: 600; }}
QLabel#onboardingStatus {{ color: {colors.muted}; }}
QLabel#onboardingStatus[status="error"] {{ color: {colors.danger}; }}
QProgressBar {{
    background: {colors.surface_subtle}; border: 1px solid {colors.border};
    border-radius: 4px; min-height: 7px; max-height: 7px;
}}
QProgressBar::chunk {{ background: {colors.primary}; border-radius: 3px; }}
QGroupBox {{
    background: {colors.surface}; border: 1px solid {colors.border};
    border-radius: 6px; margin-top: 0; padding-top: 34px;
}}
QGroupBox::title {{
    subcontrol-origin: padding; subcontrol-position: top left;
    left: 16px; top: 12px; padding: 0; color: {colors.muted};
    font-size: 10pt; font-weight: 600;
}}
QCheckBox {{ spacing: 9px; background: transparent; }}
QCheckBox::indicator {{
    width: 16px; height: 16px; border-radius: 3px;
    background: {colors.input}; border: 1px solid {colors.control_border};
}}
QCheckBox::indicator:hover {{ border-color: {colors.selected}; }}
QCheckBox::indicator:checked {{
    background: {colors.selected}; border-color: {colors.selected}; image: url({check_icon});
}}
QCheckBox::indicator:disabled {{
    background: {colors.disabled}; border-color: {colors.disabled};
}}
QCheckBox::indicator:checked:disabled {{ background: {colors.disabled_text}; }}
QTabBar::tab {{
    background: transparent; color: {colors.muted}; border: none;
    border-bottom: 2px solid transparent; padding: 10px 18px; font-weight: 600;
}}
QTabBar::tab:selected {{ color: {colors.text}; border-bottom-color: {colors.selected}; }}
QTabBar::tab:hover {{ color: {colors.text}; }}
QTabWidget::pane {{ border: none; border-top: 1px solid {colors.border}; }}
QFrame#sidebar {{
    background: {colors.surface_subtle}; border: none; border-right: 1px solid {colors.border};
}}
QLabel#brandTitle {{ font-size: 12pt; font-weight: 700; letter-spacing: 1px; }}
QLabel#brandVersion {{ color: {colors.muted}; font-size: 8pt; }}
QLabel#saveStatus {{ color: {colors.muted}; font-weight: 600; }}
QLabel#saveStatus[status="success"] {{ color: {colors.selected}; }}
QLabel#saveStatus[status="error"] {{ color: {colors.danger}; }}
QLabel#statusLabel {{ color: {colors.text}; font-weight: 600; }}
QLabel#statusLabel[status="success"] {{ color: {colors.selected}; }}
QLabel#statusLabel[status="error"] {{ color: {colors.danger}; }}
QPushButton {{
    background: {colors.primary}; color: white; border: 1px solid {colors.primary};
    border-radius: 5px; padding: 7px 16px; font-weight: 600;
}}
QPushButton:hover {{ background: {colors.primary_hover}; }}
QPushButton[danger="true"] {{
    background: {colors.danger}; border-color: {colors.danger};
}}
QPushButton[danger="true"]:hover {{ background: {colors.danger_hover}; }}
QPushButton:disabled {{
    background: {colors.disabled}; color: {colors.disabled_text}; border-color: {colors.disabled};
}}
QPushButton[secondary="true"] {{
    background: {colors.surface}; color: {colors.text}; border: 1px solid {colors.border};
}}
QPushButton[secondary="true"]:hover {{ background: {colors.surface_subtle}; }}
QPushButton[shortcutButton="true"] {{ padding: 0; }}
QPushButton[chip="true"] {{
    background: transparent; color: {colors.muted}; border: 1px solid {colors.border};
    border-radius: 13px; padding: 4px 12px 4px 10px; font-weight: 500;
}}
QPushButton[chip="true"]:checked {{
    background: {colors.surface_subtle}; color: {colors.text}; border-color: {colors.control_border};
}}
QPushButton[chip="true"]:hover {{ border-color: {colors.control_border}; }}
QPushButton[segment="true"] {{
    background: {colors.surface}; color: {colors.muted}; border: 1px solid {colors.border};
    border-radius: 0; padding: 5px 14px; font-weight: 500;
}}
QPushButton[segment="true"][first="true"] {{
    border-top-left-radius: 5px; border-bottom-left-radius: 5px;
}}
QPushButton[segment="true"][last="true"] {{
    border-top-right-radius: 5px; border-bottom-right-radius: 5px; border-left: none;
}}
QPushButton[segment="true"]:checked {{
    background: {colors.surface_subtle}; color: {colors.text}; font-weight: 600;
}}
QPushButton[segment="true"]:hover {{ color: {colors.text}; }}
QLabel#kpiValue {{ font-size: 20pt; font-weight: 600; }}
QLabel#heroNow {{ font-size: 13pt; }}
QLabel#kpiCaption {{ color: {colors.muted}; font-size: 9pt; }}
QLabel#cardTitle {{ font-size: 11pt; font-weight: 600; }}
QLabel#totalsValue {{ font-weight: 600; }}
QPushButton QLabel#actionButtonLabel:enabled {{
    background: transparent; color: white; font-weight: 600;
}}
QPushButton[secondary="true"] QLabel#actionButtonLabel:enabled {{ color: {colors.text}; }}
QPushButton QLabel#shortcutKeycap:enabled {{
    background: {colors.input}; color: {colors.muted};
    border: 1px solid {colors.border}; border-radius: 4px;
    padding: 0; font-family: "Cascadia Mono", Consolas, monospace;
    font-size: 8pt; font-weight: 600;
}}
QPushButton QLabel#actionButtonLabel:disabled,
QPushButton QLabel#shortcutKeycap:disabled {{ color: {colors.disabled_text}; }}
QPushButton QLabel#shortcutKeycap:disabled {{
    background: transparent; border-color: {colors.disabled_text};
}}
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
    background: {colors.input}; border: 1px solid {colors.control_border}; border-radius: 5px; padding: 6px;
}}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {{
    background: {colors.surface_subtle}; color: {colors.disabled_text};
    border-color: {colors.disabled};
}}
QComboBox {{ padding-right: 38px; }}
QComboBox::drop-down {{
    subcontrol-origin: border; subcontrol-position: top right;
    width: 32px; background: transparent; border: none;
    border-left: 1px solid {colors.border}; border-top-right-radius: 5px;
    border-bottom-right-radius: 5px;
}}
QComboBox::drop-down:hover {{ background: {colors.surface_subtle}; }}
QComboBox::down-arrow {{ image: none; width: 0; height: 0; }}
QComboBox QAbstractItemView {{
    background: {colors.input}; color: {colors.text}; border: 1px solid {colors.border};
    selection-background-color: {colors.selected}; selection-color: white;
    outline: none; padding: 4px;
}}
FocusAwareSpinBox, FocusAwareDoubleSpinBox {{
    padding-right: 30px; min-width: 150px; max-width: 200px;
}}
FocusAwareSpinBox::up-button, FocusAwareDoubleSpinBox::up-button {{
    subcontrol-origin: border; subcontrol-position: top right;
    width: 24px; background: transparent;
    border: 1px solid transparent; border-top-right-radius: 5px;
}}
FocusAwareSpinBox::down-button, FocusAwareDoubleSpinBox::down-button {{
    subcontrol-origin: border; subcontrol-position: bottom right;
    width: 24px; background: transparent;
    border: 1px solid transparent; border-bottom-right-radius: 5px;
}}
FocusAwareSpinBox::up-button:hover, FocusAwareSpinBox::down-button:hover,
FocusAwareDoubleSpinBox::up-button:hover, FocusAwareDoubleSpinBox::down-button:hover {{
    background: {colors.surface_subtle}; border-color: {colors.border};
}}
FocusAwareSpinBox::up-arrow, FocusAwareSpinBox::down-arrow,
FocusAwareDoubleSpinBox::up-arrow, FocusAwareDoubleSpinBox::down-arrow {{
    image: none; width: 0; height: 0;
}}
QLineEdit[invalid="true"], QComboBox[invalid="true"],
QSpinBox[invalid="true"], QDoubleSpinBox[invalid="true"] {{ border: 2px solid {colors.danger}; }}
QPushButton[keyboardFocus="true"], QLineEdit[keyboardFocus="true"],
QComboBox[keyboardFocus="true"], QSpinBox[keyboardFocus="true"],
QDoubleSpinBox[keyboardFocus="true"], QAbstractItemView[keyboardFocus="true"],
QToolButton#disclosureButton[keyboardFocus="true"],
QToolButton#editButton[keyboardFocus="true"],
QToolButton#revealButton[keyboardFocus="true"] {{
    border: 2px solid {colors.selected};
}}
QToolButton#disclosureButton {{
    background: transparent; color: {colors.text}; border: none;
    border-radius: 7px; padding: 10px 12px; text-align: left; font-weight: 600;
}}
QToolButton#disclosureButton:hover {{ background: {colors.surface_subtle}; }}
QToolButton#editButton, QToolButton#revealButton {{
    background: transparent; color: {colors.text};
    border: 1px solid transparent; border-radius: 4px; padding: 0;
}}
QToolButton#editButton:hover, QToolButton#revealButton:hover {{
    background: {colors.surface_subtle}; border-color: {colors.border};
}}
QFrame#advancedSection {{
    background: {colors.window}; border: 1px solid {colors.border}; border-radius: 5px;
}}
QFrame#advancedSectionContent {{
    background: transparent; border: none; border-top: 1px solid {colors.border};
    border-radius: 0;
}}
QSlider::groove:horizontal {{
    height: 4px; background: {colors.input}; border-radius: 2px;
}}
QSlider::sub-page:horizontal {{
    background: {colors.selected}; border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: {colors.selected}; border: 3px solid {colors.surface};
    width: 10px; margin: -6px 0; border-radius: 8px;
}}
QSlider::handle:horizontal:hover,
QSlider[keyboardFocus="true"]::handle:horizontal {{
    border-color: {colors.input};
}}
QSlider:disabled::sub-page:horizontal {{ background: {colors.disabled}; }}
QSlider:disabled::handle:horizontal {{
    background: {colors.surface_subtle}; border-color: {colors.disabled_text};
}}
QListWidget#navigation {{
    background: transparent; border: none; padding: 4px 0 12px 0; outline: none;
}}
QListWidget#navigation::item {{
    padding: 0 14px 0 20px; border: none; color: {colors.text};
}}
QListWidget#navigation::item:disabled {{
    color: {colors.muted}; background: transparent; font-size: 8pt;
    padding-bottom: 6px; font-weight: 600;
}}
QListWidget#navigation::item:hover {{ background: {colors.window}; color: {colors.text}; }}
QListWidget#navigation::item:selected {{
    background: {colors.surface}; color: {colors.text}; font-weight: 600;
}}
QTableWidget, QTreeWidget, QPlainTextEdit {{
    background: {colors.input}; alternate-background-color: {colors.surface};
    border: 1px solid {colors.border}; gridline-color: {colors.border};
    selection-background-color: {colors.selected};
}}
QTableWidget#policyView, QTreeWidget#policyView {{
    background: {colors.surface}; alternate-background-color: {colors.window};
    border: 1px solid {colors.border}; border-radius: 6px;
    selection-background-color: {colors.border}; selection-color: {colors.text};
    outline: none;
}}
QTableWidget#policyView::item, QTreeWidget#policyView::item {{
    border: none; border-bottom: 1px solid {colors.border}; padding: 8px 10px;
}}
QTableWidget#policyView::item:hover, QTreeWidget#policyView::item:hover {{
    background: {colors.surface};
}}
QTableWidget#policyView::item:selected, QTreeWidget#policyView::item:selected {{
    background: {colors.border}; color: {colors.text};
}}
QTableWidget#policyView::item:disabled, QTreeWidget#policyView::item:disabled {{
    color: {colors.muted};
}}
QWidget[policyCell="true"] {{ background: transparent; }}
QLabel#policyBadge {{
    background: transparent; color: {colors.muted};
    border: 1px solid transparent; border-radius: 8px;
    padding: 3px 8px; font-size: 9pt;
}}
QLabel#policyBadge[tone="free"] {{
    color: {colors.selected}; border-color: {colors.selected}; font-weight: 600;
}}
QLabel#policyBadge[tone="coins"] {{
    background: rgba(210, 153, 34, 40); color: {colors.text}; border-color: #d29922;
}}
QLabel#policyBadge[tone="gems"] {{
    background: rgba(163, 113, 247, 40); color: {colors.text}; border-color: #a371f7;
}}
QLabel#policyUnavailable {{
    font-size: 12pt; font-weight: 600;
}}
QLabel#policyStatus {{
    background: transparent; color: {colors.muted};
    border: 1px solid transparent; border-radius: 8px;
    padding: 3px 8px; font-size: 9pt;
}}
QLabel#policyStatus[tone="applied"] {{
    color: {colors.primary}; border-color: {colors.primary};
}}
QCheckBox[policyToggle="true"] {{
    background: transparent; spacing: 8px; font-weight: 600;
}}
QHeaderView#policyHeader {{
    background: transparent; border: none;
    border-top-left-radius: 5px; border-top-right-radius: 5px;
}}
QHeaderView#policyHeader::section {{
    background: {colors.surface}; color: {colors.text};
    border: none; border-bottom: 1px solid {colors.border};
    padding: 0 8px; min-height: 42px; font-weight: 600;
}}
QHeaderView#policyHeader::section:first {{ border-top-left-radius: 5px; }}
QHeaderView#policyHeader::section:last {{ border-top-right-radius: 5px; }}
QHeaderView#policyHeader::section:only-one {{
    border-top-left-radius: 5px; border-top-right-radius: 5px;
}}
QHeaderView#policyHeader::up-arrow,
QHeaderView#policyHeader::down-arrow {{
    image: none; width: 0; height: 0;
}}
QTableCornerButton::section {{
    background: {colors.surface}; border: none; border-bottom: 1px solid {colors.border};
}}
QHeaderView::section {{
    background: {colors.surface}; border: none; border-bottom: 1px solid {colors.border};
    padding: 7px; font-weight: 600;
}}
QToolTip {{ background: {colors.surface}; color: {colors.text}; border: 1px solid {colors.border}; }}
""" + _scrollbars(colors)


def _system_colors(app: QApplication) -> _Colors:
    scheme = app.styleHints().colorScheme()
    if scheme == Qt.ColorScheme.Dark:
        return _DARK
    if scheme == Qt.ColorScheme.Light:
        return _LIGHT

    system_window = app.style().standardPalette().color(QPalette.ColorRole.Window)
    return _DARK if system_window.lightness() < 128 else _LIGHT


def apply_theme(app: QApplication, theme: str) -> None:
    global _keyboard_focus_filter

    if _keyboard_focus_filter is None or _keyboard_focus_filter.parent() is not app:
        _keyboard_focus_filter = _KeyboardFocusFilter(app)
        app.installEventFilter(_keyboard_focus_filter)
    colors = _DARK if theme == "dark" else _LIGHT if theme == "light" else _system_colors(app)
    palette = QPalette()
    for role, color in (
        (QPalette.ColorRole.Window, colors.window),
        (QPalette.ColorRole.WindowText, colors.text),
        (QPalette.ColorRole.Base, colors.input),
        (QPalette.ColorRole.AlternateBase, colors.surface_subtle),
        (QPalette.ColorRole.ToolTipBase, colors.surface),
        (QPalette.ColorRole.ToolTipText, colors.text),
        (QPalette.ColorRole.Text, colors.text),
        (QPalette.ColorRole.Button, colors.surface),
        (QPalette.ColorRole.ButtonText, colors.text),
        (QPalette.ColorRole.Highlight, colors.selected),
        (QPalette.ColorRole.HighlightedText, "#ffffff"),
        (QPalette.ColorRole.PlaceholderText, colors.muted),
        (QPalette.ColorRole.Mid, colors.border),
        (QPalette.ColorRole.Light, colors.control_border),
        (QPalette.ColorRole.Midlight, colors.disabled),
        (QPalette.ColorRole.Dark, colors.scroll),
        (QPalette.ColorRole.Shadow, colors.scroll_hover),
        (QPalette.ColorRole.Link, colors.primary),
        (QPalette.ColorRole.LinkVisited, colors.primary_hover),
    ):
        palette.setColor(role, QColor(color))
    for role in (
        QPalette.ColorRole.WindowText,
        QPalette.ColorRole.Text,
        QPalette.ColorRole.ButtonText,
        QPalette.ColorRole.PlaceholderText,
    ):
        palette.setColor(
            QPalette.ColorGroup.Disabled,
            role,
            QColor(colors.disabled_text),
        )
    app.setProperty("fmvTheme", theme)
    app.setPalette(palette)
    stylesheet = _stylesheet(_PALETTE_COLORS)
    if app.styleSheet() != stylesheet:
        app.setStyleSheet(stylesheet)


def refresh_widget_theme(widget: QWidget, theme: str) -> None:
    """Refresh one visible widget subtree after an application palette change."""

    def needs_repolish(child: QWidget) -> bool:
        if child.objectName() in {"policyBadge", "policyStatus"}:
            return True
        if type(child).__name__ in {"PolicyCheckBox", "_BulkCheckBox"}:
            return False
        ancestor = child.parentWidget()
        while ancestor is not None and ancestor is not widget:
            if ancestor.property("policyCell") is True:
                return False
            ancestor = ancestor.parentWidget()
        return child.property("policyCell") is not True

    for child in (widget, *widget.findChildren(QWidget)):
        if not needs_repolish(child):
            continue
        child.style().unpolish(child)
        child.style().polish(child)
        child.update()
    widget.setProperty("fmvTheme", theme)
