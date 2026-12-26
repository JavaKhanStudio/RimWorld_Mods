---
name: ask-sounds
description: Ask Simon to choose a sound (a creature's voice, a howl, a weapon, a machine, a place), with a picture of the thing that makes it beside the sound files. Use before any `atelier ask` whose takes are sounds, on every RimWorld mod board, and when an ask on sounds comes back with a question unanswered.
---

# Asking Simon to choose a sound

Simon, on rimworld-miningworld r316 (26 Dec 2026), where 12 sound files for four creatures came with no picture. He answered one
question of four: "To be clear next time, save it as a skill, i want a picture of the concerned monster with the sounds, make it
easier to decide."

**Every thing whose sound is asked has its picture on the same card**, a monster above all. He does not know it by its name.

1. **One picture for each thing, one question for each thing.** Four creatures: four pictures, never one sheet of all four.
   The thing alone, large, as it looks in the game today: its texture (`texPath` in its Def) enlarged on a plain ground of the
   cave's tone, or a crop of a picture of the game. If the ask is about one moment (it bites, it hides), show that moment.
2. **Read the picture before attaching it**: is it the right creature, whole, legible at a glance?
3. **Attach it before that thing's sounds**, so the card reads picture, takes, picture, takes:

       atelier attach r42 demon.webp --no-option --caption "Shows: the horned demon, question 1. Its voices: 1A, 1B, 1C"
       atelier attach r42 1A-demon.ogg --caption "1A horned demon, in the game now: rhinoceros. Order: call, call, angry, hurt, dying"

4. **The question points to it**: `"info"` opens with `The horned demon: fig. 1.` and says the order of what is heard. Do not write
   "Unseen: a choice of sound" in place of the picture.
5. **Say that you cannot listen**: a session measures loudness only, so your pick goes by what fits the creature.
6. **Asking again** (some questions came back empty): add the pictures to the SAME ticket, beside its sounds, and ask only what
   is unanswered. What he picked stays picked.

Making the sound files: `tools/r316/voices.py` (the game's clips, as the game plays them) and `tools/r279/sounds.py` (clips of our
own) in RimWorld_MiningWorld. Never commit a clip that is the game's.
