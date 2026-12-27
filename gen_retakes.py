#!/usr/bin/env python3
"""Lumi says every phonics sound. Several takes of each; every take is kept in voice/lumi/phonics/takes, scored by its sounds, so the teacher can choose by ear."""
import pathlib, random, json, re, base64, os, requests, difflib
import numpy as np
import gen_lumi as g, check_lumi as c
CAP = 700          # credits, never more
# second round: only the sounds that the teacher sent back
S = {"l": ("luh",), "m": ("muh",), "n": ("nuh",), "r": ("ruh",), "v": ("vuh",)}
W = dict(l="lə", m="mə", n="nə", r="ɹə", v="və", uu="ʊ")
OUT = pathlib.Path("voice/lumi/phonics/takes2"); OUT.mkdir(parents=True, exist_ok=True)
cost, log, n = 0.0, [], {}
def keep(k, x, how):
    if len(x) < g.SR * .05 or g.level(x).max() < .003: return
    x = g.tidy(x); n[k] = n.get(k, 0) + 1; f = OUT / f"{k}_{n[k]}.mp3"; g.save(x, f)
    got = c.ipa(f); a, b = c.fold(W[k]), c.fold(got); s = difflib.SequenceMatcher(None, a, b).ratio()
    log.append(dict(id=k, take=n[k], how=how, dur=round(len(x) / g.SR, 2), want=W[k], got=got, score=round(s, 2))); print("PH", k, n[k], how, log[-1]["dur"], got, round(s, 2), flush=True)
def split(x, want):   # pieces between silences
    m = g.level(x); on = m > max(m.max() * .025, .002); P = []; s = None; gap = 0
    for i in range(0, len(x), 441):
        v = on[i:i + 441].any()
        if v:
            if s is None: s = i
            e = i + 441; gap = 0
        elif s is not None:
            gap += 441
            if gap > .28 * g.SR: P.append((s, e)); s = None
    if s is not None: P.append((s, e))
    P = [p for p in P if p[1] - p[0] > .04 * g.SR]
    return [x[max(0, a - 2200):b + 3500] for a, b in P] if len(P) == want else None
g.STYLE = "[teaching phonics, clear and friendly] "
for r_ in range(2):
    ks = list(S); random.Random(r_ + 11).shuffle(ks)
    r = g.read_list([S[k][0] for k in ks for _ in (0, 1)])
    for k, x in zip([k for k in ks for _ in (0, 1)], r or []): keep(k, x, S[k][0])
# the short oo of "book": whole words said slowly; the vowel is cut out later, at its natural speed
g.STYLE = "[very slowly, stretching the vowel in the middle of each word] "
W["uu"] = "ʊ"
for r_ in range(2):
    r = g.read_list(["Woood.", "Could.", "Goood.", "Book."] if r_ else ["Good.", "Hood.", "Wood.", "Should."])
    for x in r or []: keep("uu", x, "word")
json.dump(dict(credits=round(g.spent + cost), takes=log), open("voice/lumi/phonics/takes2.json", "w"), ensure_ascii=False, indent=0)
print("credits", g.spent, "+", cost)
