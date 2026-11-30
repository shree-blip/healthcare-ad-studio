import sys, json
from faster_whisper import WhisperModel
model = WhisperModel("small", device="cpu", compute_type="int8")
import glob, os
for wav in sorted(glob.glob("audio/*.wav")):
    name = os.path.basename(wav)
    segments, info = model.transcribe(wav, language="en", vad_filter=True)
    print("\n==================== %s ====================" % name)
    for s in segments:
        print("[%6.2f -> %6.2f] %s" % (s.start, s.end, s.text.strip()))
