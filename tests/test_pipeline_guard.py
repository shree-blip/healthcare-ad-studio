import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from studio.render import export_blocked


def test_original_render_script_is_unchanged():
    text = open(os.path.join(ROOT, "scripts", "render.py"), encoding="utf-8").read()
    assert "zoompan" in text
    assert "studio" not in text
    assert "compliance" not in text


def test_policy_failure_does_not_block_unless_strict():
    failed = {"pass": False}
    assert export_blocked({}, failed) is False
    assert export_blocked({"compliance_mode": "warn"}, failed) is False
    assert export_blocked({"compliance_mode": "strict"}, failed) is True
    assert export_blocked({"compliance_mode": "strict"}, {"pass": True}) is False
