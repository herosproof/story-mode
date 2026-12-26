#!/usr/bin/env python3
"""Story Intro, lines s17_1 to s22_1: Lumi reads them in one performance, several takes, cut apart by timing."""
import json, pathlib
import gen_lumi as g
O = pathlib.Path("voice/intro_takes")
L = [("s17_1", "[cute New Zealand accent] [excited] ", "Welcome to my world! These are the four areas: Castle, Forest, Mountain, and Sky!"),
     ("s18_1", "[serious] ", "To seal the cracks, I need five magic crystals."),
     ("s19_1", "[proud] ", "I already have the purple crystal!"),
     ("s20_1", "[cute New Zealand accent] [serious] ", "You must find the other four. Each area's guardian protects one."),
     ("s21_1", "[cheerfully] ", "You'll meet many people along the way."),
     ("s22_1", "[energetic] ", "Work together, heroes! Are you ready?"),
     ("end", "[shouting happily] ", "Let's GO!!")]
import numpy as np
rep = {}
for t in range(1, 7):
    prompt, spans = "", []
    for i, (k, tag, s) in enumerate(L):
        prompt += (" [pause] " if i else "") + tag
        spans.append((len(prompt), len(prompt) + len(s))); prompt += s
    data, al = g.api(prompt)
    x = g.pcm(data); (O).mkdir(parents=True, exist_ok=True); (O / f"take{t}_full.mp3").write_bytes(data)
    if not al or len(al["characters"]) != len(prompt): print("no timing", t); continue
    st, en, m = al["character_start_times_seconds"], al["character_end_times_seconds"], g.level(x)
    cuts = [0]
    for (a0, a1), (b0, b1) in zip(spans, spans[1:]):
        lo, hi = max(0, en[a1 - 2] - .05), min(len(x) / g.SR, st[b0] + .12)
        i, j = int(lo * g.SR), max(int(hi * g.SR), int(lo * g.SR) + g.SR // 10)
        q = m[i:j] < max(m.max() * .02, .0015); best, run, s0 = (0, 0), 0, 0
        for n, z in enumerate(q):
            if z:
                if not run: s0 = n
                run += 1
                if run > best[0]: best = (run, s0)
            else: run = 0
        cuts.append(i + best[1] + best[0] // 2 if best[0] else i + int(np.argmin(m[i:j])))
    cuts.append(len(x))
    for (k, _, s), a, b in zip(L, cuts, cuts[1:]):
        y = g.tidy(x[a:b]); h, heard = g.hear(y, s); g.save(y, O / f"take{t}_{k}.mp3")
        rep[f"{t}_{k}"] = [round(h, 2), round(len(y) / g.SR, 2), heard]; print(t, k, rep[f"{t}_{k}"], flush=True)
json.dump(rep, open(O / "report.json", "w"), indent=1); print("credits", g.spent)
