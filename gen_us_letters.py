#!/usr/bin/env python3
"""American Lumi says the names of the letters: four takes of each, for Larimarly to choose from. Model and voice come from the workflow (V4, as she chose on Dec 27)."""
import json, pathlib, random, re, difflib
import gen_lumi as g, check_lumi as c
assert g.MODEL == "eleven_v4" and g.VOICE == "E7m2Gg88qMxBh3JNjIIS", (g.MODEL, g.VOICE)
CAP = 1900  # characters sent, never more (a bit under half of that in credits)
LET = dict(a="eɪ", b="biː", c="siː", d="diː", e="iː", f="ɛf", g="dʒiː", h="eɪtʃ", i="aɪ", j="dʒeɪ", k="keɪ", l="ɛl", m="ɛm", n="ɛn", o="oʊ", p="piː", q="kjuː", r="ɑːɹ", s="ɛs", t="tiː", u="juː", v="viː", w="dʌbəljuː", x="ɛks", y="waɪ", z="ziː")
NAME = dict(a="Ay", b="Bee", c="See", d="Dee", e="Ee", f="Eff", g="Jee", h="Aitch", i="Eye", j="Jay", k="Kay", l="Ell", m="Em", n="En", o="Oh", p="Pee", q="Cue", r="Are", s="Ess", t="Tee", u="You", v="Vee", w="Double-you", x="Ex", y="Why", z="Zee")
O = pathlib.Path("voice/lumi-us/letters"); O.mkdir(parents=True, exist_ok=True); log = []
ab = list(LET); mixd = ab[:]; random.Random(8).shuffle(mixd); mix2 = ab[:]; random.Random(21).shuffle(mix2)
def record(take, ks, say):
    if g.spent + sum(len(say(k)) + 11 for k in ks) + 13 > CAP: print("cap reached"); return
    parts = g.read_list([say(k) for k in ks])
    if not parts or any(len(x) < g.SR * .08 or g.level(x).max() < .004 for x in parts):
        print("  split", take, ks, flush=True)
        if len(ks) > 4: record(take, ks[:len(ks) // 2], say); record(take, ks[len(ks) // 2:], say)
        return
    for k, x in zip(ks, parts):
        x = g.tidy(x); f = O / f"{k}_{take}.mp3"; g.save(x, f); got = c.ipa(f); a, b = c.fold(LET[k]), c.fold(got)
        s = difflib.SequenceMatcher(None, a, b).ratio(); log.append(dict(l=k, t=take, got=got, want=LET[k], score=round(s, 2), dur=round(len(x) / g.SR, 2))); print("SC", k, take, got, round(s, 2), log[-1]["dur"], flush=True)
for take, order, say in ((1, ab, str.upper), (2, mixd, str.upper), (3, mix2, NAME.get), (4, ab, NAME.get)):
    print("== take", take, flush=True)
    for i in (0, 13): record(take, order[i:i + 13], say)
json.dump(dict(characters=g.spent, takes=log), open(O / "takes.json", "w"), ensure_ascii=False, indent=0); print("characters", g.spent)
