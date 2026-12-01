#!/usr/bin/env python3
"""Read a creative JSON and print pass, fail, and flag lines.

This does not render a video and it does not change scripts/render.py.
By default the process exits 0 even when a line fails, so a warning cannot
stop the existing pipeline. Pass --strict to exit 1 when something fails.

Usage: python3 scripts/compliance_gate.py creative.json [--json] [--strict]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from studio.compliance import evaluate, format_report


def main(argv):
    if len(argv) < 2:
        print("Usage: python3 scripts/compliance_gate.py creative.json [--json]", file=sys.stderr)
        return 2
    with open(argv[1], encoding="utf-8") as handle:
        package = json.load(handle)
    result = evaluate(package)
    if "--json" in argv:
        print(json.dumps(result, indent=2))
    else:
        print(format_report(result))
        if not result["pass"]:
            print("This is a warning. The existing render command was not run and was not stopped.")
    if "--strict" in argv and not result["pass"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
