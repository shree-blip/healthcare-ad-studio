#!/usr/bin/env python3
"""Run the existing studio commands on a tiny synthetic sample.

Does not change those commands. Prints each exit code. Writes render.json
the same way a person would, then calls the scripts that are already in the repo.

Usage:
  python3 scripts/run_legacy_sample.py --out /tmp/legacy-out
  python3 scripts/run_legacy_sample.py --scripts /path/to/other/scripts --out /tmp/other-out
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--scripts", default=os.path.join(ROOT, "scripts"))
    parser.add_argument("--repo", default=ROOT)
    args = parser.parse_args()
    out = os.path.abspath(args.out)
    scripts = os.path.abspath(args.scripts)
    repo = os.path.abspath(args.repo)
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(out)
    logo = os.path.join(repo, "assets", "logo.example.png")
    if not os.path.exists(logo):
        print("FAIL  missing assets/logo.example.png")
        return 2
    brand = {
        "clinic_name": "Sample Clinic",
        "logo_lockup_png": logo,
        "logo_cream_png": logo,
        "colors": {"green": [0, 48, 18], "gold": [255, 200, 58], "ink": [70, 86, 74], "bg": [250, 250, 247]},
        "cta": "Book Your Free Consultation",
        "phone": "",
        "address": "",
        "website": "",
        "fonts": {
            "family_ttc": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "symbols": "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "fallback_bold": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        },
    }
    brand_path = os.path.join(out, "brand.json")
    _write(brand_path, brand)
    video = os.path.join(out, "sample.mp4")
    _ffmpeg([
        "-f", "lavfi", "-i", "color=c=0x12381c:s=1080x1920:d=1:r=30",
        "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=1",
        "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", video,
    ])
    base = os.path.join(out, "base.wav")
    _ffmpeg([
        "-f", "lavfi", "-i", "sine=frequency=330:sample_rate=48000:duration=1.5",
        "-ac", "2", base,
    ])
    still = os.path.join(out, "still.jpg")
    _ffmpeg(["-f", "lavfi", "-i", "color=c=0x234032:s=1080x1350:d=0.1", "-frames:v", "1", still])
    spec = os.path.join(out, "spec.json")
    _write(spec, [{
        "start": 0.04, "end": 0.42, "text": "Book your consult", "font": "body", "emph": ["consult"],
    }])
    placed = os.path.join(out, "spec.placed.json")
    env = os.environ.copy()
    env["BRAND_JSON"] = brand_path
    steps = []
    steps.append(_py(scripts, "face_place.py", [
        video, "[[0, 0.5]]", spec, placed, "1920", "1200",
    ], env, out))
    track = os.path.join(out, "track")
    steps.append(_py(scripts, "gen_caption_track.py", [track, "0.5", placed, "1920"], env, out))
    end = os.path.join(out, "endcard")
    steps.append(_py(scripts, "gen_endcard.py", [end, "0.4", "1920"], env, out))
    audio = os.path.join(out, "audio.wav")
    audio_cfg = os.path.join(out, "audio.json")
    _write(audio_cfg, {
        "sfxdir": out, "base": base, "dur": 1.5, "out": audio,
        "lines": [], "pop": [], "whoosh": [], "ding": [],
    })
    steps.append(_py(scripts, "build_audio.py", [audio_cfg], env, out))
    frame = os.path.join(out, "frame.jpg")
    _ffmpeg(["-i", video, "-frames:v", "1", frame])
    thumb = os.path.join(out, "thumb.jpg")
    steps.append(_py(scripts, "gen_thumbnail.py", [
        frame, thumb, "SAMPLE", "BOOK YOUR", "CONSULT", "FREE", "VISIT", "9x16",
    ], env, out))
    render_cfg = os.path.join(out, "render.json")
    mp4 = os.path.join(out, "sample.mp4".replace("sample.mp4", "Ad_9x16.mp4"))
    _write(render_cfg, {
        "src": video,
        "segments": [[0, 0.5]],
        "speed": {},
        "topcrop": [],
        "crop": None,
        "track": os.path.join(track, "f%05d.png"),
        "endcard": os.path.join(end, "e%05d.png"),
        "cover": thumb,
        "audio": audio,
        "out": mp4,
    })
    steps.append(_py(scripts, "render.py", [render_cfg], env, out))
    static_cfg = os.path.join(out, "statics.json")
    _write(static_cfg, {
        "logo": logo,
        "colors": {"gold": [255, 201, 60], "ink": [11, 24, 16], "band": [9, 38, 24]},
        "out_4x5": "out4",
        "out_9x16": "out9",
        "posters": [{
            "src": "still.jpg", "out": "Consult", "kind": "close",
            "lines": ["Book your", "free consult"], "emph": ["free"],
        }],
    })
    steps.append(_py(scripts, "make_static_ads.py", [static_cfg], env, out))
    whisper = _try_transcribe(scripts, out, base, env)
    steps.append(whisper)
    failed = [step for step in steps if step["code"] != 0]
    summary = {"out": out, "video": mp4, "steps": steps, "ok": not failed and os.path.exists(mp4)}
    _write(os.path.join(out, "legacy-steps.json"), summary)
    print(json.dumps(summary, indent=2))
    return 0 if summary["ok"] else 1


def _try_transcribe(scripts, out, base, env):
    import importlib.util
    if importlib.util.find_spec("faster_whisper") is None:
        return {
            "script": "transcribe.py",
            "code": 0,
            "skipped": True,
            "optional": True,
            "tail": "faster-whisper is not installed here, so transcribe.py and inject_wt.py were not run.",
        }
    audio_dir = os.path.join(out, "audio")
    os.makedirs(audio_dir, exist_ok=True)
    shutil.copy(base, os.path.join(audio_dir, "sample.wav"))
    # transcribe.py globs audio/*.wav from the current directory.
    return _py(scripts, "transcribe.py", [], env, out, optional=True)


def _py(scripts, name, argv, env, cwd, optional=False):
    cmd = [sys.executable, os.path.join(scripts, name), *argv]
    proc = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    tail = "\n".join((proc.stderr or proc.stdout or "").splitlines()[-12:])
    row = {"script": name, "code": proc.returncode, "tail": tail, "optional": optional}
    if optional and proc.returncode != 0:
        row["skipped"] = True
        row["real_code"] = proc.returncode
        row["code"] = 0
    print(f"{name} -> {proc.returncode}")
    if proc.returncode != 0 and not optional:
        print(tail)
    return row


def _ffmpeg(args):
    proc = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr[-500:])


def _write(path, payload):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RuntimeError as exc:
        print("FAIL", exc)
        sys.exit(2)
