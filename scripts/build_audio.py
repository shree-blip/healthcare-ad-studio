#!/usr/bin/env python3
"""Build a combined ad audio track: music bed + VO lines (natural speed, placed) + SFX.
Usage: build_audio.py config.json"""
import sys, json, os, subprocess
cfg = json.load(open(sys.argv[1]))
SFX = cfg["sfxdir"]; dur = cfg["dur"]
if cfg.get("base"):                 # keep an existing full mix (original VO + music), just add SFX
    inputs = ["-i", cfg["base"]]
    filt = ["[0:a]aresample=48000,aformat=channel_layouts=stereo[bed]"]
else:                               # build from a music bed
    inputs = ["-i", cfg["bed"]]
    filt = [f"[0:a]atrim=0:{dur+0.15},asetpts=PTS-STARTPTS,loudnorm=I=-25:TP=-3,"
            f"afade=t=in:d=0.4,afade=t=out:st={dur-1.0:.2f}:d=0.95[bed]"]
labels = ["[bed]"]; idx = 1
for ln in cfg["lines"]:                       # VO lines: already loudnorm'd, placed at their time, natural speed
    inputs += ["-i", ln["file"]]; ms = int(round(ln["at"]*1000))
    filt.append(f"[{idx}:a]adelay={ms}|{ms}[v{idx}]"); labels.append(f"[v{idx}]"); idx += 1
def add(times, fname, vol):
    global idx
    for t in times:
        inputs.extend(["-i", os.path.join(SFX, fname)]); ms = int(round(t*1000))
        filt.append(f"[{idx}:a]adelay={ms}|{ms},volume={vol}[s{idx}]"); labels.append(f"[s{idx}]"); idx += 1
add(cfg.get("pop", []),    "pop.wav",    0.5)
add(cfg.get("whoosh", []), "whoosh.wav", 0.6)
add(cfg.get("ding", []),   "ding.wav",   0.5)
filt.append("".join(labels) + f"amix=inputs={len(labels)}:duration=longest:normalize=0,"
            "alimiter=limit=0.97:attack=4:release=60[aout]")
cmd = ["ffmpeg","-y","-v","error"] + inputs + ["-filter_complex",";".join(filt),
       "-map","[aout]","-ar","48000","-ac","2", cfg["out"]]
subprocess.run(cmd, check=True)
d = subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",cfg["out"]]).decode().strip()
print(f"audio -> {os.path.basename(cfg['out'])}  {d}s  ({len(cfg['lines'])} lines, {idx-1-len(cfg['lines'])} sfx)")
