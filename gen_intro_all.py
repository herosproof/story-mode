#!/usr/bin/env python3
"""The whole story intro in one voice: regular Lumi and American Lumi, four performances each, cut apart by timing."""
import json, pathlib
import numpy as np
import gen_lumi as g
NZ = "[cute New Zealand accent] "
P1 = [("s01_1", NZ + "[whispers] ", "Hey..."), ("s01_2", "[thoughtful] ", "Can anyone hear me?"), ("s01_3", "[pleading] ", "I need help!"), ("s01_4", "[worried] ", "My world is in danger!"),
      ("s02_1", "[shy] ", "Hello!"), ("s02_2", NZ, "I'm a mage from another world."), ("s03_1", "[happy] ", "My name is Lumi."),
      ("s04_1", "[playfully] ", "Maybe you've seen me somewhere... maybe in a book?"), ("s05_1", "[proud] ", "I've been studying magic really, really hard!"),
      ("s06_1", NZ + "[sad] ", "But I made a big mistake during an experiment... Can you help me?"), ("s07_1", "[worried] ", "Four cracks opened across my world!"),
      ("s07_2", "[worried] ", "Everyone is acting strange... Only heroes can fix this!"), ("s08_1", "[hopeful] ", "Will you help me?"), ("s08b_1", "[pleading] ", "Will you PLEASE help me?"),
      ("s09_1", "[happy] ", "Thank you... thank you so much!"), ("s10_1", NZ + "[serious] ", "Before I bring you here, I need to create an anchor!"),
      ("s11_1", "[proud] ", "Perfect! The magic circle is complete!"), ("s12_1", "[excited] ", "Now... Let's go!")]
P2 = [("s17_1", NZ + "[excited] ", "Welcome to my world! These are the four areas: Castle, Forest, Mountain, and Sky!"), ("s18_1", "[serious] ", "To seal the cracks, I need five magic crystals."),
      ("s19_1", "[proud] ", "I already have the purple crystal!"), ("s20_1", NZ + "[serious] ", "You must find the other four. Each area's guardian protects one."),
      ("s21_1", "[cheerfully] ", "You'll meet many people along the way."), ("s22_1", "[energetic] ", "Work together, heroes! Are you ready?"), ("s22_2", "[shouting happily] ", "Let's... GO!!")]
rep = {}
for who, voice in (("lumi", "iIPqKwQuoACVblElW7Zo"), ("us", "E7m2Gg88qMxBh3JNjIIS")):
    g.VOICE = voice
    for t in range(1, 5):
        for part, L in enumerate((P1, P2), 1):
            O = pathlib.Path("voice/intro") / who / str(t); O.mkdir(parents=True, exist_ok=True)
            x = None
            for tries in range(3):
                prompt, spans = "", []
                for i, (k, tag, s) in enumerate(L):
                    if who == "us": tag = tag.replace(NZ, "")
                    prompt += (" [pause] " if i else "") + tag
                    spans.append((len(prompt), len(prompt) + len(s))); prompt += s
                data, al = g.api(prompt)
                if data and al and len(al["characters"]) == len(prompt): x = g.pcm(data); break
                print("no timing", who, t, part, flush=True)
            if x is None: continue
            (O / f"full{part}.mp3").write_bytes(data)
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
                try:
                    y = g.tidy(x[a:b]); h, heard = g.hear(y, s.replace("...", " ")); g.save(y, O / f"{k}.mp3")
                    rep[f"{who}/{t}/{k}"] = [round(h, 2), round(len(y) / g.SR, 2), heard]
                except Exception as e: rep[f"{who}/{t}/{k}"] = [0, 0, "ERR " + str(e)]
                print(who, t, k, rep[f"{who}/{t}/{k}"], flush=True)
pathlib.Path("voice/intro/report.json").write_text(json.dumps(rep, indent=1)); print("credits", g.spent)
