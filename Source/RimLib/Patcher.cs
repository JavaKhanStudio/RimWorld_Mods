using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using Verse;

namespace RimLib
{
    /// <summary>
    /// Applies a mod's Harmony patches under its own id, one patch class at a time, so a patch
    /// that fails is logged with the mod's name and the others still apply. Call it once, from
    /// the mod's <see cref="Mod"/> constructor: <c>Patcher.PatchAll(this);</c>
    /// </summary>
    public static class Patcher
    {
        /// <summary>
        /// Applies every [HarmonyPatch] class in <paramref name="mod"/>'s assembly with a Harmony
        /// whose id is the mod's packageId. Logs one line per patch class applied and one error
        /// per class that failed. Returns that Harmony instance (to unpatch, or patch by hand).
        /// </summary>
        public static Harmony PatchAll(Mod mod)
        {
            ModContentPack content = mod.Content;
            var harmony = new Harmony(content.PackageId);
            int applied = 0, failed = 0;
            // Harmony's own PatchAll stops at the first exception: one processor per class instead.
            foreach (Type type in AccessTools.GetTypesFromAssembly(mod.GetType().Assembly))
            {
                if (!type.IsDefined(typeof(HarmonyPatch), false)) continue;
                try
                {
                    // Patch() returns Harmony's replacements: name the originals this class
                    // patched, those where this mod's patch count grew (two classes may share one).
                    var before = OwnPatchCounts(harmony);
                    harmony.CreateClassProcessor(type).Patch();
                    foreach (var pair in OwnPatchCounts(harmony))
                    {
                        if (before.TryGetValue(pair.Key, out int was) && was >= pair.Value) continue;
                        MethodBase method = pair.Key;
                        Log.Message($"[RimLib] {content.PackageId}: patched {method.DeclaringType?.FullName}.{method.Name} with {type.FullName}");
                    }
                    applied++;
                }
                catch (Exception e)
                {
                    Log.Error($"[RimLib] {content.Name} ({content.PackageId}): patch {type.FullName} failed, the others still apply: {e}");
                    failed++;
                }
            }
            if (failed > 0)
                Log.Warning($"[RimLib] {content.Name} ({content.PackageId}): {applied} patch classes applied, {failed} failed");
            return harmony;
        }

        /// <summary>For every method <paramref name="harmony"/>'s id has patched: how many of its patches it holds.</summary>
        static Dictionary<MethodBase, int> OwnPatchCounts(Harmony harmony)
        {
            var counts = new Dictionary<MethodBase, int>();
            foreach (MethodBase method in harmony.GetPatchedMethods())
            {
                HarmonyLib.Patches info = Harmony.GetPatchInfo(method);
                counts[method] = new[] { info.Prefixes, info.Postfixes, info.Transpilers, info.Finalizers }
                    .Sum(list => list.Count(p => p.owner == harmony.Id));
            }
            return counts;
        }
    }
}
