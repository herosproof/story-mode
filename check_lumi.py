#!/usr/bin/env python3
"""Listens to every word clip as sounds (not spelling) and lists the ones that differ from American English."""
import json, pathlib, subprocess, difflib, re
import numpy as np, torch
from transformers import AutoProcessor, AutoModelForCTC
from phonemizer.backend import EspeakBackend
from gen_lumi import spoken
M = "facebook/wav2vec2-lv-60-espeak-cv-ft"
pr, mo, es = AutoProcessor.from_pretrained(M), AutoModelForCTC.from_pretrained(M).eval(), EspeakBackend("en-us", with_stress=False)
SAMEP = [("ɾ", "t"), ("ᵻ", "ɪ"), ("ɐ", "ə"), ("ʌ", "ə"), ("ɚ", "əɹ"), ("ɜː", "əɹ"), ("ɝ", "əɹ"), ("r", "ɹ"), ("ɑː", "ɑ"), ("ɔː", "ɑ"), ("ɔ", "ɑ"), ("ɒ", "ɑ"), ("ː", ""), ("ɫ", "l"), ("i", "i"), ("ʔ", "t")]
def fold(s):
    s = re.sub(r"\s", "", s)
    for a, b in SAMEP: s = s.replace(a, b)
    return re.sub(r"əɹɹ", "əɹ", s)
def want(t):
    return re.sub(r"\s", "", es.phonemize([t.replace("→", ",").replace("~", "")], strip=True)[0])
def ipa(path):
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True)
    y = np.concatenate([np.zeros(3200, np.float32), np.frombuffer(p.stdout, np.float32), np.zeros(4800, np.float32)])
    with torch.no_grad(): lo = mo(pr(y, sampling_rate=16000, return_tensors="pt").input_values).logits
    return re.sub(r"\s", "", pr.batch_decode(lo.argmax(-1))[0])
def score(path, t):
    w, g = want(t), ipa(path)
    a, b = fold(w), fold(g)
    s = difflib.SequenceMatcher(None, a, b).ratio()
    r = a.count("ɹ") - b.count("ɹ")
    return s - .12 * abs(r), w, g, r
if __name__ == "__main__":
    L = json.load(open(__import__("os").environ.get("LUMI_LINES", "lumi_lines.json"), encoding="utf-8")); out = []
    for k, t in L.items():
        f = pathlib.Path(__import__("os").environ.get("LUMI_OUT", "voice/lumi")) / (k + ".mp3")
        if f.exists(): out.append((*score(f, spoken(t)), k))
    out.sort(key=lambda x: x[0])
    for s, w, g, r, k in out:
        if s < .999: print(f"CHK {s:.2f} r{r:+d} {k} want {w} got {g}", flush=True)
    print("same", sum(x[0] >= .999 for x in out), "of", len(out))
