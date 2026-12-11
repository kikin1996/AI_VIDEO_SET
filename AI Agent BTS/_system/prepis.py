"""Přepis řeči z klipů (faster-whisper, CPU). python prepis.py <cil.json> <klip>..."""
import sys, json, os, subprocess, numpy as np
from faster_whisper import WhisperModel
m = WhisperModel("medium", device="cpu", compute_type="int8")
out = {}
for f in sys.argv[2:]:
    n = os.path.basename(f)[-7:-4]
    a = np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",f,"-ac","1","-ar","16000","-f","s16le","-"],capture_output=True).stdout,np.int16).astype(np.float32)/32768
    segs, info = m.transcribe(a, language="cs", word_timestamps=True, vad_filter=True)
    out[n] = [{"od": round(s.start, 2), "do": round(s.end, 2), "text": s.text.strip(),
               "slova": [[round(w.start, 2), round(w.end, 2), w.word.strip(), round(w.probability, 2)] for w in s.words]} for s in segs]
    print(n, " | ".join(s["text"] for s in out[n]), flush=True)
json.dump(out, open(sys.argv[1], "w", encoding="utf8"), ensure_ascii=False, indent=1)
