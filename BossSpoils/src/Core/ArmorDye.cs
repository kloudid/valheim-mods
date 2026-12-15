using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace BossSpoils.Core
{
    /// <summary>
    /// Gives a cloned vanilla armor piece its own colours when worn.
    ///
    /// Valheim draws chest and leg armor in two ways: the body mesh is repainted
    /// with the textures on SharedData.m_armorMaterial (_ChestTex, _LegsTex ...),
    /// and extra meshes under attach_* children are added on top. Both are
    /// re-dyed here. Bump and metal maps are kept so the leather grain survives.
    /// </summary>
    internal static class ArmorDye
    {
        public static void Apply(ItemDrop item, DyePalette palette, string cacheKey, Texture2D bodyOverlay = null)
        {
            ItemDrop.ItemData.SharedData shared = item.m_itemData.m_shared;

            if (shared.m_armorMaterial != null)
            {
                Material dyed = new Material(shared.m_armorMaterial) { name = item.name + "_armor" };
                foreach (string property in dyed.GetTexturePropertyNames())
                {
                    if (!IsColourMap(property))
                    {
                        continue;
                    }

                    Texture source = dyed.GetTexture(property);
                    if (source == null)
                    {
                        continue;
                    }

                    dyed.SetTexture(property, TextureTools.Dye(source, palette, cacheKey, bodyOverlay));
                    Log.Debug($"{item.name}: dyed armor texture {property} ({source.name} {source.width}x{source.height})");
                }
                shared.m_armorMaterial = dyed;
            }

            foreach (Renderer renderer in item.GetComponentsInChildren<Renderer>(true)
                         .Where(r => ItemVisuals.IsWornPart(item.transform, r.transform)))
            {
                renderer.sharedMaterials = renderer.sharedMaterials
                    .Select(m => DyeMaterial(m, palette, cacheKey))
                    .ToArray();
            }
        }

        private static readonly Dictionary<Material, Material> MaterialCache = new Dictionary<Material, Material>();

        private static Material DyeMaterial(Material source, DyePalette palette, string cacheKey)
        {
            if (source == null)
            {
                return null;
            }

            if (MaterialCache.TryGetValue(source, out Material cached))
            {
                return cached;
            }

            var dyed = new Material(source) { name = source.name + "_" + cacheKey };
            foreach (string property in dyed.GetTexturePropertyNames())
            {
                if (IsColourMap(property) && dyed.GetTexture(property) is Texture texture)
                {
                    dyed.SetTexture(property, TextureTools.Dye(texture, palette, cacheKey));
                }
            }

            MaterialCache[source] = dyed;
            return dyed;
        }

        /// <summary>Albedo-like maps only; normal, metal, mask and noise maps are left alone.</summary>
        private static bool IsColourMap(string property)
        {
            string p = property.ToLowerInvariant();
            if (!p.Contains("tex"))
            {
                return false;
            }

            string[] skip = { "bump", "normal", "metal", "mask", "noise", "emission", "detail", "snow", "wet", "rain", "moss", "style" };
            return !skip.Any(p.Contains);
        }
    }
}
