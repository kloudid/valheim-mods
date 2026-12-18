using System.Collections.Generic;
using System.Linq;
using Jotunn.Managers;
using UnityEngine;

namespace BossSpoils.Core
{
    /// <summary>Texture set for a Blender-made model, relative to the Assets folder.</summary>
    internal sealed class ModelTextures
    {
        public string Albedo;
        public string Normal;
        public string Emission;
        public FilterMode AlbedoFilter = FilterMode.Trilinear;
        public Color EmissionColor = Color.white;
        public float Glossiness = 0.12f;
    }

    /// <summary>
    /// Swaps the model an item shows when it lies on the ground (and on item stands)
    /// for a Blender model, keeping the cloned prefab's physics, sounds and networking.
    /// Ground replacement leaves attach_skin alone. AttachArmor supplies the fitted mesh.
    /// </summary>
    internal static class ItemVisuals
    {
        public const string VisualName = "bossspoils_visual";
        private static readonly int MainTex = Shader.PropertyToID("_MainTex");
        private static readonly int BumpMap = Shader.PropertyToID("_BumpMap");
        private static readonly int EmissionMap = Shader.PropertyToID("_EmissionMap");
        private static readonly int EmissionColor = Shader.PropertyToID("_EmissionColor");
        private static readonly int ColorId = Shader.PropertyToID("_Color");
        private static readonly int Glossiness = Shader.PropertyToID("_Glossiness");
        private static readonly int Metallic = Shader.PropertyToID("_Metallic");
        private static readonly int Cutoff = Shader.PropertyToID("_Cutoff");

        // VisEquipment.AttachArmor clones attach_skin and rebinds each renderer
        // to the actual wearer. Keep the painted leather underneath for joints.
        public static void AttachArmor(GameObject prefab, string meshPath, string rendererName)
        {
            GameObject player = PrefabManager.Instance.GetPrefab("Player");
            SkinnedMeshRenderer body = player?.GetComponent<VisEquipment>()?.m_bodyModel;
            Mesh mesh = ModAssets.LoadMesh(meshPath, body);
            MeshRenderer ground = prefab.GetComponentsInChildren<MeshRenderer>(true)
                .FirstOrDefault(r => r.name == VisualName);
            if (mesh == null || mesh.bindposes.Length == 0 || ground == null)
            {
                Log.Warning($"Using painted leather for {prefab.name} because the fitted mesh is unavailable.");
                return;
            }

            Transform skin = prefab.transform.Find("attach_skin");
            if (skin == null)
            {
                skin = new GameObject("attach_skin").transform;
                skin.SetParent(prefab.transform, false);
            }
            skin.gameObject.SetActive(false);
            // The cloned leather shirt has a skirt which would poke through our hem.
            foreach (var old in skin.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                old.enabled = false;
            }

            var worn = new GameObject(rendererName) { layer = body.gameObject.layer };
            worn.transform.SetParent(skin, false);
            worn.transform.localRotation = body.transform.localRotation;
            worn.transform.localScale = body.transform.localScale;
            var renderer = worn.AddComponent<SkinnedMeshRenderer>();
            renderer.sharedMesh = mesh;
            renderer.sharedMaterial = ground.sharedMaterial;
            renderer.quality = SkinQuality.Bone2;
            renderer.localBounds = body.localBounds;
        }

        /// <param name="meshInAttachSpace">
        /// False (armor, materials): the mesh is authored around the prefab root. True (weapons and
        /// tools): the mesh is authored in the space of the "attach" child, which is the object
        /// Valheim puts in the player's hand, so its origin is the grip.
        /// </param>
        public static bool ReplaceGroundModel(GameObject prefab, string meshPath, ModelTextures textures, bool meshInAttachSpace = false)
        {
            Mesh mesh = ModAssets.LoadMesh(meshPath);
            if (mesh == null)
            {
                Log.Warning($"{prefab.name}: keeping the vanilla model because {meshPath} is missing.");
                return false;
            }

            // Weapons keep their particle effects (the dropped-item sparkle and the upgrade glow);
            // only their meshes are swapped.
            List<Renderer> vanillaRenderers = prefab.GetComponentsInChildren<Renderer>(true)
                .Where(r => !IsWornPart(prefab.transform, r.transform))
                .Where(r => !meshInAttachSpace || r is MeshRenderer || r is SkinnedMeshRenderer)
                .ToList();

            Material template = PickTemplate(vanillaRenderers);
            Material material = CreateMaterial(template, textures, prefab.name);
            Log.Debug($"{prefab.name}: ground model material from {(template != null ? template.name : "none")} ({material.shader.name})");

            // Hide the vanilla ground model. Child objects are disabled rather than
            // destroyed so nothing that references them breaks.
            Transform attach = prefab.transform.Find("attach");
            foreach (Renderer renderer in vanillaRenderers)
            {
                // The root and "attach" must stay active (attach is what goes in the hand),
                // so a renderer sitting on them is switched off instead.
                if (renderer.transform == prefab.transform || renderer.transform == attach)
                {
                    renderer.enabled = false;
                }
                else
                {
                    renderer.gameObject.SetActive(false);
                }
            }

            foreach (LODGroup lod in prefab.GetComponentsInChildren<LODGroup>(true))
            {
                Object.DestroyImmediate(lod, true);
            }

            foreach (Collider collider in prefab.GetComponentsInChildren<Collider>(true))
            {
                if (!IsWornPart(prefab.transform, collider.transform))
                {
                    collider.enabled = false;
                }
            }

            // Item stands copy the "attach" child when it exists, so the new model goes
            // inside it; otherwise it hangs directly off the prefab root.
            Transform parent = attach ?? prefab.transform;
            parent.gameObject.SetActive(true);
            Transform existing = parent.Find(VisualName);
            if (existing != null)
            {
                Object.DestroyImmediate(existing.gameObject, true);
            }

            var visual = new GameObject(VisualName);
            visual.layer = prefab.layer;
            visual.transform.SetParent(parent, false);

            if (meshInAttachSpace)
            {
                visual.transform.localPosition = Vector3.zero;
                visual.transform.localRotation = Quaternion.identity;
                visual.transform.localScale = Vector3.one;
            }
            else
            {
                // Line the model up with the prefab root whatever offset "attach" has, so the
                // Blender model's origin is the item's origin and the collider below fits it.
                visual.transform.position = prefab.transform.position;
                visual.transform.rotation = prefab.transform.rotation;
                Vector3 parentScale = parent.lossyScale;
                Vector3 rootScale = prefab.transform.lossyScale;
                visual.transform.localScale = new Vector3(
                    rootScale.x / Mathf.Max(0.0001f, parentScale.x),
                    rootScale.y / Mathf.Max(0.0001f, parentScale.y),
                    rootScale.z / Mathf.Max(0.0001f, parentScale.z));
            }

            visual.AddComponent<MeshFilter>().sharedMesh = mesh;
            var meshRenderer = visual.AddComponent<MeshRenderer>();
            meshRenderer.sharedMaterials = Enumerable.Repeat(material, mesh.subMeshCount).ToArray();

            // A box that hugs the mesh keeps the item from sinking into the ground or
            // rolling away. A little padding stops thin hides from tunnelling.
            var box = prefab.AddComponent<BoxCollider>();
            Bounds bounds = BoundsInRootSpace(prefab.transform, visual.transform, mesh.bounds);
            box.center = bounds.center;
            box.size = Vector3.Max(bounds.size, new Vector3(0.05f, 0.05f, 0.05f));

            return true;
        }

        private static Bounds BoundsInRootSpace(Transform root, Transform visual, Bounds local)
        {
            var result = new Bounds(root.InverseTransformPoint(visual.TransformPoint(local.center)), Vector3.zero);
            for (int i = 0; i < 8; i++)
            {
                Vector3 corner = local.center + Vector3.Scale(local.extents,
                    new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1));
                result.Encapsulate(root.InverseTransformPoint(visual.TransformPoint(corner)));
            }
            return result;
        }

        /// <summary>A soft coloured light so the item is easy to spot at night.</summary>
        public static void AddGlow(GameObject prefab, Color color, float range, float intensity)
        {
            Transform visual = prefab.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == VisualName) ?? prefab.transform;
            var lightObject = new GameObject("bossspoils_glow");
            lightObject.layer = prefab.layer;
            lightObject.transform.SetParent(visual, false);
            lightObject.transform.localPosition = new Vector3(0f, 0.15f, 0f);

            var light = lightObject.AddComponent<Light>();
            light.type = LightType.Point;
            light.color = color;
            light.range = range;
            light.intensity = intensity;
            light.shadows = LightShadows.None;
            light.renderMode = LightRenderMode.ForceVertex;
        }

        /// <summary>
        /// The opaque, lit material of the vanilla ground model. Some item prefabs also carry
        /// particle effects whose renderers come first and use transparent particle shaders;
        /// those would draw the model see-through with jumbled triangles, so they are skipped.
        /// </summary>
        private static Material PickTemplate(IEnumerable<Renderer> renderers)
        {
            List<Material> candidates = renderers
                .Where(r => r is MeshRenderer || r is SkinnedMeshRenderer)
                .SelectMany(r => r.sharedMaterials)
                .Where(m => m != null && m.HasProperty(MainTex) && m.renderQueue < 3000 && !m.shader.name.Contains("Particle"))
                .ToList();
            return candidates.FirstOrDefault(m => m.shader.name.Contains("Creature"))
                   ?? candidates.FirstOrDefault(m => m.HasProperty(BumpMap))
                   ?? candidates.FirstOrDefault();
        }

        public static Material CreateMaterial(Material template, ModelTextures textures, string name)
        {
            Shader fallback = Shader.Find("Custom/Creature") ?? Shader.Find("Standard");
            Material material = template != null
                ? new Material(template)
                : new Material(fallback);
            material.name = name + "_bossspoils";

            Texture2D albedo = textures.Albedo != null ? ModAssets.LoadTexture(textures.Albedo) : null;
            Texture2D normal = textures.Normal != null ? ModAssets.LoadTexture(textures.Normal, linear: true) : null;
            Texture2D emission = textures.Emission != null ? ModAssets.LoadTexture(textures.Emission) : null;

            if (albedo != null && material.HasProperty(MainTex))
            {
                albedo.filterMode = textures.AlbedoFilter;
                material.SetTexture(MainTex, albedo);
                material.SetTextureScale(MainTex, Vector2.one);
                material.SetTextureOffset(MainTex, Vector2.zero);
            }

            if (material.HasProperty(ColorId))
            {
                material.SetColor(ColorId, Color.white);
            }

            // Vanilla leather uses alpha-tested fur edges; the baked models are solid, so
            // switch the cut-out off to stop thin parts flickering away at a distance.
            material.DisableKeyword("_ALPHATEST_ON");
            if (material.HasProperty(Cutoff))
            {
                material.SetFloat(Cutoff, 0f);
            }

            if (material.HasProperty(BumpMap))
            {
                material.SetTexture(BumpMap, normal);
                if (normal != null)
                {
                    material.EnableKeyword("_NORMALMAP");
                }
            }

            if (material.HasProperty(Metallic))
            {
                material.SetFloat(Metallic, 0f);
            }

            if (material.HasProperty(Glossiness))
            {
                material.SetFloat(Glossiness, textures.Glossiness);
            }

            if (emission != null && material.HasProperty(EmissionMap))
            {
                material.SetTexture(EmissionMap, emission);
                material.SetColor(EmissionColor, textures.EmissionColor);
                material.EnableKeyword("_EMISSION");
                material.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            }

            return material;
        }

        /// <summary>
        /// True for anything under an attach_* child (attach_skin, attach_Spine2...): those parts are
        /// what the player wears. A plain "attach" child is the shared ground/item-stand model and is
        /// replaced like the rest.
        /// </summary>
        public static bool IsWornPart(Transform root, Transform t)
        {
            for (Transform current = t; current != null && current != root; current = current.parent)
            {
                if (current.name.StartsWith("attach_"))
                {
                    return true;
                }
            }
            return false;
        }
    }
}
