using System.Collections.Generic;
using UnityEngine;

namespace Beside.Pet
{
    /// <summary>
    /// Everything that keeps a floor tap from walking the pet, in one place: PetWalker.Suspend is a single switch, and
    /// several owners used to flip it on their own (PetRest while a pet lies, the FurLab panel) and could undo each
    /// other. Each owner sets its own block here; PetWalker is suspended while any block is on.
    ///  - PetInteractions: blocked unless 이동 mode is on (2026-12-01: walking is a mode, not every floor tap)
    ///  - PetRest: while a pet lies down or stands up
    ///  - FurBenchmark: while its IMGUI panel is open
    /// </summary>
    public static class PetWalkGate
    {
        static readonly HashSet<object> blockers = new HashSet<object>();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() => blockers.Clear();   // Enter Play Mode without a domain reload keeps statics

        public static bool Blocked => blockers.Count > 0;

        public static void Set(object owner, bool block)
        {
            if (owner == null) return;
            bool changed = block ? blockers.Add(owner) : blockers.Remove(owner);
            if (!changed) return;
            var walker = PetWalker.Instance;
            if (walker != null) walker.Suspend(blockers.Count > 0);
        }
    }
}
