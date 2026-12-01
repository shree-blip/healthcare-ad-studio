import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from studio.footage_library import (
    clearance_blockers,
    desktop_directory,
    index_clips,
    ingest_zips,
    match_lines,
    setup,
)


def test_desktop_path_is_a_path():
    path = desktop_directory()
    assert path.name == "Desktop" or path.exists()


def test_setup_creates_isolated_clinic_trees(tmp_path):
    result = setup(tmp_path)
    root = Path(result["root"])
    irving = root / "Irving-Health-and-Wellness"
    naperville = root / "Naperville-Health-and-Wellness"
    for folder in (irving, naperville):
        assert (folder / "raw").is_dir()
        assert (folder / "working").is_dir()
        assert (folder / "exports").is_dir()
        assert (folder / "cleared.json").is_file()
    deny = json.loads((naperville / "deny.json").read_text())
    assert "Botox 101.mov" in deny["deny"]
    assert "Myth Monday Botox.mov" in deny["deny"]
    assert json.loads((irving / "deny.json").read_text())["deny"] == []
    cleared = naperville / "cleared.json"
    cleared.write_text(json.dumps({"cleared": ["keep-me.mp4"]}))
    setup(tmp_path)
    assert json.loads(cleared.read_text())["cleared"] == ["keep-me.mp4"]


def test_zip_ingest_is_safe_and_leaves_raw_files_alone(tmp_path):
    root = tmp_path / "Healthcare-Ad-Studio"
    setup(root)
    raw = root / "Naperville-Health-and-Wellness" / "raw"
    original = raw / "already-here.mp4"
    original.write_bytes(b"original-bytes")
    before = original.read_bytes()
    archive_path = raw / "drop.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("../escape.mp4", b"nope")
        archive.writestr("notes.txt", b"hello")
        archive.writestr("lobby/consult-room.mp4", b"video-bytes")
        archive.writestr("Botox 101.mov", b"denied")
        archive.writestr("higgsfield-take.mp4", b"raw-ai")
    outside = tmp_path / "escape.mp4"
    report = ingest_zips("naperville", root)
    assert not outside.exists()
    assert not (raw / "escape.mp4").exists()
    assert not (raw / "notes.txt").exists()
    assert (raw / "lobby" / "consult-room.mp4").is_file()
    assert original.read_bytes() == before
    assert archive_path.is_file()
    assert any(item["reason"] == "unsafe path" for item in report["skipped"])
    assert any(item["reason"] == "not a video" for item in report["skipped"])
    clips = index_clips("naperville", root, ingest=False)
    names = {clip["name"]: clip for clip in clips}
    assert "consult-room.mp4" in names
    assert names["consult-room.mp4"]["topics"] == ["consult"]
    assert names["Botox 101.mov"]["denied"] is True
    assert names["Botox 101.mov"]["eligible"] is False
    assert names["higgsfield-take.mp4"]["higgsfield"] is True
    assert names["higgsfield-take.mp4"]["final"] is False
    assert names["consult-room.mp4"]["cleared"] is False


def test_match_never_reads_the_other_clinic(tmp_path):
    root = tmp_path / "Healthcare-Ad-Studio"
    setup(root)
    irving_raw = root / "Irving-Health-and-Wellness" / "raw"
    naperville_raw = root / "Naperville-Health-and-Wellness" / "raw"
    (irving_raw / "consult-irving.mp4").write_bytes(b"irving")
    (naperville_raw / "consult-naperville.mp4").write_bytes(b"naperville")
    (naperville_raw / "Myth Monday Botox.mov").write_bytes(b"no")
    result = match_lines("naperville", [{"text": "The visit", "broll_topic": "consult"}], root)
    found = [clip["name"] for pick in result["picks"] for clip in pick["clips"]]
    assert found == ["consult-naperville.mp4"]
    assert result["final_ok"] is False
    assert any("not cleared" in line for line in result["blockers"])
    cleared = root / "Naperville-Health-and-Wellness" / "cleared.json"
    cleared.write_text(json.dumps({"cleared": ["consult-naperville.mp4"]}))
    ready = match_lines("naperville", [{"text": "The visit", "broll_topic": "consult"}], root)
    assert ready["final_ok"] is True
    blocked = clearance_blockers([
        {"name": "Botox 101.mov", "denied": True, "cleared": True, "higgsfield": False, "final": True},
        {"name": "higgsfield-take.mp4", "denied": False, "cleared": True, "higgsfield": True, "final": False},
    ])
    assert any("deny list" in line for line in blocked)
    assert any("Higgsfield" in line for line in blocked)


def test_optional_final_export_stops_when_a_clip_is_not_cleared():
    from studio.render import render_project
    report = render_project({
        "require_clearance": True,
        "library_clips": [{
            "name": "consult-room.mp4",
            "cleared": False,
            "denied": False,
            "higgsfield": False,
            "final": True,
        }],
    })
    assert report["rendered"] is False
    assert any("not cleared" in line for line in report["blockers"])


def test_original_render_script_does_not_import_the_library():
    text = open(os.path.join(ROOT, "scripts", "render.py"), encoding="utf-8").read()
    assert "footage_library" not in text


def test_probe_reads_a_real_clip_when_ffmpeg_exists(tmp_path):
    if not subprocess.call(["ffmpeg", "-version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0:
        return
    root = tmp_path / "Healthcare-Ad-Studio"
    setup(root)
    raw = root / "Naperville-Health-and-Wellness" / "raw"
    video = raw / "lobby-consult.mp4"
    subprocess.check_call([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", "color=c=black:s=1080x1920:d=0.4",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(video),
    ])
    clips = index_clips("naperville", root, ingest=False)
    clip = next(item for item in clips if item["name"] == "lobby-consult.mp4")
    assert clip["aspect"] == "9:16"
    assert clip["duration"] and clip["duration"] > 0
