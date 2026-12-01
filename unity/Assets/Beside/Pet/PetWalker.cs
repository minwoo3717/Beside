using System;
using System.Collections.Generic;
using System.Globalization;
using Beside.AR;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.XR.ARFoundation;
using UnityEngine.XR.ARSubsystems;
using UnityEngine.XR.Interaction.Toolkit.AR.Inputs;
using UnityEngine.XR.Interaction.Toolkit.Interactors;

namespace Beside.Pet
{
    /// <summary>
    /// Tap the floor and the placed pet walks there with its Walk clip, then stands in Idle. The GLB Walk clip walks in
    /// place (GLB_SPEC §3.1), so the root is moved here, at the speed the clip's feet move on the ground.
    ///  - Installs itself like ProductEvents (no scene object). Added at runtime, so there are no Inspector values: the
    ///    tuning is in the constants below (TapToWalk = false turns it off).
    ///  - A tap is ScreenSpaceSelectInput's tap (the tap start position changed), not a select attempt: pinch, twist and
    ///    drag count as a select too. It is handled one frame later, like the template's spawn trigger, so the ray pose
    ///    follows the touch first.
    ///  - Only in SpawnLimiter Block mode with the limit reached, on a pet with a Walk clip, not right after placing it.
    ///    Ignored over UI, on the pet itself and while the pet is held.
    ///  - Holding the pet, an action chip (ClipStarted), Stop (leaving the AR page) and Suspend (FurLab panel) end a walk.
    ///  - Clips through PetAnimationPlayer.PlayOn only: Play raises ClipStarted, which ProductEvents sends as
    ///    animation_play, and the chips follow the clip that is really playing (DesignedUIController.SyncChipWithPet).
    ///  - Moves in Update: ShellFurRenderer reads the position change in LateUpdate to lay the fur back.
    /// Logcat: [PetWalker].
    /// </summary>
    public class PetWalker : MonoBehaviour
    {
        public const bool TapToWalk = true;
        /// <summary>Multiplies the speed measured from the Walk clip (feet slide forward: lower, backward: higher).</summary>
        public const float SpeedMultiplier = 1f;
        public const float TurnDegPerSec = 270f;
        /// <summary>A detected floor more than this (m) above or below the pet's feet is another surface (a table).</summary>
        public const float MaxHeightDiff = 0.10f;
        public const float MaxWalkDistance = 3f;
        /// <summary>Taps this soon (s) after the pet appeared are ignored: the placing tap must not turn into a walk.</summary>
        public const float IgnoreAfterPlaceSec = 0.3f;
        public const float MaxDeltaTime = 0.1f;
        /// <summary>Speed in body lengths per second when the Walk clip's feet give no usable speed.</summary>
        public const float FallbackBodyLengthsPerSec = 0.7f;
        public const int StrideSamples = 30;

        const string WalkClip = "Walk";
        const string IdleClip = "Idle";
        const string OtherFloorText = "강아지가 있는 바닥을 눌러 주세요";
        const string TooFarText = "조금 더 가까운 바닥을 눌러 주세요";
        const float BindRetrySeconds = 1f;
        const float MinWorldSpeed = 0.05f, MaxWorldSpeed = 2f;   // m/s: a measured speed outside this is not trusted
        const float MinBodyLength = 0.05f;                       // m: never zero, even without the loader's collider

        static PetWalker instance;
        static bool quitting;

        /// <summary>The one walker, created on first use (null outside Play mode and while quitting).</summary>
        public static PetWalker Instance
        {
            get
            {
                if (instance == null && !quitting && Application.isPlaying)
                {
                    instance = FindAnyObjectByType<PetWalker>();
                    if (instance == null)
                    {
                        var go = new GameObject("BesidePetWalker");
                        DontDestroyOnLoad(go);
                        instance = go.AddComponent<PetWalker>();
                    }
                }
                return instance;
            }
        }

        public bool IsWalking { get; private set; }

        /// <summary>A tap that does not start a walk, as a Korean sentence the UI shows as it is.</summary>
        public event Action<string> WalkRejected;

        SpawnLimiter limiter;
        PetAnimationPlayer petAnim;
        ScreenSpaceSelectInput selectInput;
        XRRayInteractor rayInteractor;
        float nextBindAt;

        Vector2 lastTap;
        bool tapPending, suspended;
        GameObject tapPet;

        GameObject placedPet;   // limiter.PlacedModels[0], to know when it appeared
        float placedAt;

        GameObject walkPet;
        Animation walkAnim;
        Vector3 target;

        GameObject strideFor;   // the pet strideLocal was measured on
        float strideLocal;      // root-local units per second: the current lossyScale is applied every frame

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()   // Enter Play Mode without a domain reload keeps statics
        {
            instance = null;
            quitting = false;
            Application.quitting -= OnQuitting;
            Application.quitting += OnQuitting;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void AutoInstall() => _ = Instance;

        static void OnQuitting() => quitting = true;

        void Awake()
        {
            if (instance != null && instance != this) { Destroy(this); return; }
            instance = this;
        }

        void OnDestroy()
        {
            if (petAnim != null) petAnim.ClipStarted -= OnClipStarted;
            if (instance == this) instance = null;
        }

        // =====================================================================
        // public API
        // =====================================================================

        /// <summary>Ends a walk and goes back to Idle (nothing when not walking).</summary>
        public void Stop()
        {
            if (IsWalking) EndWalk(true);
        }

        /// <summary>on: Stop and ignore taps until Suspend(false).</summary>
        public void Suspend(bool on)
        {
            suspended = on;
            if (!on) return;
            tapPending = false;
            Stop();
        }

        // =====================================================================
        // frame
        // =====================================================================

        void Update()
        {
            if (Time.unscaledTime >= nextBindAt) { nextBindAt = Time.unscaledTime + BindRetrySeconds; Bind(); }

            List<GameObject> placed = limiter != null ? limiter.PlacedModels : null;
            GameObject first = placed != null && placed.Count > 0 ? placed[0] : null;
            if (first != placedPet) { placedPet = first; placedAt = Time.unscaledTime; }

            if (tapPending) { tapPending = false; HandleTap(); }
            ReadTap(first);
            Move();
        }

        /// <summary>Finds what is missing (like ProductEvents.Bind): the scene objects can appear after this one.</summary>
        void Bind()
        {
            if (limiter != null && petAnim != null && selectInput != null && rayInteractor != null) return;
            bool found = false;
            if (limiter == null && (limiter = FindAnyObjectByType<SpawnLimiter>()) != null) found = true;
            if (petAnim == null && (petAnim = FindAnyObjectByType<PetAnimationPlayer>()) != null)
            {
                petAnim.ClipStarted += OnClipStarted;
                found = true;
            }
            if (selectInput == null && (selectInput = FindAnyObjectByType<ScreenSpaceSelectInput>()) != null) found = true;
            if (rayInteractor == null && (rayInteractor = FindRayInteractor()) != null) found = true;
            if (found)
                Debug.Log($"[PetWalker] limiter={Name(limiter)}, petAnim={Name(petAnim)}, selectInput={Name(selectInput)}, ray={Name(rayInteractor)}");
        }

        /// <summary>The template's touch ray ("Screen Space Ray Interactor") when there are several ray interactors.</summary>
        static XRRayInteractor FindRayInteractor()
        {
            var all = FindObjectsByType<XRRayInteractor>(FindObjectsInactive.Exclude);
            if (all.Length == 0) return null;
            if (all.Length > 1)
                foreach (var r in all)
                    if (r.gameObject.name.Contains("Screen Space")) return r;
            return all[0];
        }

        static string Name(Component c) => c != null ? c.name : "NOT FOUND";

        /// <summary>Same tap test as ScreenSpaceSelectInput.Update. Read every frame so a new tap is a change from the last
        /// frame; marked for the next frame only when a walk could start.</summary>
        void ReadTap(GameObject pet)
        {
            if (selectInput == null) return;
            var prev = lastTap;
            bool tap = selectInput.tapStartPositionInput.TryReadValue(out lastTap) && prev != lastTap;
            if (!tap || !TapToWalk || suspended) return;
            if (limiter == null || limiter.mode != SpawnLimiter.Mode.Block || !limiter.IsFull) return;
            if (pet == null || petAnim == null || rayInteractor == null || !HasWalkClip(pet)) return;
            if (Time.unscaledTime - placedAt < IgnoreAfterPlaceSec) return;
            tapPending = true;
            tapPet = pet;
        }

        void HandleTap()
        {
            GameObject pet = tapPet;
            tapPet = null;
            if (suspended || pet == null || !pet.activeInHierarchy || rayInteractor == null || petAnim == null) return;

            if (rayInteractor.hasSelection) return;   // the tap grabbed something
            if (EventSystem.current != null && EventSystem.current.IsPointerOverGameObject(-1)) return;   // XRUIInputModule: one pointer
            // on the pet: the AR hit below would be the floor behind it (the ray does not let 3D objects hide AR hits)
            if (rayInteractor.TryGetCurrent3DRaycastHit(out var hit) && hit.collider != null && hit.collider.transform.IsChildOf(pet.transform))
                return;

            Vector3 root = pet.transform.position;
            Vector3 goal;
            if (rayInteractor.TryGetCurrentARRaycastHit(out var arHit) && arHit.trackable is ARPlane plane
                && plane.alignment == PlaneAlignment.HorizontalUp)
            {
                goal = arHit.pose.position;
                float rise = goal.y - root.y;
                if (Mathf.Abs(rise) > MaxHeightDiff) { Reject(OtherFloorText, $"surface {F(rise)} m from the pet's feet"); return; }
            }
            else
            {
                // floor not detected there (its dots are hidden after placing, so people tap such places):
                // the floor at the pet's feet, extended
                var cam = Camera.main;
                if (cam == null) return;
                Ray ray = cam.ScreenPointToRay(lastTap);
                if (!new Plane(Vector3.up, root).Raycast(ray, out float enter)) { Reject(OtherFloorText, "tap does not reach the floor"); return; }
                goal = ray.GetPoint(enter);
            }

            Vector3 flat = goal - root;
            flat.y = 0f;
            float dist = flat.magnitude;
            if (dist > MaxWalkDistance) { Reject(TooFarText, $"{F(dist)} m away"); return; }
            if (dist <= ArriveRadius(BodyLength(pet))) return;

            target = goal;
            if (IsWalking && walkPet == pet) return;   // already walking: only the goal changes

            Animation anim = PetAnimation(pet);
            if (anim == null) return;
            if (strideFor != pet)
            {
                strideLocal = MeasureStride(pet, anim, BodyLength(pet));
                strideFor = pet;
            }
            if (!petAnim.PlayOn(anim, WalkClip)) return;
            walkPet = pet;
            walkAnim = anim;
            IsWalking = true;
            Debug.Log($"[PetWalker] walk {F(dist)} m");
        }

        void Reject(string text, string reason)
        {
            Debug.Log("[PetWalker] tap refused: " + reason);
            WalkRejected?.Invoke(text);
        }

        void Move()
        {
            if (!IsWalking) return;
            if (walkPet == null || !walkPet.activeInHierarchy || walkAnim == null) { IsWalking = false; return; }
            if (rayInteractor != null && rayInteractor.hasSelection) { EndWalk(true); return; }   // the user grabbed it

            float dt = Mathf.Min(Time.deltaTime, MaxDeltaTime);
            Transform t = walkPet.transform;
            Vector3 pos = t.position;
            Vector3 flat = target - pos;
            flat.y = 0f;
            float dist = flat.magnitude;
            if (dist <= ArriveRadius(BodyLength(walkPet)))
            {
                t.position = target;
                EndWalk(true);
                return;
            }

            // up axis only; the root's forward is the pet's front (spawner faces it to the camera, loader puts the head on +Z)
            t.rotation = Quaternion.RotateTowards(t.rotation, Quaternion.LookRotation(flat, Vector3.up), TurnDegPerSec * dt);
            Vector3 forward = t.forward;
            forward.y = 0f;
            float angle = forward.sqrMagnitude > 1e-8f ? Vector3.Angle(forward, flat) : 90f;
            float speed = strideLocal * Mathf.Abs(t.lossyScale.x) * SpeedMultiplier;
            float step = Mathf.Min(dist, speed * Mathf.Clamp01(Mathf.Cos(angle * Mathf.Deg2Rad)) * dt);
            if (step <= 0f) return;

            float y = pos.y;
            pos += flat / dist * step;
            pos.y = y + (target.y - y) * step / dist;
            t.position = pos;   // kinematic Rigidbody, and ARTransformer moves the pet only while it is held
        }

        void EndWalk(bool idle)
        {
            IsWalking = false;
            if (idle && petAnim != null && walkAnim != null) petAnim.PlayOn(walkAnim, IdleClip);
        }

        /// <summary>The user started a clip (PetWalker never calls Play): the walk ends, that clip keeps playing.</summary>
        void OnClipStarted(string clip) => IsWalking = false;

        // =====================================================================
        // pet
        // =====================================================================

        static Animation PetAnimation(GameObject pet) => pet != null ? pet.GetComponentInChildren<Animation>(true) : null;

        static bool HasWalkClip(GameObject pet)
        {
            Animation anim = PetAnimation(pet);
            return anim != null && anim.GetClip(WalkClip) != null;
        }

        /// <summary>Longer horizontal side (m) of the loader's BoxCollider on LoadedModel.</summary>
        static float BodyLength(GameObject pet)
        {
            Transform model = pet.transform.Find(RuntimeModelLoader.ModelRootName);
            BoxCollider box = model != null ? model.GetComponent<BoxCollider>() : null;
            if (box == null) box = pet.GetComponentInChildren<BoxCollider>(true);
            if (box == null) return MinBodyLength;
            Vector3 size = Vector3.Scale(box.size, box.transform.lossyScale);
            return Mathf.Max(MinBodyLength, Mathf.Abs(size.x), Mathf.Abs(size.z));
        }

        static float ArriveRadius(float bodyLength) => Mathf.Max(0.02f, 0.05f * bodyLength);

        // =====================================================================
        // stride speed
        // =====================================================================

        /// <summary>
        /// Root-local speed at which the Walk clip's feet move backwards while they are on the ground, so the pet does not
        /// slide. Measured once per pet in this frame by sampling the clip: every transform under the Animation is put
        /// back afterwards (a pet that has played nothing yet has no Rest layer and would keep the mid-stride pose).
        /// Falls back to FallbackBodyLengthsPerSec when the result is not a plausible walking speed.
        /// </summary>
        float MeasureStride(GameObject pet, Animation anim, float bodyLength)
        {
            Transform root = pet.transform;
            AnimationClip walk = anim.GetClip(WalkClip);
            float clipLength = walk != null ? walk.length : 0f;
            float local = float.NaN;
            int feetUsed = 0;

            Transform[] all = anim.GetComponentsInChildren<Transform>(true);
            var savedPos = new Vector3[all.Length];
            var savedRot = new Quaternion[all.Length];
            var savedScale = new Vector3[all.Length];
            for (int i = 0; i < all.Length; i++)
            {
                savedPos[i] = all[i].localPosition; savedRot[i] = all[i].localRotation; savedScale[i] = all[i].localScale;
            }
            try
            {
                Transform[] bones = BodyBones(pet);
                if (walk != null && clipLength > 1e-4f && bones.Length >= 4)
                {
                    AnimationClip rest = anim.GetClip(PetAnimationPlayer.RestClip);
                    if (rest != null) rest.SampleAnimation(anim.gameObject, 0f);
                    var restPos = new Vector3[bones.Length];
                    for (int i = 0; i < bones.Length; i++) restPos[i] = root.InverseTransformPoint(bones[i].position);

                    int[] feet = PickFeet(restPos);
                    if (feet != null)
                    {
                        var ys = new float[feet.Length][];
                        var zs = new float[feet.Length][];
                        for (int f = 0; f < feet.Length; f++) { ys[f] = new float[StrideSamples]; zs[f] = new float[StrideSamples]; }
                        for (int i = 0; i < StrideSamples; i++)
                        {
                            walk.SampleAnimation(anim.gameObject, (float)i / StrideSamples * clipLength);
                            for (int f = 0; f < feet.Length; f++)
                            {
                                Vector3 p = root.InverseTransformPoint(bones[feet[f]].position);
                                ys[f][i] = p.y;
                                zs[f][i] = p.z;
                            }
                        }
                        local = StrideSpeed(ys, zs, clipLength, out feetUsed);
                    }
                }
            }
            finally
            {
                for (int i = 0; i < all.Length; i++)
                {
                    if (all[i] == null) continue;
                    all[i].localPosition = savedPos[i]; all[i].localRotation = savedRot[i]; all[i].localScale = savedScale[i];
                }
            }

            float scale = Mathf.Abs(root.lossyScale.x);
            float world = local * scale;
            bool fallback = float.IsNaN(world) || world < MinWorldSpeed || world > MaxWorldSpeed;
            if (fallback) local = scale > 1e-6f ? FallbackBodyLengthsPerSec * bodyLength / scale : 0f;
            Debug.Log($"[PetWalker] stride v={F(local * scale)} m/s local={F(local)} feet={feetUsed} clip={F(clipLength)} s fallback={(fallback ? "true" : "false")}");
            return local;
        }

        /// <summary>Bones of the body mesh: the SkinnedMeshRenderer with the most bones.</summary>
        static Transform[] BodyBones(GameObject pet)
        {
            Transform[] best = Array.Empty<Transform>();
            foreach (var smr in pet.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                Transform[] bones = smr.bones;
                if (bones != null && bones.Length > best.Length) best = bones;
            }
            var list = new List<Transform>(best.Length);
            foreach (var b in best) if (b != null) list.Add(b);
            return list.ToArray();
        }

        /// <summary>
        /// The four feet among the rest-pose bone positions (root-local): the lowest bone of each quadrant, front/back split
        /// at the mean z and left/right at x = 0. Not "the four lowest bones": every leg has four bones, so two could come
        /// from one leg. Returns the indices (front-left, front-right, back-left, back-right), or null when a quadrant is empty.
        /// </summary>
        internal static int[] PickFeet(Vector3[] rest)
        {
            if (rest == null || rest.Length < 4) return null;
            float meanZ = 0f;
            foreach (var p in rest) meanZ += p.z;
            meanZ /= rest.Length;

            var feet = new[] { -1, -1, -1, -1 };
            for (int i = 0; i < rest.Length; i++)
            {
                int q = (rest[i].z >= meanZ ? 0 : 2) + (rest[i].x >= 0f ? 1 : 0);
                if (feet[q] < 0 || rest[i].y < rest[feet[q]].y) feet[q] = i;
            }
            foreach (int f in feet) if (f < 0) return null;
            return feet;
        }

        /// <summary>
        /// Forward speed of one foot (root units/s) while it is on the ground. y, z: the foot over one loop of the clip at
        /// equal steps. On the ground = y within the lowest 20% of its range. For every pair of neighbouring samples that
        /// are both on the ground (the last pairs with the first: the clip loops) v = -(z[i+1] - z[i]) / (length / n);
        /// the mean of those. NaN with fewer than two such pairs.
        /// </summary>
        internal static float FootSpeed(float[] y, float[] z, float clipLength)
        {
            if (y == null || z == null || y.Length < 2 || z.Length != y.Length || !(clipLength > 0f)) return float.NaN;
            int n = y.Length;
            float minY = y[0], maxY = y[0];
            foreach (float v in y) { if (v < minY) minY = v; if (v > maxY) maxY = v; }
            float ground = minY + 0.2f * (maxY - minY);
            float dt = clipLength / n;

            float sum = 0f;
            int pairs = 0;
            for (int i = 0; i < n; i++)
            {
                int j = (i + 1) % n;
                if (y[i] > ground || y[j] > ground) continue;
                sum += -(z[j] - z[i]) / dt;
                pairs++;
            }
            return pairs >= 2 ? sum / pairs : float.NaN;
        }

        /// <summary>Median (mean of the middle two for an even count); NaN values are skipped, NaN when none is left.</summary>
        internal static float Median(IList<float> values)
        {
            var sorted = new List<float>();
            if (values != null) foreach (float v in values) if (!float.IsNaN(v)) sorted.Add(v);
            if (sorted.Count == 0) return float.NaN;
            sorted.Sort();
            int mid = sorted.Count / 2;
            return sorted.Count % 2 == 1 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) * 0.5f;
        }

        /// <summary>Root-local walking speed: the median of the feet's FootSpeed. feet = how many feet gave a value.</summary>
        internal static float StrideSpeed(float[][] ys, float[][] zs, float clipLength, out int feet)
        {
            feet = 0;
            if (ys == null || zs == null || ys.Length != zs.Length) return float.NaN;
            var speeds = new List<float>(ys.Length);
            for (int f = 0; f < ys.Length; f++)
            {
                float v = FootSpeed(ys[f], zs[f], clipLength);
                if (float.IsNaN(v)) continue;
                speeds.Add(v);
                feet++;
            }
            return Median(speeds);
        }

        static string F(float v) => v.ToString("0.000", CultureInfo.InvariantCulture);
    }
}
