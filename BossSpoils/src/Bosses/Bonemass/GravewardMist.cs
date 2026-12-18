using HarmonyLib;
using System.Linq;
using UnityEngine;

namespace BossSpoils.Bosses.Bonemass
{
    // VisEquipment clones "attach" for both hand and back slots. Only the hand
    // clone gets a light and local mist. Both die with the equipped model.
    [HarmonyPatch(typeof(VisEquipment), nameof(VisEquipment.SetRightHandEquipped))]
    internal static class GravewardMist
    {
        internal const string EffectName = "GravewardMist";
        private static Material _material;

        private static readonly int SwordHash = BonemassModule.SwordPrefab.GetStableHashCode();

        private static void Postfix(VisEquipment __instance, int hash, bool __result)
        {
            if (!__result || hash != SwordHash) return;
            GameObject held = __instance.m_rightItemInstance;
            if (held == null || held.transform.Find(EffectName) != null) return;

            var veil = new GameObject(EffectName) { layer = held.layer };
            veil.transform.SetParent(held.transform, false);
            veil.transform.localPosition = new Vector3(0f, 0f, .635f);
            var glow = veil.AddComponent<Light>();
            glow.type = LightType.Point;
            glow.color = new Color(.46f, 1f, .23f);
            glow.range = 1.15f;
            glow.intensity = .38f;
            glow.shadows = LightShadows.None;

            if (_material == null) _material = MistMaterial();
            if (_material == null) return;
            var mist = veil.AddComponent<ParticleSystem>();
            mist.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            var main = mist.main;
            main.loop = true;
            main.cullingMode = ParticleSystemCullingMode.AlwaysSimulate;
            main.duration = 1.5f;
            main.startLifetime = new ParticleSystem.MinMaxCurve(.48f, .83f);
            main.startSpeed = 0f;
            main.startSize = new ParticleSystem.MinMaxCurve(.26f, .39f);
            main.startRotation = new ParticleSystem.MinMaxCurve(0f, 2f * Mathf.PI);
            main.startColor = new Color(.39f, 1f, .17f, .20f);
            main.maxParticles = 36;
            main.simulationSpace = ParticleSystemSimulationSpace.Local;
            var shape = mist.shape;
            shape.shapeType = ParticleSystemShapeType.Box;
            shape.scale = new Vector3(.09f, .07f, .91f);
            var emission = mist.emission;
            emission.rateOverTime = 38f;
            var drift = mist.velocityOverLifetime;
            drift.enabled = true;
            drift.space = ParticleSystemSimulationSpace.World;
            drift.y = .12f;
            var fade = mist.colorOverLifetime;
            fade.enabled = true;
            var gradient = new Gradient();
            gradient.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                new[] { new GradientAlphaKey(0f, 0f), new GradientAlphaKey(1f, .24f), new GradientAlphaKey(0f, 1f) });
            fade.color = gradient;
            mist.GetComponent<ParticleSystemRenderer>().sharedMaterial = _material;
            mist.Play();
        }

        private static Material MistMaterial()
        {
            // Valheim's bundled particle shaders can be loaded but absent from
            // Shader.Find. Fall back to the item sparkle shader on the prefab.
            Shader shader = Resources.FindObjectsOfTypeAll<Shader>()
                .FirstOrDefault(s => s.name == "Legacy Shaders/Particles/Additive" && s.isSupported)
                ?? ObjectDB.instance?.GetItemPrefab(BonemassModule.SwordPrefab)
                    ?.GetComponent<ParticleSystemRenderer>()?.sharedMaterial?.shader;
            if (shader == null) return null;

            // A soft irregular falloff keeps the overlapping billboards from
            // reading as hard dots or obscuring the carved runes.
            const int size = 64;
            var texture = new Texture2D(size, size, TextureFormat.RGBA32, true)
                { wrapMode = TextureWrapMode.Clamp, name = "Graveward mist" };
            for (int y = 0; y < size; ++y)
            for (int x = 0; x < size; ++x)
            {
                float u = (x + .5f) * 2f / size - 1f;
                float v = (y + .5f) * 2f / size - 1f;
                float edge = Mathf.Clamp01(1f - u*u - v*v);
                float density = .26f + Mathf.PerlinNoise(x * .096f, y * .096f);
                texture.SetPixel(x, y, new Color(1f, 1f, 1f, edge * edge * density));
            }
            texture.Apply(true, true);
            return new Material(shader) { mainTexture = texture, name = "Graveward mist" };
        }
    }
}
