#!/usr/bin/env python3
"""Star Catch: the names of the letters and the missing sound-twin words, in Lumi's voice. Every take is scored by its sounds; the best is kept, the runner-ups stay in takes3."""
import pathlib, random, json, difflib, re
import gen_lumi as g, check_lumi as c
CAP = 640   # characters sent, never more (about half of that in credits)
LET = dict(a="eɪ", b="biː", c="siː", d="diː", e="iː", f="ɛf", g="dʒiː", h="eɪtʃ", i="aɪ", j="dʒeɪ", k="keɪ", l="ɛl", m="ɛm", n="ɛn", o="oʊ", p="piː", q="kjuː", r="ɑːɹ", s="ɛs", t="tiː", u="juː", v="viː", w="dʌbəljuː", x="ɛks", y="waɪ", z="ziː")
SAYL = dict(z="Zee")
WORD = dict(ban="bæn", base="beɪs", berry="bɛɹi", best="bɛst", bug="bʌɡ", crowd="kɹaʊd", fry="fɹaɪ", lead="liːd", lock="lɑːk", pray="pɹeɪ", sink="sɪŋk", thing="θɪŋ", van="væn", vase="veɪs", very="vɛɹi", vest="vɛst", vote="voʊt", wrong="ɹɔŋ")
J = {f"letter_{k}": (SAYL.get(k, k.upper()), v) for k, v in LET.items()}; J.update({f"word_{k}": (k.capitalize(), v) for k, v in WORD.items()})
RE = dict(letter_a=("Eh-ee", "Ay", "Eigh"), letter_f=("Eff", "Eff", "Ef"), letter_j=("Jay", "Jay", "Djay"), letter_k=("Kay", "Kay", "Cay"), letter_m=("Em", "Emm", "Em"), letter_n=("En", "Enn", "En"), letter_q=("Cue", "Queue", "Cue"),
          letter_r=("Are", "Arr", "Are"), letter_s=("Ess", "Ess", "Es"), letter_v=("Vee", "Vee", "Vee"), word_berry=("Berry", "Bury", "Bury"), word_vase=("Vayss", "Vace", "Vase"))
J = {k: v for k, v in J.items() if k in RE}
V = pathlib.Path("voice/lumi"); T = V / "takes3"; T.mkdir(exist_ok=True); log, best, n = [], {}, {}
g.STYLE = "[cheerfully] "
def rate(k, x):
    x = g.tidy(x); n[k] = n.get(k, 10) + 1; f = T / f"{k}_{n[k]}.mp3"; g.save(x, f); got = c.ipa(f); a, b = c.fold(J[k][1]), c.fold(got)
    s = difflib.SequenceMatcher(None, a, b).ratio() - (.25 if a[:1] != b[:1] else 0) - .1 * abs(a.count("ɹ") - b.count("ɹ"))
    log.append(dict(id=k, take=n[k], got=got, want=J[k][1], score=round(s, 2), dur=round(len(x) / g.SR, 2))); print("SC", k, n[k], got, round(s, 2), log[-1]["dur"], flush=True)
    if s > best.get(k, (-9,))[0]: best[k] = (s, f)
for rnd in range(3):
    todo = [k for k in J if best.get(k, (0,))[0] < .95]; random.Random(rnd + 5).shuffle(todo); todo.sort(key=lambda k: k[0])
    for grp in ("l",):
        ks = todo
        for i in range(0, len(ks), 6):
            q = ks[i:i + 6]; need = sum(len(RE[k][rnd]) + 10 for k in q) + 13
            if g.spent + need > CAP: print("cap reached"); break
            for k, x in zip(q, g.read_list([RE[k][rnd] for k in q]) or []):
                if len(x) > g.SR * .1 and g.level(x).max() > .004: rate(k, x)
for k, (s, f) in best.items(): (V / f"{k}.mp3").write_bytes(f.read_bytes())
json.dump(dict(characters=g.spent, takes=log), open(V / "takes3b.json", "w"), ensure_ascii=False, indent=0); print("characters", g.spent, "low", [(k, round(v[0], 2)) for k, v in best.items() if v[0] < .8], "none", [k for k in J if k not in best])
