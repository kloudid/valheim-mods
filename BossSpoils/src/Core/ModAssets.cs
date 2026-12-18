using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace BossSpoils.Core
{
    /// <summary>
    /// Loads the files the Blender pipeline exports (art/blender) from the
    /// plugin's Assets folder: meshes (.vmesh), textures and icon sprites (.png).
    /// Everything is cached, so asking twice returns the same Unity object.
    /// </summary>
    internal static class ModAssets
    {
        private static readonly Dictionary<string, Texture2D> Textures = new Dictionary<string, Texture2D>();
        private static readonly Dictionary<string, Sprite> Sprites = new Dictionary<string, Sprite>();
        private static readonly Dictionary<string, Mesh> Meshes = new Dictionary<string, Mesh>();

        public static string PluginDirectory { get; private set; }
        public static string AssetDirectory => Path.Combine(PluginDirectory, "Assets");

        public static void Init(string pluginDllPath)
        {
            PluginDirectory = Path.GetDirectoryName(pluginDllPath);
        }

        public static string GetPath(string relativePath) =>
            Path.Combine(AssetDirectory, relativePath.Replace('/', Path.DirectorySeparatorChar));

        public static bool Exists(string relativePath) => File.Exists(GetPath(relativePath));

        /// <summary>Loads a PNG as a texture. Normal maps must be loaded with linear = true.</summary>
        public static Texture2D LoadTexture(string relativePath, bool linear = false)
        {
            string key = relativePath + (linear ? "|linear" : "");
            if (Textures.TryGetValue(key, out Texture2D cached))
            {
                return cached;
            }

            string path = GetPath(relativePath);
            if (!File.Exists(path))
            {
                Log.Warning($"Missing texture asset: {path}");
                return null;
            }

            var texture = new Texture2D(2, 2, TextureFormat.RGBA32, true, linear)
            {
                name = Path.GetFileNameWithoutExtension(path),
                wrapMode = TextureWrapMode.Repeat,
                filterMode = FilterMode.Trilinear,
                anisoLevel = 4,
            };

            if (!texture.LoadImage(File.ReadAllBytes(path), false))
            {
                Log.Error($"Could not decode texture: {path}");
                return null;
            }

            texture.Apply(true, false);
            Textures[key] = texture;
            return texture;
        }

        public static Sprite LoadSprite(string relativePath)
        {
            if (Sprites.TryGetValue(relativePath, out Sprite cached))
            {
                return cached;
            }

            Texture2D texture = LoadTexture(relativePath);
            if (texture == null)
            {
                return null;
            }

            texture.wrapMode = TextureWrapMode.Clamp;
            Sprite sprite = Sprite.Create(texture, new Rect(0, 0, texture.width, texture.height), new Vector2(0.5f, 0.5f), 100f);
            sprite.name = texture.name;
            Sprites[relativePath] = sprite;
            return sprite;
        }

        public static Mesh LoadMesh(string relativePath, SkinnedMeshRenderer body = null)
        {
            if (Meshes.TryGetValue(relativePath, out Mesh cached))
            {
                return cached;
            }

            string path = GetPath(relativePath);
            if (!File.Exists(path))
            {
                Log.Warning($"Missing mesh asset: {path}");
                return null;
            }

            try
            {
                Mesh mesh = VMeshReader.Read(File.ReadAllBytes(path), Path.GetFileNameWithoutExtension(path), body);
                Meshes[relativePath] = mesh;
                return mesh;
            }
            catch (Exception ex)
            {
                Log.Error($"Could not read mesh {path}: {ex.Message}");
                return null;
            }
        }
    }
}
