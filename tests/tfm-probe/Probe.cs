// Smallest mod-shaped code: a Verse type, a UnityEngine type, a Harmony call.
// Built by run.sh once per TargetFramework to see which ones the installed SDK can produce.
using HarmonyLib;
using UnityEngine;
using Verse;

namespace TfmProbe
{
    [StaticConstructorOnStartup]
    public static class Probe
    {
        static Probe()
        {
            new Harmony("rimworld.tfmprobe").PatchAll();
            Log.Message("TfmProbe loaded " + Mathf.Max(1, 2) + " " + Color.white);
        }
    }
}
