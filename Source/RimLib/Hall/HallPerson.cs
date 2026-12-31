using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Verse;

namespace RimLib
{
    /// <summary>One niche of the hall: a person, and every contribution our loaded mods name them for.</summary>
    public class HallPerson
    {
        public readonly string Name;
        public readonly List<HallNameDef> Defs;

        HallPerson(string name, List<HallNameDef> defs) => (Name, Defs) = (name, defs);

        /// <summary>Everybody once, in the order the mods load.</summary>
        public static List<HallPerson> From(IEnumerable<HallNameDef> defs) =>
            defs.Where(def => !def.label.NullOrEmpty())
                .GroupBy(def => def.label.Trim(), StringComparer.OrdinalIgnoreCase)
                .Select(same => new HallPerson(same.Key, same.ToList())).ToList();

        /// <summary>What the niche says: each contribution on its line.</summary>
        public string Contributions => string.Join("\n", Defs.Select(def => def.description).Distinct());

        /// <summary>The same, each with the mod of ours that owes it.</summary>
        public string Details => Name + "\n\n" + string.Join("\n", Defs.Select(def => $"{def.description} ({def.modContentPack?.Name})"))
            + (Link == null ? "" : "\n\n" + Link);

        public string Link => Defs.Select(def => def.link).FirstOrDefault(link => !link.NullOrEmpty());

        public Color Color => Defs[0].color;

        public string Letters => Defs.Select(def => def.letters).FirstOrDefault(letters => !letters.NullOrEmpty())
            ?? string.Concat(Name.Split(new[] { ' ', '-', '_' }, StringSplitOptions.RemoveEmptyEntries).Take(2).Select(word => word[0]));

        /// <summary>Null: no logo, or its file is missing (the game says so in the log).</summary>
        public Texture2D Logo
        {
            get
            {
                string path = Defs.Select(def => def.logo).FirstOrDefault(logo => !logo.NullOrEmpty());
                return path == null ? null : ContentFinder<Texture2D>.Get(path);
            }
        }
    }
}
