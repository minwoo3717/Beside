using System.Globalization;
using UnityEngine;

namespace Beside.Pet
{
    /// <summary>
    /// Turns Neck (40 %) and Head (60 %) toward the camera on top of the playing clip, within ±60° yaw and ±30° pitch.
    /// Ported from the teammate repo (sangheon55/beside, Modules/Behaviour/PetLookAt.cs, 2026-10-30). Added here:
    ///  - the idle glances and look-arounds the teammate's PetBrain did, now and then (see the Idle constants)
    ///  - Focus 4 s when the phone comes close (0.55 m × the pet's scale, at most every 15 s)
    ///  - off while PetWalker walks (the head would turn back toward the user while walking away)
    /// Normally the head turns only AmbientWeight of the way to the camera; Focus / Wander turn it all the way.
    /// Rotations are applied in world space around the pet's up / right axes, so they do not depend on the bones' axis
    /// conventions. Nothing when the camera is behind the pet (more than 120° off its front).
    ///
    /// Device feedback 2026-11-30:
    ///  - The yaw and pitch angles themselves follow the target (SmoothDamp, starts and stops slowly) with a top speed
    ///    (MaxTurnDegPerSec). A small turn takes about 0.6–0.8 s, a big one longer: the old version eased a 0..1 weight
    ///    in a fixed time, so every turn took the same time and a big turn was much faster.
    ///  - Idle looks 15–30 s apart, 40 % skipped, never the same kind twice in a row, random durations and angles;
    ///    ambient 25 % (the Idle clip already moves the head).
    ///  - Logcat "[PetLookAt] turn …": every look change (focus, aside, back, off) with its angle and the time it took to
    ///    settle, so the speed can be checked as numbers. TestMode: idle looks every 4–6 s, none skipped.
    /// </summary>
    [DefaultExecutionOrder(100)]
    public sealed class PetLookAt : MonoBehaviour
    {
        /// <summary>Testing only: idle looks every 4–6 s and never skipped, approach every 5 s. False for builds.</summary>
        public const bool TestMode = false;
        /// <summary>Log each turn (angle, seconds) to Logcat.</summary>
        public const bool LogTurns = true;

        public const float AmbientWeight = 0.25f;
        /// <summary>SmoothDamp time of the angles: a small turn settles in about 3× this.</summary>
        public const float TurnSmoothTime = 0.25f;
        /// <summary>Top turning speed (°/s): a big turn takes longer than a small one.</summary>
        public const float MaxTurnDegPerSec = 90f;

        public const float IdleMinSeconds = TestMode ? 4f : 15f, IdleMaxSeconds = TestMode ? 6f : 30f;
        /// <summary>Chance that an idle moment does nothing at all.</summary>
        public const float IdleSkipChance = TestMode ? 0f : 0.4f;
        public const float GlanceMinSeconds = 2f, GlanceMaxSeconds = 4f;
        public const float WanderMinSeconds = 1.5f, WanderMaxSeconds = 3.5f;
        public const float WanderMinYaw = 15f, WanderMaxYaw = 45f;

        public const float ApproachDistance = 0.55f, ApproachFocusSeconds = 4f;
        public const float ApproachCooldown = TestMode ? 5f : 15f;

        enum IdleLook { None, Glance, Wander }
        enum Mode { Ambient, Focus, Wander, Off }

        PetRig rig;
        float focusUntil, wanderUntil, nextIdleAt, lastApproach = -100f;
        IdleLook lastIdle = IdleLook.None;
        Vector3 wanderDir;
        float yawNow, pitchNow, yawVel, pitchVel;   // applied angles (°) and their SmoothDamp speeds

        // turn log
        Mode mode = Mode.Ambient;
        bool turnOpen;
        float turnStart, turnYaw0, turnPitch0;
        string turnLabel;

        void Start()
        {
            rig = PetRig.For(gameObject);
            ScheduleIdle();
        }

        void ScheduleIdle() => nextIdleAt = Time.time + Random.Range(IdleMinSeconds, IdleMaxSeconds);

        /// <summary>Look straight at the user for a while. The next idle look comes 15–30 s after the focus ends, not right
        /// at its end (2026-12-01: 부르기 / 앉아 / 쓰다듬기 keep the user in view; 쓰다듬기 calls this every frame while the
        /// pet is pressed, so no look-around starts meanwhile).</summary>
        public void Focus(float seconds)
        {
            focusUntil = Mathf.Max(focusUntil, Time.time + seconds);
            wanderUntil = 0f;
            nextIdleAt = Mathf.Max(nextIdleAt, focusUntil + Random.Range(IdleMinSeconds, IdleMaxSeconds));
        }

        /// <summary>Look to one side (15–45°, left or right) for a while.</summary>
        public void Wander(float seconds)
        {
            wanderUntil = Time.time + seconds;
            float yaw = Random.Range(WanderMinYaw, WanderMaxYaw) * (Random.value < 0.5f ? -1f : 1f);
            wanderDir = Quaternion.AngleAxis(yaw, transform.up) * transform.forward;
        }

        static bool Walking
        {
            get { var w = PetWalker.Instance; return w != null && w.IsWalking; }
        }

        void OnDisable() { yawNow = pitchNow = yawVel = pitchVel = 0f; turnOpen = false; mode = Mode.Ambient; }

        void Update()
        {
            if (rig == null || !rig.HasHead) return;
            var cam = Camera.main;
            if (cam == null) return;
            if (Walking) { focusUntil = wanderUntil = 0f; ScheduleIdle(); return; }

            // the phone came close: look at the user
            Vector3 d = cam.transform.position - transform.position;
            d.y = 0f;
            float near = ApproachDistance * Mathf.Max(0.5f, transform.lossyScale.y);
            if (d.magnitude < near && Time.time - lastApproach > ApproachCooldown)
            {
                lastApproach = Time.time;
                Focus(ApproachFocusSeconds);
                ScheduleIdle();
            }

            // now and then: a glance, a look aside, or nothing; never the same kind twice in a row
            if (Time.time >= nextIdleAt && Time.time >= focusUntil && Time.time >= wanderUntil)
            {
                ScheduleIdle();
                if (Random.value < IdleSkipChance) return;
                IdleLook next = lastIdle == IdleLook.Glance ? IdleLook.Wander
                              : lastIdle == IdleLook.Wander ? IdleLook.Glance
                              : (Random.value < 0.5f ? IdleLook.Glance : IdleLook.Wander);
                lastIdle = next;
                if (next == IdleLook.Glance) Focus(Random.Range(GlanceMinSeconds, GlanceMaxSeconds));
                else Wander(Random.Range(WanderMinSeconds, WanderMaxSeconds));
            }
        }

        void LateUpdate()
        {
            if (rig == null || !rig.HasHead) return;
            var cam = Camera.main;
            if (cam == null) return;

            bool wandering = Time.time < wanderUntil;
            Vector3 from = rig.Head.position;
            Vector3 dir = wandering ? wanderDir : (cam.transform.position - from);
            if (dir.sqrMagnitude < 1e-6f) return;

            Vector3 up = rig.Up, fwd = rig.Forward, right = rig.Right;
            Vector3 flat = Vector3.ProjectOnPlane(dir, up);
            float yaw = Vector3.SignedAngle(fwd, flat, up);
            float pitch = Mathf.Asin(Mathf.Clamp(Vector3.Dot(dir.normalized, up), -1f, 1f)) * Mathf.Rad2Deg;   // + when the target is above

            Mode want = Walking || Mathf.Abs(yaw) > 120f ? Mode.Off   // walking: look ahead; behind the pet: don't twist
                      : wandering ? Mode.Wander
                      : Time.time < focusUntil ? Mode.Focus
                      : Mode.Ambient;
            float weight = want == Mode.Off ? 0f : want == Mode.Ambient ? AmbientWeight : 1f;
            float yawTarget = Mathf.Clamp(yaw, -PetRig.LookYawLimit, PetRig.LookYawLimit) * weight;
            float pitchTarget = Mathf.Clamp(pitch, -PetRig.LookPitchLimit, PetRig.LookPitchLimit) * weight;

            float dt = Time.deltaTime;
            yawNow = Mathf.SmoothDamp(yawNow, yawTarget, ref yawVel, TurnSmoothTime, MaxTurnDegPerSec, dt);
            pitchNow = Mathf.SmoothDamp(pitchNow, pitchTarget, ref pitchVel, TurnSmoothTime, MaxTurnDegPerSec, dt);

            if (LogTurns) LogTurn(want, yawTarget, pitchTarget);

            Quaternion neckRot = Quaternion.AngleAxis(yawNow * 0.4f, up) * Quaternion.AngleAxis(-pitchNow * 0.4f, right);
            Quaternion headRot = Quaternion.AngleAxis(yawNow * 0.6f, up) * Quaternion.AngleAxis(-pitchNow * 0.6f, right);
            if (rig.Neck != null) PetRig.AddWorldRotation(rig.Neck, neckRot);
            PetRig.AddWorldRotation(rig.Head, headRot);
        }

        /// <summary>A mode change opens a turn; it is logged once the head has settled on the target (within 1°, slow).
        /// The camera may move meanwhile, so the angle is target − start at the moment it settled.</summary>
        void LogTurn(Mode want, float yawTarget, float pitchTarget)
        {
            if (want != mode)
            {
                turnLabel = mode == Mode.Focus && want == Mode.Ambient ? "back"
                          : mode == Mode.Wander && want == Mode.Ambient ? "back"
                          : want.ToString().ToLowerInvariant();
                mode = want;
                turnOpen = true;
                turnStart = Time.time;
                turnYaw0 = yawNow;
                turnPitch0 = pitchNow;
            }
            if (!turnOpen) return;
            bool settled = Mathf.Abs(yawTarget - yawNow) < 1f && Mathf.Abs(pitchTarget - pitchNow) < 1f
                           && Mathf.Abs(yawVel) < 5f && Mathf.Abs(pitchVel) < 5f;
            if (!settled && Time.time - turnStart < 6f) return;
            turnOpen = false;
            float angle = new Vector2(yawTarget - turnYaw0, pitchTarget - turnPitch0).magnitude;
            if (angle < 2f) return;   // nothing to see
            Debug.Log(string.Format(CultureInfo.InvariantCulture, "[PetLookAt] turn {0} {1:0}° in {2:0.00} s{3}",
                turnLabel, angle, Time.time - turnStart, settled ? "" : " (not settled)"));
        }
    }
}
