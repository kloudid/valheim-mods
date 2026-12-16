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
            foreach (string armor in new[] { "ArmorLeatherChest", "ArmorLeatherLegs", "ArmorTrollLeatherChest", "ArmorTrollLeatherLegs", "ArmorWolfChest", "ArmorWolfLegs", "HelmetDrake", "HelmetPadded" })
            {
                Try(armor, () => DumpArmor(folder, armor));
            }
            foreach (string item in new[] { "DeerHide", "LeatherScraps", "ArmorLeatherChest", "TrophyEikthyr", "HardAntler", "Root", "ElderBark", "TrophyTheElder", "BoneFragments", "TrophyBonemass", "WolfPelt", "DragonTear", "TrophyDragonQueen", "YagluthDrop", "TrophyGoblinKing", "QueenDrop", "TrophySeekerQueen", "Carapace", "Eitr", "FaderDrop", "TrophyFader", "FlametalNew" })
            {
                Try(item, () => DumpItem(folder, item));
            }
            foreach (string weapon in new[] { "MaceIron", "Root", "MaceRootbound", "SwordIron", "BoneFragments", "HelmetDrake", "SpearCarapace", "StaffFireball" })
            {
                Try(weapon, () => DumpHeld(folder, weapon));
                ItemDrop.ItemData.SharedData weaponShared = PrefabManager.Instance.GetPrefab(weapon)?.GetComponent<ItemDrop>()?.m_itemData.m_shared;
                foreach (GameObject projectile in new[] { weaponShared?.m_attack?.m_attackProjectile, weaponShared?.m_secondaryAttack?.m_attackProjectile }
                             .Where(p => p != null).Distinct())
                {
                    Try(projectile.name, () => DumpHeld(folder, projectile.name));
                    GameObject onHit = projectile.GetComponent<Projectile>()?.m_spawnOnHit;
                    if (onHit != null)
                    {
                        Try(onHit.name, () => DumpHeld(folder, onHit.name));
                    }
                    foreach (EffectList.EffectData effect in projectile.GetComponent<Projectile>()?.m_hitEffects?.m_effectPrefabs ?? new EffectList.EffectData[0])
                    {
                        if (effect?.m_prefab != null && weapon == "StaffFireball")
                        {
                            Try(effect.m_prefab.name, () => DumpHeld(folder, effect.m_prefab.name));
                        }
                    }
                }
            }
            Try("magic recipes", () => DumpMagicRecipes(folder));
            Try("helmet mount", () => DumpHelmetMount(folder));
            Try("Dragon", () => DumpBoss(folder, "Dragon"));
            Try("GoblinKing", () => DumpBoss(folder, "GoblinKing"));
            Try("SeekerQueen", () => DumpBoss(folder, "SeekerQueen"));
            Try("Fader", () => DumpBoss(folder, "Fader"));

            Log.Info($"Dump written to {folder}");
            return folder;
        }

        /// <summary>Where each magic weapon is made, to pick the station for a new staff.</summary>
        private static void DumpMagicRecipes(string folder)
        {
            var text = new StringBuilder();
            foreach (Recipe recipe in ObjectDB.instance.m_recipes.Where(r => r != null && r.m_item != null))
            {
                ItemDrop.ItemData.SharedData shared = recipe.m_item.m_itemData.m_shared;
                if (shared.m_skillType != Skills.SkillType.ElementalMagic && shared.m_skillType != Skills.SkillType.BloodMagic)
                {
                    continue;
                }
                text.AppendLine($"{recipe.m_item.name} ({Localization.instance?.Localize(shared.m_name)}, {shared.m_skillType}): station {(recipe.m_craftingStation != null ? recipe.m_craftingStation.name : "none")} lvl {recipe.m_minStationLevel} needs " +
                    string.Join(", ", recipe.m_resources.Select(r => $"{(r.m_resItem != null ? r.m_resItem.name : "null")} {r.m_amount}(+{r.m_amountPerLevel}/lvl)")) +
                    $" | eitr {shared.m_attack?.m_attackEitr} damages {Damages(shared.m_damages)}");
            }
            File.WriteAllText(Path.Combine(folder, "recipes_magic.txt"), text.ToString());
        }

        private static string Effects(EffectList list)
        {
            return list?.m_effectPrefabs == null ? "" : string.Join(", ", list.m_effectPrefabs.Where(e => e?.m_prefab != null).Select(e => e.m_prefab.name + (e.m_enabled ? "" : " (off)")));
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
            Recipe recipe = ObjectDB.instance?.m_recipes.FirstOrDefault(r => r != null && r.m_item != null && r.m_item.name == prefabName);
            text.AppendLine(recipe == null ? "## recipe: none found"
                : $"## recipe: station {(recipe.m_craftingStation != null ? recipe.m_craftingStation.name : "none")} lvl {recipe.m_minStationLevel} upgradeOnly {recipe.m_noCraftOnlyUpgrade} needs " +
                  string.Join(", ", recipe.m_resources.Select(r => $"{(r.m_resItem != null ? r.m_resItem.name : "null")} {r.m_amount}(+{r.m_amountPerLevel}/lvl)")));
            text.AppendLine($"## helmet: hideHair={shared.m_helmetHideHair} hideBeard={shared.m_helmetHideBeard} hairSettings={shared.m_helmetHairSettings?.Count ?? 0} beardSettings={shared.m_helmetBeardSettings?.Count ?? 0}");
            text.AppendLine("## hierarchy");
            foreach (Transform t in prefab.GetComponentsInChildren<Transform>(true))
            {
                string comps = string.Join(", ", t.GetComponents<Component>().Select(c => c.GetType().Name));
                text.AppendLine($"{PathOf(prefab.transform, t)}  [{comps}]  active={t.gameObject.activeSelf} layer={LayerMask.LayerToName(t.gameObject.layer)} pos={V(t.localPosition)} rot={V(t.localEulerAngles)} scale={V(t.localScale)}");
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
            ItemDrop.ItemData.SharedData itemShared = prefab.GetComponent<ItemDrop>()?.m_itemData.m_shared;
            if (itemShared != null)
            {
                text.AppendLine($"# {prefabName}: name {itemShared.m_name} ({Localization.instance?.Localize(itemShared.m_name)}) type {itemShared.m_itemType}");
            }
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
        /// <summary>
        /// Vanilla meshes are usually not CPU-readable. Their GPU buffers still are: read the
        /// positions, first UVs and triangles back and build a readable copy for the OBJ.
        /// </summary>
        private static Mesh GpuReadableCopy(Mesh source, StringBuilder text)
        {
            try
            {
                int count = source.vertexCount;
                Vector3[] positions = ReadAttribute(source, UnityEngine.Rendering.VertexAttribute.Position, count, 3)
                    ?.Select(a => new Vector3(a[0], a[1], a[2])).ToArray();
                if (positions == null)
                {
                    text.AppendLine("(GPU readback: no positions)");
                    return null;
                }
                Vector2[] uvs = source.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.TexCoord0)
                    ? ReadAttribute(source, UnityEngine.Rendering.VertexAttribute.TexCoord0, count, 2)?.Select(a => new Vector2(a[0], a[1])).ToArray()
                    : null;

                source.indexBufferTarget |= GraphicsBuffer.Target.Raw;
                int[] indices;
                using (GraphicsBuffer ib = source.GetIndexBuffer())
                {
                    var request = UnityEngine.Rendering.AsyncGPUReadback.Request(ib);
                    request.WaitForCompletion();
                    if (request.hasError)
                    {
                        text.AppendLine("(GPU readback of the index buffer failed)");
                        return null;
                    }
                    indices = source.indexFormat == UnityEngine.Rendering.IndexFormat.UInt16
                        ? request.GetData<ushort>().Select(i => (int)i).ToArray()
                        : request.GetData<int>().ToArray();
                }

                var copy = new Mesh { name = source.name, indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
                copy.vertices = positions;
                if (uvs != null && uvs.Length == count)
                {
                    copy.uv = uvs;
                }
                copy.subMeshCount = source.subMeshCount;
                for (int s = 0; s < source.subMeshCount; s++)
                {
                    UnityEngine.Rendering.SubMeshDescriptor sub = source.GetSubMesh(s);
                    int[] tris = new int[sub.indexCount];
                    for (int i = 0; i < sub.indexCount; i++)
                    {
                        tris[i] = indices[sub.indexStart + i] + sub.baseVertex;
                    }
                    copy.SetTriangles(tris, s, false);
                }
                copy.RecalculateBounds();
                text.AppendLine($"(read back from the GPU: {count} vertices, {indices.Length / 3} triangles)");
                return copy;
            }
            catch (Exception ex)
            {
                text.AppendLine($"(GPU readback failed: {ex.Message})");
                return null;
            }
        }

        private static float[][] ReadAttribute(Mesh mesh, UnityEngine.Rendering.VertexAttribute attribute, int count, int components)
        {
            int stream = mesh.GetVertexAttributeStream(attribute);
            int offset = mesh.GetVertexAttributeOffset(attribute);
            UnityEngine.Rendering.VertexAttributeFormat format = mesh.GetVertexAttributeFormat(attribute);
            int stride = mesh.GetVertexBufferStride(stream);
            mesh.vertexBufferTarget |= GraphicsBuffer.Target.Raw;
            using (GraphicsBuffer vb = mesh.GetVertexBuffer(stream))
            {
                var request = UnityEngine.Rendering.AsyncGPUReadback.Request(vb);
                request.WaitForCompletion();
                if (request.hasError)
                {
                    return null;
                }
                byte[] data = request.GetData<byte>().ToArray();
                var result = new float[count][];
                for (int v = 0; v < count; v++)
                {
                    result[v] = new float[components];
                    for (int c = 0; c < components; c++)
                    {
                        int at = v * stride + offset;
                        result[v][c] = format == UnityEngine.Rendering.VertexAttributeFormat.Float16
                            ? Mathf.HalfToFloat(BitConverter.ToUInt16(data, at + c * 2))
                            : BitConverter.ToSingle(data, at + c * 4);
                    }
                }
                return result;
            }
        }

        private static string Damages(HitData.DamageTypes d) =>
            $"blunt={d.m_blunt} slash={d.m_slash} pierce={d.m_pierce} chop={d.m_chop} pickaxe={d.m_pickaxe} fire={d.m_fire} frost={d.m_frost} lightning={d.m_lightning} poison={d.m_poison} spirit={d.m_spirit}";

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
                text.AppendLine($"{PathOf(prefab.transform, t)}  [{comps}]  active={t.gameObject.activeSelf} layer={LayerMask.LayerToName(t.gameObject.layer)} pos={V(t.localPosition)} rot={V(t.localEulerAngles)} scale={V(t.localScale)}");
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
                    Mesh usable = mesh.isReadable ? mesh : GpuReadableCopy(mesh, text);
                    if (usable == null)
                    {
                        text.AppendLine("(mesh is not readable, so it is left out of the OBJ)");
                    }
                    else if (!(renderer is ParticleSystemRenderer) && renderer.transform.IsChildOf(space))
                    {
                        meshes.Add((usable, toSpace, renderer.name));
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
                text.AppendLine($"damages: {Damages(shared.m_damages)}");
                text.AppendLine($"damages per level: {Damages(shared.m_damagesPerLevel)}");
                text.AppendLine($"skill={shared.m_skillType} block={shared.m_blockPower}+{shared.m_blockPowerPerLevel} parry={shared.m_timedBlockBonus} knockback={shared.m_attackForce} backstab={shared.m_backstabBonus} useDurabilityDrain={shared.m_useDurabilityDrain}");
                foreach ((string label, Attack attack) in new[] { ("primary", shared.m_attack), ("secondary", shared.m_secondaryAttack) })
                {
                    if (attack == null)
                    {
                        continue;
                    }
                    text.AppendLine($"{label} attack: type={attack.m_attackType} anim={attack.m_attackAnimation} stamina={attack.m_attackStamina} eitr={attack.m_attackEitr} range={attack.m_attackRange} height={attack.m_attackHeight} offset={attack.m_attackOffset} originJoint={attack.m_attackOriginJoint} useCharacterFacing={attack.m_useCharacterFacing} projectiles={attack.m_projectiles} accuracy={attack.m_projectileAccuracy} projectile={(attack.m_attackProjectile != null ? attack.m_attackProjectile.name : "none")} projectileVel={attack.m_projectileVel} consumeItem={attack.m_consumeItem} multiplier={attack.m_damageMultiplier}");
                }
                Recipe recipe = ObjectDB.instance?.m_recipes.FirstOrDefault(r => r != null && r.m_item != null && r.m_item.name == prefabName);
                if (recipe != null)
                {
                    text.AppendLine($"## recipe: station {(recipe.m_craftingStation != null ? recipe.m_craftingStation.name : "none")} lvl {recipe.m_minStationLevel} upgradeOnly {recipe.m_noCraftOnlyUpgrade} needs " +
                        string.Join(", ", recipe.m_resources.Select(r => $"{(r.m_resItem != null ? r.m_resItem.name : "null")} {r.m_amount}(+{r.m_amountPerLevel}/lvl)")));
                }
            }

            Projectile projectileInfo = prefab.GetComponent<Projectile>();
            if (projectileInfo != null)
            {
                text.AppendLine($"## projectile: damage {Damages(projectileInfo.m_damage)} aoe={projectileInfo.m_aoe} spawnOnHit={(projectileInfo.m_spawnOnHit != null ? projectileInfo.m_spawnOnHit.name : "none")} ttl={projectileInfo.m_ttl} gravity={projectileInfo.m_gravity} respawnItem={projectileInfo.m_respawnItemOnHit} canChangeVisuals={projectileInfo.m_canChangeVisuals}");
                text.AppendLine($"## projectile effects: hit [{Effects(projectileInfo.m_hitEffects)}] hitWater [{Effects(projectileInfo.m_hitWaterEffects)}] spawnOnTtl={projectileInfo.m_spawnOnTtl} visual={(projectileInfo.m_visual != null ? projectileInfo.m_visual.name : "none")}");
            }
            Aoe aoeInfo = prefab.GetComponent<Aoe>();
            if (aoeInfo != null)
            {
                text.AppendLine($"## aoe: damage {Damages(aoeInfo.m_damage)} per level {Damages(aoeInfo.m_damagePerLevel)} radius={aoeInfo.m_radius} useAttackSettings={aoeInfo.m_useAttackSettings} useTriggers={aoeInfo.m_useTriggers} ttl={aoeInfo.m_ttl}");
            }
            foreach (ParticleSystem ps in prefab.GetComponentsInChildren<ParticleSystem>(true))
            {
                ParticleSystem.MainModule main = ps.main;
                text.AppendLine($"particles {PathOf(prefab.transform, ps.transform)}: startColor mode {main.startColor.mode} color {main.startColor.color} min {main.startColor.colorMin} max {main.startColor.colorMax}, colorOverLifetime {ps.colorOverLifetime.enabled}, trails {ps.trails.enabled}");
            }
            foreach (Light light in prefab.GetComponentsInChildren<Light>(true))
            {
                text.AppendLine($"light {PathOf(prefab.transform, light.transform)}: color {light.color} intensity {light.intensity} range {light.range}");
            }
            foreach (TrailRenderer trail in prefab.GetComponentsInChildren<TrailRenderer>(true))
            {
                text.AppendLine($"trail {PathOf(prefab.transform, trail.transform)}: start {trail.startColor} end {trail.endColor} material {(trail.sharedMaterial != null ? trail.sharedMaterial.name : "none")}");
            }

            if (meshes.Count > 0)
            {
                // Long-item summary: the attach origin is the grip (VisEquipment puts it on the
                // hand joint with no offset), so give where the grip sits along the longest axis.
                var all = new Bounds(meshes[0].toSpace.MultiplyPoint3x4(meshes[0].mesh.vertices.Length > 0 ? meshes[0].mesh.vertices[0] : Vector3.zero), Vector3.zero);
                foreach ((Mesh mesh, Matrix4x4 toSpace, string _) in meshes)
                {
                    foreach (Vector3 v in mesh.vertices)
                    {
                        all.Encapsulate(toSpace.MultiplyPoint3x4(v));
                    }
                }
                Vector3 size = all.size;
                int axis = size.x >= size.y && size.x >= size.z ? 0 : size.y >= size.z ? 1 : 2;
                string axisName = "xyz"[axis].ToString();
                float min = all.min[axis], max = all.max[axis];
                text.AppendLine($"## long axis ({space.name} space, from vertices): {axisName}, from {min:0.###} to {max:0.###}, length {max - min:0.###}");
                text.AppendLine($"grip = {space.name} origin, at {axisName}=0: {(0f - min):0.###} from the {axisName}-min end, {(max - 0f):0.###} from the {axisName}-max end");
                text.AppendLine($"vertex bounds min={V(all.min)} max={V(all.max)} size={V(all.size)}");
                // Cross-section along the long axis in 12 slices: the widest slices are the head/blade.
                const int slices = 12;
                var width = new float[slices];
                var count = new int[slices];
                foreach ((Mesh mesh, Matrix4x4 toSpace, string _) in meshes)
                {
                    foreach (Vector3 local in mesh.vertices)
                    {
                        Vector3 v = toSpace.MultiplyPoint3x4(local);
                        int slice = Mathf.Clamp((int)((v[axis] - min) / Mathf.Max(0.0001f, max - min) * slices), 0, slices - 1);
                        float across = 0f;
                        for (int k = 0; k < 3; k++)
                        {
                            if (k != axis)
                            {
                                across = Mathf.Max(across, Mathf.Abs(v[k]));
                            }
                        }
                        width[slice] = Mathf.Max(width[slice], across);
                        count[slice]++;
                    }
                }
                text.AppendLine($"cross-section from {axisName}-min to {axisName}-max (max distance from the axis per slice, vertex count): " +
                    string.Join(" | ", Enumerable.Range(0, slices).Select(i => $"{min + (max - min) * (i + 0.5f) / slices:0.##}: {width[i]:0.###} ({count[i]})")));
                text.AppendLine($"{space.name} in root space: pos={V(space == prefab.transform ? Vector3.zero : space.localPosition)} rot={V(space == prefab.transform ? Vector3.zero : space.localEulerAngles)}");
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
