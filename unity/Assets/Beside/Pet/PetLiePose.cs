using System.Collections.Generic;
using UnityEngine;

namespace Beside.Pet
{
    /// <summary>
    /// The lying pose (sphinx: belly on the floor, head up, front legs forward, hind legs folded beside the body) that
    /// <see cref="PetRest"/> fades to after a while without any interaction. RuntimeModelLoader turns it into the still
    /// clip <see cref="PetAnimationPlayer.LieClip"/>, next to the Rest clip.
    ///  - Made on 2026-12-01 in a three.js preview of the template rig (pose sheets "엎드리기 4차", hind legs from "8차" since 2026-12-01: the shin turned out
    ///    so the folded knee no longer pokes through the thigh, hind feet flat and parallel): each value is the bone's
    ///    local rotation from its rest pose, glTF axes converted the way glTFast converts them (x, -y, -z, w).
    ///  - Bones not listed keep their rest rotation (the Rest clip under it).
    ///  - Root goes down by <see cref="RootDropPerPelvisHeight"/> × the rest height of the pelvis above Root, so a dog
    ///    with longer or shorter legs than the template still lies on its belly.
    /// Only angles live here: no SMAL template data.
    /// </summary>
    public static class PetLiePose
    {
        public const string RootBone = "Root";
        public const string PelvisBone = "Pelvis";
        public const float RootDropPerPelvisHeight = -0.5866f;
        /// <summary>The halfway pose on the way down and up (<see cref="PetAnimationPlayer.LieMidClip"/>): hind legs and
        /// rump already down as in the lying pose, front legs straight and chest up, like sitting (pose sheet
        /// "중간 자세", 2026-12-01). Lying down goes stand → mid → lie (back end first), standing up the other way.</summary>
        public const float MidRootDropPerPelvisHeight = -0.5532f;

        /// <summary>The app's own "Sit" clip (2026-12-01, replacing the GLB one, which floated and lifted the hind feet):
        /// stand → the mid pose (rump on the floor, hind feet flat) → hold → stand, eased at both ends of each move.</summary>
        public const float SitDownSeconds = 0.7f, SitHoldSeconds = 1.5f, SitUpSeconds = 0.7f;

        /// <summary>The app's own "TailWag" loop (2026-12-01, replacing the GLB one, which also swung the body and
        /// opened the jaw): only Tail1..Tail7 turn left and right, a wave running down the tail, larger toward the tip.</summary>
        public static readonly string[] TailBones = { "Tail1", "Tail2", "Tail3", "Tail4", "Tail5", "Tail6", "Tail7" };
        public static readonly float[] WagDegrees = { 10f, 12f, 14f, 16f, 18f, 20f, 22f };
        public const float WagHz = 2f, WagLagPerBone = 0.45f;   // lag in radians from one tail bone to the next

        public static readonly Dictionary<string, Quaternion> Rotations = new Dictionary<string, Quaternion>
        {
            { "Pelvis", new Quaternion(-0.05234f, 0f, 0f, 0.99863f) },
            { "FL_Shoulder", new Quaternion(-0.25882f, 0f, 0f, 0.96593f) },
            { "FL_Elbow", new Quaternion(-0.43837f, 0f, 0f, 0.89879f) },
            { "FL_Wrist", new Quaternion(0.34202f, 0f, 0f, 0.93969f) },
            { "FL_Paw", new Quaternion(0.21644f, 0f, 0f, 0.97630f) },
            { "FR_Shoulder", new Quaternion(-0.25882f, 0f, 0f, 0.96593f) },
            { "FR_Elbow", new Quaternion(-0.43837f, 0f, 0f, 0.89879f) },
            { "FR_Wrist", new Quaternion(0.34202f, 0f, 0f, 0.93969f) },
            { "FR_Paw", new Quaternion(0.21644f, 0f, 0f, 0.97630f) },
            { "Neck", new Quaternion(-0.13053f, 0f, 0f, 0.99144f) },
            { "Head", new Quaternion(0.13917f, 0f, 0f, 0.99027f) },
            { "HL_Hip", new Quaternion(-0.48304f, -0.27273f, 0.12726f, 0.82225f) },
            { "HL_Knee", new Quaternion(0.78387f, 0.26991f, 0.18206f, 0.52873f) },
            { "HL_Ankle", new Quaternion(-0.87434f, -0.15895f, -0.21202f, 0.40658f) },
            { "HL_Paw", new Quaternion(0.62755f, 0.16580f, -0.13912f, 0.74789f) },
            { "HR_Hip", new Quaternion(-0.48304f, 0.27273f, -0.12726f, 0.82225f) },
            { "HR_Knee", new Quaternion(0.78387f, -0.26991f, -0.18206f, 0.52873f) },
            { "HR_Ankle", new Quaternion(-0.87434f, 0.15895f, 0.21202f, 0.40658f) },
            { "HR_Paw", new Quaternion(0.62755f, -0.16580f, 0.13912f, 0.74789f) },
            { "Tail1", new Quaternion(-0.14781f, 0f, 0f, 0.98902f) },
            { "Tail2", new Quaternion(-0.05234f, 0f, 0f, 0.99863f) },
            { "Tail3", new Quaternion(-0.03490f, 0f, 0f, 0.99939f) },
            { "Tail4", new Quaternion(-0.02618f, 0f, 0f, 0.99966f) },
        };

        public static readonly Dictionary<string, Quaternion> MidRotations = new Dictionary<string, Quaternion>
        {
            { "Pelvis", new Quaternion(-0.32557f, 0f, 0f, 0.94552f) },
            { "FL_Shoulder", new Quaternion(0.32557f, 0f, 0f, 0.94552f) },
            { "FR_Shoulder", new Quaternion(0.32557f, 0f, 0f, 0.94552f) },
            { "Neck", new Quaternion(0.14867f, 0f, 0f, 0.98889f) },
            { "Head", new Quaternion(0.11580f, 0f, 0f, 0.99327f) },
            { "HL_Hip", new Quaternion(-0.23769f, -0.29725f, 0.04715f, 0.92354f) },
            { "HL_Knee", new Quaternion(0.78387f, 0.26991f, 0.18206f, 0.52873f) },
            { "HL_Ankle", new Quaternion(-0.87434f, -0.15895f, -0.21202f, 0.40658f) },
            { "HL_Paw", new Quaternion(0.62755f, 0.16580f, -0.13912f, 0.74789f) },
            { "HR_Hip", new Quaternion(-0.23769f, 0.29725f, -0.04715f, 0.92354f) },
            { "HR_Knee", new Quaternion(0.78387f, -0.26991f, -0.18206f, 0.52873f) },
            { "HR_Ankle", new Quaternion(-0.87434f, 0.15895f, 0.21202f, 0.40658f) },
            { "HR_Paw", new Quaternion(0.62755f, -0.16580f, 0.13912f, 0.74789f) },
            { "Tail1", new Quaternion(0.06976f, 0f, 0f, 0.99756f) },
        };
    }
}
