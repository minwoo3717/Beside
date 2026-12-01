using System.Collections.Generic;
using Beside.AR;
using UnityEngine;

namespace Beside.Pet
{
    /// <summary>
    /// Adds the procedural behaviours to every placed pet (from the job or from the saved dogs): PetRest (lies down after
    /// a while without interaction) and PetRig + PetLookAt (the head follows the user). Installs itself like PetWalker and ProductEvents (no scene object, no Inspector
    /// values; LookAt = false turns it off). A pet without Neck/Head bones (static GLB) gets nothing. Logcat: [PetLookAt].
    /// </summary>
    public class PetBehaviours : MonoBehaviour
    {
        public const bool LookAt = true;
        /// <summary>Lie down after a while without interaction (PetRest).</summary>
        public const bool Rest = true;
        const float BindRetrySeconds = 1f;

        static PetBehaviours instance;

        SpawnLimiter limiter;
        float nextBindAt;
        readonly HashSet<GameObject> seen = new HashSet<GameObject>();   // a destroyed pet stays a dead key: harmless

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() => instance = null;   // Enter Play Mode without a domain reload keeps statics

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void AutoInstall()
        {
            if (instance != null || FindAnyObjectByType<PetBehaviours>() != null) return;
            var go = new GameObject("BesidePetBehaviours");
            DontDestroyOnLoad(go);
            instance = go.AddComponent<PetBehaviours>();
        }

        void Update()
        {
            if (limiter == null)
            {
                if (Time.unscaledTime < nextBindAt) return;
                nextBindAt = Time.unscaledTime + BindRetrySeconds;
                if ((limiter = FindAnyObjectByType<SpawnLimiter>()) == null) return;
            }
            List<GameObject> placed = limiter.PlacedModels;
            if (placed == null) return;
            foreach (var pet in placed)
            {
                if (pet == null || !seen.Add(pet)) continue;
                Attach(pet);
            }
        }

        static void Attach(GameObject pet)
        {
            if (Rest && pet.GetComponent<PetRest>() == null)
            {
                var anim = pet.GetComponentInChildren<Animation>(true);
                if (anim != null && anim.GetClip(PetAnimationPlayer.LieClip) != null)
                {
                    pet.AddComponent<PetRest>();
                    Debug.Log($"[PetRest] {pet.name}: added");
                }
            }
            if (!LookAt || pet.GetComponent<PetLookAt>() != null) return;
            var rig = PetRig.For(pet);
            if (rig == null || !rig.HasHead)
            {
                Debug.Log($"[PetLookAt] {pet.name}: no Head bone, not added");
                return;
            }
            pet.AddComponent<PetLookAt>();
            Debug.Log($"[PetLookAt] {pet.name}: added (neck={(rig.Neck != null ? rig.Neck.name : "-")}, head={rig.Head.name})");
        }
    }
}
