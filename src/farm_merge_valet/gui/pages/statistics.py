"""Persistent automation statistics and activity trends."""

from __future__ import annotations

from datetime import datetime, timedelta
from math import ceil, floor, log10

from PySide6.QtCore import QEvent, QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPainterPath, QPalette, QPen
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from farm_merge_valet.gui.activity_feed import wait_reason
from farm_merge_valet.gui.components.activity_panel import ActivityPanel
from farm_merge_valet.gui.components.bulk_header import BulkToggleHeader
from farm_merge_valet.gui.components.input_controls import FocusAwareComboBox
from farm_merge_valet.gui.components.policy_view import configure_policy_view
from farm_merge_valet.gui.components.status import StatusLabel
from farm_merge_valet.gui.components.widgets import secondary_button
from farm_merge_valet.gui.pages.base import AppPage, scrollable_sections
from farm_merge_valet.observability.statistics import (
    StatisticsRow,
    StatisticsSnapshot,
    TrendBucket,
)

_MIN_BUCKET_WIDTH = 10.0
_MAX_BAR_WIDTH = 24.0
_SEGMENT_GAP = 2.0
_BAR_RADIUS = 4.0
_MIN_LABEL_SPACING = 90.0

_RANGES = (
    ("Current session", "session"),
    ("Last 24 hours", "24h"),
    ("Last 7 days", "7d"),
    ("Last 30 days", "30d"),
    ("All time", "all"),
)

# Stacking and legend order. Neighbours were chosen so that every adjacent pair
# stays distinguishable for colour-blind readers (checked with the dataviz
# validator on both theme surfaces); "other" is the neutral remainder.
SERIES_LABELS: tuple[tuple[str, str], ...] = (
    ("harvest", "Урожай"),
    ("merge", "Объединения"),
    ("crates", "Ящики"),
    ("orders", "Заказы"),
    ("clear", "Расчистка"),
    ("other", "Прочее"),
)
_SERIES_COLORS_DARK = {
    "harvest": "#5f9e57",
    "merge": "#4d8fd8",
    "crates": "#c48a2c",
    "orders": "#a77ac9",
    "clear": "#cc6b4c",
    "other": "#8f887b",
}
_SERIES_COLORS_LIGHT = {
    "harvest": "#3f7f3a",
    "merge": "#2f6fbf",
    "crates": "#a8701a",
    "orders": "#8a5aae",
    "clear": "#b0502f",
    "other": "#8a8273",
}
_STATE_LABELS: tuple[tuple[str, str, str], ...] = (
    ("running", "Работал", "harvest"),
    ("waiting", "Ждал", "crates"),
    ("idle", "Нечего делать", "other"),
    ("starting", "Запуск", "merge"),
    ("paused", "Пауза", "orders"),
)


def _is_dark(palette: QPalette) -> bool:
    # Styled buttons report a transparent window colour, so ask the application
    # palette (set by the theme) whenever one is available.
    application = QApplication.instance()
    if isinstance(application, QApplication):
        palette = application.palette()
    return palette.color(QPalette.ColorRole.Window).lightness() < 128


def series_color(key: str, palette: QPalette) -> QColor:
    colors = _SERIES_COLORS_DARK if _is_dark(palette) else _SERIES_COLORS_LIGHT
    if key in colors:
        return QColor(colors[key])
    return palette.mid().color()


def _muted(palette: QPalette) -> QColor:
    color = palette.text().color()
    color.setAlpha(150)
    return color


def _hairline(palette: QPalette, alpha: int = 70) -> QColor:
    color = palette.text().color()
    color.setAlpha(alpha)
    return color


def _surface(widget: QWidget) -> QColor:
    """The card colour the chart sits on, used for the gaps and marker rings."""
    return widget.palette().color(QPalette.ColorRole.Base)


def _nice_step(raw: float) -> float:
    if raw <= 1:
        return 1.0
    exponent = 10 ** floor(log10(raw))
    for multiple in (1, 2, 5, 10):
        if multiple * exponent >= raw:
            return float(multiple * exponent)
    return float(10 * exponent)


def _nice_axis(maximum: float) -> tuple[float, float]:
    """Return a round axis top and tick step that covers ``maximum``."""
    step = _nice_step(max(1.0, maximum) / 4)
    return step * max(1, ceil(maximum / step)), step


def _tick_text(value: float) -> str:
    if value >= 10_000:
        thousands = value / 1000
        return f"{thousands:g}K"
    return f"{value:,.0f}".replace(",", " ")


def _sum_buckets(started_at: datetime, group: list[TrendBucket]) -> TrendBucket:
    series: dict[str, float] = {}
    for bucket in group:
        for key, value in bucket.series:
            series[key] = series.get(key, 0.0) + value
    return TrendBucket(
        started_at,
        sum(bucket.activity for bucket in group),
        sum(bucket.reliability for bucket in group),
        tuple(series.items()),
    )


def _bucket_parts(bucket: TrendBucket) -> list[tuple[str, float]]:
    """Split a bar into category parts; whatever is left over is "other"."""
    known = dict(bucket.series)
    parts = [(key, known.get(key, 0.0)) for key, _label in SERIES_LABELS if key != "other"]
    other = bucket.activity - sum(value for _key, value in parts)
    parts.append(("other", max(0.0, other)))
    return parts


def _series_lines(bucket: TrendBucket) -> list[str]:
    labels = dict(SERIES_LABELS)
    lines = [f"Всего действий: {bucket.activity:g}"]
    lines.extend(f"{labels[key]}: {value:g}" for key, value in _bucket_parts(bucket) if value > 0)
    if bucket.reliability:
        lines.append(f"Сбоев: {bucket.reliability:g}")
    return lines


def _top_rounded_rect(rect: QRectF, radius: float) -> QPainterPath:
    """A bar whose data end is rounded and whose baseline end stays square."""
    path = QPainterPath()
    radius = min(radius, rect.width() / 2, rect.height())
    if radius <= 0.5:
        path.addRect(rect)
        return path
    path.moveTo(rect.left(), rect.bottom())
    path.lineTo(rect.left(), rect.top() + radius)
    path.quadTo(rect.left(), rect.top(), rect.left() + radius, rect.top())
    path.lineTo(rect.right() - radius, rect.top())
    path.quadTo(rect.right(), rect.top(), rect.right(), rect.top() + radius)
    path.lineTo(rect.right(), rect.bottom())
    path.closeSubpath()
    return path


class ActivityTrend(QWidget):
    """Activity over time as stacked columns or one line per category."""

    BARS = "bars"
    LINES = "lines"

    def __init__(self) -> None:
        super().__init__()
        self._buckets: tuple[TrendBucket, ...] = ()
        self._range_key = "session"
        self._range_start: datetime | None = None
        self._range_end: datetime | None = None
        self._hover_index: int | None = None
        self._binned: tuple[TrendBucket, ...] = ()
        self._mode = self.BARS
        self._hidden: set[str] = set()
        self.setMinimumHeight(240)
        self.setAccessibleName("Activity and reliability trend")
        self.setMouseTracking(True)

    # -- data ---------------------------------------------------------------

    def set_buckets(
        self,
        buckets: tuple[TrendBucket, ...],
        range_key: str = "session",
        range_start: datetime | None = None,
        range_end: datetime | None = None,
    ) -> None:
        self._buckets = buckets
        self._range_key = range_key
        self._range_start = range_start or (buckets[0].started_at if buckets else None)
        self._range_end = range_end or (
            buckets[-1].started_at + timedelta(hours=1) if buckets else None
        )
        self._hover_index = None
        # Bin once so hover painting does not rescan the hourly history.
        self._binned = self._bin_buckets()
        self.setAccessibleDescription(
            f"{sum(bucket.activity for bucket in buckets):g} activity events and "
            f"{sum(bucket.reliability for bucket in buckets):g} reliability events"
        )
        self.update()

    def set_mode(self, mode: str) -> None:
        if mode not in (self.BARS, self.LINES) or mode == self._mode:
            return
        self._mode = mode
        self.update()

    @property
    def mode(self) -> str:
        return self._mode

    def set_series_visible(self, key: str, visible: bool) -> None:
        if visible:
            self._hidden.discard(key)
        else:
            self._hidden.add(key)
        self.update()

    def binned(self) -> tuple[TrendBucket, ...]:
        return self._binned

    def _target_count(self) -> int:
        if self._range_start is None or self._range_end is None:
            return 0
        span = max(1.0, (self._range_end - self._range_start).total_seconds())
        if self._range_key == "24h":
            return 24
        if self._range_key == "7d":
            return 7
        if self._range_key == "30d":
            return 30
        if self._range_key == "session":
            # Ten-minute bars for a single run.
            return min(48, max(1, ceil(span / 600)))
        return min(40, max(1, ceil(span / 3600)))

    def _bin_buckets(self) -> tuple[TrendBucket, ...]:
        count = self._target_count()
        if count == 0 or self._range_start is None or self._range_end is None:
            return ()
        span = max(1.0, (self._range_end - self._range_start).total_seconds())
        groups: list[list[TrendBucket]] = [[] for _ in range(count)]
        for bucket in self._buckets:
            # Stored buckets cannot be split at a rolling-range boundary.
            offset = (bucket.started_at - self._range_start).total_seconds()
            index = min(count - 1, max(0, int(offset / span * count)))
            groups[index].append(bucket)
        return tuple(
            _sum_buckets(self._range_start + timedelta(seconds=span * index / count), group)
            for index, group in enumerate(groups)
        )

    def _display_buckets(self, plot_width: float | None = None) -> tuple[TrendBucket, ...]:
        binned = self._binned
        if not binned or plot_width is None:
            return binned
        # Merge existing bins to keep bars legible at narrow widths.
        max_slots = max(1, int(plot_width // _MIN_BUCKET_WIDTH))
        if max_slots >= len(binned):
            return binned
        merged: list[list[TrendBucket]] = [[] for _ in range(max_slots)]
        for index, bucket in enumerate(binned):
            merged[min(max_slots - 1, index * max_slots // len(binned))].append(bucket)
        start = self._range_start or binned[0].started_at
        span = (
            (self._range_end - self._range_start).total_seconds()
            if self._range_start is not None and self._range_end is not None
            else 0.0
        )
        return tuple(
            _sum_buckets(start + timedelta(seconds=span * index / max_slots), group)
            for index, group in enumerate(merged)
        )

    def _visible_parts(self, bucket: TrendBucket) -> list[tuple[str, float]]:
        return [(key, value) for key, value in _bucket_parts(bucket) if key not in self._hidden]

    def _data_maximum(self, buckets: tuple[TrendBucket, ...]) -> float:
        if not buckets:
            return 0.0
        if self._mode == self.LINES:
            return max(
                (value for bucket in buckets for _key, value in self._visible_parts(bucket)),
                default=0.0,
            )
        return max(sum(value for _key, value in self._visible_parts(b)) for b in buckets)

    # -- geometry -----------------------------------------------------------

    def _plot_rect(self, left_margin: float = 48.0) -> QRect:
        return self.rect().adjusted(int(left_margin), 14, -14, -30)

    def _left_margin(self, top: float) -> float:
        # Widen the axis gutter for larger maximums so the value label never clips.
        return max(36.0, 14.0 + self.fontMetrics().horizontalAdvance(_tick_text(top)))

    def _layout(self) -> tuple[QRect, tuple[TrendBucket, ...], float, float]:
        provisional_rect = self._plot_rect()
        buckets = self._display_buckets(provisional_rect.width())
        if not buckets:
            return provisional_rect, buckets, 1.0, 1.0
        top, step = _nice_axis(self._data_maximum(buckets))
        return self._plot_rect(self._left_margin(top)), buckets, top, step

    def _slot_center(self, rect: QRect, count: int, index: int) -> float:
        return rect.left() + rect.width() * (index + 0.5) / count

    # -- interaction --------------------------------------------------------

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        rect, buckets, _top, _step = self._layout()
        hover_index: int | None = None
        hit_area = rect.adjusted(0, -14, 0, 30)
        if (
            rect.width() > 0
            and hit_area.contains(event.position().toPoint())
            and buckets
            and self._range_end is not None
        ):
            index = min(
                len(buckets) - 1,
                max(0, int((event.position().x() - rect.left()) / rect.width() * len(buckets))),
            )
            hover_index = index
            bucket = buckets[index]
            end = (
                self._range_start
                + (self._range_end - self._range_start) * (index + 1) / len(buckets)
                if self._range_start is not None
                else self._range_end
            )
            self.setToolTip(
                f"{bucket.started_at.astimezone():%d.%m %H:%M} – "
                f"{end.astimezone():%H:%M}\n" + "\n".join(_series_lines(bucket))
            )
        else:
            self.setToolTip("")
        if hover_index != self._hover_index:
            self._hover_index = hover_index
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        if self._hover_index is not None:
            self._hover_index = None
            self.update()
        super().leaveEvent(event)

    # -- painting -----------------------------------------------------------

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        palette = self.palette()
        rect, buckets, top, step = self._layout()
        if not buckets or not any(bucket.activity for bucket in buckets):
            painter.setPen(_muted(palette))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "За этот период действий нет")
            return
        self._paint_grid(painter, rect, top, step)
        slot = rect.width() / len(buckets)
        if self._hover_index is not None and self._hover_index < len(buckets):
            band = _hairline(palette, 22)
            painter.fillRect(
                QRectF(rect.left() + self._hover_index * slot, rect.top(), slot, rect.height()),
                band,
            )
        if self._mode == self.LINES:
            self._paint_lines(painter, rect, buckets, top)
        else:
            self._paint_bars(painter, rect, buckets, top)
        self._paint_time_axis(painter, rect, buckets)

    def _paint_grid(self, painter: QPainter, rect: QRect, top: float, step: float) -> None:
        palette = self.palette()
        label_width = max(1, rect.left() - 8)
        value = 0.0
        while value <= top + 1e-9:
            y = rect.bottom() - rect.height() * value / top
            painter.setPen(QPen(_hairline(palette, 110 if value == 0 else 45), 1))
            painter.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))
            painter.setPen(_muted(palette))
            painter.drawText(
                QRectF(0, y - 9, label_width, 18),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                _tick_text(value),
            )
            value += step

    def _paint_bars(
        self, painter: QPainter, rect: QRect, buckets: tuple[TrendBucket, ...], top: float
    ) -> None:
        slot = rect.width() / len(buckets)
        bar_width = max(2.0, min(_MAX_BAR_WIDTH, slot - 4.0))
        painter.setPen(Qt.PenStyle.NoPen)
        for index, bucket in enumerate(buckets):
            parts = [(key, value) for key, value in self._visible_parts(bucket) if value > 0]
            if not parts:
                continue
            left = self._slot_center(rect, len(buckets), index) - bar_width / 2
            baseline = float(rect.bottom())
            for position, (key, value) in enumerate(parts):
                height = rect.height() * value / top
                bottom = baseline - (_SEGMENT_GAP if position else 0.0)
                segment_top = baseline - height
                baseline = segment_top
                if bottom - segment_top < 1.0:
                    segment_top = bottom - 1.0
                segment = QRectF(left, segment_top, bar_width, bottom - segment_top)
                color = series_color(key, self.palette())
                if position == len(parts) - 1:
                    painter.fillPath(_top_rounded_rect(segment, _BAR_RADIUS), color)
                else:
                    painter.fillRect(segment, color)

    def _paint_lines(
        self, painter: QPainter, rect: QRect, buckets: tuple[TrendBucket, ...], top: float
    ) -> None:
        count = len(buckets)
        visible = [key for key, _label in SERIES_LABELS if key not in self._hidden]
        values = {key: [dict(_bucket_parts(bucket))[key] for bucket in buckets] for key in visible}
        drawn = [key for key in visible if any(values[key])]
        surface = _surface(self)
        for key in drawn:
            color = series_color(key, self.palette())
            points = [
                QPointF(
                    self._slot_center(rect, count, index),
                    rect.bottom() - rect.height() * value / top,
                )
                for index, value in enumerate(values[key])
            ]
            if len(drawn) == 1:
                wash = QColor(color)
                wash.setAlpha(28)
                area = QPainterPath(QPointF(points[0].x(), rect.bottom()))
                for point in points:
                    area.lineTo(point)
                area.lineTo(QPointF(points[-1].x(), rect.bottom()))
                area.closeSubpath()
                painter.fillPath(area, wash)
            pen = QPen(color, 2)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            line = QPainterPath(points[0])
            for point in points[1:]:
                line.lineTo(point)
            painter.drawPath(line)
            marked = [count - 1]
            if self._hover_index is not None and self._hover_index < count:
                marked.append(self._hover_index)
            for index in marked:
                painter.setPen(QPen(surface, 2))
                painter.setBrush(color)
                painter.drawEllipse(points[index], 4.0, 4.0)
        if self._hover_index is not None and self._hover_index < count:
            x = self._slot_center(rect, count, self._hover_index)
            painter.setPen(QPen(_hairline(self.palette(), 90), 1))
            painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))

    def _paint_time_axis(
        self, painter: QPainter, rect: QRect, buckets: tuple[TrendBucket, ...]
    ) -> None:
        label_format = (
            "%d.%m.%Y"
            if self._range_key == "all"
            else "%d.%m"
            if self._range_key in {"7d", "30d"}
            else "%H:%M"
            if self._range_key == "session"
            else "%d.%m %H:%M"
        )
        start = self._range_start or buckets[0].started_at
        end = self._range_end or (buckets[-1].started_at + timedelta(hours=1))
        span_seconds = max(1.0, (end - start).total_seconds())
        label_count = max(2, min(7, int(rect.width() / _MIN_LABEL_SPACING) + 1))
        label_box_width = 110
        painter.setPen(_muted(self.palette()))
        for tick in range(label_count):
            fraction = tick / (label_count - 1)
            moment = (start + timedelta(seconds=span_seconds * fraction)).astimezone()
            text = moment.strftime(label_format)
            if tick == 0:
                box_left, alignment = rect.left(), Qt.AlignmentFlag.AlignLeft
            elif tick == label_count - 1:
                box_left = rect.right() - label_box_width
                alignment = Qt.AlignmentFlag.AlignRight
            else:
                center_x = rect.left() + rect.width() * fraction
                box_left = int(center_x - label_box_width / 2)
                alignment = Qt.AlignmentFlag.AlignHCenter
            painter.drawText(box_left, rect.bottom() + 6, label_box_width, 20, alignment, text)


class Sparkline(QWidget):
    """A tiny trend line for a KPI tile; no axes, the tile carries the number."""

    def __init__(self, series: str) -> None:
        super().__init__()
        self._series = series
        self._values: tuple[float, ...] = ()
        self.setFixedHeight(30)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_values(self, values: tuple[float, ...]) -> None:
        self._values = values
        self.update()

    def paintEvent(self, _event) -> None:
        values = self._values
        if len(values) < 2 or not any(values):
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        area = QRectF(self.rect()).adjusted(4, 5, -6, -3)
        maximum = max(values) or 1.0
        points = [
            QPointF(
                area.left() + area.width() * index / (len(values) - 1),
                area.bottom() - area.height() * value / maximum,
            )
            for index, value in enumerate(values)
        ]
        color = series_color(self._series, self.palette())
        wash = QColor(color)
        wash.setAlpha(30)
        fill = QPainterPath(QPointF(points[0].x(), area.bottom()))
        for point in points:
            fill.lineTo(point)
        fill.lineTo(QPointF(points[-1].x(), area.bottom()))
        fill.closeSubpath()
        painter.fillPath(fill, wash)
        pen = QPen(color, 2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        line = QPainterPath(points[0])
        for point in points[1:]:
            line.lineTo(point)
        painter.drawPath(line)
        painter.setPen(QPen(_surface(self), 2))
        painter.setBrush(color)
        painter.drawEllipse(points[-1], 3.5, 3.5)


class KpiTile(QFrame):
    def __init__(self, title: str, series: str) -> None:
        super().__init__()
        self.setObjectName("metricCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 10)
        layout.setSpacing(2)
        header = QHBoxLayout()
        header.setSpacing(6)
        header.addWidget(_LegendSwatch(series))
        label = QLabel(title)
        label.setObjectName("metricLabel")
        header.addWidget(label)
        header.addStretch()
        layout.addLayout(header)
        self.value = QLabel("0")
        self.value.setObjectName("kpiValue")
        self.value.setAccessibleName(title)
        layout.addWidget(self.value)
        self.caption = QLabel("")
        self.caption.setObjectName("kpiCaption")
        layout.addWidget(self.caption)
        self.spark = Sparkline(series)
        layout.addWidget(self.spark)


class TimeBar(QWidget):
    """One horizontal bar split into the share of time spent in each state."""

    def __init__(self) -> None:
        super().__init__()
        self._segments: list[tuple[str, float, str]] = []
        self.setFixedHeight(14)
        self.setMouseTracking(True)
        self.setAccessibleName("Распределение времени")

    def set_segments(self, segments: list[tuple[str, float, str]]) -> None:
        self._segments = [segment for segment in segments if segment[1] > 0]
        self.update()

    def _rects(self) -> list[tuple[QRectF, str, float, str]]:
        total = sum(seconds for _label, seconds, _series in self._segments)
        if total <= 0:
            return []
        gaps = _SEGMENT_GAP * (len(self._segments) - 1)
        width = max(0.0, self.width() - gaps)
        rects = []
        x = 0.0
        for label, seconds, series in self._segments:
            segment_width = max(2.0, width * seconds / total)
            rects.append((QRectF(x, 0, segment_width, self.height()), label, seconds, series))
            x += segment_width + _SEGMENT_GAP
        return rects

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        tip = ""
        total = sum(seconds for _label, seconds, _series in self._segments) or 1.0
        for rect, label, seconds, _series in self._rects():
            if rect.contains(event.position()):
                duration = StatisticsPage._format_duration_ru(seconds)
                tip = f"{label}: {duration} ({seconds / total:.0%})"
        self.setToolTip(tip)
        super().mouseMoveEvent(event)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rects = self._rects()
        if not rects:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(_hairline(self.palette(), 40))
            painter.drawRoundedRect(QRectF(self.rect()), 4, 4)
            return
        painter.setPen(Qt.PenStyle.NoPen)
        for rect, _label, _seconds, series in rects:
            painter.setBrush(series_color(series, self.palette()))
            painter.drawRoundedRect(rect, 3, 3)


class RankedBars(QWidget):
    """Labelled horizontal bars, longest first, for the wait reasons."""

    _ROW = 26

    def __init__(self) -> None:
        super().__init__()
        self._rows: list[tuple[str, float]] = []
        self.setAccessibleName("Чего ждал бот")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_rows(self, rows: list[tuple[str, float]]) -> None:
        self._rows = rows
        self.setFixedHeight(max(1, len(rows)) * self._ROW)
        self.setAccessibleDescription(
            "; ".join(
                f"{label}: {StatisticsPage._format_duration_ru(value)}" for label, value in rows
            )
        )
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        palette = self.palette()
        metrics = self.fontMetrics()
        if not self._rows:
            painter.setPen(_muted(palette))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignVCenter, "Ожиданий не было.")
            return
        width = self.width()
        label_width = int(width * 0.42)
        value_width = 86
        track_left = label_width + 12
        track_width = max(10, width - track_left - value_width - 8)
        maximum = max(value for _label, value in self._rows) or 1.0
        bar_color = series_color("crates", palette)
        for index, (label, value) in enumerate(self._rows):
            top = index * self._ROW
            text_rect = QRect(0, top, label_width, self._ROW)
            painter.setPen(palette.text().color())
            painter.drawText(
                text_rect,
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                metrics.elidedText(label, Qt.TextElideMode.ElideRight, label_width),
            )
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(_hairline(palette, 28))
            track = QRectF(track_left, top + self._ROW / 2 - 4, track_width, 8)
            painter.drawRoundedRect(track, 4, 4)
            painter.setBrush(bar_color)
            filled = QRectF(track.left(), track.top(), max(8.0, track_width * value / maximum), 8)
            painter.drawRoundedRect(filled, 4, 4)
            painter.setPen(_muted(palette))
            painter.drawText(
                QRect(width - value_width, top, value_width, self._ROW),
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                StatisticsPage._format_duration_ru(value),
            )


class _LegendSwatch(QFrame):
    """Palette-aware colour dot for legends and tiles."""

    def __init__(self, series: str) -> None:
        super().__init__()
        self._series = series
        self.setFixedSize(10, 10)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = series_color(self._series, self.palette())
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawEllipse(self.rect())


class _SeriesChip(QPushButton):
    """Legend entry that also shows or hides its category on the chart."""

    def __init__(self, series: str, label: str) -> None:
        super().__init__(label)
        self.series = series
        self.setProperty("chip", True)
        self.setCheckable(True)
        self.setChecked(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Нажмите, чтобы скрыть или показать на графике")
        self.setStyleSheet("padding-left: 26px;")

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = series_color(self.series, self.palette())
        center = QPointF(15, self.height() / 2)
        if self.isChecked():
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
        else:
            painter.setPen(QPen(color, 1.5))
            painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(center, 5, 5)


def _segment_button(text: str, *, first: bool = False, last: bool = False) -> QPushButton:
    button = QPushButton(text)
    button.setProperty("segment", True)
    button.setProperty("first", first)
    button.setProperty("last", last)
    button.setCheckable(True)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


def _card_title(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("cardTitle")
    return label


class _NumericItem(QTableWidgetItem):
    def __lt__(self, other: QTableWidgetItem) -> bool:
        return float(self.data(Qt.ItemDataRole.UserRole)) < float(
            other.data(Qt.ItemDataRole.UserRole)
        )


_KPI_SERIES: tuple[tuple[str, str], ...] = (
    ("merge", "Объединения"),
    ("crates", "Ящики"),
    ("harvest", "Урожай"),
    ("orders", "Заказы"),
)


class StatisticsPage(AppPage):
    range_changed = Signal(str)
    export_requested = Signal(str)
    reset_requested = Signal()

    def __init__(self) -> None:
        super().__init__("Statistics", "Review persistent automation activity and reliability.")
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(14)

        toolbar = QHBoxLayout()
        self.range_select = FocusAwareComboBox()
        self.range_select.set_choices(_RANGES)
        self.range_select.setAccessibleName("Statistics time range")
        self.export_button = QPushButton("Export")
        self.reset_button = secondary_button("Reset statistics")
        range_label = QLabel("Range")
        range_label.setBuddy(self.range_select)
        toolbar.addWidget(range_label)
        toolbar.addWidget(self.range_select)
        toolbar.addStretch()
        toolbar.addWidget(self.export_button)
        toolbar.addWidget(self.reset_button)
        content_layout.addLayout(toolbar)

        # Headline numbers, each with its own small trend.
        tiles = QGridLayout()
        tiles.setSpacing(10)
        self.rate_tile = KpiTile("Действий в час", "other")
        tiles.addWidget(self.rate_tile, 0, 0)
        self.series_tiles: dict[str, KpiTile] = {}
        for column, (key, title) in enumerate(_KPI_SERIES, start=1):
            tile = KpiTile(title, key)
            self.series_tiles[key] = tile
            tiles.addWidget(tile, 0, column)
        for column in range(len(_KPI_SERIES) + 1):
            tiles.setColumnStretch(column, 1)
        content_layout.addLayout(tiles)

        # Main chart.
        trend_card = QFrame()
        trend_card.setObjectName("card")
        trend_layout = QVBoxLayout(trend_card)
        trend_layout.setContentsMargins(16, 14, 16, 12)
        trend_layout.setSpacing(10)
        header = QHBoxLayout()
        header.addWidget(_card_title("Полезные действия по времени"))
        header.addStretch()
        self.bars_button = _segment_button("Столбцы", first=True)
        self.lines_button = _segment_button("Линии", last=True)
        self.bars_button.setChecked(True)
        self.mode_group = QButtonGroup(self)
        self.mode_group.setExclusive(True)
        segments = QHBoxLayout()
        segments.setSpacing(0)
        for button in (self.bars_button, self.lines_button):
            self.mode_group.addButton(button)
            segments.addWidget(button)
        header.addLayout(segments)
        trend_layout.addLayout(header)

        legend = QHBoxLayout()
        legend.setSpacing(6)
        self.series_chips: dict[str, _SeriesChip] = {}
        self.trend: ActivityTrend
        for key, label in SERIES_LABELS:
            chip = _SeriesChip(key, label)
            chip.toggled.connect(lambda shown, key=key: self.trend.set_series_visible(key, shown))
            self.series_chips[key] = chip
            legend.addWidget(chip)
        legend.addStretch()
        trend_layout.addLayout(legend)

        self.trend = ActivityTrend()
        trend_layout.addWidget(self.trend)
        self.trend_hint = QLabel()
        self.trend_hint.setObjectName("pageSubtitle")
        self.trend_hint.setWordWrap(True)
        trend_layout.addWidget(self.trend_hint)

        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setStyleSheet("color: palette(mid);")
        trend_layout.addWidget(divider)
        totals = QGridLayout()
        totals.setHorizontalSpacing(24)
        totals.setVerticalSpacing(2)
        self.actions_value = self._total(totals, 0, "Объединения и перемещения")
        self.interactions_value = self._total(totals, 1, "Урожай и расчистка")
        self.workflows_value = self._total(totals, 2, "Заказы, ящики-награды и прочее")
        self.reliability_value = self._total(totals, 3, "Сбои")
        trend_layout.addLayout(totals)
        content_layout.addWidget(trend_card)

        # Time distribution next to the live activity panel.
        lower = QHBoxLayout()
        lower.setSpacing(14)
        time_card = QFrame()
        time_card.setObjectName("card")
        time_layout = QVBoxLayout(time_card)
        time_layout.setContentsMargins(16, 14, 16, 14)
        time_layout.setSpacing(10)
        time_layout.addWidget(_card_title("Куда уходит время"))
        self.time_bar = TimeBar()
        time_layout.addWidget(self.time_bar)
        self.time_legend = QHBoxLayout()
        self.time_legend.setSpacing(16)
        time_layout.addLayout(self.time_legend)
        self.time_summary = QLabel("Нет данных")
        self.time_summary.setObjectName("pageSubtitle")
        self.time_summary.setWordWrap(True)
        time_layout.addWidget(self.time_summary)
        waits_title = QLabel("Чего ждал")
        waits_title.setObjectName("metricLabel")
        time_layout.addSpacing(4)
        time_layout.addWidget(waits_title)
        self.wait_bars = RankedBars()
        time_layout.addWidget(self.wait_bars)
        time_layout.addStretch()
        # Plain-text copy of the wait list for screen readers and tests.
        self.time_breakdown = QLabel()
        self.time_breakdown.setTextFormat(Qt.TextFormat.PlainText)
        lower.addWidget(time_card, 3)

        self.activity_panel = ActivityPanel()
        lower.addWidget(self.activity_panel, 2)
        content_layout.addLayout(lower)

        details_row = QHBoxLayout()
        self.details_button = secondary_button("Подробно ▸")
        self.details_button.setCheckable(True)
        self.details_button.setAccessibleName("Показать подробную таблицу")
        details_row.addWidget(self.details_button)
        details_row.addStretch()
        content_layout.addLayout(details_row)

        # Everything scrolls, so the details table below the cards stays reachable.
        sections = scrollable_sections(self.page_layout)
        sections.addWidget(content)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(("Metric", "Breakdown", "Value"))
        self.table.setAccessibleName("Statistics breakdown")
        configure_policy_view(self.table)
        # Qt does not grow rows for wrapped text; disable wrapping so ElideRight applies.
        self.table.setWordWrap(False)
        self.table.setHorizontalHeader(BulkToggleHeader({}, self.table))
        self.table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeMode.ResizeToContents
        )
        self.table.setSortingEnabled(True)
        self.table.sortByColumn(0, Qt.SortOrder.AscendingOrder)
        self.table.horizontalHeader().setSortIndicatorShown(False)
        self.table.setMinimumHeight(360)
        sections.addWidget(self.table)
        self.table.hide()
        sections.addStretch()
        self.details_button.toggled.connect(self._toggle_details)
        self.status_label = StatusLabel("Statistics have not been loaded.")
        self.page_layout.addWidget(self.status_label)

        self.range_select.currentIndexChanged.connect(self._range_selected)
        self.export_button.clicked.connect(lambda: self.export_requested.emit(self.range_key))
        self.reset_button.clicked.connect(self.reset_requested)
        self.bars_button.toggled.connect(
            lambda checked: self.trend.set_mode(
                ActivityTrend.BARS if checked else ActivityTrend.LINES
            )
        )
        self._last_snapshot: StatisticsSnapshot | None = None
        self._row_keys: list[tuple[str, tuple[tuple[str, str], ...]]] = []

    @property
    def range_key(self) -> str:
        return str(self.range_select.currentData())

    @staticmethod
    def _total(layout: QGridLayout, column: int, title: str) -> QLabel:
        label = QLabel(title)
        label.setObjectName("metricLabel")
        value = QLabel("0")
        value.setObjectName("totalsValue")
        value.setAccessibleName(title)
        layout.addWidget(label, 0, column)
        layout.addWidget(value, 1, column)
        return value

    def _toggle_details(self, shown: bool) -> None:
        self.table.setVisible(shown)
        self.details_button.setText("Подробно ▾" if shown else "Подробно ▸")

    @staticmethod
    def _state_seconds(rows: tuple[StatisticsRow, ...]) -> dict[str, float]:
        states: dict[str, float] = {}
        for row in rows:
            if row.metric == "duration.seconds":
                state = dict(row.dimensions).get("state", "")
                states[state] = states.get(state, 0.0) + row.value
        return states

    def _clear_time_legend(self) -> None:
        while self.time_legend.count():
            item = self.time_legend.takeAt(0)
            if item is None:
                continue
            widget = item.widget()
            inner = item.layout()
            if widget is not None:
                widget.deleteLater()
            elif inner is not None:
                while inner.count():
                    child = inner.takeAt(0)
                    child_widget = child.widget() if child is not None else None
                    if child_widget is not None:
                        child_widget.deleteLater()
                inner.deleteLater()

    def _update_time(self, rows: tuple[StatisticsRow, ...]) -> None:
        states = self._state_seconds(rows)
        waits: dict[str, float] = {}
        for row in rows:
            if row.metric == "wait.seconds":
                reason = wait_reason(dict(row.dimensions).get("reason"))
                waits[reason] = waits.get(reason, 0.0) + row.value
        total = sum(states.values())
        self._clear_time_legend()
        if total <= 0:
            self.time_bar.set_segments([])
            self.time_summary.setText("Нет данных — запустите бота")
            self.time_breakdown.setText("")
            self.wait_bars.set_rows([])
            return
        segments = []
        parts = []
        for state, label, series in _STATE_LABELS:
            seconds = states.get(state, 0.0)
            if seconds < 1:
                continue
            segments.append((label, seconds, series))
            parts.append(f"{label.lower()}: {self._format_duration_ru(seconds)}")
            entry = QHBoxLayout()
            entry.setSpacing(6)
            entry.addWidget(_LegendSwatch(series))
            text = QLabel(f"{label} <b>{seconds / total:.0%}</b>")
            text.setToolTip(self._format_duration_ru(seconds))
            entry.addWidget(text)
            self.time_legend.addLayout(entry)
        self.time_legend.addStretch()
        self.time_bar.set_segments(segments)
        self.time_summary.setText(
            f"Всего {self._format_duration_ru(total)}: " + " · ".join(parts) + "."
        )
        top = sorted(waits.items(), key=lambda item: item[1], reverse=True)[:6]
        self.wait_bars.set_rows(top)
        self.time_breakdown.setText(
            "\n".join(f"• {reason}: {self._format_duration_ru(seconds)}" for reason, seconds in top)
            if top
            else "Ожиданий не было."
        )

    def _update_tiles(self, snapshot: StatisticsSnapshot | None) -> None:
        binned = self.trend.binned()
        totals: dict[str, float] = {}
        activity = 0.0
        for bucket in snapshot.trend if snapshot is not None else ():
            activity += bucket.activity
            for key, value in bucket.series:
                totals[key] = totals.get(key, 0.0) + value
        for key, tile in self.series_tiles.items():
            value = totals.get(key, 0.0)
            tile.value.setText(self._number(value))
            tile.caption.setText(
                f"{value / activity:.0%} всех действий" if activity > 0 else "пока нет"
            )
            tile.spark.set_values(tuple(dict(bucket.series).get(key, 0.0) for bucket in binned))
        states = self._state_seconds(snapshot.rows) if snapshot is not None else {}
        active = sum(states.get(state, 0.0) for state in ("running", "waiting", "idle"))
        if active >= 60:
            self.rate_tile.value.setText(self._number(round(activity / (active / 3600))))
            self.rate_tile.caption.setText(f"за {self._format_duration_ru(active)} работы")
        else:
            self.rate_tile.value.setText("—")
            self.rate_tile.caption.setText("мало данных")
        self.rate_tile.spark.set_values(tuple(bucket.activity for bucket in binned))

    def _trend_hint(self, snapshot: StatisticsSnapshot) -> str:
        interval = {
            "24h": "один час",
            "7d": "один день",
            "30d": "один день",
            "all": "равный отрезок всего времени",
            "session": "10 минут (у длинных запусков — больше)",
        }[snapshot.range_key]
        hint = f"Каждый столбец — {interval}."
        binned = self.trend.binned()
        if binned:
            peak = max(binned, key=lambda bucket: bucket.activity)
            if peak.activity > 0:
                moment = peak.started_at.astimezone()
                when = (
                    f"{moment:%H:%M}"
                    if snapshot.range_key in {"session", "24h"}
                    else f"{moment:%d.%m}"
                )
                hint += f" Пик — {when}: {self._number(peak.activity)} действий."
        return hint + " Наведите мышь, чтобы увидеть цифры; нажмите на категорию, чтобы скрыть её."

    @staticmethod
    def _format_duration_ru(seconds: float) -> str:
        total_seconds = int(round(seconds))
        hours, remainder = divmod(total_seconds, 3600)
        minutes, remaining_seconds = divmod(remainder, 60)
        if hours:
            return f"{hours} ч {minutes} мин"
        if minutes:
            return f"{minutes} мин {remaining_seconds} с"
        return f"{remaining_seconds} с"

    def _range_selected(self) -> None:
        self.range_changed.emit(self.range_key)

    def set_snapshot(self, snapshot: StatisticsSnapshot | None) -> None:
        if snapshot is None:
            self._last_snapshot = None
            self._row_keys = []
            self.status_label.set_error("Statistics are unavailable.")
            for card_value in (
                self.actions_value,
                self.interactions_value,
                self.workflows_value,
            ):
                card_value.setText("0")
            self.reliability_value.setText("0")
            self.table.setRowCount(0)
            self.trend.set_buckets(())
            self._update_tiles(None)
            self._update_time(())
            return
        if snapshot == self._last_snapshot:
            return
        self._last_snapshot = snapshot
        actions = snapshot.total("action.")
        interactions = snapshot.total("interaction.")
        workflows = snapshot.total("workflow.") + snapshot.total("shop.")
        # Matches the reliability trend's own definition (observability/statistics.py):
        # recoveries, board-blocks, and action failures, plus literal warnings/errors.
        reliability = snapshot.total("reliability.", "warnings", "errors")
        self.actions_value.setText(self._number(actions))
        self.interactions_value.setText(self._number(interactions))
        self.workflows_value.setText(self._number(workflows))
        self.reliability_value.setText(self._number(reliability))
        self.trend.set_buckets(
            snapshot.trend,
            snapshot.range_key,
            snapshot.range_start_at,
            snapshot.range_end_at,
        )
        self.trend_hint.setText(self._trend_hint(snapshot))
        self._update_tiles(snapshot)
        self._update_time(snapshot.rows)
        self._update_table(snapshot.rows)
        self.status_label.set_status(f"{len(snapshot.rows)} aggregate breakdowns")

    def _update_table(self, rows: tuple[StatisticsRow, ...]) -> None:
        new_keys = [(row.metric, row.dimensions) for row in rows]
        if new_keys == self._row_keys:
            # Sorting changes table row positions; locate rows by their stored keys.
            position_by_key: dict[tuple[str, tuple[tuple[str, str], ...]], int] = {}
            for row_index in range(self.table.rowCount()):
                key_item = self.table.item(row_index, 0)
                if key_item is not None:
                    position_by_key[key_item.data(Qt.ItemDataRole.UserRole)] = row_index
            changed = False
            for row in rows:
                position = position_by_key.get((row.metric, row.dimensions))
                if position is None:
                    continue
                item = self.table.item(position, 2)
                if item is not None and item.data(Qt.ItemDataRole.UserRole) != row.value:
                    item.setText(self._display_value(row.metric, row.value))
                    item.setData(Qt.ItemDataRole.UserRole, row.value)
                    changed = True
            if changed:
                header = self.table.horizontalHeader()
                self.table.sortItems(header.sortIndicatorSection(), header.sortIndicatorOrder())
            return
        self._row_keys = new_keys
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            metric_text = row.metric.replace("_", " ").replace(".", " › ").title()
            metric = QTableWidgetItem(metric_text)
            metric.setData(Qt.ItemDataRole.UserRole, (row.metric, row.dimensions))
            metric.setToolTip(self._metric_tooltip(row.metric, metric_text))
            details_text = (
                " · ".join(
                    f"{key.replace('_', ' ').title()}: {value.replace('_', ' ').title()}"
                    for key, value in row.dimensions
                )
                or "All"
            )
            details = QTableWidgetItem(details_text)
            details.setToolTip(details_text)
            value = _NumericItem(self._display_value(row.metric, row.value))
            value.setData(Qt.ItemDataRole.UserRole, row.value)
            value.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(row_index, 0, metric)
            self.table.setItem(row_index, 1, details)
            self.table.setItem(row_index, 2, value)
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setSortIndicatorShown(False)

    @staticmethod
    def _number(value: float) -> str:
        numeric = float(value)
        return f"{int(numeric):,}" if numeric.is_integer() else f"{numeric:,.1f}"

    @staticmethod
    def _format_duration(seconds: float) -> str:
        total_seconds = int(round(seconds))
        hours, remainder = divmod(total_seconds, 3600)
        minutes, remaining_seconds = divmod(remainder, 60)
        if hours:
            return f"{hours}h {minutes}m"
        if minutes:
            return f"{minutes}m"
        return f"{remaining_seconds}s"

    @classmethod
    def _display_value(cls, metric: str, value: float) -> str:
        # duration.* accumulates raw seconds; every other metric is a plain
        # occurrence/quantity count, so only durations need unit conversion.
        if metric.startswith("duration."):
            return cls._format_duration(value)
        return cls._number(value)

    @classmethod
    def _metric_tooltip(cls, metric: str, metric_text: str) -> str:
        if cls._counted_in_cards(metric):
            return metric_text
        return f"{metric_text}\nNot included in the summary cards above."

    @staticmethod
    def _counted_in_cards(metric: str) -> bool:
        return metric.startswith(
            ("action.", "interaction.", "workflow.", "shop.", "reliability.")
        ) or metric in {"warnings", "errors"}
