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
                    // Patch() returns Harmony's replacements: name the originals this class patched.
                    var before = new HashSet<MethodBase>(harmony.GetPatchedMethods());
                    harmony.CreateClassProcessor(type).Patch();
                    foreach (MethodBase method in harmony.GetPatchedMethods().Where(m => !before.Contains(m)))
                        Log.Message($"[RimLib] {content.PackageId}: patched {method.DeclaringType?.FullName}.{method.Name} with {type.FullName}");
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
    }
}
