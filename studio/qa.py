"""Editorial score plus a technical probe of a finished file."""
import json
import os
import re
import subprocess

from studio.compliance import evaluate
from studio.load import load_presets, load_templates


def build_report(package, media_path=None, compliance=None, applied=None):
    compliance = compliance or evaluate(package)
    editorial = score_edit(package, applied=applied)
    technical = probe_media(media_path, package) if media_path else None
    scores = list(editorial)
    if technical is not None:
        scores.append(technical["score"])
    else:
        scores.append({
            "id": "audio",
            "label": "Audio mix",
            "score": 0,
            "max": 14,
            "notes": "No file was measured.",
        })
    scores.append({
        "id": "compliance",
        "label": "Policy gate",
        "score": 8 if compliance.get("pass") else 0,
        "max": 8,
        "notes": "Passed." if compliance.get("pass") else "Blocked. See the gate messages.",
    })
    overall = sum(item["score"] for item in scores)
    passed = bool(compliance.get("pass")) and overall >= 80
    if technical is not None and not technical.get("pass"):
        passed = False
    return {
        "pass": passed,
        "overall": overall,
        "scores": scores,
        "compliance": compliance,
        "technical": None if technical is None else technical["details"],
        "template_id": package.get("template_id"),
    }


def score_edit(package, applied=None):
    applied = applied or package.get("render") or {}
    templates = load_templates()
    template = templates.get(package.get("template_id") or "")
    scores = []
    scores.append(_hook_score(package, template))
    scores.append(_pacing_score(package))
    scores.append(_motion_score(package, applied))
    scores.append(_broll_score(package))
    scores.append(_grade_score(applied))
    scores.append(_caption_score(package, applied))
    scores.append(_end_card_score(package))
    return scores


def probe_media(path, package):
    presets = load_presets()
    preset_id = package.get("preset") or "9:16"
    spec = presets["presets"][preset_id]
    audio_spec = presets["audio"]
    details = {
        "path": os.path.basename(path),
        "preset": preset_id,
    }
    problems = []
    try:
        info = _ffprobe(path)
    except Exception as exc:
        return {
            "pass": False,
            "score": {"id": "audio", "label": "Audio mix", "score": 0, "max": 14, "notes": "The file could not be read."},
            "details": {"error": str(exc)},
        }
    video = next((s for s in info.get("streams", []) if s.get("codec_type") == "video" and s.get("disposition", {}).get("attached_pic") != 1), None)
    audio = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), None)
    if not video:
        problems.append("No video stream.")
    else:
        details["width"] = int(video.get("width") or 0)
        details["height"] = int(video.get("height") or 0)
        details["video_codec"] = video.get("codec_name")
        details["profile"] = video.get("profile")
        details["pix_fmt"] = video.get("pix_fmt")
        if details["width"] != spec["width"] or details["height"] != spec["height"]:
            problems.append(f"Resolution is {details['width']}x{details['height']}. {preset_id} should be {spec['width']}x{spec['height']}.")
        if video.get("codec_name") != "h264":
            problems.append("Video codec should be H.264.")
        if "high" not in (video.get("profile") or "").lower():
            problems.append("Video profile should be High.")
    if not audio:
        problems.append("No audio stream.")
    else:
        details["audio_codec"] = audio.get("codec_name")
        details["sample_rate"] = int(audio.get("sample_rate") or 0)
        if audio.get("codec_name") != "aac":
            problems.append("Audio codec should be AAC.")
        if details["sample_rate"] != audio_spec["sample_rate"]:
            problems.append(f"Audio sample rate is {details['sample_rate']}. It should be {audio_spec['sample_rate']}.")
    duration = float(info.get("format", {}).get("duration") or 0)
    details["duration"] = round(duration, 3)
    loud = _loudness(path)
    details["integrated_lufs"] = loud.get("input_i")
    details["true_peak_dbtp"] = loud.get("input_tp")
    try:
        lufs = float(loud.get("input_i"))
        peak = float(loud.get("input_tp"))
    except (TypeError, ValueError):
        lufs = None
        peak = None
        problems.append("Loudness could not be measured.")
    if lufs is not None and abs(lufs - audio_spec["integrated_lufs"]) > 1.5:
        problems.append(f"Integrated loudness is {lufs:.1f} LUFS. Target is {audio_spec['integrated_lufs']}.")
    if peak is not None and peak > audio_spec["true_peak_dbtp"] + 0.1:
        problems.append(f"True peak is {peak:.1f} dBTP. It must be at or under {audio_spec['true_peak_dbtp']}.")
    blacks = _detect(path, "blackdetect=d=0.15:pic_th=0.98", r"black_start:([\d.]+)\s+black_end:([\d.]+)")
    silences = _detect(path, "silencedetect=n=-50dB:d=0.45", r"silence_start:\s*([\d.]+)")
    silence_spans = _silence_spans(path)
    details["black_frames"] = [{"start": a, "end": b} for a, b in blacks]
    details["silence"] = [{"start": a, "end": b} for a, b in silence_spans]
    if blacks:
        problems.append("Black frames showed up in the file.")
    for start, end in silence_spans:
        for line in package.get("lines") or []:
            ls = float(line.get("start") or 0)
            le = float(line.get("end") or 0)
            overlap = min(end, le) - max(start, ls)
            if overlap > 0.35:
                problems.append("Silence sits under a spoken line. Check the voice edit.")
                break
    audio_points = 14
    if problems:
        audio_points = 4 if lufs is not None else 0
    notes = "Loudness, peak, codec, and picture check passed." if not problems else " ".join(problems)
    return {
        "pass": not problems,
        "score": {"id": "audio", "label": "Audio mix", "score": audio_points, "max": 14, "notes": notes},
        "details": details,
    }


def _hook_score(package, template):
    max_end = 2.0 if not template else float(template.get("hook_end_max") or 2.0)
    beats = package.get("beats") or []
    hook = next((beat for beat in beats if beat.get("id") == "hook"), None)
    lines = package.get("lines") or []
    first = min(lines, key=lambda line: float(line.get("start") or 0)) if lines else None
    ok_beat = hook and hook.get("text") and float(hook.get("end") or 99) <= max_end + 0.05
    ok_line = first and first.get("text") and float(first.get("end") or 99) <= max_end + 0.05 and float(first.get("start") or 0) <= 0.4
    if ok_beat and ok_line:
        return {"id": "hook", "label": "Hook in the first 2 seconds", "score": 12, "max": 12, "notes": "The open lands inside the first two seconds."}
    if ok_beat or ok_line:
        return {"id": "hook", "label": "Hook in the first 2 seconds", "score": 6, "max": 12, "notes": "The hook is only partly in the first two seconds."}
    return {"id": "hook", "label": "Hook in the first 2 seconds", "score": 0, "max": 12, "notes": "Open with a real line before two seconds. Do not start on a logo."}


def _pacing_score(package):
    lines = sorted(package.get("lines") or [], key=lambda line: float(line.get("start") or 0))
    if len(lines) < 2:
        return {"id": "pacing", "label": "Pacing against the voice", "score": 0, "max": 12, "notes": "Add timed lines so the cuts can follow the read."}
    gaps = []
    for prev, nxt in zip(lines, lines[1:]):
        gaps.append(float(nxt.get("start") or 0) - float(prev.get("end") or 0))
    late = float(lines[0].get("start") or 0) > 0.45
    loose = any(gap > 0.5 for gap in gaps)
    if late or loose:
        return {"id": "pacing", "label": "Pacing against the voice", "score": 4, "max": 12, "notes": "A cut is late or a gap sits between lines. Tighten the edit to the voice."}
    return {"id": "pacing", "label": "Pacing against the voice", "score": 12, "max": 12, "notes": "Lines sit against each other. No dead air between them."}


def _motion_score(package, applied):
    if applied.get("motion_text") or applied.get("crossfade"):
        return {"id": "motion", "label": "Motion", "score": 10, "max": 10, "notes": "Captions are timed on screen and the shots crossfade."}
    return {"id": "motion", "label": "Motion", "score": 0, "max": 10, "notes": "The cut looks static. Add timed motion type and a short crossfade between shots."}


def _broll_score(package):
    lines = package.get("lines") or []
    footage = package.get("footage") or []
    if not lines:
        return {"id": "broll", "label": "Picture matches the line", "score": 0, "max": 12, "notes": "No lines to match."}
    matched = 0
    for line in lines:
        topic = (line.get("broll_topic") or "").strip().lower()
        if topic and _footage_has_topic(footage, topic):
            matched += 1
    if matched == len(lines):
        return {"id": "broll", "label": "Picture matches the line", "score": 12, "max": 12, "notes": "Every line has footage tagged for that topic."}
    if matched:
        return {"id": "broll", "label": "Picture matches the line", "score": int(12 * matched / len(lines)), "max": 12, "notes": f"{matched} of {len(lines)} lines have matching footage."}
    return {"id": "broll", "label": "Picture matches the line", "score": 0, "max": 12, "notes": "Tag each line with the kind of clinic footage that should be on screen."}


def _grade_score(applied):
    if applied.get("grade"):
        return {"id": "grade", "label": "Color", "score": 8, "max": 8, "notes": "A consistent grade is applied to the shots. The end card stays flat brand color."}
    return {"id": "grade", "label": "Color", "score": 0, "max": 8, "notes": "No grade was applied."}


def _caption_score(package, applied):
    lines = package.get("lines") or []
    if not lines:
        return {"id": "captions", "label": "Captions", "score": 0, "max": 12, "notes": "No caption lines."}
    complete = all(line.get("caption") and line.get("start") is not None and line.get("end") is not None for line in lines)
    if complete and (applied.get("motion_text") or package.get("caption_style")):
        return {"id": "captions", "label": "Captions", "score": 12, "max": 12, "notes": "Every line has a timed caption in one style."}
    if complete:
        return {"id": "captions", "label": "Captions", "score": 8, "max": 12, "notes": "Captions are timed. Mark the style so the burn-in stays consistent."}
    return {"id": "captions", "label": "Captions", "score": 2, "max": 12, "notes": "Some lines have no caption or no timing."}


def _end_card_score(package):
    card = package.get("end_card") or {}
    duration = float(card.get("duration") or 0)
    if card.get("cta") and card.get("logo") and duration >= 2:
        return {"id": "end_card", "label": "End card", "score": 12, "max": 12, "notes": "The end card has the clinic logo and a booking line."}
    if card.get("cta"):
        return {"id": "end_card", "label": "End card", "score": 4, "max": 12, "notes": "The end card needs the clinic logo and at least two seconds."}
    return {"id": "end_card", "label": "End card", "score": 0, "max": 12, "notes": "Add an end card with this clinic's logo and the booking line."}


def _footage_has_topic(footage, topic):
    for item in footage:
        topics = item.get("topics") or []
        if isinstance(topics, str):
            topics = [topics]
        single = item.get("topic")
        if single:
            topics = list(topics) + [single]
        if topic in {str(value).lower() for value in topics}:
            return True
    return False


def _ffprobe(path):
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", path,
    ], text=True)
    return json.loads(raw)


def _loudness(path):
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-i", path, "-af",
         "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    raw = proc.stderr
    start = raw.rfind("{")
    end = raw.rfind("}")
    if start < 0 or end < start:
        return {}
    try:
        return json.loads(raw[start:end + 1])
    except json.JSONDecodeError:
        return {}


def _detect(path, audio_or_video_filter, pattern):
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-i", path, "-vf" if "black" in audio_or_video_filter else "-af",
         audio_or_video_filter, "-f", "null", "-"],
        capture_output=True, text=True,
    )
    return re.findall(pattern, proc.stderr)


def _silence_spans(path):
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-i", path, "-af",
         "silencedetect=n=-50dB:d=0.45", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    starts = [float(value) for value in re.findall(r"silence_start:\s*([\d.]+)", proc.stderr)]
    ends = [float(value) for value in re.findall(r"silence_end:\s*([\d.]+)", proc.stderr)]
    spans = []
    for index, start in enumerate(starts):
        end = ends[index] if index < len(ends) else start
        spans.append((start, end))
    return spans
