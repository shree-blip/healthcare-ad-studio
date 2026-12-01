#!/usr/bin/env python3
"""Set up each clinic's Desktop footage folder, unzip raw drops, and pick clips.

Does not render an ad and does not call scripts/render.py.

  python3 scripts/footage_library.py setup
  python3 scripts/footage_library.py index --clinic naperville
  python3 scripts/footage_library.py match --clinic naperville --creative creative.json
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from studio.footage_library import CLINICS, index_clips, match_lines, resolve_clinic, setup


def main(argv):
    parser = argparse.ArgumentParser(description="Local clinic footage folders.")
    parser.add_argument("command", choices=("setup", "index", "match"))
    parser.add_argument("--clinic", default="")
    parser.add_argument("--creative", default="")
    parser.add_argument("--root", default="", help="Workspace folder. Defaults to Desktop/Healthcare-Ad-Studio.")
    args = parser.parse_args(argv[1:])
    root = args.root or None
    if args.command == "setup":
        result = setup(root)
        print(f"Workspace: {result['root']}")
        print("Each clinic has raw/, working/, exports/, cleared.json, and deny.json.")
        print("Drop a Drive zip into that clinic's raw folder. The original render command is unchanged.")
        return 0
    if not args.clinic:
        print("Name the clinic: naperville or irving.", file=sys.stderr)
        return 2
    try:
        clinic_id = resolve_clinic(args.clinic)
    except KeyError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if args.command == "index":
        clips = index_clips(clinic_id, root)
        folder = CLINICS[clinic_id]["folder"]
        print(f"{folder}: {len(clips)} video(s) in raw/")
        for clip in clips:
            flags = []
            if clip["denied"]:
                flags.append("denied")
            if clip["higgsfield"]:
                flags.append("not final")
            if not clip["cleared"]:
                flags.append("not cleared")
            extra = f" ({', '.join(flags)})" if flags else ""
            print(f"  {clip['name']}  {clip['aspect'] or 'unknown shape'}  topics={','.join(clip['topics']) or 'none'}{extra}")
        if not clips:
            print("No videos yet. Download the clinic's Drive folder as a zip and put it in raw/.")
        return 0
    if not args.creative:
        print("Pass --creative with the script JSON.", file=sys.stderr)
        return 2
    with open(args.creative, encoding="utf-8") as handle:
        creative = json.load(handle)
    lines = creative.get("lines") or []
    result = match_lines(clinic_id, lines, root)
    print(json.dumps(result, indent=2))
    if result["final_ok"]:
        print("Cleared for a final export of these picks.")
        return 0
    print("Not ready for a final export. See blockers above. scripts/render.py was not run.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
