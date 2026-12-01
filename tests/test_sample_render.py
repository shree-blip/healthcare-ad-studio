import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from studio.sample import run_sample


def test_sample_pipeline_meets_the_delivery_bar():
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        return
    report = run_sample()
    assert report.get("rendered") is True, report.get("compliance")
    technical = report["technical"]
    assert technical["width"] == 1080
    assert technical["height"] == 1920
    assert technical["video_codec"] == "h264"
    assert "high" in (technical["profile"] or "").lower()
    assert technical["audio_codec"] == "aac"
    assert technical["sample_rate"] == 48000
    assert float(technical["true_peak_dbtp"]) <= -1.0
    assert abs(float(technical["integrated_lufs"]) - (-14)) <= 1.5
    assert report["technical"]["black_frames"] == []
    assert report["pass"], report["scores"]
