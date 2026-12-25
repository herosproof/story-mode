#!/usr/bin/env python3
"""Voice audition for Lumi's practice words: the same lines on different models and methods.
Writes voice/audition/<method>/<n>.mp3 for the page at /voice-audition/."""
import difflib, json, os, pathlib, re, subprocess, sys, time
import numpy as np, requests

VOICE = "iIPqKwQuoACVblElW7Zo"  # Lumi the Witch
OUT = pathlib.Path("voice/audition")
LINES = json.load(open("voice_audition.json", encoding="utf-8"))
STYLE = "[cheerfully] "  # not "[clearly]": the models clear their throat!
SR = 44100


def tts(model, text):
    body = {"text": text, "model_id": model, "voice_settings": {"stability": 0.5}}
    for attempt in range(5):
        r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}?output_format=mp3_44100_128",
                          headers={"xi-api-key": os.environ["ELEVEN_API_KEY"]}, json=body, timeout=180)
        if r.status_code == 200:
            return r.content
        print(f"  {model}: {r.status_code} {r.text[:240]}")
        if r.status_code in (400, 422) and "voice_settings" in body:
            body.pop("voice_settings")
        elif r.status_code in (429, 500, 502, 503):
            time.sleep(8 * (attempt + 1))
        else:
            return None
    return None


def pcm(data, sr=SR):
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "-", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], input=data, capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32).copy()


def loud(x):
    n = SR // 100
    m = np.sqrt(np.convolve(x * x, np.ones(n) / n, "same"))
    return m > max(m.max() * 0.03, 0.002)


def tidy(x):
    """Trim silence, set every clip to the same speech level, soft edges."""
    a = np.flatnonzero(loud(x))
    x = x[max(0, a[0] - int(.04 * SR)): a[-1] + int(.12 * SR)]
    v = x[loud(x)]
    x = x * (10 ** (-19 / 20) / max(1e-6, np.sqrt(np.mean(v * v))))
    pk = np.abs(x).max()
    if pk > .89:
        x = np.tanh(x / pk * 1.1) / np.tanh(1.1) * .89
    f = int(.008 * SR)
    x[:f] *= np.linspace(0, 1, f)
    x[-f:] *= np.linspace(1, 0, f)
    return x


def save(x, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-b:a", "96k", str(path)], input=x.astype(np.float32).tobytes(), check=True)


def split(x, want):
    """Cut a list reading at its longest pauses."""
    on = np.flatnonzero(loud(x))
    gaps = np.flatnonzero(np.diff(on) > int(.25 * SR))
    if len(gaps) < want - 1:
        return None
    best = sorted(sorted(gaps, key=lambda g: on[g] - on[g + 1])[: want - 1])
    cuts = [0] + [(on[g] + on[g + 1]) // 2 for g in best] + [len(x)]
    return [x[a:b] for a, b in zip(cuts, cuts[1:])]


ears = None


def hear(path, text):
    global ears
    if ears is None:
        from faster_whisper import WhisperModel
        ears = WhisperModel("small.en", device="cpu", compute_type="int8")
    x = pcm(open(path, "rb").read(), 16000)
    x = np.concatenate([np.zeros(4800, np.float32), x, np.zeros(8000, np.float32)])
    segs, _ = ears.transcribe(x, language="en", beam_size=5)
    got = " ".join(s.text.strip() for s in segs)
    n = lambda s: re.sub(r"[^a-z0-9' ]", "", s.lower())
    print(f"  {path} {len(x)/16000-.8:.2f}s want <{text}> heard <{got}> {difflib.SequenceMatcher(None, n(text), n(got)).ratio():.2f}")


for model in ("eleven_v3", "eleven_v4"):
    short = model[-2:]
    for i, t in enumerate(LINES):
        d = tts(model, STYLE + (t if t[-1] in ".!?" else t + "."))
        if d:
            p = OUT / f"{short}-single" / f"{i}.mp3"
            save(tidy(pcm(d)), p)
            hear(p, t)
    words = [t for t in LINES if t[-1] not in ".!?"]
    for take in range(4):
        d = tts(model, STYLE + " [pause] ".join(w[0].upper() + w[1:] + "." for w in words))
        parts = split(pcm(d), len(words)) if d else None
        # a comma pair such as "go, went" stays one clip only when the cuts fall between list items
        if parts and min(loud(p).sum() for p in parts) > .08 * SR:
            for w, x in zip(words, parts):
                p = OUT / f"{short}-list" / f"{LINES.index(w)}.mp3"
                save(tidy(x), p)
                hear(p, w)
            break
        print(f"  {model} list take {take + 1}: could not split")
