using System.Globalization;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Beside.Pet
{
    /// <summary>
    /// Lies down (sphinx pose, <see cref="PetLiePose"/>) after <see cref="IdleSeconds"/> without any interaction while
    /// standing in Idle, and stands up again on the next one. Added to every placed pet by PetBehaviours.
    ///  - Down in two steps, back end first: stand → LieMid (rump down, front legs straight, like sitting) → Lie
    ///    (front legs slide forward). Up the other way: Lie → LieMid → Idle (front end first, as dogs do).
    ///  - Lying, the head keeps moving a little: Idle's Neck/Head/ear motion is added on top (LieHead, additive,
    ///    layer 2). PetLookAt still turns the head toward the user over it.
    ///  - Interaction: a touch anywhere (floor tap, button, holding the pet), an action clip (ClipStarted) or walking.
    ///  - Waking: a button press plays its clip straight from the pose the pet is in (PlayOn cross-fades from it); any
    ///    other touch stands up. The check waits one frame so a button's clip is seen first.
    ///  - Walking: blocked (PetWalkGate) from lying down until standing again, so the tap that wakes the pet does not
    ///    also send it walking; the next tap walks (option 가, 2026-12-01: PetWalker itself is unchanged).
    ///  - The fades are not user actions: they do not raise ClipStarted (ProductEvents, PetWalker listen to it).
    /// Logcat "[PetRest] lie down / lying / stand up …". TestMode: lies down after 5 s.
    /// </summary>
    public sealed class PetRest : MonoBehaviour
    {
        /// <summary>Testing only: lie down after 5 s. False for builds.</summary>
        public const bool TestMode = false;
        public const float IdleSeconds = TestMode ? 5f : 20f;
        public const float DownToMidSeconds = 0.7f, MidToLieSeconds = 0.8f;   // lying down: back end, then front end
        public const float LieToMidSeconds = 0.5f, MidToStandSeconds = 0.5f;  // standing up: front end, then back end
        public const float HeadInSeconds = 1.0f, HeadOutSeconds = 0.3f;
        static readonly string[] HeadBones = { "Neck", "Head", "Ear_L", "Ear_R" };

        enum Phase { Standing, GoingDown, Lying, GettingUp }

        Animation anim;
        PetAnimationPlayer player;
        Phase phase = Phase.Standing;
        float lastActive, phaseEnd, unblockAt;
        bool blocking, headReady;
        int wakeFrame = -1;

        public bool IsLying => phase == Phase.GoingDown || phase == Phase.Lying;
        /// <summary>Standing (not lying, not on the way down or up).</summary>
        public bool IsUp => phase == Phase.Standing;

        /// <summary>Stands up now (PetInteractions). reason null: front end first, then back to Idle, as on a touch;
        /// otherwise the caller is about to play its own clip from the pose the pet is in.</summary>
        public void Wake(string reason)
        {
            if (phase != Phase.Standing) StandUp(reason);
        }

        void Start()
        {
            anim = GetComponentInChildren<Animation>(true);
            lastActive = Time.time;
        }

        void OnDisable()
        {
            if (player != null) player.ClipStarted -= OnClipStarted;
            player = null;
            HeadSway(false, 0f);
            phase = Phase.Standing;
            wakeFrame = -1;
            SetWalkBlock(false);
        }

        void Update()
        {
            if (anim == null) return;
            if (player == null && (player = FindAnyObjectByType<PetAnimationPlayer>()) != null) player.ClipStarted += OnClipStarted;

            var walker = PetWalker.Instance;
            if (Pressed() || (walker != null && walker.IsWalking)) lastActive = Time.time;

            switch (phase)
            {
                case Phase.Standing:
                    if (blocking && Time.time >= unblockAt) SetWalkBlock(false);
                    if (Time.time - lastActive >= IdleSeconds && InIdle()) LieDown();
                    break;

                case Phase.GoingDown:
                case Phase.Lying:
                    if (wakeFrame < 0 && PressedThisFrame()) wakeFrame = Time.frameCount + 1;
                    if (wakeFrame >= 0 && Time.frameCount >= wakeFrame) { StandUp(null); break; }
                    if (phase == Phase.GoingDown && Time.time >= phaseEnd)
                    {
                        PetAnimationPlayer.FadeTo(anim, PetAnimationPlayer.LieClip, MidToLieSeconds);
                        HeadSway(true, MidToLieSeconds + HeadInSeconds);
                        phase = Phase.Lying;
                        Debug.Log($"[PetRest] {name}: lying");
                    }
                    break;

                case Phase.GettingUp:
                    if (Time.time >= phaseEnd && player != null)
                    {
                        PetAnimationPlayer.FadeTo(anim, player.idleClip, MidToStandSeconds);
                        phase = Phase.Standing;
                        unblockAt = Time.time + MidToStandSeconds;   // the walk block ends once standing
                    }
                    break;
            }
        }

        void LieDown()
        {
            if (anim.GetClip(PetAnimationPlayer.LieClip) == null) { lastActive = Time.time; return; }
            bool mid = PetAnimationPlayer.FadeTo(anim, PetAnimationPlayer.LieMidClip, DownToMidSeconds);
            if (!mid) PetAnimationPlayer.FadeTo(anim, PetAnimationPlayer.LieClip, DownToMidSeconds + MidToLieSeconds);
            phase = mid ? Phase.GoingDown : Phase.Lying;
            phaseEnd = Time.time + DownToMidSeconds;
            wakeFrame = -1;
            SetWalkBlock(true);
            if (!mid) HeadSway(true, DownToMidSeconds + MidToLieSeconds + HeadInSeconds);
            Debug.Log(string.Format(CultureInfo.InvariantCulture, "[PetRest] {0}: lie down after {1:0} s", name, Time.time - lastActive));
        }

        /// <summary>clip: the action that woke the pet (it is already fading in), or null to stand up front end first.</summary>
        void StandUp(string clip)
        {
            wakeFrame = -1;
            if (phase == Phase.Standing) return;
            lastActive = Time.time;
            HeadSway(false, HeadOutSeconds);
            if (clip != null || player == null)
            {
                phase = Phase.Standing;
                unblockAt = Time.time + MidToStandSeconds;
            }
            else if (phase == Phase.GettingUp) return;
            else if (PetAnimationPlayer.FadeTo(anim, PetAnimationPlayer.LieMidClip, LieToMidSeconds))
            {
                phase = Phase.GettingUp;
                phaseEnd = Time.time + LieToMidSeconds;
            }
            else
            {
                PetAnimationPlayer.FadeTo(anim, player.idleClip, LieToMidSeconds + MidToStandSeconds);
                phase = Phase.Standing;
                unblockAt = Time.time + LieToMidSeconds + MidToStandSeconds;
            }
            Debug.Log($"[PetRest] {name}: stand up ({clip ?? "touch"})");
        }

        void OnClipStarted(string clip)
        {
            lastActive = Time.time;
            if (phase != Phase.Standing) StandUp(clip);
        }

        /// <summary>Idle's head motion over the lying pose: a copy of the Idle clip on Neck/Head/ears only, additive on
        /// layer 2 (relative to Idle's first frame, so only the motion is added). Made on first use.</summary>
        void HeadSway(bool on, float seconds)
        {
            if (anim == null) return;
            if (!headReady)
            {
                if (!on) return;
                headReady = true;
                AnimationClip idle = player != null ? anim.GetClip(player.idleClip) : null;
                if (idle == null) return;
                anim.AddClip(idle, PetAnimationPlayer.LieHeadClip);
                AnimationState st = anim[PetAnimationPlayer.LieHeadClip];
                foreach (string bone in HeadBones)
                {
                    Transform t = FindBone(anim.transform, bone);
                    if (t != null) st.AddMixingTransform(t, false);
                }
                st.blendMode = AnimationBlendMode.Additive;
                st.layer = 2;
                st.wrapMode = WrapMode.Loop;
                st.weight = 0f;
                st.enabled = true;
            }
            if (anim[PetAnimationPlayer.LieHeadClip] == null) return;
            if (seconds <= 0f) { anim[PetAnimationPlayer.LieHeadClip].weight = on ? 1f : 0f; return; }
            anim.Blend(PetAnimationPlayer.LieHeadClip, on ? 1f : 0f, seconds);
        }

        static Transform FindBone(Transform root, string bone)
        {
            foreach (var t in root.GetComponentsInChildren<Transform>(true)) if (t.name == bone) return t;
            return null;
        }

        /// <summary>Idle is the clip with the most weight (not a one-shot, a walk or a lying pose).</summary>
        bool InIdle()
        {
            if (player == null) return false;
            string best = null; float bestWeight = 0f;
            foreach (AnimationState st in anim)
                if (st.name != PetAnimationPlayer.RestClip && st.name != PetAnimationPlayer.LieHeadClip && st.enabled && st.weight > bestWeight)
                { bestWeight = st.weight; best = st.name; }
            return best != null && best.StartsWith(player.idleClip, System.StringComparison.Ordinal);
        }

        void SetWalkBlock(bool on)
        {
            if (on == blocking) return;
            blocking = on;
            PetWalkGate.Set(this, on);
        }

        static bool PressedThisFrame()
        {
            var ts = Touchscreen.current;
            if (ts != null) foreach (var t in ts.touches) if (t.press.wasPressedThisFrame) return true;
            var m = Mouse.current;
            return m != null && m.leftButton.wasPressedThisFrame;
        }

        static bool Pressed()
        {
            var ts = Touchscreen.current;
            if (ts != null) foreach (var t in ts.touches) if (t.press.isPressed) return true;
            var m = Mouse.current;
            return m != null && m.leftButton.isPressed;
        }
    }
}
