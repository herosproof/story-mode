#!/usr/bin/env python3
"""Second tries for Lumi's clips. Reads each word several times, scores every take by its sounds, and keeps the best.
retakes.json: {"must": {key: {"say": text, "want": sounds}}, "maybe": [keys], "shout": {file: {"say":..., "check":...}}}
"must" clips are always replaced. "maybe" clips are replaced only when a new take is clearly better."""
import json, pathlib, random, tempfile, difflib, re
import gen_lumi as g, check_lumi as c
from phonemizer.backend import EspeakBackend
gb = EspeakBackend("en-gb", with_stress=False)
R = json.load(open("retakes.json", encoding="utf-8")); L = g.LINES
V = pathlib.Path("voice/lumi"); tmp = pathlib.Path(tempfile.mkdtemp())
def close(want, got):
    a, b = c.fold(want), c.fold(got)
    return difflib.SequenceMatcher(None, a, b).ratio() - .15 * max(0, b.count("ɹ") - a.count("ɹ"))
def wants(k):
    m = R["must"].get(k)
    if m and m.get("want"): return [m["want"]]
    t = g.spoken(L[k])
    return [c.want(t), re.sub(r"\s", "", gb.phonemize([t.replace("→", ",")], strip=True)[0]).replace("əʊ", "oʊ")]
def rate(k, path):
    got = c.ipa(path); return max(close(w, got) for w in wants(k)), got
def full(k, x, say):
    x = g.tidy(x); p = tmp / f"{k}.mp3"; g.save(x, p); s, got = rate(k, p); h, heard = g.hear(x, say)
    return s * .7 + h * .3, s, got, heard, x
if R["maybe"] == "auto":   # everything after the part Marley already listened to, if it sounds off
    low = [(rate(k, V / f"{k}.mp3"), k) for k in L if k not in R["must"] and (k.startswith("say_") or k[5:] > R["after"]) and (V / f"{k}.mp3").exists()]
    R["maybe"] = [k for (s, _), k in sorted(low) if s < .6][:60]
    print("to retake", R["maybe"], flush=True)
keys = list(R["must"]) + [k for k in R["maybe"] if k not in R["must"]]
say = {k: R["must"].get(k, {}).get("say") or g.spoken(L[k]) for k in keys}
best = {}
for rnd in range(5):
    todo = [k for k in keys if best.get(k, (0, 0))[1] < .93]
    random.Random(rnd).shuffle(todo)
    for i in range(0, len(todo), 8):
        ks = todo[i:i + 8]
        while len(ks) < 5: ks.append(random.choice([k for k in L if k.startswith("word_") and k not in ks]))
        parts = g.read_list([say.get(k, g.spoken(L[k])) for k in ks])
        for k, x in zip(ks, parts or []):
            if k in say and len(x) > g.SR * .12 and g.level(x).max() > .004:
                r = full(k, x, say[k])
                if r[0] > best.get(k, (-1,))[0]: best[k] = r
    print("round", rnd + 1, "left", len(todo), "credits", g.spent, flush=True)
for k, m in R.get("variants", {}).items():   # stubborn words: try several spellings and directions
    want, top = m["want"], None
    for v in m["says"]:
        for take in range(2):
            pre, w = (v.split("|") + [""])[:2] if "|" in v else ("", v)
            keep, g.STYLE = g.STYLE, pre or g.STYLE
            pads = random.sample([x for x in L if x.startswith("word_") and 3 < len(L[x]) < 8 and "~" not in L[x]], 3)
            parts = g.read_list([g.spoken(L[pads[0]]), w, g.spoken(L[pads[1]]), w, g.spoken(L[pads[2]])]); g.STYLE = keep
            for x in ([parts[1], parts[3]] if parts else []):
                x = g.tidy(x); p = tmp / "v.mp3"; g.save(x, p); got = c.ipa(p); h, heard = g.hear(x, m["text"]); s = .7 * close(want, got) + .3 * h
                if c.fold(got)[:2] != c.fold(want)[:2]: s -= .3   # the start of the word must be right
                if got.count('ɹ') > want.count('ɹ'): s -= .15
                print(f"VAR {k} [{v}] {s:.2f} {got} <{heard}>", flush=True)
                if top is None or s > top[0]: top = (s, x, v, got)
    g.save(top[1], V / f"{k}.mp3"); print("VAR pick", k, top[2], top[3], round(top[0], 2), flush=True)
for f, m in R.get("takes", {}).items():   # save every take, so Marley can choose by ear
    n = 0
    for w in m["says"]:
        a, b, d = m["with"]; parts = g.read_list([a, w, b, w, d])
        for x in ([parts[1], parts[3]] if parts else []):
            x = g.tidy(x); n += 1; p = V / "takes" / f"{f}_{n}.mp3"; p.parent.mkdir(exist_ok=True); g.save(x, p); h, heard = g.hear(x, m["text"])
            print(f"TAKE {f}_{n} [{w}] {len(x)/g.SR:.2f}s {h:.2f} {c.ipa(p)} <{heard}>", flush=True)
for k in keys:
    old = g.pcm((V / f"{k}.mp3").read_bytes()); o = full(k, old, say[k]); n = best.get(k)
    use = n and (k in R["must"] or n[0] > o[0] + .1)
    if use: g.save(n[4], V / f"{k}.mp3")
    print(f"RT {'NEW ' if use else 'keep'} {k} old {o[0]:.2f} {o[2]} <{o[3]}> | new {n and round(n[0],2)} {n and n[2]} <{n and n[3]}>", flush=True)
for f, m in R["shout"].items():
    top = None
    for i in range(m.get("takes", 5)):
        data, _ = g.api(m["say"]); x = g.tidy(g.pcm(data)); h, heard = g.hear(x, m["check"]); d = len(x) / g.SR
        s = h - (.3 if d > m["max"] else 0)
        print(f"SH {f} take {i+1} {d:.2f}s {h:.2f} <{heard}>", flush=True)
        g.save(x, pathlib.Path("voice/lumi/takes") / f"{f}_{i+1}.mp3")
        if top is None or s > top[0]: top = (s, x, i + 1)
    g.save(top[1], V / f"{f}.mp3"); print("SH pick", f, top[2])
print("credits", g.spent)
