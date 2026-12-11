"""Shared construction for sortable policy trees."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from PySide6.QtCore import QModelIndex, QPersistentModelIndex, QRect, QSize
from PySide6.QtGui import QCursor, QPainter, QPalette
from PySide6.QtWidgets import QApplication, QTreeWidget

from farm_merge_valet.gui.components.bulk_header import BulkToggleHeader
from farm_merge_valet.gui.components.metrics import POLICY_TREE_INDENTATION
from farm_merge_valet.gui.components.policy_view import (
    PolicyTreeToolbar,
    configure_policy_view,
)

_SELECTION_MARK_WIDTH = 3


class PolicyTreeWidget(QTreeWidget):
    """A policy tree whose expander column matches the row it belongs to.

    Qt paints the branch area (the arrows and the indentation) with the plain
    base color, so alternating, hovered and selected rows otherwise show a
    differently colored block at their left edge.
    """

    def drawBranches(
        self, painter: QPainter, rect: QRect, index: QModelIndex | QPersistentModelIndex
    ) -> None:
        app = QApplication.instance()
        palette = app.palette() if isinstance(app, QApplication) else self.palette()
        selected = self.selectionModel() is not None and self.selectionModel().isRowSelected(
            index.row(), index.parent()
        )
        hovered = self.indexAt(self.viewport().mapFromGlobal(QCursor.pos())).siblingAtColumn(
            0
        ) == index.sibling(index.row(), 0)
        row_height = max(1, rect.height())
        alternate = (
            self.alternatingRowColors()
            and ((rect.top() + self.verticalOffset()) // row_height) % 2 == 1
        )
        if selected:
            fill = palette.color(QPalette.ColorRole.Mid)
        elif hovered:
            fill = palette.color(QPalette.ColorRole.Button)
        elif alternate:
            fill = palette.color(QPalette.ColorRole.AlternateBase)
        else:
            fill = palette.color(QPalette.ColorRole.Base)
        # One extra pixel overlaps the row's own cell so fractional display
        # scaling (125%, 150%) leaves no blended seam between the two.
        painter.fillRect(rect.adjusted(0, 0, 1, 0), fill)
        painter.fillRect(
            rect.left(), rect.bottom(), rect.width() + 1, 1, palette.color(QPalette.ColorRole.Mid)
        )
        if selected:
            painter.fillRect(
                rect.left(),
                rect.top(),
                _SELECTION_MARK_WIDTH,
                rect.height(),
                palette.color(QPalette.ColorRole.Link),
            )
        super().drawBranches(painter, rect, index)


@dataclass(frozen=True)
class PolicyTreeScaffold:
    tree: QTreeWidget
    header: BulkToggleHeader
    toolbar: PolicyTreeToolbar


def create_policy_tree(
    *,
    header_labels: tuple[str, ...],
    bulk_labels: Mapping[int, str],
    accessible_name: str,
    search_placeholder: str,
    search_accessible_name: str,
    scope: str,
    icon_size: QSize,
    minimum_section_size: int | None = None,
) -> PolicyTreeScaffold:
    tree = PolicyTreeWidget()
    tree.setHeaderLabels(header_labels)
    header = BulkToggleHeader(bulk_labels, tree)
    tree.setHeader(header)
    configure_policy_view(tree)
    tree.setRootIsDecorated(True)
    tree.setIndentation(POLICY_TREE_INDENTATION)
    tree.setIconSize(icon_size)
    tree.setUniformRowHeights(True)
    tree.setMouseTracking(True)
    tree.setAccessibleName(accessible_name)
    if minimum_section_size is not None:
        header.setMinimumSectionSize(minimum_section_size)
    toolbar = PolicyTreeToolbar(
        tree,
        placeholder=search_placeholder,
        accessible_name=search_accessible_name,
        scope=scope,
    )
    return PolicyTreeScaffold(tree, header, toolbar)
