#!/usr/bin/env python3
"""Star Catch: the names of the letters and the missing sound-twin words, in Lumi's voice. Every take is scored by its sounds; the best is kept, the runner-ups stay in takes3."""
import pathlib, random, json, difflib, re
import gen_lumi as g, check_lumi as c
CAP = 1100   # characters sent, never more (about half of that in credits)
LET = dict(a="eɪ", b="biː", c="siː", d="diː", e="iː", f="ɛf", g="dʒiː", h="eɪtʃ", i="aɪ", j="dʒeɪ", k="keɪ", l="ɛl", m="ɛm", n="ɛn", o="oʊ", p="piː", q="kjuː", r="ɑːɹ", s="ɛs", t="tiː", u="juː", v="viː", w="dʌbəljuː", x="ɛks", y="waɪ", z="ziː")
SAYL = dict(z="Zee")
WORD = dict(ban="bæn", base="beɪs", berry="bɛɹi", best="bɛst", bug="bʌɡ", crowd="kɹaʊd", fry="fɹaɪ", lead="liːd", lock="lɑːk", pray="pɹeɪ", sink="sɪŋk", thing="θɪŋ", van="væn", vase="veɪs", very="vɛɹi", vest="vɛst", vote="voʊt", wrong="ɹɔŋ")
J = {f"letter_{k}": (SAYL.get(k, k.upper()), v) for k, v in LET.items()}; J.update({f"word_{k}": (k.capitalize(), v) for k, v in WORD.items()})
V = pathlib.Path("voice/lumi"); T = V / "takes3"; T.mkdir(exist_ok=True); log, best, n = [], {}, {}
g.STYLE = "[cheerfully] "
def rate(k, x):
    x = g.tidy(x); n[k] = n.get(k, 0) + 1; f = T / f"{k}_{n[k]}.mp3"; g.save(x, f); got = c.ipa(f); a, b = c.fold(J[k][1]), c.fold(got)
    s = difflib.SequenceMatcher(None, a, b).ratio() - (.25 if a[:1] != b[:1] else 0) - .1 * abs(a.count("ɹ") - b.count("ɹ"))
    log.append(dict(id=k, take=n[k], got=got, want=J[k][1], score=round(s, 2), dur=round(len(x) / g.SR, 2))); print("SC", k, n[k], got, round(s, 2), log[-1]["dur"], flush=True)
    if s > best.get(k, (-9,))[0]: best[k] = (s, f)
for rnd in range(4):
    todo = [k for k in J if best.get(k, (0,))[0] < .95]; random.Random(rnd + 5).shuffle(todo); todo.sort(key=lambda k: k[0])
    for grp in ("l", "w"):
        ks = [k for k in todo if k[0] == grp]
        for i in range(0, len(ks), 9):
            q = ks[i:i + 9]; need = sum(len(J[k][0]) + 10 for k in q) + 13
            if g.spent + need > CAP: print("cap reached"); break
            for k, x in zip(q, g.read_list([J[k][0] for k in q]) or []):
                if len(x) > g.SR * .1 and g.level(x).max() > .004: rate(k, x)
for k, (s, f) in best.items(): (V / f"{k}.mp3").write_bytes(f.read_bytes())
json.dump(dict(characters=g.spent, takes=log), open(V / "takes3.json", "w"), ensure_ascii=False, indent=0); print("characters", g.spent, "low", [(k, round(v[0], 2)) for k, v in best.items() if v[0] < .8], "none", [k for k in J if k not in best])
