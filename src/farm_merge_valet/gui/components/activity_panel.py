"""'What the bot is doing now' card plus the recent-actions list."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QListWidget, QListWidgetItem, QVBoxLayout, QWidget

from farm_merge_valet.gui.activity_feed import PROBLEM, SessionActivity
from farm_merge_valet.gui.theme import warning_color

_EMPTY = "Пока ничего — нажмите «Старт»"


class ActivityPanel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        now_card = QFrame()
        now_card.setObjectName("card")
        now_layout = QVBoxLayout(now_card)
        now_title = QLabel("Сейчас")
        now_title.setObjectName("metricLabel")
        self.now_value = QLabel("Бот не запущен")
        self.now_value.setObjectName("metricValue")
        self.now_value.setWordWrap(True)
        self.now_value.setAccessibleName("Что бот делает сейчас")
        now_layout.addWidget(now_title)
        now_layout.addWidget(self.now_value)
        layout.addWidget(now_card)

        recent_card = QFrame()
        recent_card.setObjectName("card")
        recent_layout = QVBoxLayout(recent_card)
        recent_title = QLabel("Последние действия")
        recent_title.setObjectName("metricLabel")
        self.recent_list = QListWidget()
        self.recent_list.setAccessibleName("Последние действия бота")
        self.recent_list.setMinimumHeight(220)
        self.recent_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.recent_list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.recent_list.addItem(_EMPTY)
        recent_layout.addWidget(recent_title)
        recent_layout.addWidget(self.recent_list)
        layout.addWidget(recent_card)

    def set_activity(self, activity: SessionActivity) -> None:
        self.now_value.setText(activity.now)
        self.recent_list.clear()
        if not activity.recent:
            self.recent_list.addItem(_EMPTY)
            return
        for timestamp, entry in activity.recent:
            item = QListWidgetItem(f"{timestamp}   {entry.text}")
            if entry.category == PROBLEM:
                item.setForeground(warning_color(self.palette()))
                font = item.font()
                font.setBold(True)
                item.setFont(font)
            self.recent_list.addItem(item)
