#!/usr/bin/env python3
"""Score a creative, and measure a finished mp4 when you pass one.

Usage: python3 scripts/qa_report.py creative.json [video.mp4]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from studio.qa import build_report


def main(argv):
    if len(argv) < 2:
        print("Usage: python3 scripts/qa_report.py creative.json [video.mp4]", file=sys.stderr)
        return 2
    with open(argv[1], encoding="utf-8") as handle:
        package = json.load(handle)
    media = argv[2] if len(argv) > 2 else None
    report = build_report(package, media_path=media)
    print(json.dumps(report, indent=2))
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
