"""Short fixture render used by tests and CI. No clinic footage and no paid APIs."""
import os
import subprocess
import tempfile

from PIL import Image, ImageDraw

from studio.render import render_project


def run_sample(root=None):
    root = root or tempfile.mkdtemp(prefix="studio-sample-")
    os.makedirs(root, exist_ok=True)
    logo = os.path.join(root, "naperville-logo.png")
    _logo(logo)
    segments = []
    tones = []
    colors = ("0x1C4E73", "0x2C7EA9", "0xD4A017")
    durations = (2.0, 2.0, 2.05)
    topics = ("conversation", "clinic", "provider")
    for index, (color, duration, topic) in enumerate(zip(colors, durations, topics)):
        video = os.path.join(root, f"naperville-{topic}.mp4")
        audio = os.path.join(root, f"naperville-{topic}.wav")
        _color_clip(video, color, duration)
        _tone(audio, 360 + index * 40, duration, level=0.25)
        segments.append({"file": video, "duration": duration, "topic": topic})
        tones.append({"file": audio, "duration": duration})
    bed = os.path.join(root, "bed.wav")
    _tone(bed, 196, 9.0, level=0.12)
    height = 1920
    cy = int(height * 0.72)
    package = {
        "entity_id": "naperville",
        "mode": "export",
        "preset": "9:16",
        "template_id": "offer_consult",
        "caption_style": "motion",
        "logo_path": logo,
        "landing_url": "https://www.napervillehwclinic.com/book",
        "targeting": {"age_min": 18, "countries": ["US"], "note": "Target people 18 and older."},
        "topics": ["consult"],
        "script": (
            "The visit starts with a real conversation. "
            "A licensed provider at Naperville Health & Wellness Clinic builds the hour around your goals. "
            "Book your free consultation."
        ),
        "captions": [
            "A real conversation",
            "A licensed provider",
            "Book your free consultation",
        ],
        "on_screen_text": ["Naperville Health & Wellness Clinic"],
        "beats": [
            {"id": "hook", "start": 0.05, "end": 1.7, "text": "The visit starts with a real conversation."},
            {"id": "offer", "start": 1.9, "end": 3.6, "text": "A licensed provider is in the room."},
            {"id": "consult", "start": 3.8, "end": 5.5, "text": "The hour is built around your goals."},
            {"id": "cta", "start": 5.7, "end": 8.0, "text": "Book your free consultation."},
        ],
        "lines": [
            {"start": 0.05, "end": 1.7, "text": "The visit starts with a real conversation.",
             "caption": "A real conversation", "caption_cy": cy, "broll_topic": "conversation"},
            {"start": 1.9, "end": 3.6, "text": "A licensed provider is in the room.",
             "caption": "A licensed provider", "caption_cy": cy, "broll_topic": "clinic"},
            {"start": 3.8, "end": 5.5, "text": "The hour is built around your goals.",
             "caption": "Built around your goals", "caption_cy": cy, "broll_topic": "provider"},
        ],
        "end_card": {
            "cta": "Book Free Consultation",
            "phone": "(877) 885-8784",
            "duration": 2.4,
            "logo": True,
        },
        "footage": [
            {"kind": "upload", "filename": os.path.basename(item["file"]), "source": "ai_generated", "topics": [item["topic"]]}
            for item in segments
        ],
        "voice": {"mode": "profile", "profile_id": "provider", "consent_confirmed": True},
    }
    out = os.path.join(root, "sample-9x16.mp4")
    qa_path = os.path.join(root, "qa.json")
    report = render_project({
        "preset": "9:16",
        "creative": package,
        "segments": segments,
        "audio_segments": tones,
        "bed": bed,
        "logo_path": logo,
        "out": out,
        "qa": qa_path,
        "x264_preset": "ultrafast",
    }, workdir=root)
    report["sample_dir"] = root
    return report


def _logo(path):
    image = Image.new("RGBA", (480, 180), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((20, 40, 460, 140), radius=16, fill=(44, 126, 169, 255))
    image.save(path)


def _color_clip(path, color, duration):
    _run([
        "ffmpeg", "-y", "-nostdin", "-hide_banner",
        "-f", "lavfi", "-i", f"color=c={color}:s=1080x1920:d={duration}:r=30",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-an", path,
    ])


def _tone(path, frequency, duration, level):
    _run([
        "ffmpeg", "-y", "-nostdin", "-hide_banner",
        "-f", "lavfi", "-i", f"sine=frequency={frequency}:sample_rate=48000:duration={duration}",
        "-af", f"volume={level},aformat=channel_layouts=stereo",
        "-ar", "48000", "-ac", "2", path,
    ])


def _run(cmd):
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        tail = "\n".join((proc.stderr or "").splitlines()[-20:])
        raise RuntimeError(tail)
