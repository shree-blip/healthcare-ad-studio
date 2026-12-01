"""Local footage library. One Desktop folder per clinic. Never reads across clinics.

This does not replace scripts/render.py. The team downloads a Drive folder as a zip,
drops it in that clinic's raw folder, and this module indexes it.
"""
import json
import os
import sys
import zipfile
from pathlib import Path


WORKSPACE_NAME = "Healthcare-Ad-Studio"
VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}

CLINICS = {
    "ihwc": {
        "folder": "Irving-Health-and-Wellness",
        "name": "Irving Health & Wellness Clinic",
        "deny": [],
    },
    "naperville": {
        "folder": "Naperville-Health-and-Wellness",
        "name": "Naperville Health & Wellness Clinic",
        "deny": ["Botox 101.mov", "Myth Monday Botox.mov"],
    },
}

TOPIC_WORDS = {
    "consult": ["consult", "consultation", "visit"],
    "clinic": ["clinic", "lobby", "reception", "exterior", "office"],
    "provider": ["provider", "doctor", "nurse", "staff"],
    "iv": ["iv", "hydration", "drip"],
    "weight": ["weight", "glp"],
    "laser": ["laser"],
    "filler": ["filler", "fillers"],
    "botox": ["botox"],
}


def desktop_directory():
    """The Desktop folder on macOS, Windows, or Linux. Does not create it."""
    home = Path.home()
    candidates = []
    if sys.platform == "win32":
        profile = Path(os.environ.get("USERPROFILE") or home)
        candidates.extend([
            profile / "Desktop",
            profile / "OneDrive" / "Desktop",
            home / "OneDrive" / "Desktop",
            home / "Desktop",
        ])
    else:
        xdg = os.environ.get("XDG_DESKTOP_DIR")
        if xdg:
            candidates.append(Path(os.path.expanduser(xdg)))
        candidates.append(home / "Desktop")
    for path in candidates:
        if path.is_dir():
            return path
    return candidates[-1] if candidates else home / "Desktop"


def workspace_root(root=None):
    if root:
        return Path(root)
    override = os.environ.get("STUDIO_WORKSPACE")
    if override:
        return Path(override)
    return desktop_directory() / WORKSPACE_NAME


def resolve_clinic(key):
    text = (key or "").strip().lower().replace("_", "-")
    for clinic_id, meta in CLINICS.items():
        if text in (clinic_id, meta["folder"].lower()):
            return clinic_id
    known = ", ".join(meta["folder"] for meta in CLINICS.values())
    raise KeyError(f"Unknown clinic '{key}'. Use one of: {known}.")


def clinic_dir(clinic_id, root=None):
    clinic_id = resolve_clinic(clinic_id)
    return workspace_root(root) / CLINICS[clinic_id]["folder"]


def setup(root=None):
    """Create the Desktop workspace. Safe to run again. Does not wipe edits."""
    base = workspace_root(root)
    created = []
    for clinic_id, meta in CLINICS.items():
        folder = base / meta["folder"]
        for name in ("raw", "working", "exports"):
            path = folder / name
            path.mkdir(parents=True, exist_ok=True)
            created.append(str(path))
        deny_path = folder / "deny.json"
        cleared_path = folder / "cleared.json"
        if not deny_path.exists():
            deny_path.write_text(json.dumps({"deny": list(meta["deny"])}, indent=2) + "\n", encoding="utf-8")
        if not cleared_path.exists():
            cleared_path.write_text(json.dumps({"cleared": []}, indent=2) + "\n", encoding="utf-8")
    return {"root": str(base), "folders": created}


def load_deny(clinic_id, root=None):
    path = clinic_dir(clinic_id, root) / "deny.json"
    if not path.exists():
        return list(CLINICS[resolve_clinic(clinic_id)]["deny"])
    data = json.loads(path.read_text(encoding="utf-8"))
    return list(data.get("deny") or [])


def load_cleared(clinic_id, root=None):
    path = clinic_dir(clinic_id, root) / "cleared.json"
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return [str(name) for name in (data.get("cleared") or [])]


def is_video(name):
    return Path(name).suffix.lower() in VIDEO_EXTENSIONS


def is_safe_zip_name(name):
    text = (name or "").replace("\\", "/")
    if text.startswith("/") or text.startswith("//"):
        return False
    if len(text) >= 2 and text[1] == ":":
        return False
    parts = [part for part in text.split("/") if part not in ("", ".")]
    return bool(parts) and all(part != ".." for part in parts)


def is_denied(name, deny_names):
    base = Path(name).name.casefold()
    return any(Path(item).name.casefold() == base for item in deny_names)


def is_higgsfield(name):
    return "higgsfield" in Path(name).name.casefold()


def topics_for(name):
    tokens = set(_tokens(Path(name).stem))
    found = []
    for topic, words in TOPIC_WORDS.items():
        if tokens.intersection(words):
            found.append(topic)
    return found


def ingest_zips(clinic_id, root=None):
    """Unzip videos dropped in raw/. Leaves the zip and every existing file alone."""
    raw = clinic_dir(clinic_id, root) / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    report = {"extracted": [], "skipped": []}
    for zip_path in sorted(raw.rglob("*.zip")):
        if not zip_path.is_file():
            continue
        try:
            archive = zipfile.ZipFile(zip_path)
        except zipfile.BadZipFile:
            report["skipped"].append({"zip": zip_path.name, "reason": "not a zip file"})
            continue
        with archive:
            for info in archive.infolist():
                if info.is_dir():
                    continue
                if not is_safe_zip_name(info.filename):
                    report["skipped"].append({"zip": zip_path.name, "name": info.filename, "reason": "unsafe path"})
                    continue
                if not is_video(info.filename):
                    report["skipped"].append({"zip": zip_path.name, "name": info.filename, "reason": "not a video"})
                    continue
                relative = Path(info.filename.replace("\\", "/"))
                destination = raw.joinpath(*relative.parts)
                if destination.exists():
                    report["skipped"].append({"zip": zip_path.name, "name": info.filename, "reason": "already in raw"})
                    continue
                destination.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info, "r") as source, open(destination, "wb") as target:
                    target.write(source.read())
                report["extracted"].append(str(destination.relative_to(raw)))
    return report


def index_clips(clinic_id, root=None, ingest=True):
    clinic_id = resolve_clinic(clinic_id)
    if ingest:
        ingest_zips(clinic_id, root)
    raw = clinic_dir(clinic_id, root) / "raw"
    deny = load_deny(clinic_id, root)
    cleared = {Path(name).name.casefold() for name in load_cleared(clinic_id, root)}
    clips = []
    if not raw.exists():
        return clips
    for path in sorted(raw.rglob("*")):
        if not path.is_file() or path.suffix.lower() == ".zip" or not is_video(path.name):
            continue
        probe = _probe(path)
        denied = is_denied(path.name, deny)
        higgsfield = is_higgsfield(path.name)
        name = path.name
        clips.append({
            "clinic_id": clinic_id,
            "name": name,
            "path": str(path),
            "duration": probe["duration"],
            "width": probe["width"],
            "height": probe["height"],
            "aspect": probe["aspect"],
            "topics": topics_for(name),
            "denied": denied,
            "higgsfield": higgsfield,
            "final": not higgsfield,
            "cleared": name.casefold() in cleared,
            "eligible": not denied and not higgsfield,
        })
    return clips


def match_lines(clinic_id, lines, root=None):
    """Pick clips for this clinic only. Another clinic's folder is never read."""
    clinic_id = resolve_clinic(clinic_id)
    clips = [clip for clip in index_clips(clinic_id, root) if clip["eligible"]]
    picks = []
    for line in lines or []:
        topic = str(line.get("broll_topic") or "").strip().lower()
        hits = [clip for clip in clips if topic and topic in clip["topics"]]
        picks.append({
            "text": line.get("text") or "",
            "topic": topic,
            "clips": [_public_clip(clip) for clip in hits],
        })
    chosen = []
    for pick in picks:
        chosen.extend(pick["clips"])
    blockers = clearance_blockers(chosen)
    return {
        "clinic_id": clinic_id,
        "folder": CLINICS[clinic_id]["folder"],
        "picks": picks,
        "final_ok": not blockers,
        "blockers": blockers,
    }


def clearance_blockers(clips):
    blockers = []
    for clip in clips:
        name = clip.get("name") or "clip"
        if clip.get("denied"):
            blockers.append(f"{name} is on the deny list. Do not use it.")
        elif clip.get("higgsfield") or clip.get("final") is False:
            blockers.append(f"{name} is raw Higgsfield output and is not a final clip.")
        elif not clip.get("cleared"):
            blockers.append(
                f"{name} is not cleared. Watch it for patient faces, then add the file name to cleared.json."
            )
    return blockers


def final_export_blockers(clips):
    return clearance_blockers(clips)


def _public_clip(clip):
    return {
        "name": clip["name"],
        "duration": clip["duration"],
        "aspect": clip["aspect"],
        "topics": clip["topics"],
        "cleared": clip["cleared"],
        "final": clip["final"],
        "denied": clip["denied"],
        "higgsfield": clip["higgsfield"],
    }


def _tokens(text):
    cleaned = []
    word = []
    for char in text.lower():
        if char.isalnum():
            word.append(char)
        else:
            if word:
                cleaned.append("".join(word))
                word = []
    if word:
        cleaned.append("".join(word))
    return cleaned


def _probe(path):
    import json as _json
    import subprocess
    empty = {"duration": None, "width": None, "height": None, "aspect": None}
    try:
        raw = subprocess.check_output(
            [
                "ffprobe", "-v", "error", "-show_streams", "-show_format",
                "-of", "json", str(path),
            ],
            text=True,
            timeout=20,
            stderr=subprocess.DEVNULL,
        )
        data = _json.loads(raw)
    except (OSError, subprocess.SubprocessError, _json.JSONDecodeError, ValueError):
        return empty
    video = next((item for item in data.get("streams") or [] if item.get("codec_type") == "video"), None)
    if not video:
        return empty
    width = int(video.get("width") or 0) or None
    height = int(video.get("height") or 0) or None
    duration = video.get("duration") or (data.get("format") or {}).get("duration")
    try:
        duration = round(float(duration), 3) if duration is not None else None
    except (TypeError, ValueError):
        duration = None
    return {
        "duration": duration,
        "width": width,
        "height": height,
        "aspect": _aspect(width, height),
    }


def _aspect(width, height):
    if not width or not height:
        return None
    ratio = width / height
    named = (("9:16", 9 / 16), ("4:5", 4 / 5), ("1:1", 1), ("16:9", 16 / 9))
    for label, value in named:
        if abs(ratio - value) < 0.08:
            return label
    return f"{width}:{height}"
