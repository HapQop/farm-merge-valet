from __future__ import annotations

import json
from pathlib import Path

from farm_merge_valet.browser.manager import recenter_saved_window


def _write_placement(profile: Path, **placement: object) -> Path:
    preferences = profile / "Default" / "Preferences"
    preferences.parent.mkdir(parents=True)
    preferences.write_text(
        json.dumps({"browser": {"window_placement": placement}, "other": "kept"}),
        encoding="utf-8",
    )
    return preferences


def test_an_off_screen_saved_window_is_moved_to_the_centre(tmp_path: Path) -> None:
    preferences = _write_placement(
        tmp_path,
        left=-1522,
        top=0,
        right=33,
        bottom=832,
        maximized=False,
        work_area_left=0,
        work_area_top=0,
        work_area_right=1536,
        work_area_bottom=816,
    )

    assert recenter_saved_window(tmp_path) is True

    data = json.loads(preferences.read_text(encoding="utf-8"))
    placement = data["browser"]["window_placement"]
    assert placement["left"] >= 0 and placement["right"] <= 1536
    assert placement["top"] >= 0 and placement["bottom"] <= 816
    assert placement["left"] + placement["right"] == 1536  # centred horizontally
    assert data["other"] == "kept"


def test_a_visible_saved_window_is_left_alone(tmp_path: Path) -> None:
    preferences = _write_placement(
        tmp_path,
        left=100,
        top=50,
        right=1300,
        bottom=800,
        maximized=True,
        work_area_left=0,
        work_area_top=0,
        work_area_right=1536,
        work_area_bottom=816,
    )
    before = preferences.read_text(encoding="utf-8")

    assert recenter_saved_window(tmp_path) is False
    assert preferences.read_text(encoding="utf-8") == before


def test_a_missing_profile_is_ignored(tmp_path: Path) -> None:
    assert recenter_saved_window(tmp_path) is False
