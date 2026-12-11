"""Focused page widgets for the desktop application shell."""

from __future__ import annotations

import logging

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from farm_merge_valet import __version__
from farm_merge_valet.gui.activity_feed import COUNTER_LABELS, SessionActivity
from farm_merge_valet.gui.components.action_button import ActionButton
from farm_merge_valet.gui.components.widgets import (
    secondary_button,
    set_styled_property,
)
from farm_merge_valet.gui.controller import ApplicationState, ApplicationStatus
from farm_merge_valet.gui.pages.base import AppPage

logger = logging.getLogger(__name__)


class DashboardPage(AppPage):
    run_requested = Signal()
    pause_requested = Signal()
    overlay_requested = Signal()
    game_window_toggle_requested = Signal()
    update_notes_requested = Signal()
    update_download_requested = Signal()
    update_skip_requested = Signal()
    release_notes_requested = Signal()

    def __init__(self) -> None:
        super().__init__("Dashboard", "Control automation and review live state.")

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(12)

        self.update_banner = QFrame()
        self.update_banner.setObjectName("updateBanner")
        banner_layout = QHBoxLayout(self.update_banner)
        self.update_label = QLabel()
        self.update_label.setObjectName("updateBannerText")
        self.update_label.setWordWrap(True)
        notes_button = secondary_button("What's new")
        download_button = QPushButton("Download")
        skip_button = secondary_button("Skip this version")
        notes_button.clicked.connect(self.update_notes_requested)
        download_button.clicked.connect(self.update_download_requested)
        skip_button.clicked.connect(self.update_skip_requested)
        banner_layout.addWidget(self.update_label, 1)
        banner_layout.addWidget(notes_button)
        banner_layout.addWidget(download_button)
        banner_layout.addWidget(skip_button)
        self.update_banner.hide()
        content_layout.addWidget(self.update_banner)

        # One main card: state, what the bot is doing, the next step and the controls.
        hero = QFrame()
        hero.setObjectName("card")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(20, 16, 20, 16)
        hero_layout.setSpacing(6)
        top_row = QHBoxLayout()
        top_row.setSpacing(10)
        self.mode_value = QLabel("Stopped")
        self.mode_value.setObjectName("metricValue")
        self.mode_value.setAccessibleName("Mode")
        top_row.addWidget(self.mode_value)
        top_row.addStretch()
        self.run_button = ActionButton("Start")
        self.pause_button = ActionButton("Pause", secondary=True)
        self.run_button.clicked.connect(self.run_requested)
        self.pause_button.clicked.connect(self.pause_requested)
        top_row.addWidget(self.pause_button)
        top_row.addWidget(self.run_button)
        hero_layout.addLayout(top_row)
        self.now_value = QLabel("Бот не запущен")
        self.now_value.setObjectName("heroNow")
        self.now_value.setWordWrap(True)
        self.now_value.setAccessibleName("Что бот делает сейчас")
        hero_layout.addWidget(self.now_value)
        self.guidance_value = QLabel()
        self.guidance_value.setObjectName("pageSubtitle")
        self.guidance_value.setWordWrap(True)
        hero_layout.addWidget(self.guidance_value)
        self.activity_value = QLabel("No activity yet")
        self.activity_value.setObjectName("pageSubtitle")
        self.activity_value.setWordWrap(True)
        self.activity_value.hide()
        hero_layout.addWidget(self.activity_value)
        hero_layout.addSpacing(6)
        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setStyleSheet("color: palette(mid);")
        hero_layout.addWidget(divider)
        connection = QHBoxLayout()
        connection.setSpacing(24)
        self.browser_value = self._detail(connection, "Browser", "Not checked")
        self.runtime_value = self._detail(connection, "Runtime", "Waiting")
        connection.addStretch()
        hero_layout.addLayout(connection)
        # The phase is shown in plain words in the "now" line instead.
        self.phase_value = QLabel("—")
        content_layout.addWidget(hero)

        # This run's results as one quiet row rather than six boxes.
        counters_card = QFrame()
        counters_card.setObjectName("card")
        counters_layout = QVBoxLayout(counters_card)
        counters_layout.setContentsMargins(20, 14, 20, 14)
        counters_layout.setSpacing(8)
        counters_title = QLabel("За этот запуск")
        counters_title.setObjectName("metricLabel")
        counters_layout.addWidget(counters_title)
        counters = QGridLayout()
        counters.setHorizontalSpacing(16)
        counters.setVerticalSpacing(0)
        self.counter_values: dict[str, QLabel] = {}
        for column, (key, title) in enumerate(COUNTER_LABELS):
            value = QLabel("0")
            value.setObjectName("kpiValue")
            value.setAccessibleName(title)
            label = QLabel(title)
            label.setObjectName("kpiCaption")
            counters.addWidget(value, 0, column)
            counters.addWidget(label, 1, column)
            counters.setColumnStretch(column, 1)
            self.counter_values[key] = value
        counters_layout.addLayout(counters)
        content_layout.addWidget(counters_card)

        hint_row = QHBoxLayout()
        hint = QLabel("Последние действия и графики — на вкладке «Статистика».")
        hint.setObjectName("pageSubtitle")
        hint_row.addWidget(hint)
        hint_row.addStretch()
        self.game_window_button = secondary_button("Спрятать окно игры")
        self.game_window_button.setToolTip(
            "Убирает окно браузера с игрой за край экрана. Игра продолжает работать "
            "на полной скорости, в отличие от свёрнутого окна."
        )
        self.game_window_button.clicked.connect(self.game_window_toggle_requested)
        hint_row.addWidget(self.game_window_button)
        self.overlay_button = secondary_button("Show compact overlay")
        self.overlay_button.clicked.connect(self.overlay_requested)
        hint_row.addWidget(self.overlay_button)
        content_layout.addLayout(hint_row)

        self.page_layout.addWidget(content)
        self.page_layout.addStretch()
        self.version_label = QLabel(f"Farm Merge Valet {__version__}")
        self.version_label.setObjectName("dashboardVersion")
        self.version_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.version_label.setAccessibleName("Application version")
        self.release_notes_link = QLabel()
        self.release_notes_link.setObjectName("dashboardVersion")
        self.release_notes_link.setAccessibleName("What's new")
        self.release_notes_link.linkActivated.connect(
            lambda _link: self.release_notes_requested.emit()
        )
        self.set_release_notes_loading(False)
        version_row = QHBoxLayout()
        version_row.setSpacing(4)
        version_row.addWidget(self.version_label)
        version_row.addWidget(self.release_notes_link)
        version_row.addStretch()
        self.page_layout.addLayout(version_row)
        self._start_stop_hotkey: str | None = None
        self._pause_hotkey: str | None = None
        self._status = ApplicationStatus()
        self.set_status(ApplicationStatus())

    @staticmethod
    def _detail(layout: QHBoxLayout, title: str, value: str) -> QLabel:
        pair = QHBoxLayout()
        pair.setSpacing(6)
        label = QLabel(title)
        label.setObjectName("metricLabel")
        output = QLabel(value)
        output.setObjectName("totalsValue")
        output.setAccessibleName(title)
        pair.addWidget(label)
        pair.addWidget(output)
        layout.addLayout(pair)
        return output

    def set_status(self, status: ApplicationStatus) -> None:
        self._status = status
        self.mode_value.setText(status.mode)
        self.browser_value.setText(status.browser)
        self.runtime_value.setText(status.runtime)
        self.phase_value.setText(status.phase)
        self.activity_value.setText(status.last_activity)
        # Only show controller messages (errors, 'settings saved'); the default is noise.
        self.activity_value.setVisible(status.last_activity != ApplicationStatus().last_activity)
        self.guidance_value.setText(self._guidance(status))
        set_styled_property(self.mode_value, "state", status.state.value.casefold())
        active = status.state.active
        self.run_button.setEnabled(status.state is not ApplicationState.STOPPING)
        self.pause_button.setEnabled(active and status.state is not ApplicationState.STOPPING)
        run_label = "Stop" if active else "Start"
        pause_label = (
            "Resume"
            if status.state in {ApplicationState.PAUSED, ApplicationState.RESUMING}
            else "Pause"
        )
        self.run_button.set_action(run_label, self._start_stop_hotkey, danger=active)
        self.pause_button.set_action(pause_label, self._pause_hotkey)

    def set_activity(self, activity: SessionActivity) -> None:
        self.now_value.setText(activity.now)
        for key, label in self.counter_values.items():
            label.setText(f"{activity.counters.get(key, 0):,}".replace(",", " "))

    @staticmethod
    def _guidance(status: ApplicationStatus) -> str:
        if status.state is ApplicationState.STOPPED:
            return "Open the managed game, then start automation when the browser is ready."
        if status.state in {ApplicationState.STARTING, ApplicationState.RESUMING}:
            return "Keep the managed game open while Farm Merge Valet prepares the runtime."
        if status.state is ApplicationState.PAUSED:
            return "Review the latest activity, then resume automation when ready."
        if status.state is ApplicationState.STOPPING:
            return "Waiting for automation to stop safely."
        return "Automation is active. Monitor the latest activity for progress and warnings."

    def set_hotkeys(self, start_stop: str | None, pause_resume: str | None) -> None:
        self._start_stop_hotkey = start_stop
        self._pause_hotkey = pause_resume
        self.set_status(self._status)

    def set_available_update(self, version: str | None) -> None:
        if version is None:
            self.update_banner.hide()
            return
        self.update_label.setText(f"Farm Merge Valet {version} is available.")
        self.update_banner.show()

    def set_release_notes_loading(self, loading: bool) -> None:
        self.release_notes_link.setText(
            "· Loading release notes…" if loading else "· <a href='release-notes'>What's new</a>"
        )

    def set_game_window_hidden(self, hidden: bool) -> None:
        self.game_window_button.setText("Показать окно игры" if hidden else "Спрятать окно игры")

    def set_overlay_visible(self, visible: bool) -> None:
        self.overlay_button.setText("Hide compact overlay" if visible else "Show compact overlay")
