"""Agency-style export: presets, safe captions, grade, crossfades, loudness, end card."""
import os
import json
import subprocess
import tempfile

from studio.compliance import evaluate
from studio.load import load_entities, load_presets, preset_by_id
from studio.qa import build_report


GRADE = "eq=contrast=1.06:saturation=1.08:brightness=0.01:gamma=0.98"


def export_blocked(config, compliance):
    """Policy failures stop the optional renderer only when compliance_mode is strict."""
    return (config.get("compliance_mode") or "warn") == "strict" and not compliance.get("pass")


def render_project(config, workdir=None):
    if config.get("require_clearance"):
        from studio.footage_library import clearance_blockers
        blockers = clearance_blockers(config.get("library_clips") or [])
        if blockers:
            return {
                "rendered": False,
                "blocked": True,
                "blockers": blockers,
                "note": "Final export needs every chosen clip cleared in that clinic's cleared.json. scripts/render.py does not use this check.",
            }
    package = dict(config.get("creative") or {})
    onboard = config.get("onboarding") or {}
    for key in ("footage", "voice"):
        if key in onboard and key not in package:
            package[key] = onboard[key]
    if config.get("logo_path"):
        package["logo_path"] = config["logo_path"]
    package["mode"] = "export"
    package["preset"] = config.get("preset") or package.get("preset") or "9:16"
    entities = load_entities(config.get("entities_path"))
    entity = entities.get(package.get("entity_id"))
    compliance = evaluate(package, entities=entities)
    # Warn by default. This optional renderer never replaces scripts/render.py.
    # Set compliance_mode to "strict" only when a failed check should stop this optional export.
    if export_blocked(config, compliance):
        report = build_report(package, compliance=compliance, applied={})
        report["rendered"] = False
        report["blocked"] = True
        report["note"] = "Strict mode stopped this optional export. The original scripts/render.py command does not read this check."
        return report
    if not entity:
        report = build_report(package, compliance=compliance, applied={})
        report["rendered"] = False
        report["blocked"] = False
        report["note"] = "Pick a clinic in the optional project file. scripts/render.py was not changed."
        return report

    preset = preset_by_id(package["preset"])
    presets = load_presets()
    fade = float(presets["video"]["crossfade_seconds"])
    fps = int(presets["video"]["fps"])
    segments = config.get("segments") or []
    if not segments:
        raise RuntimeError("Add segment files from the clinic footage before rendering.")
    out_path = config["out"]
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    work = workdir or tempfile.mkdtemp(prefix="studio-render-")
    font = _find_font()
    end_card = package.get("end_card") or {}
    end_duration = float(end_card.get("duration") or 2.4)
    end_path = os.path.join(work, "endcard.mp4")
    _make_endcard(end_path, end_duration, preset, entity, end_card, font, fps, config.get("x264_preset") or "medium")
    durations = [float(item["duration"]) for item in segments] + [end_duration]
    video_path = os.path.join(work, "video.mp4")
    _render_video(
        segments, end_path, durations, preset, fade, fps, package, font, video_path,
        config.get("x264_preset") or "medium", presets,
    )
    audio_path = os.path.join(work, "audio.wav")
    _render_audio(config, durations, fade, audio_path, presets)
    muxed = os.path.join(work, "muxed.mp4")
    _mux(video_path, audio_path, muxed, preset, presets, config.get("x264_preset") or "medium")
    os.replace(muxed, out_path)
    applied = {"grade": True, "motion_text": True, "crossfade": len(durations) > 1, "ducking": bool(config.get("bed"))}
    report = build_report(package, media_path=out_path, compliance=compliance, applied=applied)
    report["rendered"] = True
    report["out"] = out_path
    if config.get("qa"):
        os.makedirs(os.path.dirname(os.path.abspath(config["qa"])), exist_ok=True)
        with open(config["qa"], "w", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2)
    return report


def _x264_preset(name):
    # ultrafast and superfast cannot write H.264 High. veryfast is the fastest preset that can.
    if name in ("ultrafast", "superfast"):
        return "veryfast"
    return name or "medium"


def _render_video(segments, end_path, durations, preset, fade, fps, package, font, dest, x264_preset, presets):
    x264_preset = _x264_preset(x264_preset)
    inputs = []
    filters = []
    width, height = preset["width"], preset["height"]
    for index, segment in enumerate(segments):
        inputs.extend(["-i", segment["file"]])
        filters.append(
            f"[{index}:v]trim=0:{durations[index]},setpts=PTS-STARTPTS,"
            f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},"
            f"{GRADE},fps={fps},format=yuv420p[v{index}]"
        )
    end_index = len(segments)
    inputs.extend(["-i", end_path])
    filters.append(
        f"[{end_index}:v]trim=0:{durations[-1]},setpts=PTS-STARTPTS,fps={fps},format=yuv420p[v{end_index}]"
    )
    labels = [f"v{i}" for i in range(end_index + 1)]
    chain, current, _elapsed = _xfade(labels, durations, fade)
    filters.extend(chain)
    caption_filters, current = _captions(current, package, preset, font)
    filters.extend(caption_filters)
    filter_complex = ";".join(filters)
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-hide_banner", *inputs,
        "-filter_complex", filter_complex,
        "-map", f"[{current}]",
        "-an",
        "-c:v", "libx264", "-preset", x264_preset, "-profile:v", "high", "-level", "4.2",
        "-pix_fmt", "yuv420p", "-r", str(fps),
        "-b:v", preset["video_bitrate"], "-maxrate", preset["maxrate"], "-bufsize", preset["bufsize"],
        dest,
    ]
    _run(cmd)


def _render_audio(config, durations, fade, dest, presets):
    pieces = config.get("audio_segments") or []
    work = os.path.dirname(dest)
    voiced = os.path.join(work, "voiced.wav")
    if pieces:
        _splice(pieces, durations[:-1], fade, voiced)
    elif config.get("vo"):
        _fit_audio(config["vo"], sum(durations[:-1]) - fade * max(0, len(durations) - 2), voiced)
    else:
        raise RuntimeError("Add a voice track before rendering.")
    target = _chain_duration(durations, fade)
    mixed = os.path.join(work, "mixed.wav")
    if config.get("bed"):
        _duck(voiced, config["bed"], target, mixed)
    else:
        _fit_audio(voiced, target, mixed)
    _loudnorm(mixed, dest, presets["audio"])


def _mux(video, audio, dest, preset, presets, x264_preset):
    x264_preset = _x264_preset(x264_preset)
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-hide_banner",
        "-i", video, "-i", audio,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", x264_preset, "-profile:v", "high", "-level", "4.2",
        "-pix_fmt", "yuv420p",
        "-b:v", preset["video_bitrate"], "-maxrate", preset["maxrate"], "-bufsize", preset["bufsize"],
        "-c:a", "aac", "-b:a", preset["audio_bitrate"], "-ar", str(presets["audio"]["sample_rate"]), "-ac", "2",
        "-movflags", "+faststart",
        dest,
    ]
    _run(cmd)


def _make_endcard(path, duration, preset, entity, end_card, font, fps, x264_preset):
    x264_preset = _x264_preset(x264_preset)
    colors = (entity or {}).get("colors") or {}
    bg = _hex(colors.get("bg") or [247, 245, 239])
    ink = _hex(colors.get("ink") or [24, 40, 32])
    gold = _hex(colors.get("gold") or [201, 162, 74])
    primary = _hex(colors.get("green") or [30, 92, 58])
    name = _esc((entity or {}).get("name") or "Clinic")
    cta = _esc(end_card.get("cta") or (entity or {}).get("cta") or "Book a consultation")
    phone = _esc(end_card.get("phone") or "")
    width, height = preset["width"], preset["height"]
    # Keep the type inside the safe band: around 42% to 68% of the frame.
    name_y = int(height * 0.40)
    cta_y = int(height * 0.52)
    phone_y = int(height * 0.62)
    draw = [
        f"drawtext=fontfile='{font}':text='{name}':fontsize=42:fontcolor={ink}:x=(w-text_w)/2:y={name_y}",
        f"drawtext=fontfile='{font}':text='{cta}':fontsize=36:fontcolor={primary}:x=(w-text_w)/2:y={cta_y}",
    ]
    if phone:
        draw.append(
            f"drawtext=fontfile='{font}':text='{phone}':fontsize=28:fontcolor={gold}:x=(w-text_w)/2:y={phone_y}"
        )
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-hide_banner",
        "-f", "lavfi", "-i", f"color=c={bg}:s={width}x{height}:d={duration}:r={fps}",
        "-vf", ",".join(draw),
        "-c:v", "libx264", "-preset", x264_preset, "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-an", path,
    ]
    _run(cmd)


def _xfade(labels, durations, fade):
    if len(labels) == 1:
        return [], labels[0], durations[0]
    parts = []
    current = labels[0]
    elapsed = durations[0]
    for index in range(1, len(labels)):
        offset = max(0.0, elapsed - fade)
        out = f"x{index}"
        parts.append(
            f"[{current}][{labels[index]}]xfade=transition=fade:duration={fade:.3f}:offset={offset:.3f}[{out}]"
        )
        current = out
        elapsed = elapsed + durations[index] - fade
    return parts, current, elapsed


def _captions(label, package, preset, font):
    height = preset["height"]
    filters = []
    current = label
    lines = package.get("lines") or []
    for index, line in enumerate(lines):
        caption = line.get("caption") or line.get("text")
        if not caption:
            continue
        start = float(line.get("start") or 0)
        end = float(line.get("end") or start + 1)
        cy = line.get("caption_cy")
        y = int(cy - 28) if cy is not None else int(height * 0.72)
        out = f"c{index}"
        filters.append(
            f"[{current}]drawtext=fontfile='{font}':text='{_esc(caption)}':fontsize=40:fontcolor=white:"
            f"box=1:boxcolor=black@0.55:boxborderw=18:x=(w-text_w)/2:y={y}:"
            f"enable='between(t,{start:.3f},{end:.3f})'[{out}]"
        )
        current = out
    return filters, current


def _splice(pieces, durations, fade, dest):
    inputs = []
    filters = []
    labels = []
    for index, piece in enumerate(pieces):
        inputs.extend(["-i", piece["file"]])
        duration = float(piece.get("duration") or durations[index])
        fade_out = max(0.0, duration - 0.02)
        filters.append(
            f"[{index}:a]aresample=48000,aformat=channel_layouts=stereo,"
            f"atrim=0:{duration},asetpts=PTS-STARTPTS,"
            f"afade=t=in:st=0:d=0.015,afade=t=out:st={fade_out:.3f}:d=0.015[a{index}]"
        )
        labels.append(f"a{index}")
    if len(labels) == 1:
        filters.append(f"[{labels[0]}]anull[outa]")
    else:
        current = labels[0]
        for index in range(1, len(labels)):
            out = f"ax{index}"
            filters.append(f"[{current}][{labels[index]}]acrossfade=d={fade:.3f}:c1=tri:c2=tri[{out}]")
            current = out
        filters.append(f"[{current}]anull[outa]")
    cmd = ["ffmpeg", "-y", "-nostdin", "-hide_banner", *inputs, "-filter_complex", ";".join(filters),
           "-map", "[outa]", "-ar", "48000", "-ac", "2", dest]
    _run(cmd)


def _fit_audio(src, duration, dest):
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-hide_banner", "-i", src,
        "-af", f"aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{duration:.3f},afade=t=in:d=0.015,afade=t=out:st={max(0, duration-0.02):.3f}:d=0.015",
        "-ar", "48000", "-ac", "2", dest,
    ]
    _run(cmd)


def _duck(vo, bed, duration, dest):
    filt = (
        f"[0:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{duration:.3f},volume=0.9,asplit=2[vo][vosc];"
        f"[1:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{duration:.3f},volume=0.28[bed];"
        f"[bed][vosc]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=280:makeup=1[ducked];"
        f"[ducked][vo]amix=inputs=2:duration=first:normalize=0[mix]"
    )
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-hide_banner", "-i", vo, "-i", bed,
        "-filter_complex", filt, "-map", "[mix]", "-ar", "48000", "-ac", "2", dest,
    ]
    _run(cmd)


def _loudnorm(src, dest, audio_spec):
    measure = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-i", src, "-af",
         "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    raw = measure.stderr
    start, end = raw.rfind("{"), raw.rfind("}")
    stats = json.loads(raw[start:end + 1]) if start >= 0 else {}
    if stats.get("input_i"):
        filt = (
            "loudnorm=I=-14:TP=-1.5:LRA=11:"
            f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
            f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
            f"offset={stats['target_offset']}:linear=true"
        )
    else:
        filt = "loudnorm=I=-14:TP=-1.5:LRA=11"
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-hide_banner", "-i", src, "-af", filt,
        "-ar", str(audio_spec["sample_rate"]), "-ac", "2", dest,
    ]
    _run(cmd)


def _chain_duration(durations, fade):
    total = durations[0]
    for duration in durations[1:]:
        total += duration - fade
    return total


def _find_font():
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        "/Library/Fonts/Arial Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    raise RuntimeError("No bold font found for burned-in captions. Install fonts-dejavu-core.")


def _hex(rgb):
    return "0x{:02X}{:02X}{:02X}".format(*(int(channel) for channel in rgb))


def _esc(text):
    return (text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019").replace("%", "\\%"))


def _run(cmd):
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        tail = "\n".join((proc.stderr or "").splitlines()[-25:])
        raise RuntimeError(f"ffmpeg failed.\n{tail}")
