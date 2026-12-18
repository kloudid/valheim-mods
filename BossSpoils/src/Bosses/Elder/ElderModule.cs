using System;
using System.Collections.Generic;
using System.Linq;
using BepInEx.Configuration;
using BossSpoils.Core;
using Jotunn.Configs;
using Jotunn.Entities;
using Jotunn.Managers;
using UnityEngine;

namespace BossSpoils.Bosses.Elder
{
    /// <summary>
    /// The Elder drops Roots, which are forged with Bronze and Fine Wood into the
    /// Rootbound Mace. Its hits can root enemies, slowing them for a few seconds.
    /// </summary>
    internal sealed class ElderModule : IBossModule
    {
        public const string RootsPrefab = "ElderRoots";
        public const string MacePrefab = "MaceRootbound";
        public const string RootedEffectName = "SE_BossSpoils_Rooted";

        private const string RootsBase = "Root";
        private const string MaceBase = "MaceIron";
        private const string Bronze = "Bronze";
        private const string FineWood = "FineWood";

        /// <summary>Sap green, the colour of the Elder's glowing roots.</summary>
        public static readonly Color SapGlow = new Color(0.45f, 1f, 0.35f);

        public string BossPrefabName => "gd_king";

        private ElderConfig _config;
        private CustomItem _roots;
        private CustomItem _mace;
        private SE_Stats _rooted;
        private BossDrop _drop;

        internal ElderConfig Config => _config;

        public void BindConfig(ConfigFile config)
        {
            _config = ElderConfig.Bind(config);
            config.SettingChanged += (_, __) => ApplyConfig();
            SynchronizationManager.OnConfigurationSynchronized += (_, __) => ApplyConfig();
        }

        public void CreateContent()
        {
            CreateRoots();
            _rooted = CreateRootedEffect();
            CreateMace();

            _drop = new BossDrop(BossPrefabName, RootsPrefab);
            _drop.Attach(_roots.ItemPrefab);

            ApplyConfig();
        }

        private void CreateRoots()
        {
            var itemConfig = new ItemConfig
            {
                Name = "$item_bossspoils_elderroots",
                Description = "$item_bossspoils_elderroots_description",
                Icons = Icons("icons/elder/elder_roots.png"),
            };

            _roots = new CustomItem(RootsPrefab, RootsBase, itemConfig);
            ItemDrop.ItemData.SharedData shared = _roots.ItemDrop.m_itemData.m_shared;
            shared.m_itemType = ItemDrop.ItemData.ItemType.Material;
            shared.m_maxStackSize = 50;
            shared.m_weight = 1f;
            shared.m_teleportable = true;

            bool swapped = ItemVisuals.ReplaceGroundModel(_roots.ItemPrefab, "meshes/elder/elder_roots.vmesh", new ModelTextures
            {
                Albedo = "textures/elder/elder_roots_albedo.png",
                AlbedoFilter = FilterMode.Point,
                Normal = "textures/elder/elder_roots_normal.png",
                Emission = "textures/elder/elder_roots_emission.png",
                EmissionColor = Color.white * 2f,
                Glossiness = 0.12f,
            });

            if (swapped && _config.GlowLight.Value)
            {
                ItemVisuals.AddGlow(_roots.ItemPrefab, SapGlow, 1.1f, 0.38f);
            }

            ItemManager.Instance.AddItem(_roots);
        }

        private void CreateMace()
        {
            var itemConfig = new ItemConfig
            {
                Name = "$item_bossspoils_rootboundmace",
                Description = "$item_bossspoils_rootboundmace_description",
                Icons = Icons("icons/elder/rootbound_mace.png"),
                CraftingStation = CraftingStations.Forge,
                RepairStation = CraftingStations.Forge,
                MinStationLevel = _config.StationLevel.Value,
                Requirements = new[]
                {
                    new RequirementConfig(RootsPrefab, _config.RootsCost.Value, _config.RootsPerUpgrade.Value, true),
                    new RequirementConfig(Bronze, _config.BronzeCost.Value, _config.BronzePerUpgrade.Value, true),
                    new RequirementConfig(FineWood, _config.FineWoodCost.Value, _config.FineWoodPerUpgrade.Value, true),
                },
            };

            _mace = new CustomItem(MacePrefab, MaceBase, itemConfig);

            // The model is made in the space of the vanilla mace's "attach" child, the
            // object Valheim puts in the player's hand, so it sits in the grip correctly.
            ItemVisuals.ReplaceGroundModel(_mace.ItemPrefab, "meshes/elder/rootbound_mace.vmesh", new ModelTextures
            {
                Albedo = "textures/elder/rootbound_mace_albedo.png",
                AlbedoFilter = FilterMode.Point,
                Normal = "textures/elder/rootbound_mace_normal.png",
                Emission = "textures/elder/rootbound_mace_emission.png",
                EmissionColor = Color.white * 1.6f,
                Glossiness = 0.2f,
            }, meshInAttachSpace: true);

            ItemManager.Instance.AddItem(_mace);
        }

        private SE_Stats CreateRootedEffect()
        {
            SE_Stats effect = ScriptableObject.CreateInstance<SE_Stats>();
            effect.name = RootedEffectName;
            effect.m_name = "$se_bossspoils_rooted";
            effect.m_tooltip = "$se_bossspoils_rooted_tooltip";
            effect.m_icon = ModAssets.LoadSprite("icons/elder/rooted.png")
                            ?? ModAssets.LoadSprite("icons/elder/elder_roots.png");

            ItemManager.Instance.AddStatusEffect(new CustomStatusEffect(effect, false));
            return effect;
        }

        /// <summary>
        /// Pushes the current config onto the live prefabs, recipe, status effect and drop table.
        /// Runs at start, on local edits and when a server sends its settings.
        /// </summary>
        private void ApplyConfig()
        {
            if (_mace == null || _rooted == null)
            {
                return;
            }

            try
            {
                _drop?.Apply(_config.DropEnabled.Value, _config.DropAmount.Value, _config.DropChance.Value, _config.DropOnePerPlayer.Value);

                _rooted.m_ttl = _config.RootedDuration.Value;
                _rooted.m_speedModifier = -_config.RootedSlow.Value;

                ItemDrop.ItemData.SharedData shared = _mace.ItemDrop.m_itemData.m_shared;
                shared.m_damages.m_blunt = _config.Blunt.Value;
                shared.m_damagesPerLevel.m_blunt = _config.BluntPerLevel.Value;
                shared.m_damages.m_poison = _config.Poison.Value;
                shared.m_damagesPerLevel.m_poison = _config.PoisonPerLevel.Value;
                shared.m_maxDurability = _config.Durability.Value;
                shared.m_durabilityPerLevel = _config.DurabilityPerLevel.Value;
                shared.m_weight = _config.Weight.Value;
                shared.m_maxQuality = _config.MaxQuality.Value;
                shared.m_attackStatusEffect = _config.RootedEnabled.Value ? _rooted : null;
                shared.m_attackStatusEffectChance = _config.RootedChance.Value;

                Recipe recipe = _mace.Recipe?.Recipe;
                if (recipe == null)
                {
                    return;
                }

                recipe.m_minStationLevel = _config.StationLevel.Value;
                foreach (Piece.Requirement requirement in recipe.m_resources ?? Array.Empty<Piece.Requirement>())
                {
                    switch (ResourceName(requirement))
                    {
                        case RootsPrefab:
                            requirement.m_amount = _config.RootsCost.Value;
                            requirement.m_amountPerLevel = _config.RootsPerUpgrade.Value;
                            break;
                        case Bronze:
                            requirement.m_amount = _config.BronzeCost.Value;
                            requirement.m_amountPerLevel = _config.BronzePerUpgrade.Value;
                            break;
                        case FineWood:
                            requirement.m_amount = _config.FineWoodCost.Value;
                            requirement.m_amountPerLevel = _config.FineWoodPerUpgrade.Value;
                            break;
                    }
                }
            }
            catch (Exception ex)
            {
                Log.Error($"Could not apply The Elder settings: {ex}");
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
            var art = new Dictionary<string, string> { { RootsPrefab, "elder_roots" }, { MacePrefab, "rootbound_mace" } };
            foreach (string name in new[] { RootsPrefab, MacePrefab })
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
                yield return ModAssets.Exists($"icons/elder/{art[name]}.png")
                    ? $"{(customIcon ? "PASS" : "FAIL")} {name} icon: {(hasIcon ? shared.m_icons[0].name : "none")}"
                    : $"SKIP {name} icon (icons/elder/{art[name]}.png is not in Assets yet)";

                if (!ModAssets.Exists($"meshes/elder/{art[name]}.vmesh"))
                {
                    yield return $"SKIP {name} ground model (meshes/elder/{art[name]}.vmesh is not in Assets yet)";
                    continue;
                }

                MeshRenderer visual = prefab.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r => r.name == ItemVisuals.VisualName);
                yield return $"{(visual != null ? "PASS" : "FAIL")} {name} ground model is the Blender model";

                Material groundMaterial = visual != null ? visual.sharedMaterial : null;
                bool opaque = groundMaterial != null && groundMaterial.renderQueue < 3000 && !groundMaterial.shader.name.Contains("Particle");
                yield return $"{(opaque ? "PASS" : "FAIL")} {name} ground model uses an opaque lit shader ({(groundMaterial != null ? groundMaterial.shader.name : "none")})";
            }

            ItemDrop.ItemData.SharedData mace = db.GetItemPrefab(MacePrefab)?.GetComponent<ItemDrop>()?.m_itemData.m_shared;
            if (mace != null)
            {
                bool statsOk = Mathf.Approximately(mace.m_damages.m_blunt, _config.Blunt.Value)
                               && Mathf.Approximately(mace.m_damages.m_poison, _config.Poison.Value)
                               && mace.m_attack != null;
                yield return $"{(statsOk ? "PASS" : "FAIL")} {MacePrefab}: blunt {mace.m_damages.m_blunt}+{mace.m_damagesPerLevel.m_blunt}/lvl, poison {mace.m_damages.m_poison}+{mace.m_damagesPerLevel.m_poison}/lvl, durability {mace.m_maxDurability}, attack {(mace.m_attack != null ? mace.m_attack.m_attackAnimation : "none")}";

                bool rootedOk = !_config.RootedEnabled.Value
                                || (mace.m_attackStatusEffect != null && mace.m_attackStatusEffect.name == RootedEffectName
                                    && Mathf.Approximately(mace.m_attackStatusEffectChance, _config.RootedChance.Value));
                yield return $"{(rootedOk ? "PASS" : "FAIL")} {MacePrefab}: on hit {(mace.m_attackStatusEffect != null ? mace.m_attackStatusEffect.name : "nothing")} at {mace.m_attackStatusEffectChance:0.##} chance";
            }

            if (!inWorld)
            {
                yield return "SKIP recipe and Rooted effect (checked once a world is loaded)";
            }
            else
            {
                Recipe recipe = db.m_recipes.FirstOrDefault(r => r != null && r.m_item != null && r.m_item.name == MacePrefab);
                if (recipe == null)
                {
                    yield return $"FAIL no recipe for {MacePrefab}";
                }
                else
                {
                    string station = recipe.m_craftingStation != null ? recipe.m_craftingStation.m_name : "none";
                    string resources = string.Join(", ", recipe.m_resources.Select(r =>
                        $"{(r.m_resItem != null ? r.m_resItem.name : "null")} {r.m_amount}(+{r.m_amountPerLevel}/lvl)"));
                    bool stationOk = station == "$piece_forge";
                    bool amountsOk = Needs(recipe, RootsPrefab, _config.RootsCost.Value)
                                     && Needs(recipe, Bronze, _config.BronzeCost.Value)
                                     && Needs(recipe, FineWood, _config.FineWoodCost.Value);
                    bool resolved = recipe.m_resources.All(r => r.m_resItem != null && !r.m_resItem.name.StartsWith("JVLmock_"));
                    yield return $"{(stationOk && amountsOk && resolved ? "PASS" : "FAIL")} recipe {MacePrefab}: station {station} lvl {recipe.m_minStationLevel}, needs {resources}";
                }

                StatusEffect registered = db.GetStatusEffect(RootedEffectName.GetStableHashCode());
                bool slowOk = registered is SE_Stats stats && stats.m_speedModifier < 0f;
                yield return $"{(registered != null && slowOk ? "PASS" : "FAIL")} status effect {RootedEffectName} registered (speed {(registered as SE_Stats)?.m_speedModifier:+0.##;-0.##} for {registered?.m_ttl}s)";
            }

            string drops = _drop?.Describe() ?? "not attached";
            bool dropOk = _drop?.Entry != null && _drop.Entry.m_amountMin == _config.DropAmount.Value
                          && drops.Contains($"{RootsPrefab} x{_config.DropAmount.Value}");
            yield return $"{(dropOk ? "PASS" : "FAIL")} The Elder drops: {drops}";
        }

        private static bool Needs(Recipe recipe, string prefab, int amount) =>
            recipe.m_resources.Any(r => r.m_resItem != null && r.m_resItem.name == prefab && r.m_amount == amount);
    }
}
