using System.Collections.Generic;
using UnityEngine;

namespace Beside.Pet
{
    /// <summary>
    /// Neck and Head bones of one placed pet (the spawned shell), for procedural motion on top of the clips (PetLookAt).
    /// Ported in part from the teammate repo (sangheon55/beside, Pet/PetRig.cs, 2026-10-30): bone lookup by name and the
    /// per-frame reset. Feet / pelvis heights (foot grounding) and the RigProfile asset are left out: the names and limits
    /// are constants here (the SMAL-derived template rig, GLB_SPEC rigged).
    ///  - Axes: the loader turns the model so the head is +Z of the shell, so Forward/Up/Right are the shell's axes.
    ///  - Every frame, in Update (before the Animation component evaluates), the procedural bones go back to the rotation
    ///    they had when this was added. A clip that animates them overwrites that, and either way the rotations added in
    ///    LateUpdate never pile up from frame to frame (the reset is never seen: rendering comes after LateUpdate).
    /// Get one with <see cref="For"/>; it is added on demand (no scene setup).
    /// </summary>
    [DefaultExecutionOrder(-1000)]
    public class PetRig : MonoBehaviour
    {
        public const string NeckName = "Neck";
        public const string HeadName = "Head";
        public const string JawName = "Jaw";
        public const float LookYawLimit = 60f;     // degrees left / right
        public const float LookPitchLimit = 30f;   // degrees up / down

        public Transform Neck { get; private set; }
        public Transform Head { get; private set; }
        /// <summary>Opened by PetMouth (panting, barking); null on a rig without one.</summary>
        public Transform Jaw { get; private set; }
        public bool HasHead => Head != null;

        public Vector3 Forward => transform.forward;
        public Vector3 Up => transform.up;
        public Vector3 Right => transform.right;

        readonly List<Transform> procedural = new List<Transform>();
        readonly Dictionary<Transform, Quaternion> rest = new Dictionary<Transform, Quaternion>();
        bool initialized;

        public static PetRig For(GameObject pet)
        {
            if (pet == null) return null;
            var rig = pet.GetComponent<PetRig>();
            if (rig == null) rig = pet.AddComponent<PetRig>();
            rig.Init();
            return rig;
        }

        void Init()
        {
            if (initialized) return;
            initialized = true;

            // the body's skin bones first (a GLB may have other nodes with the same name), then anything under the model
            Transform model = transform.Find(RuntimeModelLoader.ModelRootName);
            if (model == null) model = transform;
            SkinnedMeshRenderer skin = null;
            foreach (var smr in model.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                if (skin == null || (smr.bones?.Length ?? 0) > (skin.bones?.Length ?? 0)) skin = smr;

            var byName = new Dictionary<string, Transform>();
            if (skin != null && skin.bones != null)
                foreach (var b in skin.bones)
                    if (b != null && !byName.ContainsKey(Key(b.name))) byName[Key(b.name)] = b;
            foreach (var t in model.GetComponentsInChildren<Transform>(true))
                if (!byName.ContainsKey(Key(t.name))) byName[Key(t.name)] = t;

            Neck = byName.TryGetValue(Key(NeckName), out var n) ? n : null;
            Head = byName.TryGetValue(Key(HeadName), out var h) ? h : null;
            Jaw = byName.TryGetValue(Key(JawName), out var j) ? j : null;
            AddProcedural(Neck);
            AddProcedural(Head);
            AddProcedural(Jaw);
        }

        /// <summary>Case-insensitive, ignoring "_", ".", "-" and spaces.</summary>
        static string Key(string name) =>
            string.IsNullOrEmpty(name) ? "" : name.Replace("_", "").Replace(".", "").Replace(" ", "").Replace("-", "").ToLowerInvariant();

        void AddProcedural(Transform t)
        {
            if (t == null || rest.ContainsKey(t)) return;
            procedural.Add(t);
            rest[t] = t.localRotation;
        }

        /// <summary>Rotates a bone by a world-space rotation on top of its current pose (call from LateUpdate).</summary>
        public static void AddWorldRotation(Transform bone, Quaternion worldDelta)
        {
            if (bone == null) return;
            bone.rotation = worldDelta * bone.rotation;
        }

        void Update()
        {
            foreach (var t in procedural)
                if (t != null) t.localRotation = rest[t];
        }
    }
}
