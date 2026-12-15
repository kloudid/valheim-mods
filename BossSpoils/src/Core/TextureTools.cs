using System.Collections.Generic;
using UnityEngine;

namespace BossSpoils.Core
{
    /// <summary>
    /// A three stop gradient used to re-dye vanilla leather. Dark leather maps to
    /// Shadow, mid tones to Base and the brightest highlights to Highlight.
    /// </summary>
    internal struct DyePalette
    {
        public Color Shadow;
        public Color Base;
        public Color Highlight;

        /// <summary>0 keeps the original colours, 1 is a full re-dye.</summary>
        public float Strength;

        public Color Evaluate(float luminance)
        {
            return luminance < 0.5f
                ? Color.Lerp(Shadow, Base, luminance * 2f)
                : Color.Lerp(Base, Highlight, (luminance - 0.5f) * 2f);
        }
    }

    internal static class TextureTools
    {
        private static readonly Dictionary<string, Texture2D> DyeCache = new Dictionary<string, Texture2D>();

        /// <summary>
        /// Game textures are not CPU readable. Copying through a RenderTexture gives
        /// a readable Texture2D with the same pixels.
        /// </summary>
        public static Texture2D GetReadableCopy(Texture source, bool linear = false)
        {
            if (source == null)
            {
                return null;
            }

            RenderTexture previous = RenderTexture.active;
            RenderTexture rt = RenderTexture.GetTemporary(
                source.width, source.height, 0, RenderTextureFormat.ARGB32,
                linear ? RenderTextureReadWrite.Linear : RenderTextureReadWrite.sRGB);

            try
            {
                Graphics.Blit(source, rt);
                RenderTexture.active = rt;
                var copy = new Texture2D(source.width, source.height, TextureFormat.RGBA32, true, linear)
                {
                    name = source.name,
                    wrapMode = source.wrapMode,
                    filterMode = source.filterMode,
                    anisoLevel = source.anisoLevel,
                };
                copy.ReadPixels(new Rect(0, 0, source.width, source.height), 0, 0);
                copy.Apply(true, false);
                return copy;
            }
            finally
            {
                RenderTexture.active = previous;
                RenderTexture.ReleaseTemporary(rt);
            }
        }

        /// <summary>
        /// Re-dyes a texture with a gradient map. Pixels are weighted by saturation, so
        /// coloured leather is re-dyed while grey metal, bone and stitching keep their look.
        /// An optional overlay (straight alpha) is painted on top, scaled to fit.
        /// The result is cached per source texture and palette key.
        /// </summary>
        public static Texture2D Dye(Texture source, DyePalette palette, string cacheKey, Texture2D overlay = null)
        {
            if (source == null)
            {
                return null;
            }

            string key = $"{source.name}:{source.GetInstanceID()}:{cacheKey}";
            if (DyeCache.TryGetValue(key, out Texture2D cached))
            {
                return cached;
            }

            Texture2D readable = GetReadableCopy(source);
            Color32[] pixels = readable.GetPixels32();
            int width = readable.width;
            int height = readable.height;

            Color32[] overlayPixels = overlay != null ? overlay.GetPixels32() : null;
            int overlayWidth = overlay != null ? overlay.width : 0;
            int overlayHeight = overlay != null ? overlay.height : 0;

            for (int i = 0; i < pixels.Length; i++)
            {
                Color32 p = pixels[i];
                float r = p.r / 255f, g = p.g / 255f, b = p.b / 255f;

                float max = Mathf.Max(r, Mathf.Max(g, b));
                float min = Mathf.Min(r, Mathf.Min(g, b));
                float saturation = max <= 0.0001f ? 0f : (max - min) / max;
                float luminance = 0.2126f * r + 0.7152f * g + 0.0722f * b;

                // Leather sits mostly in the 0.1 to 0.6 luminance band. Stretch it so
                // the gradient uses its whole range, which keeps grain and wear visible.
                float stretched = Mathf.Clamp01((luminance - 0.04f) / 0.6f);
                float weight = Mathf.SmoothStep(0.06f, 0.3f, saturation) * palette.Strength;

                Color dyed = palette.Evaluate(stretched);
                Color result = Color.Lerp(new Color(r, g, b), dyed, weight);

                if (overlayPixels != null)
                {
                    int x = i % width;
                    int y = i / width;
                    int ox = Mathf.Min(overlayWidth - 1, x * overlayWidth / width);
                    int oy = Mathf.Min(overlayHeight - 1, y * overlayHeight / height);
                    Color32 o = overlayPixels[oy * overlayWidth + ox];
                    float a = o.a / 255f;
                    if (a > 0f)
                    {
                        result = Color.Lerp(result, new Color(o.r / 255f, o.g / 255f, o.b / 255f), a);
                    }
                }

                pixels[i] = new Color32(
                    (byte)Mathf.RoundToInt(Mathf.Clamp01(result.r) * 255f),
                    (byte)Mathf.RoundToInt(Mathf.Clamp01(result.g) * 255f),
                    (byte)Mathf.RoundToInt(Mathf.Clamp01(result.b) * 255f),
                    p.a);
            }

            readable.SetPixels32(pixels);
            readable.name = source.name + "_bossspoils_" + cacheKey;
            readable.Apply(true, false);
            DyeCache[key] = readable;
            return readable;
        }
    }
}
