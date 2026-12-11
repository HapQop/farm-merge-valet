"""Auto-hiding toasts must never be treated as a blocking popup."""

import json
import re
import shutil
import subprocess

import pytest

from farm_merge_valet.cdp.scripts import _overlay_context_expression

_NODE = shutil.which("node")


def _passive(popup: str) -> bool:
    script = _overlay_context_expression()
    match = re.search(r"  const toastPopup = .*?\n  const activePopup", script, re.DOTALL)
    assert match is not None
    snippet = match.group(0).removesuffix("\n  const activePopup")
    program = f"""
{snippet}
const popup = {popup};
console.log(JSON.stringify(Boolean(passivePopup(popup))));
"""
    result = subprocess.run(
        [_NODE, "-e", program], capture_output=True, text=True, check=True, timeout=20
    )
    return json.loads(result.stdout)


@pytest.mark.skipif(_NODE is None, reason="node is not installed")
def test_swipeable_auto_hiding_quest_toast_is_passive() -> None:
    quest_toast = (
        "{getToastHeight() {}, _scheduleAutoHide() {}, close() {}, interactiveChildren: true}"
    )
    plain_toast = "{getToastHeight() {}, close() {}, interactiveChildren: false}"
    real_popup = "{close() {}, interactiveChildren: true, children: []}"
    interactive_toast = "{getToastHeight() {}, close() {}, interactiveChildren: true}"

    assert _passive(quest_toast) is True
    assert _passive(plain_toast) is True
    assert _passive(real_popup) is False
    assert _passive(interactive_toast) is False
