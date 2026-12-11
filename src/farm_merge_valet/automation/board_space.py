"""Shared board-capacity assessment for automation workflows."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from farm_merge_valet.automation.phases import Phase
from farm_merge_valet.core.merge_planner import MergeAction

# At least this many supply crates waiting while no more than this many cells
# are free counts as crate pressure (see BoardSpaceAssessment.crate_pressure).
CRATE_PRESSURE_BACKLOG = 10
CRATE_PRESSURE_EMPTY_CELLS = 3


class BoardSpaceStatus(Enum):
    AVAILABLE = "available"
    RECOVERABLE = "recoverable"
    BLOCKED = "blocked"


@dataclass(frozen=True)
class BoardSpaceRequest:
    requester: str
    required_empty_cells: int
    resume_phase: Phase
    action_key: tuple[object, ...] = ()


@dataclass(frozen=True)
class BoardSpaceAssessment:
    empty_cells: int
    reserve: int
    merge_actions: tuple[MergeAction, ...]
    # Many supply crates are waiting but only a few cells are free: free space
    # with whatever merges are ready instead of slowly gathering groups of five.
    crate_pressure: bool = False

    @property
    def full(self) -> bool:
        return self.empty_cells == 0

    @property
    def needs_merge(self) -> bool:
        return (
            self.full
            or (self.empty_cells <= self.reserve and bool(self.merge_actions))
            or (self.crate_pressure and bool(self.merge_actions))
        )

    def status_for(self, required_empty_cells: int) -> BoardSpaceStatus:
        if self.empty_cells >= required_empty_cells:
            return BoardSpaceStatus.AVAILABLE
        if self.merge_actions:
            return BoardSpaceStatus.RECOVERABLE
        return BoardSpaceStatus.BLOCKED
