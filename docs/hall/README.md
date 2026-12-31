# The hall of names

A temple opened from the main menu, with a niche for everyone whose work our mods stand on (r284; Simon's picks on r113).
RimLib draws it (`Source/RimLib/Hall/`); each mod names its own people in its own `Defs/HallNames.xml`:

```xml
<RimLib.HallNameDef>                              <!-- a mod that does not need RimLib adds MayRequire="javakhanstudio.rimlib" -->
  <defName>MyMod_Hall_Somebody</defName>          <!-- your mod's prefix: of two equal defNames the game keeps only one -->
  <label>Somebody</label>                         <!-- the name; the same name in two mods is one niche with both contributions -->
  <description>Their Mod: what it gave ours</description>
  <logo>MyMod/Hall/Somebody</logo>                <!-- optional: a square PNG of 112 pixels under Textures/ -->
  <letters>So</letters>                           <!-- shown when there is no logo -->
  <color>(90, 100, 110)</color>                   <!-- behind the letters -->
  <link>https://...</link>                        <!-- optional: a click opens it -->
</RimLib.HallNameDef>
```

`tests/hall/run.sh` checks it; `tests/hall/run.sh --real` does it with the names of every repo beside this one.
Both leave their pictures in `_scratch/hall/`.

## Logos: whose, and by what right

Only a logo whose licence lets us ship it goes in; everyone else has their letters. Keep the SVG here, ship a small PNG.

| Who | Logo | Right |
|---|---|---|
| Andreas Pardeike | Harmony's: [HarmonyLogo.png](https://github.com/pardeike/Harmony/blob/master/HarmonyLogo.png); `harmony.svg` is traced from it by `tools/r284/trace_logo.py` | MIT, Copyright (c) 2017 Andreas Pardeike (that repository's `LICENSE`, below) |

Looked for on 31 December 2026 and not used: SirRandoo, hodlhodl, swemoney and the Toolkit Community (their repositories hold
interface icons and preview pictures, no logo of theirs); Jaxe-Dev (the Bubbles icon, in a repository without a licence);
Ludeon Studios (a trademark). GitHub and Steam profile pictures carry no licence. The others: no logo looked for beyond the
Workshop page or link their mod gives.

## Harmony's licence

MIT License

Copyright (c) 2017 Andreas Pardeike

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
