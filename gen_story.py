#!/usr/bin/env python3
"""Lumi's missing Story Mode clips (regular Lumi). Same recorder as gen_lumi.py, other list, other folder, lower limit."""
import json, pathlib
import gen_lumi as g
g.LINES = json.load(open("story_lines.json", encoding="utf-8"))
g.OUT = pathlib.Path("voice/story")
g.MAX_CREDITS = 16000
g.main()
