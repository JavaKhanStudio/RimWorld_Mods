#!/usr/bin/env python3
"""The combination rules of modlists/combos.py (r86). Offline.
  python3 modlists/tests/test_combos.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import combos, sweep

themes = {"roman": {}, "medieval": {}}
rx = {"roman": (sweep.compile_words(["rom(e|an|ans)"]), None), "medieval": (sweep.compile_words(["medieval"]), None)}
fact = lambda title, fav: {"title": title, "favorited": fav}
facts = {"1": fact("A Greco-Roman Rimworld", 11), "2": fact("Neolithic (Roman)", 20), "3": fact("Just Romance", 900),
         "4": fact("roman balls", 0), "5": fact("Medieval Empires", 826)}
found = {i: {"roman"} for i in "1234"} | {"5": {"medieval"}, "9": {"roman"}}      # 9: Steam did not answer
got = combos.pick(themes, rx, found, facts)
assert got == {"roman": ["2", "1"], "medieval": ["5"]}, got

mod = lambda i, how, where="title": {"id": i, "packageId": "p" + i, "translation": False,
                                     "themes": {"roman": {"how": how, "where": where}}}
mods = [mod("1", "curated"), mod("2", "guessed"), mod("3", "guessed", "description")]
got = combos.played(themes, mods, [{"p1", "p2", "x"}, {"p1", "p2", "p3"}, {"p1"}, {"p2", "p3"}])
assert got == {"roman": [{"saves": 2, "mods": ["1", "2"]}], "medieval": []}, got
print("ok")
