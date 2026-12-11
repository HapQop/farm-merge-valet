"""The train station popup must never be treated as an advert to dismiss."""

import json
import re
import shutil
import subprocess

import pytest

from farm_merge_valet.cdp.scripts import _HEALTH_EXPRESSION, _dismiss_overlay_expression

_NODE = shutil.which("node")


def _classification_snippet(script: str) -> str:
    match = re.search(
        r"  const trainStationPopup = .*?'_upsellPopupOptions' in activePopup\);",
        script,
        re.DOTALL,
    )
    assert match is not None
    return match.group(0)


def _is_promotional(snippet: str, popup: str, train_popup: str = "null") -> bool:
    program = f"""
const services = {{specialOfferService: {{}}, recurringConversionService: {{}}}};
const levelUpPopup = null;
globalThis.window = {{__fmvTrainPopup: null}};
const activePopup = {popup};
window.__fmvTrainPopup = {train_popup} === 'self' ? activePopup : null;
const activePopupService = activePopup?.service || activePopup?._service;
{snippet}
console.log(JSON.stringify(Boolean(promotionalPopup)));
"""
    result = subprocess.run(
        [_NODE, "-e", program], capture_output=True, text=True, check=True, timeout=20
    )
    return json.loads(result.stdout)


@pytest.mark.skipif(_NODE is None, reason="node is not installed")
@pytest.mark.parametrize(
    "script", [_HEALTH_EXPRESSION, _dismiss_overlay_expression(1)], ids=["health", "dismiss"]
)
def test_train_station_popup_with_ticket_upsell_is_not_promotional(script: str) -> None:
    snippet = _classification_snippet(script)
    advert = "{close() {}, _upsellPopupOptions: {}}"
    train = "{close() {}, _upsellPopupOptions: {}, _onVisitButtonPressed() {}}"

    assert _is_promotional(snippet, advert) is True
    assert _is_promotional(snippet, train) is False
    assert _is_promotional(snippet, "{close() {}, _upsellPopupOptions: {}}", "'self'") is False
    assert _is_promotional(snippet, "null") is False
