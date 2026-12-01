#!/usr/bin/env python3
"""Render a short synthetic ad and write a QA report. No paid APIs and no stock footage."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from studio.sample import run_sample


def main():
    report = run_sample(os.environ.get("STUDIO_SAMPLE_DIR"))
    print(f"sample score {report.get('overall')}/100  pass={report.get('pass')}")
    technical = report.get("technical") or {}
    print(
        "loudness {lufs} LUFS  peak {peak} dBTP  {w}x{h}  {dur}s".format(
            lufs=technical.get("integrated_lufs"),
            peak=technical.get("true_peak_dbtp"),
            w=technical.get("width"),
            h=technical.get("height"),
            dur=technical.get("duration"),
        )
    )
    if not report.get("pass"):
        for item in report.get("scores") or []:
            if item.get("score") != item.get("max"):
                print(f"  {item.get('label')}: {item.get('score')}/{item.get('max')}  {item.get('notes')}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
