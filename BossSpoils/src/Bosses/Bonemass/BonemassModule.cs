using System;
using System.Collections.Generic;
using System.Linq;
using BepInEx.Configuration;
using BossSpoils.Core;
using Jotunn.Configs;
using Jotunn.Entities;
using Jotunn.Managers;
using UnityEngine;

namespace BossSpoils.Bosses.Bonemass
{
    /// <summary>
    /// Bonemass drops Legendary Bone Fragments, which are forged with Iron and ordinary
    /// Bone Fragments into the Bone Sword: a sword with spirit damage for the undead.
    /// </summary>
    internal sealed class BonemassModule : IBossModule
    {
        public const string FragmentsPrefab = "LegendaryBoneFragments";
        public const string SwordPrefab = "SwordBonemass";

        private const string FragmentsBase = "BoneFragments";
        private const string SwordBase = "SwordIron";
        private const string Iron = "Iron";
        private const string BoneFragments = "BoneFragments";

        /// <summary>Sickly swamp green, the colour of Bonemass's ooze.</summary>
        public static readonly Color OozeGlow = new Color(0.62f, 0.9f, 0.25f);

        public string BossPrefabName => "Bonemass";

        private BonemassConfig _config;
        private CustomItem _fragments;
        private CustomItem _sword;
        private BossDrop _drop;

        internal BonemassConfig Config => _config;

        public void BindConfig(ConfigFile config)
        {
            _config = BonemassConfig.Bind(config);
            config.SettingChanged += (_, __) => ApplyConfig();
            SynchronizationManager.OnConfigurationSynchronized += (_, __) => ApplyConfig();
        }

        public void CreateContent()
        {
            CreateFragments();
            CreateSword();

            _drop = new BossDrop(BossPrefabName, FragmentsPrefab);
            _drop.Attach(_fragments.ItemPrefab);

            ApplyConfig();
        }

        private void CreateFragments()
        {
            var itemConfig = new ItemConfig
            {
                Name = "$item_bossspoils_legendarybonefragments",
                Description = "$item_bossspoils_legendarybonefragments_description",
                Icons = Icons("icons/bonemass/legendary_bone_fragments.png"),
            };

            _fragments = new CustomItem(FragmentsPrefab, FragmentsBase, itemConfig);
            ItemDrop.ItemData.SharedData shared = _fragments.ItemDrop.m_itemData.m_shared;
            shared.m_itemType = ItemDrop.ItemData.ItemType.Material;
            shared.m_maxStackSize = 50;
            shared.m_weight = 0.5f;
            shared.m_teleportable = true;

            bool swapped = ItemVisuals.ReplaceGroundModel(_fragments.ItemPrefab, "meshes/bonemass/legendary_bone_fragments.vmesh", new ModelTextures
            {
                Albedo = "textures/bonemass/legendary_bone_fragments_albedo.png",
                Normal = "textures/bonemass/legendary_bone_fragments_normal.png",
                Emission = "textures/bonemass/legendary_bone_fragments_emission.png",
                EmissionColor = Color.white * 2f,
                Glossiness = 0.18f,
            });

            if (swapped && _config.GlowLight.Value)
            {
                ItemVisuals.AddGlow(_fragments.ItemPrefab, OozeGlow, 1.4f, 0.6f);
            }

            ItemManager.Instance.AddItem(_fragments);
        }

        private void CreateSword()
        {
            var itemConfig = new ItemConfig
            {
                Name = "$item_bossspoils_bonesword",
                Description = "$item_bossspoils_bonesword_description",
                Icons = Icons("icons/bonemass/bone_sword.png"),
                CraftingStation = CraftingStations.Forge,
                RepairStation = CraftingStations.Forge,
                MinStationLevel = _config.StationLevel.Value,
                Requirements = new[]
                {
                    new RequirementConfig(FragmentsPrefab, _config.FragmentsCost.Value, _config.FragmentsPerUpgrade.Value, true),
                    new RequirementConfig(Iron, _config.IronCost.Value, _config.IronPerUpgrade.Value, true),
                    new RequirementConfig(BoneFragments, _config.BoneFragmentsCost.Value, _config.BoneFragmentsPerUpgrade.Value, true),
                },
            };

            _sword = new CustomItem(SwordPrefab, SwordBase, itemConfig);

            // The model is made in the space of the vanilla sword's "attach" child, the
            // object Valheim puts in the player's hand: grip at the origin, blade along +Z,
            // blade width along X.
            ItemVisuals.ReplaceGroundModel(_sword.ItemPrefab, "meshes/bonemass/bone_sword.vmesh", new ModelTextures
            {
                Albedo = "textures/bonemass/bone_sword_albedo.png",
                AlbedoFilter = FilterMode.Point,
                Normal = "textures/bonemass/bone_sword_normal.png",
                Emission = "textures/bonemass/bone_sword_emission.png",
                EmissionColor = Color.white * 1.6f,
                Glossiness = 0.25f,
            }, meshInAttachSpace: true);

            ItemManager.Instance.AddItem(_sword);
        }

        /// <summary>
        /// Pushes the current config onto the live prefabs, recipe and drop table.
        /// Runs at start, on local edits and when a server sends its settings.
        /// </summary>
        private void ApplyConfig()
        {
            if (_sword == null)
            {
                return;
            }

            try
            {
                _drop?.Apply(_config.DropEnabled.Value, _config.DropAmount.Value, _config.DropChance.Value, _config.DropOnePerPlayer.Value);

                ItemDrop.ItemData.SharedData shared = _sword.ItemDrop.m_itemData.m_shared;
                shared.m_damages.m_slash = _config.Slash.Value;
                shared.m_damagesPerLevel.m_slash = _config.SlashPerLevel.Value;
                shared.m_damages.m_spirit = _config.Spirit.Value;
                shared.m_damagesPerLevel.m_spirit = _config.SpiritPerLevel.Value;
                shared.m_maxDurability = _config.Durability.Value;
                shared.m_durabilityPerLevel = _config.DurabilityPerLevel.Value;
                shared.m_weight = _config.Weight.Value;
                shared.m_maxQuality = _config.MaxQuality.Value;

                Recipe recipe = _sword.Recipe?.Recipe;
                if (recipe == null)
                {
                    return;
                }

                recipe.m_minStationLevel = _config.StationLevel.Value;
                foreach (Piece.Requirement requirement in recipe.m_resources ?? Array.Empty<Piece.Requirement>())
                {
                    switch (ResourceName(requirement))
                    {
                        case FragmentsPrefab:
                            requirement.m_amount = _config.FragmentsCost.Value;
                            requirement.m_amountPerLevel = _config.FragmentsPerUpgrade.Value;
                            break;
                        case Iron:
                            requirement.m_amount = _config.IronCost.Value;
                            requirement.m_amountPerLevel = _config.IronPerUpgrade.Value;
                            break;
                        case BoneFragments:
                            requirement.m_amount = _config.BoneFragmentsCost.Value;
                            requirement.m_amountPerLevel = _config.BoneFragmentsPerUpgrade.Value;
                            break;
                    }
                }
            }
            catch (Exception ex)
            {
                Log.Error($"Could not apply Bonemass settings: {ex}");
            }
        }
        private static string ResourceName(Piece.Requirement requirement)
        {
            string name = requirement?.m_resItem != null ? requirement.m_resItem.name : string.Empty;
            const string mockPrefix = "JVLmock_";
            return name.StartsWith(mockPrefix) ? name.Substring(mockPrefix.Length) : name;
        }

        private static Sprite[] Icons(string path)
        {
            Sprite sprite = ModAssets.LoadSprite(path);
            return sprite != null ? new[] { sprite } : null;
        }

        public IEnumerable<string> RunSelfTest(bool inWorld)
        {
            ObjectDB db = ObjectDB.instance;
            if (db == null)
            {
                yield return "FAIL ObjectDB is not loaded";
                yield break;
            }

            // The art is made separately; a missing file is reported as SKIP (the item then
            // keeps the vanilla look), and a shipped file that is not applied as FAIL.
            var art = new Dictionary<string, string> { { FragmentsPrefab, "legendary_bone_fragments" }, { SwordPrefab, "bone_sword" } };
            foreach (string name in new[] { FragmentsPrefab, SwordPrefab })
            {
                GameObject prefab = db.GetItemPrefab(name);
                ItemDrop drop = prefab != null ? prefab.GetComponent<ItemDrop>() : null;
                if (drop == null)
                {
                    yield return $"FAIL {name} is not in ObjectDB";
                    continue;
                }

                ItemDrop.ItemData.SharedData shared = drop.m_itemData.m_shared;
                string displayName = Localization.instance != null ? Localization.instance.Localize(shared.m_name) : shared.m_name;
                bool translated = !displayName.StartsWith("$") && !displayName.StartsWith("[");
                yield return $"{(translated ? "PASS" : "FAIL")} {name} is in ObjectDB as \"{displayName}\"";

                bool hasIcon = shared.m_icons != null && shared.m_icons.Length > 0 && shared.m_icons[0] != null;
                bool customIcon = hasIcon && shared.m_icons[0].name.StartsWith(art[name]);
                yield return ModAssets.Exists($"icons/bonemass/{art[name]}.png")
                    ? $"{(customIcon ? "PASS" : "FAIL")} {name} icon: {(hasIcon ? shared.m_icons[0].name : "none")}"
                    : $"SKIP {name} icon (icons/bonemass/{art[name]}.png is not in Assets yet)";

                if (!ModAssets.Exists($"meshes/bonemass/{art[name]}.vmesh"))
                {
                    yield return $"SKIP {name} ground model (meshes/bonemass/{art[name]}.vmesh is not in Assets yet)";
                    continue;
                }

                MeshRenderer visual = prefab.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r => r.name == ItemVisuals.VisualName);
                yield return $"{(visual != null ? "PASS" : "FAIL")} {name} ground model is the Blender model";

                Material groundMaterial = visual != null ? visual.sharedMaterial : null;
                bool opaque = groundMaterial != null && groundMaterial.renderQueue < 3000 && !groundMaterial.shader.name.Contains("Particle");
                yield return $"{(opaque ? "PASS" : "FAIL")} {name} ground model uses an opaque lit shader ({(groundMaterial != null ? groundMaterial.shader.name : "none")})";
            }

            ItemDrop.ItemData.SharedData sword = db.GetItemPrefab(SwordPrefab)?.GetComponent<ItemDrop>()?.m_itemData.m_shared;
            if (sword != null)
            {
                bool statsOk = Mathf.Approximately(sword.m_damages.m_slash, _config.Slash.Value)
                               && Mathf.Approximately(sword.m_damages.m_spirit, _config.Spirit.Value)
                               && sword.m_attack != null && sword.m_attackStatusEffect == null;
                yield return $"{(statsOk ? "PASS" : "FAIL")} {SwordPrefab}: slash {sword.m_damages.m_slash}+{sword.m_damagesPerLevel.m_slash}/lvl, spirit {sword.m_damages.m_spirit}+{sword.m_damagesPerLevel.m_spirit}/lvl, durability {sword.m_maxDurability}+{sword.m_durabilityPerLevel}/lvl, weight {sword.m_weight}, attacks {(sword.m_attack != null ? sword.m_attack.m_attackAnimation : "none")}/{(sword.m_secondaryAttack != null ? sword.m_secondaryAttack.m_attackAnimation : "none")}";
            }

            if (!inWorld)
            {
                yield return "SKIP recipe (checked once a world is loaded)";
            }
            else
            {
                Recipe recipe = db.m_recipes.FirstOrDefault(r => r != null && r.m_item != null && r.m_item.name == SwordPrefab);
                if (recipe == null)
                {
                    yield return $"FAIL no recipe for {SwordPrefab}";
                }
                else
                {
                    string station = recipe.m_craftingStation != null ? recipe.m_craftingStation.m_name : "none";
                    string resources = string.Join(", ", recipe.m_resources.Select(r =>
                        $"{(r.m_resItem != null ? r.m_resItem.name : "null")} {r.m_amount}(+{r.m_amountPerLevel}/lvl)"));
                    bool stationOk = station == "$piece_forge" && recipe.m_minStationLevel == _config.StationLevel.Value;
                    bool amountsOk = Needs(recipe, FragmentsPrefab, _config.FragmentsCost.Value)
                                     && Needs(recipe, Iron, _config.IronCost.Value)
                                     && Needs(recipe, BoneFragments, _config.BoneFragmentsCost.Value);
                    bool resolved = recipe.m_resources.All(r => r.m_resItem != null && !r.m_resItem.name.StartsWith("JVLmock_"));
                    yield return $"{(stationOk && amountsOk && resolved ? "PASS" : "FAIL")} recipe {SwordPrefab}: station {station} lvl {recipe.m_minStationLevel}, needs {resources}";
                }
            }
            string drops = _drop?.Describe() ?? "not attached";
            bool dropOk = _drop?.Entry != null && _drop.Entry.m_amountMin == _config.DropAmount.Value
                          && drops.Contains($"{FragmentsPrefab} x{_config.DropAmount.Value}");
            yield return $"{(dropOk ? "PASS" : "FAIL")} Bonemass drops: {drops}";
        }

        private static bool Needs(Recipe recipe, string prefab, int amount) =>
            recipe.m_resources.Any(r => r.m_resItem != null && r.m_resItem.name == prefab && r.m_amount == amount);
    }
}
