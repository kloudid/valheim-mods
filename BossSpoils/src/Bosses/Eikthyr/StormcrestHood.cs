using System;
using BossSpoils.Core;
using HarmonyLib;
using UnityEngine;

namespace BossSpoils.Bosses.Eikthyr
{
    // Valheim mounts helmets rigidly on Head. Skin only the equipped copy so
    // the ends of the hood stay with the same upper spine joint as the tunic.
    [HarmonyPatch(typeof(VisEquipment), nameof(VisEquipment.SetHelmetEquipped))]
    internal static class StormcrestHood
    {
        private static readonly int HoodHash = EikthyrModule.HoodPrefab.GetStableHashCode();
        private static Mesh _worn;

        private static void Postfix(VisEquipment __instance, int __0, bool __result)
        {
            if (!__result || __0 != HoodHash) return;
            Transform mount = __instance.m_helmet;
            Transform visual = __instance.m_helmetItemInstance?.transform.Find(ItemVisuals.VisualName);
            SkinnedMeshRenderer body = __instance.m_bodyModel;
            if (mount == null || visual == null || body == null || body.sharedMesh == null) return;
            MeshRenderer rigid = visual.GetComponent<MeshRenderer>();
            Mesh source = visual.GetComponent<MeshFilter>()?.sharedMesh;
            if (rigid == null || !rigid.enabled || source == null) return;

            Transform[] bones = body.bones;
            int head = Array.IndexOf(bones, mount.parent);
            int chest = Array.FindIndex(bones, b => b != null && b.name == "Spine2");
            if (head < 0 || chest < 0) return;
            if (_worn == null)
            {
                // Use the rig's bind pose so equipping while looking sideways
                // cannot bake a twist into the cloth.
                Matrix4x4[] poses = body.sharedMesh.bindposes;
                if (poses.Length != bones.Length) return;
                Matrix4x4 toHead = Matrix4x4.TRS(mount.localPosition, mount.localRotation, mount.localScale);
                _worn = BuildSkin(source, poses[chest] * poses[head].inverse * toHead);
            }

            var cloth = new GameObject(ItemVisuals.VisualName) { layer = visual.gameObject.layer };
            cloth.transform.SetParent(visual, false);
            var skin = cloth.AddComponent<SkinnedMeshRenderer>();
            skin.rootBone = mount;
            skin.bones = new[] { mount, bones[chest] };
            skin.sharedMesh = _worn;
            skin.sharedMaterials = rigid.sharedMaterials;
            skin.quality = SkinQuality.Bone2;
            skin.localBounds = new Bounds(Vector3.zero, Vector3.one * .8f);
            rigid.enabled = false;
        }

        private static Mesh BuildSkin(Mesh source, Matrix4x4 toChest)
        {
            Mesh mesh = UnityEngine.Object.Instantiate(source);
            mesh.name = "stormcrest_hood";
            mesh.bindposes = new[] { Matrix4x4.identity, toChest };
            Vector3[] vertices = mesh.vertices;
            var weights = new BoneWeight[vertices.Length];
            for (int i = 0; i < weights.Length; i++)
            {
                // Helmet-space metres. Keep the sides planted, but let the
                // open ends follow the jaw partway instead of stretching taut.
                float front = Mathf.InverseLerp(-.01f, .09f, vertices[i].z);
                float t = Mathf.InverseLerp(-.075f - .015f * front, -.155f - .090f * front, vertices[i].y);
                float chest = Mathf.SmoothStep(0f, 1f, t);
                weights[i] = chest <= .5f
                    ? new BoneWeight { boneIndex0 = 0, weight0 = 1 - chest, boneIndex1 = 1, weight1 = chest }
                    : new BoneWeight { boneIndex0 = 1, weight0 = chest, boneIndex1 = 0, weight1 = 1 - chest };
            }
            mesh.boneWeights = weights;
            return mesh;
        }
    }
}
