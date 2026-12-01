using System;
using Beside.AR;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.XR.Interaction.Toolkit.Interactables;

namespace Beside.Pet
{
    /// <summary>
    /// The 상호작용 buttons (2026-12-01, replacing the clip chips): 부르기, 이동, 앉아, 쓰다듬기.
    ///  - 부르기 (<see cref="Call"/>): stands up if lying, turns in place toward the user with the Walk clip (any angle,
    ///    small turns slowed to at least <see cref="MinTurnSeconds"/> so the steps show), then tilts its head (HeadTilt)
    ///    and looks at the user for a while.
    ///  - 이동 (<see cref="SetMoveMode"/>): a switch; floor taps walk the pet (PetWalker) only while it is on.
    ///  - 앉아 (<see cref="Sit"/>): turns toward the user like 부르기, then the Sit clip (sits, then back to Idle) while
    ///    looking at the user (2026-12-01).
    ///  - 쓰다듬기 (<see cref="SetPetMode"/>): a switch; while on, pressing the pet wags its tail (TailWag) and letting go
    ///    barks (PetMouth). Moving / turning the pet with a finger is off meanwhile (its XRGrabInteractable is
    ///    disabled), so the press goes to petting. It looks at the user the whole time the pet is pressed (no idle
    ///    look-arounds meanwhile). 이동 and 쓰다듬기 are never on together. (No panting: device feedback
    ///    2026-12-01.)
    /// Only 앉아 goes through PetAnimationPlayer.Play (ClipStarted → ProductEvents "animation_play"); the others use
    /// FadeTo / PlayOn and send no event yet (metrics for them wait for the server side, 2026-12-01).
    /// Installs itself like PetBehaviours (no scene object).
    /// </summary>
    public sealed class PetInteractions : MonoBehaviour
    {
        public const float CallTurnDegPerSec = 200f, CallDoneDeg = 3f, MinTurnSeconds = 0.4f;
        public const float CallWaitUpSeconds = 2.5f, CallFocusSeconds = 4f, CallMaxSeconds = 5f;
        public const float PetFadeSeconds = 0.25f;
        public const string SitClip = "Sit", TiltClip = "HeadTilt", WagClip = "TailWag", WalkClip = "Walk";
        const float BindRetrySeconds = 1f, GrabRefreshSeconds = 0.5f;

        public static PetInteractions Instance { get; private set; }

        public bool MoveMode { get; private set; }
        /// <summary>부르기 is running: turning toward the user, then the head tilt (the button shows it).</summary>
        public bool Calling => (callPet != null && !callThenSit) || (tiltAnim != null && tiltAnim.IsPlaying(TiltClip));
        /// <summary>앉아 is turning toward the user before it sits (then PlayingClip is "Sit").</summary>
        public bool SitPending => callPet != null && callThenSit;
        public bool PetMode { get; private set; }
        /// <summary>A mode was switched (also by <see cref="ResetModes"/>).</summary>
        public event Action ModesChanged;

        SpawnLimiter limiter;
        PetAnimationPlayer player;
        float nextBindAt, nextGrabAt;

        GameObject callPet;
        Animation tiltAnim;   // the called pet, while its HeadTilt plays
        float callStart;
        bool callTurning, callWalking, callThenSit;
        float callSpeed;

        GameObject pettingPet;
        PetMouth pettingMouth;
        PetLookAt pettingLook;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() => Instance = null;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void AutoInstall()
        {
            if (Instance != null || FindAnyObjectByType<PetInteractions>() != null) return;
            var go = new GameObject("BesidePetInteractions");
            DontDestroyOnLoad(go);
            go.AddComponent<PetInteractions>();
        }

        void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(gameObject); return; }
            Instance = this;
        }

        void Start() => PetWalkGate.Set(this, !MoveMode);   // floor taps walk only in 이동 mode

        void OnDestroy()
        {
            if (Instance == this) Instance = null;
            PetWalkGate.Set(this, false);
        }

        // =====================================================================
        // buttons
        // =====================================================================

        public void Call() => FaceUser(false);

        /// <summary>Turns toward the user first, then sits looking at the user.</summary>
        public void Sit() => FaceUser(true);

        void FaceUser(bool thenSit)
        {
            GameObject pet = FirstPet();
            if (pet == null) return;
            CancelCall();
            EndPetting(false);
            var walker = PetWalker.Instance;
            if (walker != null) walker.Stop();
            callPet = pet;
            callThenSit = thenSit;
            tiltAnim = null;
            callStart = Time.time;
            callTurning = callWalking = false;
        }

        public void SetMoveMode(bool on)
        {
            if (on && PetMode) SetPetModeCore(false);
            MoveMode = on;
            PetWalkGate.Set(this, !on);
            ModesChanged?.Invoke();
        }

        public void SetPetMode(bool on)
        {
            if (on && MoveMode) { MoveMode = false; PetWalkGate.Set(this, true); }
            SetPetModeCore(on);
            ModesChanged?.Invoke();
        }

        /// <summary>Both switches off, any 부르기 dropped (leaving the AR page, the pet gone).</summary>
        public void ResetModes()
        {
            CancelCall();
            if (!MoveMode && !PetMode) return;
            MoveMode = false;
            PetWalkGate.Set(this, true);
            SetPetModeCore(false);
            ModesChanged?.Invoke();
        }

        void SetPetModeCore(bool on)
        {
            if (PetMode == on) return;
            PetMode = on;
            if (!on) EndPetting(false);
            RefreshGrab();
        }

        // =====================================================================
        // frame
        // =====================================================================

        void Update()
        {
            if ((limiter == null || player == null) && Time.unscaledTime >= nextBindAt)
            {
                nextBindAt = Time.unscaledTime + BindRetrySeconds;
                if (limiter == null) limiter = FindAnyObjectByType<SpawnLimiter>();
                if (player == null) player = FindAnyObjectByType<PetAnimationPlayer>();
            }
            if (PetMode && Time.unscaledTime >= nextGrabAt) { nextGrabAt = Time.unscaledTime + GrabRefreshSeconds; RefreshGrab(); }   // newly placed pets
            UpdateCall();
            UpdatePetting();
        }

        GameObject FirstPet()
        {
            if (limiter == null || limiter.PlacedModels == null) return null;
            foreach (var pet in limiter.PlacedModels) if (pet != null && pet.activeInHierarchy) return pet;
            return null;
        }

        /// <summary>쓰다듬기 on: no moving / turning the pets with a finger (the press is for petting).</summary>
        void RefreshGrab()
        {
            if (limiter == null || limiter.PlacedModels == null) return;
            foreach (var pet in limiter.PlacedModels)
            {
                if (pet == null) continue;
                foreach (var grab in pet.GetComponentsInChildren<XRGrabInteractable>(true))
                    if (grab.enabled == PetMode) grab.enabled = !PetMode;
            }
        }

        // ---------- 부르기 ----------

        void UpdateCall()
        {
            if (callPet == null) return;
            var cam = Camera.main;
            var anim = callPet.activeInHierarchy ? callPet.GetComponentInChildren<Animation>() : null;
            if (cam == null || anim == null || Time.time - callStart > CallMaxSeconds) { CancelCall(); return; }

            if (!callTurning)
            {
                var rest = callPet.GetComponent<PetRest>();
                if (rest != null && !rest.IsUp)
                {
                    if (rest.IsLying) rest.Wake(null);   // front end first, then the back (PetRest)
                    if (Time.time - callStart < CallWaitUpSeconds) return;
                }
                callTurning = true;
                callSpeed = -1f;
            }

            Transform t = callPet.transform;
            Vector3 to = Vector3.ProjectOnPlane(cam.transform.position - t.position, Vector3.up);
            Vector3 fwd = Vector3.ProjectOnPlane(t.forward, Vector3.up);
            if (to.sqrMagnitude < 1e-4f || fwd.sqrMagnitude < 1e-6f) { FinishCall(anim); return; }
            float angle = Vector3.Angle(fwd, to);
            if (callSpeed < 0f) callSpeed = Mathf.Min(CallTurnDegPerSec, angle / MinTurnSeconds);   // small turns take a moment
            if (!callWalking && angle > CallDoneDeg && anim.GetClip(WalkClip) != null)
            {
                PetAnimationPlayer.FadeTo(anim, WalkClip, 0.2f);   // steps on the spot, however small the turn
                callWalking = true;
            }
            t.rotation = Quaternion.RotateTowards(t.rotation, Quaternion.LookRotation(to, Vector3.up), Mathf.Max(callSpeed, 1f) * Time.deltaTime);
            if (angle <= CallDoneDeg) FinishCall(anim);
        }

        void FinishCall(Animation anim)
        {
            GameObject pet = callPet;
            bool sit = callThenSit;
            callPet = null;
            callThenSit = false;
            var look = pet != null ? pet.GetComponent<PetLookAt>() : null;
            if (sit)
            {
                if (player != null) player.Play(SitClip);   // ClipStarted: the 앉아 metric, PetRest
                var sitClip = anim.GetClip(SitClip);
                if (look != null) look.Focus((sitClip != null ? sitClip.length : 3f) + 0.5f);
                Debug.Log("[PetInteractions] sit: facing the user");
                return;
            }
            if (player != null)
            {
                if (anim.GetClip(TiltClip) != null && player.PlayOn(anim, TiltClip)) tiltAnim = anim;   // one-shot, then Idle (no ClipStarted)
                else if (callWalking) PetAnimationPlayer.FadeTo(anim, player.idleClip, 0.25f);
            }
            if (look != null) look.Focus(CallFocusSeconds);
            Debug.Log("[PetInteractions] call: facing the user");
        }

        void CancelCall()
        {
            if (callPet != null && callWalking && player != null)
            {
                var anim = callPet.GetComponentInChildren<Animation>();
                if (anim != null) PetAnimationPlayer.FadeTo(anim, player.idleClip, 0.25f);
            }
            callPet = null;
            callThenSit = false;
            tiltAnim = null;
        }

        // ---------- 쓰다듬기 ----------

        void UpdatePetting()
        {
            if (!PetMode) return;
            if (pettingPet != null)
            {
                if (!pettingPet.activeInHierarchy) EndPetting(false);
                else if (!Pressed()) EndPetting(true);
                else if (pettingLook != null) pettingLook.Focus(0.5f);   // kept on while pressed: no look-arounds
                return;
            }
            if (!PressedThisFrame(out Vector2 pos)) return;
            if (EventSystem.current != null && EventSystem.current.IsPointerOverGameObject(-1)) return;   // a button
            var cam = Camera.main;
            if (cam == null) return;
            GameObject pet = HitPet(cam.ScreenPointToRay(pos));
            if (pet != null) StartPetting(pet);
        }

        GameObject HitPet(Ray ray)
        {
            if (limiter == null || limiter.PlacedModels == null) return null;
            GameObject found = null;
            float best = float.MaxValue;
            foreach (var hit in Physics.RaycastAll(ray, 20f, ~0, QueryTriggerInteraction.Collide))
            {
                if (hit.distance >= best) continue;
                foreach (var pet in limiter.PlacedModels)
                    if (pet != null && hit.transform.IsChildOf(pet.transform)) { best = hit.distance; found = pet; break; }
            }
            return found;
        }

        void StartPetting(GameObject pet)
        {
            CancelCall();
            pettingPet = pet;
            var rest = pet.GetComponent<PetRest>();
            if (rest != null) rest.Wake(WagClip);   // straight from the lying pose into the wag
            var anim = pet.GetComponentInChildren<Animation>();
            if (anim != null && anim.GetClip(WagClip) != null) PetAnimationPlayer.FadeTo(anim, WagClip, PetFadeSeconds);
            pettingMouth = pet.GetComponent<PetMouth>();
            if (pettingMouth == null) pettingMouth = pet.AddComponent<PetMouth>();   // for the bark on release
            pettingLook = pet.GetComponent<PetLookAt>();
            if (pettingLook != null) pettingLook.Focus(0.5f);
        }

        /// <summary>bark: the finger was lifted (barks); otherwise the petting just stops (mode off, other action).</summary>
        void EndPetting(bool bark)
        {
            if (pettingPet == null) return;
            var anim = pettingPet.activeInHierarchy ? pettingPet.GetComponentInChildren<Animation>() : null;
            if (anim != null && player != null) PetAnimationPlayer.FadeTo(anim, player.idleClip, PetFadeSeconds);
            if (bark && pettingMouth != null) pettingMouth.Bark();
            if (pettingLook != null) pettingLook.Focus(1f);   // a moment more while it barks
            pettingPet = null;
            pettingMouth = null;
            pettingLook = null;
        }

        static bool PressedThisFrame(out Vector2 pos)
        {
            pos = default;
            var ts = Touchscreen.current;
            if (ts != null && ts.primaryTouch.press.wasPressedThisFrame) { pos = ts.primaryTouch.position.ReadValue(); return true; }
            var m = Mouse.current;
            if (m != null && m.leftButton.wasPressedThisFrame) { pos = m.position.ReadValue(); return true; }
            return false;
        }

        static bool Pressed()
        {
            var ts = Touchscreen.current;
            if (ts != null && ts.primaryTouch.press.isPressed) return true;
            var m = Mouse.current;
            return m != null && m.leftButton.isPressed;
        }
    }
}
