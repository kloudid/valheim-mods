using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using BossSpoils.Core;
using Jotunn.Entities;
using Jotunn.Managers;
using UnityEngine;

namespace BossSpoils.Diagnostics
{
    /// <summary>
    /// Developer tool: writes reference data from the running game to
    /// BepInEx/plugins/BossSpoils/dumps so armor art can be made in Blender to fit
    /// the player. Nothing here ships with the mod and the dumps folder is git-ignored.
    ///
    ///   player_body_*.obj   the player body meshes with UVs (Blender: import OBJ, forward -Z, up Y)
    ///   player_bones.txt    body bone names, parents and bind poses
    ///   armor_*.txt / .png  texture slots and textures of vanilla armor materials
    ///   item_*.txt          shaders and properties used by vanilla item ground models
    /// </summary>
    internal sealed class DumpCommand : ConsoleCommand
    {
        public override string Name => "bossspoils_dump";
        public override string Help => "Boss Spoils (dev): dump player body, bones and armor textures for Blender";
        public override bool IsSecret => true;

        public override void Run(string[] args)
        {
            string folder = DumpAll();
            Console.instance?.Print($"Boss Spoils dump written to {folder}");
        }

        public static string DumpAll()
        {
            string folder = Path.Combine(ModAssets.PluginDirectory, "dumps");
            Directory.CreateDirectory(folder);

            Try("player", () => DumpPlayer(folder));
            foreach (string armor in new[] { "ArmorLeatherChest", "ArmorLeatherLegs", "ArmorTrollLeatherChest", "ArmorTrollLeatherLegs" })
            {
                Try(armor, () => DumpArmor(folder, armor));
            }
            foreach (string item in new[] { "DeerHide", "LeatherScraps", "ArmorLeatherChest", "TrophyEikthyr", "HardAntler" })
            {
                Try(item, () => DumpItem(folder, item));
            }

            Log.Info($"Dump written to {folder}");
            return folder;
        }

        private static void Try(string what, Action action)
        {
            try
            {
                action();
            }
            catch (Exception ex)
            {
                Log.Warning($"Dump of {what} failed: {ex.Message}");
            }
        }

        private static void DumpPlayer(string folder)
        {
            GameObject player = PrefabManager.Instance.GetPrefab("Player");
            VisEquipment vis = player.GetComponent<VisEquipment>();
            SkinnedMeshRenderer body = vis.m_bodyModel;

            var bones = new StringBuilder();
            bones.AppendLine($"# body renderer: {PathOf(player.transform, body.transform)}  root bone: {body.rootBone?.name}");
            bones.AppendLine("# index | bone | parent | local position | local rotation (euler) | bindpose (row major 4x4)");
            Matrix4x4[] bindposes = body.sharedMesh.bindposes;
            for (int i = 0; i < body.bones.Length; i++)
            {
                Transform b = body.bones[i];
                Matrix4x4 m = i < bindposes.Length ? bindposes[i] : Matrix4x4.identity;
                bones.AppendLine(string.Join(" | ",
                    i.ToString(CultureInfo.InvariantCulture),
                    b.name,
                    b.parent != null ? b.parent.name : "-",
                    V(b.localPosition),
                    V(b.localEulerAngles),
                    string.Join(" ", Enumerable.Range(0, 16).Select(k => F(m[k / 4, k % 4]))))) ;
            }
            File.WriteAllText(Path.Combine(folder, "player_bones.txt"), bones.ToString());

            for (int i = 0; i < vis.m_models.Length; i++)
            {
                Mesh mesh = vis.m_models[i].m_mesh;
                WriteObj(Path.Combine(folder, $"player_body_{i}.obj"), mesh, $"model {i} ({mesh.name})");
                Material baseMaterial = vis.m_models[i].m_baseMaterial;
                File.WriteAllText(Path.Combine(folder, $"player_body_{i}_material.txt"), DescribeMaterial(baseMaterial));
            }

            Material bodyMaterial = body.sharedMaterial;
            File.WriteAllText(Path.Combine(folder, "player_body_material.txt"), DescribeMaterial(bodyMaterial));
        }

        private static void DumpArmor(string folder, string prefabName)
        {
            GameObject prefab = PrefabManager.Instance.GetPrefab(prefabName);
            ItemDrop.ItemData.SharedData shared = prefab.GetComponent<ItemDrop>().m_itemData.m_shared;

            var text = new StringBuilder();
            text.AppendLine($"# {prefabName}");
            text.AppendLine("## hierarchy");
            foreach (Transform t in prefab.GetComponentsInChildren<Transform>(true))
            {
                string comps = string.Join(", ", t.GetComponents<Component>().Select(c => c.GetType().Name));
                text.AppendLine($"{PathOf(prefab.transform, t)}  [{comps}]  active={t.gameObject.activeSelf} pos={V(t.localPosition)} rot={V(t.localEulerAngles)} scale={V(t.localScale)}");
            }

            if (shared.m_armorMaterial != null)
            {
                text.AppendLine("## m_armorMaterial");
                text.AppendLine(DescribeMaterial(shared.m_armorMaterial));
                foreach (string property in shared.m_armorMaterial.GetTexturePropertyNames())
                {
                    Texture texture = shared.m_armorMaterial.GetTexture(property);
                    if (texture != null)
                    {
                        bool linear = property.ToLowerInvariant().Contains("bump");
                        Texture2D readable = TextureTools.GetReadableCopy(texture, linear);
                        File.WriteAllBytes(Path.Combine(folder, $"{prefabName}{property}.png"), readable.EncodeToPNG());
                    }
                }
            }

            foreach (SkinnedMeshRenderer skinned in prefab.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                text.AppendLine($"## skinned {PathOf(prefab.transform, skinned.transform)} mesh={skinned.sharedMesh?.name} bones={skinned.bones.Length}");
                text.AppendLine(DescribeMaterial(skinned.sharedMaterial));
            }

            File.WriteAllText(Path.Combine(folder, $"armor_{prefabName}.txt"), text.ToString());
        }

        private static void DumpItem(string folder, string prefabName)
        {
            GameObject prefab = PrefabManager.Instance.GetPrefab(prefabName);
            var text = new StringBuilder();
            foreach (Renderer renderer in prefab.GetComponentsInChildren<Renderer>(true))
            {
                text.AppendLine($"## {PathOf(prefab.transform, renderer.transform)} ({renderer.GetType().Name}) bounds={renderer.bounds.size}");
                foreach (Material m in renderer.sharedMaterials)
                {
                    text.AppendLine(DescribeMaterial(m));
                }
            }
            foreach (Collider c in prefab.GetComponentsInChildren<Collider>(true))
            {
                text.AppendLine($"collider {PathOf(prefab.transform, c.transform)} {c.GetType().Name} bounds={c.bounds.size}");
            }
            File.WriteAllText(Path.Combine(folder, $"item_{prefabName}.txt"), text.ToString());
        }

        private static string DescribeMaterial(Material material)
        {
            if (material == null)
            {
                return "material: none";
            }

            var text = new StringBuilder();
            text.AppendLine($"material {material.name} shader {material.shader.name} keywords [{string.Join(", ", material.shaderKeywords)}]");
            Shader shader = material.shader;
            for (int i = 0; i < shader.GetPropertyCount(); i++)
            {
                string name = shader.GetPropertyName(i);
                string value;
                switch (shader.GetPropertyType(i))
                {
                    case UnityEngine.Rendering.ShaderPropertyType.Texture:
                        Texture t = material.GetTexture(name);
                        value = t != null ? $"{t.name} {t.width}x{t.height}" : "none";
                        break;
                    case UnityEngine.Rendering.ShaderPropertyType.Color:
                        value = material.GetColor(name).ToString();
                        break;
                    case UnityEngine.Rendering.ShaderPropertyType.Vector:
                        value = material.GetVector(name).ToString();
                        break;
                    default:
                        value = material.GetFloat(name).ToString(CultureInfo.InvariantCulture);
                        break;
                }
                text.AppendLine($"  {name} ({shader.GetPropertyType(i)}) = {value}");
            }
            return text.ToString();
        }

        /// <summary>Unity is left handed; OBJ/Blender are right handed, so X is mirrored and faces flipped.</summary>
        private static void WriteObj(string path, Mesh source, string comment)
        {
            Mesh mesh = source;
            if (!mesh.isReadable)
            {
                Log.Warning($"{source.name} is not readable; copying it through the GPU.");
                mesh = CopyMesh(source);
            }

            var obj = new StringBuilder();
            obj.AppendLine($"# Boss Spoils dump: {comment}");
            obj.AppendLine($"o {source.name}");
            foreach (Vector3 v in mesh.vertices)
            {
                obj.AppendLine($"v {F(-v.x)} {F(v.y)} {F(v.z)}");
            }
            foreach (Vector2 uv in mesh.uv)
            {
                obj.AppendLine($"vt {F(uv.x)} {F(uv.y)}");
            }
            foreach (Vector3 n in mesh.normals)
            {
                obj.AppendLine($"vn {F(-n.x)} {F(n.y)} {F(n.z)}");
            }
            for (int s = 0; s < mesh.subMeshCount; s++)
            {
                obj.AppendLine($"g submesh{s}");
                int[] tris = mesh.GetTriangles(s);
                for (int i = 0; i < tris.Length; i += 3)
                {
                    int a = tris[i] + 1, b = tris[i + 2] + 1, c = tris[i + 1] + 1;
                    obj.AppendLine($"f {a}/{a}/{a} {b}/{b}/{b} {c}/{c}/{c}");
                }
            }
            File.WriteAllText(path, obj.ToString());
        }

        /// <summary>Copies a non-readable mesh by reading its GPU vertex buffer.</summary>
        private static Mesh CopyMesh(Mesh source)
        {
            var copy = new Mesh { name = source.name };
            using (var data = Mesh.AcquireReadOnlyMeshData(source))
            {
                Mesh.MeshData d = data[0];
                var positions = new Unity.Collections.NativeArray<Vector3>(d.vertexCount, Unity.Collections.Allocator.Temp);
                var normals = new Unity.Collections.NativeArray<Vector3>(d.vertexCount, Unity.Collections.Allocator.Temp);
                var uvs = new Unity.Collections.NativeArray<Vector2>(d.vertexCount, Unity.Collections.Allocator.Temp);
                d.GetVertices(positions);
                d.GetNormals(normals);
                d.GetUVs(0, uvs);
                copy.SetVertices(positions);
                copy.SetNormals(normals);
                copy.SetUVs(0, uvs);
                copy.subMeshCount = d.subMeshCount;
                for (int s = 0; s < d.subMeshCount; s++)
                {
                    var indices = new Unity.Collections.NativeArray<int>(d.GetSubMesh(s).indexCount, Unity.Collections.Allocator.Temp);
                    d.GetIndices(indices, s);
                    copy.SetIndices(indices, MeshTopology.Triangles, s);
                    indices.Dispose();
                }
                positions.Dispose();
                normals.Dispose();
                uvs.Dispose();
            }
            return copy;
        }

        private static string PathOf(Transform root, Transform t)
        {
            string path = t.name;
            for (Transform p = t.parent; p != null && p != root.parent; p = p.parent)
            {
                path = p.name + "/" + path;
            }
            return path;
        }

        private static string F(float f) => f.ToString("0.######", CultureInfo.InvariantCulture);
        private static string V(Vector3 v) => $"({F(v.x)}, {F(v.y)}, {F(v.z)})";
    }
}
