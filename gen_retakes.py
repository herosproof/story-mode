#!/usr/bin/env python3
"""Lumi says every phonics sound. Several takes of each; every take is kept in voice/lumi/phonics/takes, scored by its sounds, so the teacher can choose by ear."""
import pathlib, random, json, re, base64, os, requests, difflib
import numpy as np
import gen_lumi as g, check_lumi as c
CAP = 2800          # credits, never more
B = "bl br cl cr dr fl fr gl gr pl sk sl sm sn sp st sw tr".split()
# id: (ways to write it for the voice, sounds we want to hear, IPA for the phoneme tag)
S = {"b": ("buh",), "d": ("duh",), "g": ("guh",), "h": ("huh",), "j": ("juh",), "k": ("kuh",), "p": ("puh",), "t": ("tuh",), "w": ("wuh",), "y": ("yuh",), "ch": ("chuh",),
     "f": ("ffff",), "l": ("llll", "ulll"), "m": ("mmmm",), "n": ("nnnn",), "r": ("rrrr", "ruh"), "s": ("ssss",), "v": ("vvvv",), "z": ("zzzz",), "sh": ("shhh",), "th": ("thhh",), "ng": ("nggg", "ing"),
     "a": ("aah", "æ", "aaa"), "e": ("eh", "ehh"), "i": ("ih", "ihh"), "o": ("ah", "ahh"), "u": ("uh", "uhh"),
     "ay": ("ay", "ayy"), "ee": ("eee",), "igh": ("eye",), "oh": ("oh",), "oo": ("ooo",), "yoo": ("you",), "uu": ("uuh", "ʊ"), "ow": ("ow",), "oy": ("oy",), "ar": ("are",), "or": ("or",), "er": ("er", "err"), "air": ("air",)}
S.update({b: (b + "uh",) for b in B})
W = dict(b="bə", d="də", g="ɡə", h="hə", j="dʒə", k="kə", p="pə", t="tə", w="wə", y="jə", ch="tʃə", f="f", l="l", m="m", n="n", r="ɹ", s="s", v="v", z="z", sh="ʃ", th="θ", ng="ŋ", a="æ", e="ɛ", i="ɪ", o="ɑ", u="ʌ",
         ay="eɪ", ee="iː", igh="aɪ", oh="oʊ", oo="uː", yoo="juː", uu="ʊ", ow="aʊ", oy="ɔɪ", ar="ɑːɹ", er="ɜːɹ", air="ɛɹ"); W["or"] = "ɔːɹ"
W.update({b: b.replace("c", "k").replace("g", "ɡ").replace("r", "ɹ") + "ə" for b in B})
OUT = pathlib.Path("voice/lumi/phonics/takes"); OUT.mkdir(parents=True, exist_ok=True)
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
# 1. the same voice that says her words, in short calm lists: each sound twice in a row
g.STYLE = "[teaching phonics, clear and friendly] "
for way in range(3):
    ks = [k for k in S if len(S[k]) > way] if way else list(S)
    random.Random(way + 3).shuffle(ks)
    for i in range(0, len(ks), 5):
        part = ks[i:i + 5]; texts = [t for k in part for t in (S[k][way],) * 2]
        if g.spent + cost > CAP - 260: break
        r = g.read_list(texts)
        for k, x in zip([k for k in part for _ in (0, 1)], r or []): keep(k, x, S[k][way])
print("credits after lists", g.spent, flush=True)
# 2. a model that can read exact sounds (IPA)
def exact(ks):
    global cost
    t = ' <break time="0.9s" /> '.join(f'<phoneme alphabet="ipa" ph="{W[k]}">{S[k][0]}</phoneme>' for k in ks)
    r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{g.VOICE}?output_format=mp3_44100_128", headers={"xi-api-key": os.environ["ELEVEN_API_KEY"]}, json={"text": t, "model_id": "eleven_flash_v2", "voice_settings": {"stability": .6, "similarity_boost": .85}}, timeout=120)
    if r.status_code != 200: print("exact", r.status_code, r.text[:200], flush=True); return False
    cost += float(r.headers.get("character-cost") or len(t) * .5); P = split(g.pcm(r.content), len(ks)); print("exact", ks, r.headers.get("character-cost"), P and len(P), flush=True)
    for k, x in zip(ks, P or []): keep(k, x, "ipa")
    return True
bad = [k for k in S if max([l["score"] for l in log if l["id"] == k] or [0]) < .99]; bad += [k for k in "aeiou" if k not in bad]
for i in range(0, len(bad), 4):
    if g.spent + cost > CAP - 130: break
    if not exact(bad[i:i + 4]): break
json.dump(dict(credits=round(g.spent + cost), takes=log), open("voice/lumi/phonics/takes.json", "w"), ensure_ascii=False, indent=0)
print("credits", g.spent, "+", cost)
