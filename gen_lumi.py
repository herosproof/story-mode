#!/usr/bin/env python3
"""Lumi's shared practice voice: every word and sentence the games use, in one voice.
Reads lumi_lines.json, has "Lumi the Witch" read the lines in short lists (this keeps her tone
steady), cuts the lists apart, checks each clip by listening back, and redoes unclear ones.
Clips go to voice/lumi/. Lines that already have a clip are skipped; to redo one, delete its mp3.
"""
import base64, difflib, json, os, pathlib, random, re, subprocess, time
import numpy as np, requests

VOICE, MODEL, STYLE = os.environ.get("LUMI_VOICE", "iIPqKwQuoACVblElW7Zo"), os.environ.get("LUMI_MODEL", "eleven_v3"), "[cheerfully] "
OUT, SR = pathlib.Path(os.environ.get("LUMI_OUT", "voice/lumi")), 44100
LINES = json.load(open(os.environ.get("LUMI_LINES", "lumi_lines.json"), encoding="utf-8"))
MAX_CREDITS = int(os.environ.get("LUMI_MAX", 45000))
SAY = {"~ ago": "ago", "I was ~": "I was", "You were ~": "You were", "He / She / It was ~": "He was, she was, it was", "We / They were ~": "We were, they were", "OK": "Okay",
       "a.m.": "A M", "p.m.": "P M", "P.E.": "P E", "the U.K.": "the U K"}
SAME = [("by", "bye", "buy"), ("read", "reed"), ("two", "to", "too"), ("four", "for"), ("eight", "ate"), ("sea", "see"), ("sun", "son"), ("one", "won"), ("write", "right"), ("flower", "flour"),
        ("meat", "meet"), ("hi", "high"), ("no", "know"), ("new", "knew"), ("ok", "okay"), ("pair", "pear", "pare"), ("red", "read"), ("blue", "blew"), ("wood", "would"), ("bean", "been"), ("road", "rode", "rowed"),
        ("week", "weak"), ("our", "hour"), ("son", "sun"), ("dear", "deer"), ("tail", "tale"), ("be", "bee"), ("I", "eye", "aye"), ("ant", "aunt"), ("cafe", "café"), ("grey", "gray"), ("donut", "doughnut"), ("whale", "wale", "wail"),
        ("night", "knight"), ("axe", "ax"), ("plane", "plain"), ("threw", "through"), ("cell", "sell"), ("bare", "bear"), ("wear", "where"), ("their", "there"), ("mail", "male"), ("sale", "sail"), ("steak", "stake"), ("break", "brake"), ("peace", "piece"), ("heard", "herd"), ("tea", "t"), ("why", "y"), ("cue", "queue"), ("wait", "weight"), ("mage", "maige"), ("pm", "p m"), ("am", "a m"), ("pe", "p e"), ("uk", "u k")]
NUM = dict(zip("0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 22 30 40 50 60 70 80 90 100 1000".split(),
               "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty twentytwo thirty forty fifty sixty seventy eighty ninety onehundred onethousand".split()))
spent = 0


def spoken(t):
    return SAY.get(t, t.replace("...", " "))


def norm(s):
    s = s.lower().replace("’", "'").replace("o'clock", "oclock").replace("twenty-two", "twentytwo").replace("100", "onehundred")
    s = re.sub(r"\b([ap])\.? ?m\b\.?", r"\1m", s)
    s = re.sub(r"\bp\.? ?e\b\.?", "pe", s)
    s = re.sub(r"\bu\.? ?k\b\.?", "uk", s)
    w = re.sub(r"[^a-z0-9é ]", "", re.sub(r"[-–—,.!?…]", " ", s)).split()
    def digits(x):
        if not x.isdigit() or not 0 < int(x) < 1000:
            return x
        n, o = int(x), ""
        ones = "x one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
        tens = "x x twenty thirty forty fifty sixty seventy eighty ninety".split()
        if n > 99:
            o, n = ones[n // 100] + "hundred", n % 100
        if n > 19:
            o, n = o + tens[n // 10], n % 10
        return o + (ones[n] if n else "")
    w = [digits(NUM.get(x, x)) for x in w]
    groups = {x.lower(): g[0].lower() for g in SAME for x in g}
    return "".join(groups.get(x, x) for x in w)


def api(text):
    global spent
    for attempt in range(6):
        r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}/with-timestamps?output_format=mp3_44100_128", headers={"xi-api-key": os.environ["ELEVEN_API_KEY"]},
                          json={"text": text, "model_id": MODEL, "voice_settings": {"stability": 0.5}}, timeout=240)
        if r.status_code == 200:
            spent += len(text)
            j = r.json()
            return base64.b64decode(j["audio_base64"]), j.get("alignment")
        print("  api", r.status_code, r.text[:200], flush=True)
        if r.status_code not in (429, 500, 502, 503):
            raise SystemExit("stopped: the voice service refused the request")
        time.sleep(8 * (attempt + 1))
    return None, None


def pcm(data, sr=SR):
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "-", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], input=data, capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32).copy()


def level(x):
    n = SR // 100
    return np.sqrt(np.convolve(x * x, np.ones(n) / n, "same"))


def tidy(x):
    m = level(x)
    on = m > max(m.max() * .03, .002)
    a = np.flatnonzero(on)
    x, on = x[max(0, a[0] - int(.05 * SR)): a[-1] + int(.14 * SR)], on[max(0, a[0] - int(.05 * SR)): a[-1] + int(.14 * SR)]
    v = x[on]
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


def read_list(texts):
    """One take of several lines -> one piece of sound per line (or None)."""
    prompt, spans = STYLE, []
    for i, t in enumerate(texts):
        s = t[0].upper() + t[1:]
        s = s if s[-1] in ".!?" else s + "."
        if i:
            prompt += " [pause] "
        spans.append((len(prompt), len(prompt) + len(s)))
        prompt += s
    data, al = api(prompt)
    if not data:
        return None
    x = pcm(data)
    if not al or len(al["characters"]) != len(prompt):
        # no letter timing: cut at the longest pauses instead
        m = level(x)
        on = np.flatnonzero(m > max(m.max() * .03, .002))
        gaps = np.flatnonzero(np.diff(on) > int(.2 * SR))
        print("  no letter timing", len(prompt), al and len(al["characters"]), "pauses", len(gaps), "for", len(texts), flush=True)
        if len(gaps) < len(texts) - 1:
            return None
        best = sorted(sorted(gaps, key=lambda g: on[g] - on[g + 1])[:len(texts) - 1])
        cuts = [0] + [(on[g] + on[g + 1]) // 2 for g in best] + [len(x)]
        return [x[a:b] for a, b in zip(cuts, cuts[1:])]
    st, en = al["character_start_times_seconds"], al["character_end_times_seconds"]
    m = level(x)
    cuts = [0]
    for (a0, a1), (b0, b1) in zip(spans, spans[1:]):
        lo, hi = max(0, en[a1 - 2] - .05), min(len(x) / SR, st[b0] + .12)
        i, j = int(lo * SR), max(int(hi * SR), int(lo * SR) + SR // 10)
        q = m[i:j] < max(m.max() * .02, .0015)
        best, run, s = (0, 0), 0, 0
        for k, z in enumerate(q):
            if z:
                if not run:
                    s = k
                run += 1
                if run > best[0]:
                    best = (run, s)
            else:
                run = 0
        cuts.append(i + best[1] + best[0] // 2 if best[0] else i + int(np.argmin(m[i:j])))
    cuts.append(len(x))
    return [x[a:b] for a, b in zip(cuts, cuts[1:])]


ears = None


def hear(x, text):
    """Score 0-1 for how clearly a clip says its line."""
    global ears
    if ears is None:
        from faster_whisper import WhisperModel
        ears = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=4)
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-ar", "16000", "-f", "f32le", "-"], input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    y = np.concatenate([np.zeros(4800, np.float32), np.frombuffer(p.stdout, np.float32), np.zeros(8000, np.float32)])
    segs, _ = ears.transcribe(y, language="en", beam_size=5, condition_on_previous_text=False)
    got = " ".join(s.text.strip() for s in segs)
    a, b = norm(text), norm(got)
    score = 1.0 if a == b else min(.99, difflib.SequenceMatcher(None, a, b).ratio())
    n = max(3, len(re.sub(r"[^a-z]", "", text.lower())))
    if len(x) / SR > 1.1 + .14 * n:   # dragged out, or an extra noise
        score *= .8
    return score, got


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    best = {}
    todo = [k for k in LINES if not (OUT / f"{k}.mp3").exists()]
    print(len(todo), "lines to record", flush=True)

    def offer(k, x, how):
        if len(x) < SR * .12 or level(x).max() < .004:
            return
        x = tidy(x)
        s, got = hear(x, spoken(LINES[k]))
        if s > best.get(k, (-1,))[0]:
            best[k] = (s, got, how)
            save(x, OUT / f"{k}.mp3")

    for rnd in range(1, 7):
        left = [k for k in todo if best.get(k, (0,))[0] < 1]
        if rnd > 3:
            left = [k for k in left if best.get(k, (0,))[0] < .85]
        if not left or spent > MAX_CREDITS:
            break
        random.Random(rnd).shuffle(left)
        words, says = [k for k in left if k.startswith("word_")], [k for k in left if k.startswith("say_")]
        groups = [g[i:i + n] for g, n in ((words, 9), (says, 5)) for i in range(0, len(g), n)]
        print(f"round {rnd}: {len(left)} lines, {len(groups)} lists, {spent} credits so far", flush=True)
        for g in groups:
            if spent > MAX_CREDITS:
                break
            # very small lists wobble, so pad them with lines that are already good
            pad = [k for k in LINES if k not in g and k.startswith(g[0][:4]) and best.get(k, (0,))[0] == 1][:max(0, 4 - len(g))]
            ks = pad[:1] + g + pad[1:]
            parts = read_list([spoken(LINES[k]) for k in ks])
            if parts:
                for k, x in zip(ks, parts):
                    if k in g:
                        offer(k, x, f"list{rnd}")
    print("credits", spent)
    bad = sorted((v[0], k, v[1]) for k, v in best.items() if v[0] < 1)
    print("clear", sum(v[0] == 1 for v in best.values()), "of", len(todo), "| missing", [k for k in todo if k not in best])
    for s, k, got in bad:
        print(f"  UNSURE {s:.2f} {k} heard <{got}>")


if __name__ == "__main__":
    main()
