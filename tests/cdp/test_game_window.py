from __future__ import annotations

from typing import Any

import pytest

from farm_merge_valet.cdp import targets


@pytest.fixture
def fake_browser(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    state: dict[str, Any] = {
        "bounds": {"left": -7, "top": -7, "width": 1552, "height": 832, "windowState": "maximized"},
        "calls": [],
    }
    monkeypatch.setattr(
        targets,
        "_load_json_endpoint",
        lambda _port, _path: {"webSocketDebuggerUrl": "ws://127.0.0.1:9222/devtools/browser/x"},
    )
    monkeypatch.setattr(targets, "_load_targets", lambda _port: [{"id": "page-1", "type": "page"}])
    monkeypatch.setattr(targets, "discover_game_targets", lambda _targets, _title=None: ())

    def command(_ws: str, method: str, params: dict[str, Any] | None = None, **_kw: Any):
        if method == "Browser.getWindowForTarget":
            return {"windowId": 7, "bounds": dict(state["bounds"])}
        assert method == "Browser.setWindowBounds"
        state["calls"].append(params["bounds"])
        state["bounds"].update(params["bounds"])
        return {}

    monkeypatch.setattr(targets, "_command_target", command)
    targets._hidden_window_bounds.clear()
    return state


def test_hiding_moves_the_window_off_screen_instead_of_minimizing(fake_browser) -> None:
    assert targets.set_game_window_hidden(9222, True) is True

    assert fake_browser["bounds"]["windowState"] == "normal"
    assert fake_browser["bounds"]["left"] <= -10000
    assert all(call.get("windowState") != "minimized" for call in fake_browser["calls"])


def test_showing_restores_the_previous_position_and_maximized_state(fake_browser) -> None:
    targets.set_game_window_hidden(9222, True)

    assert targets.set_game_window_hidden(9222, False) is False

    assert fake_browser["bounds"]["left"] == -7
    assert fake_browser["bounds"]["width"] == 1552
    assert fake_browser["bounds"]["windowState"] == "maximized"


def test_toggle_shows_a_window_that_is_already_off_screen(fake_browser) -> None:
    # The bot app was restarted while the window was hidden: the toggle must
    # bring it back rather than "hide" it again and remember the off-screen spot.
    fake_browser["bounds"].update(left=-20000, top=0, windowState="normal")

    assert targets.toggle_game_window(9222) is False

    assert fake_browser["bounds"]["left"] > -10000


def test_show_hidden_window_leaves_a_visible_window_alone(fake_browser) -> None:
    assert targets.show_hidden_game_window(9222) is False
    assert fake_browser["calls"] == []
