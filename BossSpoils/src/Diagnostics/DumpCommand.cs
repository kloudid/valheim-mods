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
    ///   held_*.txt / .obj   hierarchy and mesh bounds of a weapon in the space of its "attach"
    ///                       child (the object put in the hand), and the held mesh in that space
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
            foreach (string armor in new[] { "ArmorLeatherChest", "ArmorLeatherLegs", "ArmorTrollLeatherChest", "ArmorTrollLeatherLegs", "ArmorWolfChest", "ArmorWolfLegs", "HelmetDrake" })
            {
                Try(armor, () => DumpArmor(folder, armor));
            }
            foreach (string item in new[] { "DeerHide", "LeatherScraps", "ArmorLeatherChest", "TrophyEikthyr", "HardAntler", "Root", "ElderBark", "TrophyTheElder", "BoneFragments", "TrophyBonemass", "WolfPelt", "DragonTear", "TrophyDragonQueen" })
            {
                Try(item, () => DumpItem(folder, item));
            }
            foreach (string weapon in new[] { "MaceIron", "Root", "MaceRootbound", "SwordIron", "BoneFragments", "HelmetDrake" })
            {
                Try(weapon, () => DumpHeld(folder, weapon));
            }
            Try("helmet mount", () => DumpHelmetMount(folder));
            Try("Dragon", () => DumpBoss(folder, "Dragon"));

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
            text.AppendLine($"## shared: type={shared.m_itemType} armor={shared.m_armor}+{shared.m_armorPerLevel}/lvl durability={shared.m_maxDurability}+{shared.m_durabilityPerLevel}/lvl weight={shared.m_weight} movement={shared.m_movementModifier} quality={shared.m_maxQuality} set={shared.m_setName} x{shared.m_setSize} -> {(shared.m_setStatusEffect != null ? shared.m_setStatusEffect.name : "none")} equipSE={(shared.m_equipStatusEffect != null ? shared.m_equipStatusEffect.name : "none")}");
            text.AppendLine($"## helmet: hideHair={shared.m_helmetHideHair} hideBeard={shared.m_helmetHideBeard} hairSettings={shared.m_helmetHairSettings?.Count ?? 0} beardSettings={shared.m_helmetBeardSettings?.Count ?? 0}");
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

        /// <summary>
        /// Describes a weapon the way the hand sees it. VisEquipment instantiates the prefab's
        /// "attach" child and parents it to the hand bone with no offset, so everything is
        /// reported in attach space. The OBJ uses the same convention as the body dump: X is
        /// mirrored, so Blender's OBJ import (forward -Z, up Y) gives Blender = (-ux, -uz, uy).
        /// </summary>
        private static void DumpHeld(string folder, string prefabName)
        {
            GameObject prefab = PrefabManager.Instance.GetPrefab(prefabName);
            if (prefab == null)
            {
                Log.Warning($"Dump: {prefabName} not found");
                return;
            }

            Transform attach = prefab.transform.Find("attach");
            Transform space = attach ?? prefab.transform;
            var text = new StringBuilder();
            text.AppendLine($"# {prefabName}: attach child {(attach != null ? "found" : "MISSING (root used)")}");
            text.AppendLine($"# children of the root, in order: {string.Join(", ", Enumerable.Range(0, prefab.transform.childCount).Select(i => prefab.transform.GetChild(i).name))}");
            if (attach != null)
            {
                text.AppendLine($"# attach relative to root: pos={V(attach.localPosition)} rot={V(attach.localEulerAngles)} scale={V(attach.localScale)}");
            }

            text.AppendLine("## hierarchy (local transforms)");
            foreach (Transform t in prefab.GetComponentsInChildren<Transform>(true))
            {
                string comps = string.Join(", ", t.GetComponents<Component>().Select(c => c.GetType().Name));
                text.AppendLine($"{PathOf(prefab.transform, t)}  [{comps}]  active={t.gameObject.activeSelf} pos={V(t.localPosition)} rot={V(t.localEulerAngles)} scale={V(t.localScale)}");
            }

            var meshes = new System.Collections.Generic.List<(Mesh mesh, Matrix4x4 toSpace, string name)>();
            text.AppendLine($"## renderers, bounds in {space.name} space");
            foreach (Renderer renderer in prefab.GetComponentsInChildren<Renderer>(true))
            {
                Mesh mesh = renderer is SkinnedMeshRenderer skinned ? skinned.sharedMesh : renderer.GetComponent<MeshFilter>()?.sharedMesh;
                Matrix4x4 toSpace = space.worldToLocalMatrix * renderer.transform.localToWorldMatrix;
                text.AppendLine($"### {PathOf(prefab.transform, renderer.transform)} ({renderer.GetType().Name}) mesh={(mesh != null ? mesh.name : "none")} verts={(mesh != null ? mesh.vertexCount : 0)}");
                if (mesh != null)
                {
                    Bounds b = mesh.bounds;
                    var inSpace = new Bounds(toSpace.MultiplyPoint3x4(b.center), Vector3.zero);
                    for (int i = 0; i < 8; i++)
                    {
                        inSpace.Encapsulate(toSpace.MultiplyPoint3x4(b.center + Vector3.Scale(b.extents,
                            new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1))));
                    }
                    text.AppendLine($"mesh bounds local min={V(b.min)} max={V(b.max)}");
                    text.AppendLine($"mesh bounds in {space.name} min={V(inSpace.min)} max={V(inSpace.max)} size={V(inSpace.size)}");
                    if (!mesh.isReadable)
                    {
                        text.AppendLine("(mesh is not readable, so it is left out of the OBJ)");
                    }
                    else if (!(renderer is ParticleSystemRenderer) && renderer.transform.IsChildOf(space))
                    {
                        meshes.Add((mesh, toSpace, renderer.name));
                    }
                }
                foreach (Material m in renderer.sharedMaterials)
                {
                    text.AppendLine(DescribeMaterial(m));
                }
            }

            foreach (Collider c in prefab.GetComponentsInChildren<Collider>(true))
            {
                text.AppendLine($"collider {PathOf(prefab.transform, c.transform)} {c.GetType().Name} enabled={c.enabled}");
            }

            ItemDrop drop = prefab.GetComponent<ItemDrop>();
            if (drop != null)
            {
                ItemDrop.ItemData.SharedData shared = drop.m_itemData.m_shared;
                text.AppendLine($"## shared: type={shared.m_itemType} weight={shared.m_weight} durability={shared.m_maxDurability}+{shared.m_durabilityPerLevel} quality={shared.m_maxQuality}");
                text.AppendLine($"damages blunt={shared.m_damages.m_blunt} slash={shared.m_damages.m_slash} pierce={shared.m_damages.m_pierce} poison={shared.m_damages.m_poison} per level blunt={shared.m_damagesPerLevel.m_blunt}");
                text.AppendLine($"attack={shared.m_attack?.m_attackAnimation} secondary={shared.m_secondaryAttack?.m_attackAnimation} attackStatus={(shared.m_attackStatusEffect != null ? shared.m_attackStatusEffect.name : "none")} chance={shared.m_attackStatusEffectChance}");
            }

            File.WriteAllText(Path.Combine(folder, $"held_{prefabName}.txt"), text.ToString());
            if (meshes.Count > 0)
            {
                WriteObjCombined(Path.Combine(folder, $"held_{prefabName}.obj"), meshes, $"{prefabName} in {space.name} space");
            }
        }

        /// <summary>
        /// Where the player wears a helmet, and the player's head in that space.
        /// VisEquipment.SetHelmetEquipped hands VisEquipment.m_helmet to AttachItem, which puts a
        /// copy of the item's "attach" child under it with no offset, so helmet space is attach
        /// space. Head vertices are moved from mesh space into helmet space through the bind
        /// pose of the nearest body bone above m_helmet, which is exact for the rigid head.
        /// </summary>
        private static void DumpHelmetMount(string folder)
        {
            GameObject player = PrefabManager.Instance.GetPrefab("Player");
            VisEquipment vis = player.GetComponent<VisEquipment>();
            SkinnedMeshRenderer body = vis.m_bodyModel;
            Transform helmet = vis.m_helmet;

            var text = new StringBuilder();
            text.AppendLine($"# helmet joint: {PathOf(player.transform, helmet)}");
            text.AppendLine($"local pos={V(helmet.localPosition)} rot={V(helmet.localEulerAngles)} scale={V(helmet.localScale)} lossyScale={V(helmet.lossyScale)}");
            text.AppendLine("## parents, nearest first");
            for (Transform p = helmet.parent; p != null && p != player.transform; p = p.parent)
            {
                text.AppendLine($"{p.name}: pos={V(p.localPosition)} rot={V(p.localEulerAngles)} scale={V(p.localScale)}");
            }

            Transform[] bones = body.bones;
            int boneIndex = -1;
            for (Transform p = helmet; p != null && boneIndex < 0; p = p.parent)
            {
                boneIndex = Array.IndexOf(bones, p);
            }
            if (boneIndex < 0)
            {
                text.AppendLine("helmet joint is not under a body bone; head OBJ skipped");
                File.WriteAllText(Path.Combine(folder, "helmet_mount.txt"), text.ToString());
                return;
            }

            Transform bone = bones[boneIndex];
            Matrix4x4 helmetInBone = bone.worldToLocalMatrix * helmet.localToWorldMatrix;
            text.AppendLine($"## nearest body bone: {bone.name} (index {boneIndex})");
            text.AppendLine($"helmet in {bone.name} space: pos={V(helmetInBone.GetColumn(3))} rot={V(helmetInBone.rotation.eulerAngles)} scale={V(helmetInBone.lossyScale)}");

            var headBones = new System.Collections.Generic.HashSet<int>();
            int headIndex = Array.FindIndex(bones, b => b.name == "Head");
            for (int i = 0; i < bones.Length; i++)
            {
                if (headIndex >= 0 && bones[i].IsChildOf(bones[headIndex]))
                {
                    headBones.Add(i);
                }
            }
            text.AppendLine($"head bones: {string.Join(", ", headBones.Select(i => bones[i].name))}");

            for (int model = 0; model < vis.m_models.Length; model++)
            {
                Mesh mesh = vis.m_models[model].m_mesh;
                Matrix4x4 meshToHelmet = helmetInBone.inverse * mesh.bindposes[boneIndex];
                bool readable = mesh.isReadable;
                Mesh source = readable ? mesh : CopyMesh(mesh);
                Vector3[] vertices = source.vertices;
                bool[] keep = new bool[vertices.Length];
                if (readable)
                {
                    BoneWeight[] weights = mesh.boneWeights;
                    for (int i = 0; i < vertices.Length; i++)
                    {
                        BoneWeight w = weights[i];
                        float head = (headBones.Contains(w.boneIndex0) ? w.weight0 : 0f) + (headBones.Contains(w.boneIndex1) ? w.weight1 : 0f)
                                     + (headBones.Contains(w.boneIndex2) ? w.weight2 : 0f) + (headBones.Contains(w.boneIndex3) ? w.weight3 : 0f);
                        keep[i] = head >= 0.5f;
                    }
                }
                else
                {
                    for (int i = 0; i < keep.Length; i++)
                    {
                        keep[i] = true;
                    }
                }

                var helmetSpace = new Vector3[vertices.Length];
                var bounds = new Bounds();
                bool first = true;
                int kept = 0;
                for (int i = 0; i < vertices.Length; i++)
                {
                    helmetSpace[i] = meshToHelmet.MultiplyPoint3x4(vertices[i]);
                    if (keep[i])
                    {
                        kept++;
                        if (first)
                        {
                            bounds = new Bounds(helmetSpace[i], Vector3.zero);
                            first = false;
                        }
                        bounds.Encapsulate(helmetSpace[i]);
                    }
                }
                text.AppendLine($"## model {model} ({mesh.name}): {(readable ? $"{kept} head vertices (Head weight >= 0.5)" : "mesh not readable, whole body written")}");
                text.AppendLine($"head bounds in helmet space min={V(bounds.min)} max={V(bounds.max)} size={V(bounds.size)}");

                var remap = new int[vertices.Length];
                var obj = new StringBuilder();
                obj.AppendLine($"# Boss Spoils dump: player model {model} head in helmet (attach) space; X mirrored like the other dumps");
                obj.AppendLine($"o head_{model}");
                int count = 0;
                for (int i = 0; i < vertices.Length; i++)
                {
                    if (!keep[i])
                    {
                        continue;
                    }
                    remap[i] = ++count;
                    Vector3 v = helmetSpace[i];
                    obj.AppendLine($"v {F(-v.x)} {F(v.y)} {F(v.z)}");
                }
                for (int s = 0; s < source.subMeshCount; s++)
                {
                    int[] tris = source.GetTriangles(s);
                    for (int i = 0; i < tris.Length; i += 3)
                    {
                        if (keep[tris[i]] && keep[tris[i + 1]] && keep[tris[i + 2]])
                        {
                            obj.AppendLine($"f {remap[tris[i]]} {remap[tris[i + 2]]} {remap[tris[i + 1]]}");
                        }
                    }
                }
                string name = model == 0 ? "player_head_in_helmet_space.obj" : $"player_head_in_helmet_space_{model}.obj";
                File.WriteAllText(Path.Combine(folder, name), obj.ToString());
            }

            File.WriteAllText(Path.Combine(folder, "helmet_mount.txt"), text.ToString());
        }

        private static void DumpBoss(string folder, string prefabName)
        {
            GameObject prefab = PrefabManager.Instance.GetPrefab(prefabName);
            var text = new StringBuilder();
            if (prefab == null)
            {
                text.AppendLine($"# {prefabName} not found");
            }
            else
            {
                Character character = prefab.GetComponent<Character>();
                text.AppendLine($"# {prefabName}: name={character?.m_name} boss={character?.m_boss} flying={character?.m_flying} health={character?.m_health}");
                CharacterDrop drop = prefab.GetComponent<CharacterDrop>();
                foreach (CharacterDrop.Drop d in drop != null ? drop.m_drops : new System.Collections.Generic.List<CharacterDrop.Drop>())
                {
                    text.AppendLine($"drop {(d.m_prefab != null ? d.m_prefab.name : "null")} x{d.m_amountMin}-{d.m_amountMax} chance {d.m_chance} onePerPlayer {d.m_onePerPlayer}");
                }
            }
            File.WriteAllText(Path.Combine(folder, $"boss_{prefabName}.txt"), text.ToString());
        }

        private static void WriteObjCombined(string path, System.Collections.Generic.List<(Mesh mesh, Matrix4x4 toSpace, string name)> parts, string comment)
        {
            var obj = new StringBuilder();
            obj.AppendLine($"# Boss Spoils dump: {comment}");
            int offset = 0;
            foreach ((Mesh source, Matrix4x4 toSpace, string name) in parts)
            {
                Mesh mesh = source;
                obj.AppendLine($"o {name}_{source.name}");
                Vector3[] vertices = mesh.vertices;
                foreach (Vector3 local in vertices)
                {
                    Vector3 v = toSpace.MultiplyPoint3x4(local);
                    obj.AppendLine($"v {F(-v.x)} {F(v.y)} {F(v.z)}");
                }
                foreach (Vector2 uv in mesh.uv)
                {
                    obj.AppendLine($"vt {F(uv.x)} {F(uv.y)}");
                }
                for (int s = 0; s < mesh.subMeshCount; s++)
                {
                    int[] tris = mesh.GetTriangles(s);
                    for (int i = 0; i < tris.Length; i += 3)
                    {
                        int a = tris[i] + 1 + offset, b = tris[i + 2] + 1 + offset, c = tris[i + 1] + 1 + offset;
                        obj.AppendLine($"f {a}/{a} {b}/{b} {c}/{c}");
                    }
                }
                offset += vertices.Length;
            }
            File.WriteAllText(path, obj.ToString());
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
