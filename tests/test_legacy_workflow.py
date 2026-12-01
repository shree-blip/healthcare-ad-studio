import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_legacy_commands_still_render_a_sample():
    if not os.path.exists("/System/Library/Fonts/Supplemental/Arial Bold.ttf"):
        # The existing scripts ask for these Mac font paths. CI copies a font there first.
        return
    out = os.path.join(ROOT, "out", "legacy-ci")
    proc = subprocess.run(
        [sys.executable, os.path.join(ROOT, "scripts", "run_legacy_sample.py"), "--out", out],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise AssertionError(proc.stdout[-2000:] + "\n" + proc.stderr[-2000:])
    assert os.path.exists(os.path.join(out, "Ad_9x16.mp4"))
    assert os.path.exists(os.path.join(out, "out4", "Consult_4x5.jpg"))
    assert os.path.exists(os.path.join(out, "out9", "Consult_9x16.jpg"))
