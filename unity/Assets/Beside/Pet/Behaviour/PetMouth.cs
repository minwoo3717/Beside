using UnityEngine;

namespace Beside.Pet
{
    /// <summary>
    /// The bark of 쓰다듬기 (PetInteractions): when the finger is lifted, one bark (sound plus the jaw opening wide once),
    /// on top of the playing clip. A bark already sounding is never cut or started again (2026-12-01).
    /// Petting itself only wags the tail: the panting (sound and jaw) was dropped on device feedback, 2026-12-01.
    /// Sound from Resources (<see cref="BarkSound"/>); a missing file gives one warning and the jaw still moves. The jaw
    /// is turned in world space around the pet's right axis (opens downward), after PetLookAt (order 110); PetRig puts
    /// it back each frame so the rotations never pile up.
    /// </summary>
    [DefaultExecutionOrder(110)]
    public sealed class PetMouth : MonoBehaviour
    {
        public const string BarkSound = "BesideSounds/bark";
        public const float Volume = 0.9f;
        public const float BarkOpenDeg = 24f, BarkJawSeconds = 0.3f;

        static AudioClip barkClip;
        static bool loaded;

        PetRig rig;
        AudioSource barkSource;
        float barkStart = -100f;

        /// <summary>A bark is sounding (or its jaw motion is still on when there is no sound file).</summary>
        public bool Barking => (barkSource != null && barkSource.isPlaying) || Time.time - barkStart < BarkJawSeconds;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { barkClip = null; loaded = false; }

        static void Load()
        {
            if (loaded) return;
            loaded = true;
            barkClip = Resources.Load<AudioClip>(BarkSound);
            if (barkClip == null) Debug.LogWarning($"[PetMouth] sound missing (Resources/{BarkSound}): jaw only");
        }

        void Awake()
        {
            Load();
            rig = PetRig.For(gameObject);
            Transform at = rig != null && rig.Head != null ? rig.Head : transform;
            barkSource = at.gameObject.AddComponent<AudioSource>();
            barkSource.playOnAwake = false;
            barkSource.spatialBlend = 0.6f;   // mostly from the pet, still clear on a phone speaker
            barkSource.minDistance = 0.5f;
            barkSource.maxDistance = 8f;
            barkSource.volume = Volume;
        }

        public void Bark()
        {
            if (Barking) return;
            barkStart = Time.time;
            if (barkClip != null && barkSource != null) barkSource.PlayOneShot(barkClip);
        }

        void LateUpdate()
        {
            if (rig == null || rig.Jaw == null) return;
            float t = Time.time - barkStart;
            if (t < 0f || t >= BarkJawSeconds) return;
            float a = BarkOpenDeg * Mathf.Sin(Mathf.PI * t / BarkJawSeconds);
            if (a > 0.01f) PetRig.AddWorldRotation(rig.Jaw, Quaternion.AngleAxis(a, rig.Right));
        }
    }
}
