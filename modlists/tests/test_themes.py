#!/usr/bin/env python3
"""The theme rules of modlists/sweep.py, on titles the workshop really has (r78). Offline.
  python3 modlists/tests/test_themes.py
"""
import os, sys, tomllib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import sweep

T = tomllib.load(open(os.path.join(os.path.dirname(__file__), "..", "themes.toml"), "rb"))["themes"]
R = {k: (sweep.compile_words(t["words"]), sweep.compile_words(t.get("weak", []))) for k, t in T.items()}
fails = []
def check(theme, title, desc, searched, want, why):
    got = sweep.theme_of(*R[theme], title, desc, searched)
    if bool(got) != want:
        fails.append(f"{theme}: {title!r} -> {got} (wanted {'a tag' if want else 'none'}: {why})")

check("roman", "Vanilla Factions Expanded - Classical", "", False, True, "a strong word in the title")
check("roman", "Romance Tweaks", "", True, False, "whole words: Romance is not Rome")
check("roman", "Legion, The Undying Soldiers Race and Faction", "a race of soldiers", True, False, "legion alone is weak")
check("roman", "Caesar's Legion Armory", "", True, True, "caesar is strong")
check("roman", "Legion Banners", "banners of the Roman senate", True, True, "a weak word with a second one")
check("roman", "Ponpeco Hair", "hair from Legion, the Destiny game", True, False, "one word in a description")
check("roman", "Some Faction Pack", "legions and the senate of Rome", False, False, "description only for the theme's own search")
check("roman", "Some Faction Pack", "legions and the senate of Rome", True, True, "two words, searched")
check("roman", "Legions Pack", "more legion units", True, False, "a plural is the same word")
check("space", "Save Our Ship 2", "", False, True, "a phrase")
check("pirates", "Save Our Ship 2", "a ship to fly to orbit; pirates attack it", True, False, "a spaceship that fights pirates")
check("pirates", "Boats (Continued)", "", False, True, "boats stay")
check("pirates", "Ship Cannons", "naval guns for your sailing boat", True, True, "two sea words, searched")

tr = [("Vanilla Factions Expanded - Classical [Fr]", True), ("Gravship Storage - 简&繁中文汉化包", True),
      ("Rus Vanilla Factions Expanded - Classical", True), ("Vanilla Factions Expanded - Classical", False),
      ("Chinese Furniture", False)]
for title, want in tr:
    if bool(sweep.TRANSLATION.search(title)) != want:
        fails.append(f"translation: {title!r} wanted {want}")

print("\n".join(fails) or "ok: 18 cases")
sys.exit(1 if fails else 0)
