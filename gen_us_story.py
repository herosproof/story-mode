#!/usr/bin/env python3
"""American Lumi: the Story Mode practice sentences and words she has no clip for yet. Same recorder as gen_lumi.py."""
import json, pathlib
import gen_lumi as g
g.VOICE = "E7m2Gg88qMxBh3JNjIIS"
g.LINES = json.load(open("us_story_lines.json", encoding="utf-8"))
g.OUT = pathlib.Path("voice/us-story")
g.MAX_CREDITS = 14000
g.main()
