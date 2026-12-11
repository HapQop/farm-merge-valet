"""The free timer skip and Discovery Book claim scripts, run against fake game objects."""

import json
import shutil
import subprocess

import pytest

from farm_merge_valet.cdp.scripts import (
    _DISCOVERY_CLAIM_EXPRESSION,
    _FREE_TIMER_SKIP_EXPRESSION,
)

_NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(_NODE is None, reason="node is not installed")


def _run(setup: str, expression: str, report: str) -> object:
    program = f"""
const window = {{}};
{setup}
const result = {expression.strip()};
console.log(JSON.stringify({{result, report: {report}}}));
"""
    output = subprocess.run(
        [_NODE, "-e", program], capture_output=True, text=True, check=True, timeout=20
    )
    return json.loads(output.stdout)


_BUTTON = """
function button(visible) {
  const listeners = {};
  return {visible, _isEnabled: true, pressed: [],
    listeners(name) { return listeners[name] || []; },
    on(name, fn) { (listeners[name] ||= []).push(fn); },
    emit(name, event) {
      this.pressed.push(name);
      (listeners[name] || []).forEach((fn) => fn(event));
    }};
}
function popout(label, visible, armed) {
  const free = button(visible);
  const item = {showFreeButton() {}, _freeButton: free, _timer: {_label: label}, skipped: false};
  if (armed) free.on('pointerup', () => { item.skipped = true; });
  return item;
}
"""


def test_free_skip_presses_only_a_button_the_game_is_showing() -> None:
    setup = (
        _BUTTON
        + """
const hidden = popout('Cooldown:1,1', false, true);
const offered = popout('Cooldown:71,65', true, true);
window.__fmvGameplayServices = {popout: {_popouts: [hidden, offered]}};
"""
    )
    data = _run(setup, _FREE_TIMER_SKIP_EXPRESSION, "[hidden.skipped, offered.skipped]")
    assert data["result"] == {"status": "submitted", "detail": "Cooldown:71,65"}
    assert data["report"] == [False, True]


def test_free_skip_reports_when_nothing_is_offered() -> None:
    setup = (
        _BUTTON
        + """
window.__fmvGameplayServices = {popout: {_popouts: [popout('a', true, false)]}};
"""
    )
    data = _run(setup, _FREE_TIMER_SKIP_EXPRESSION, "null")
    assert data["result"] == {"status": "rejected", "detail": "no-free-skip"}


def test_discovery_claim_pays_configured_rewards_like_the_book_popup() -> None:
    setup = """
const unclaimed = new Set(['goat_3', 'mystery_item']);
const inventory = {added: [], addAmount(key, amount) { this.added.push([key, amount]); }};
const discovery = {
  getUnclaimedItems: () => [...unclaimed],
  isDiscoveryUnclaimed: (id) => unclaimed.has(id),
  discoveryClaimed: (object) => unclaimed.delete(object.ID),
};
const tabs = [{fields: [{objects: [{id: 'goat_3', discoveryReward: {key: 'gems', amount: 2}}]}]}];
window.__fmvOrdersService = {_recipes: {_services: {discovery, inventory,
  configService: {_configRaw: {discovery_tab_data: {tabs}}}}}};
"""
    data = _run(
        setup, _DISCOVERY_CLAIM_EXPRESSION, "{added: inventory.added, left: [...unclaimed]}"
    )
    assert data["result"]["status"] == "submitted"
    assert json.loads(data["result"]["detail"]) == [{"id": "goat_3", "key": "gems", "amount": 2}]
    assert data["report"] == {"added": [["gems", 2]], "left": ["mystery_item"]}
