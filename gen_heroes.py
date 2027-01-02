#!/usr/bin/env python3
"""The Girl Hero's and Boy Hero's spell-card lines, in their Story Mode voices (Yuki, Karasu), plus two missing Lumi lines. Same recorder as gen_lumi.py."""
import json, pathlib
import gen_lumi as g
D = json.load(open("hero_lines.json", encoding="utf-8"))
D["lumi"] = {"say_he_is_the_guardian": "He is the guardian.", "say_the_fairy_checks_on_everyone_every_day": "The Fairy checks on everyone every day."}
for who, voice, style, cap in (("girl", "JTlYtJrcTzPC71hMLOxo", "[cheerfully] ", 2200), ("boy", "jJg2C5aupSd4j4Rf12ds", "[friendly] ", 4400), ("lumi", "iIPqKwQuoACVblElW7Zo", "[cheerfully] ", 4900)):
    print("==", who, flush=True)
    g.VOICE, g.STYLE, g.LINES, g.OUT, g.MAX_CREDITS = voice, style, D[who], pathlib.Path("voice/heroes") / who, cap
    g.main()
