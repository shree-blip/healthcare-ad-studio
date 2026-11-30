#!/usr/bin/env python3
"""Dynamic high-retention render (the default look): per-segment push-in zoom + decaying
cut-shake + punchy grade, animated caption/sticker track overlaid, end card appended,
muxed with a prebuilt audio track, cover art embedded.

config.json:
  src       : source video
  segments  : [[a,b], ...]  trim+concat windows (seconds)
  speed     : {"i": factor}  optional per-segment slow-motion (factor > 1 = slower)
  topcrop   : [i, ...]       optional per-segment top-biased crop (drops a bottom baked-in
                             caption / foreground object, pushes in on faces)
  crop      : "w:h:x:y" or null   final crop (e.g. "1080:1350:0:0" for 4:5)
  track     : caption/sticker PNG sequence (frame %05d.png) from gen_caption_track.py
  endcard   : end-card PNG sequence
  cover     : poster/thumbnail jpg to embed as attached_pic
  audio     : prebuilt audio track (build_audio.py)
  out       : output mp4
Usage: render.py config.json"""
import sys, json, subprocess, os
cfg = json.load(open(sys.argv[1])); FPS = "24000/1001"
segs = cfg["segments"]; crop = cfg.get("crop"); topcrop = set(cfg.get("topcrop", []))
speed = {int(k): float(v) for k, v in cfg.get("speed", {}).items()}
parts = []; labels = []
for i, (a, b) in enumerate(segs):
    sp = speed.get(i, 1.0)
    nf = max(1, int(round((b - a) * sp * 24000 / 1001)))
    setpts = f"setpts={sp}*(PTS-STARTPTS)" if sp != 1.0 else "setpts=PTS-STARTPTS"
    pre = "crop=750:1333:165:0," if i in topcrop else ""   # top-biased crop (1080x1920 source)
    parts.append(
        f"[0:v]trim={a}:{b},{setpts},fps={FPS},{pre}scale=1215:2160,"
        f"zoompan=z='1.03+0.05*on/{nf}':d=1:"
        f"x='iw/2-(iw/zoom/2)+13*sin(on*1.9)*exp(-on/6)':"
        f"y='ih/2-(ih/zoom/2)+13*sin(on*2.4)*exp(-on/6)':s=1080x1920:fps={FPS},setsar=1[z{i}]")
    labels.append(f"[z{i}]")
g = "".join(labels) + f"concat=n={len(segs)}:v=1:a=0," \
    "eq=contrast=1.07:saturation=1.18:brightness=0.015:gamma=0.98,unsharp=5:5:0.4:5:5:0.0"
if crop: g += f",crop={crop}"
g += ",setsar=1,format=yuv420p[body]"
parts += [g,
          "[body][1:v]overlay=0:0:format=auto,setsar=1,format=yuv420p[bc]",
          "[2:v]format=yuv420p,setsar=1,setpts=PTS-STARTPTS[c]",
          "[bc][c]concat=n=2:v=1:a=0[vout]"]
fc = ";".join(parts); tmp = cfg["out"] + ".nc.mp4"
subprocess.run(["ffmpeg","-y","-v","error","-i",cfg["src"],
    "-framerate",FPS,"-i",cfg["track"],"-framerate",FPS,"-i",cfg["endcard"],"-i",cfg["audio"],
    "-filter_complex",fc,"-map","[vout]","-map","3:a",
    "-c:v","libx264","-preset","medium","-crf","18","-profile:v","high","-r",FPS,
    "-c:a","aac","-b:a","256k","-ar","48000","-movflags","+faststart","-shortest",tmp], check=True)
cover = cfg.get("cover")
if cover and os.path.exists(cover):
    subprocess.run(["ffmpeg","-y","-v","error","-i",tmp,"-i",cover,
        "-map","0:v:0","-map","0:a:0","-map","1:0","-c","copy","-disposition:v:1","attached_pic",cfg["out"]], check=True)
    os.remove(tmp)
else:
    os.replace(tmp, cfg["out"])
d = subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",cfg["out"]]).decode().strip()
print(f"-> {os.path.basename(cfg['out'])}  {d}s")
