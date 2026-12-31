using System.Collections.Generic;
using UnityEngine;
using Verse;

namespace RimLib
{
    /// <summary>
    /// Someone whose work one of our mods stands on, for the hall of names (r284). Any mod fills it from its own XML:
    /// label = the name, description = the contribution; the mod it belongs to is the one whose Defs hold it.
    /// The same label in two mods is one person, shown once with both contributions. Two mods must not share a
    /// defName, or the game keeps only the last: start it with the mod's own prefix.
    /// </summary>
    public class HallNameDef : Def
    {
        /// <summary>Texture path of their logo, square, 112 pixels. Only one we have a right to use: docs/hall/README.md. None: their letters.</summary>
        public string logo;
        /// <summary>One to three letters shown without a logo; the name's first letters if not said.</summary>
        public string letters;
        /// <summary>Behind the letters.</summary>
        public Color color = new Color32(90, 100, 110, 255);
        /// <summary>The page a click on the niche opens.</summary>
        public string link;

        public override IEnumerable<string> ConfigErrors()
        {
            foreach (string error in base.ConfigErrors()) yield return error;
            if (label.NullOrEmpty()) yield return "a name in the hall needs a label: who it is";
            if (description.NullOrEmpty()) yield return "a name in the hall needs a description: what they made";
        }
    }
}
