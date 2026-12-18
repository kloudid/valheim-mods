using System;
using System.Collections.Generic;
using System.Linq;
using BepInEx.Configuration;
using BossSpoils.Core;
using Jotunn.Configs;
using Jotunn.Entities;
using Jotunn.Managers;
using UnityEngine;

namespace BossSpoils.Bosses.Yagluth
{
    /// <summary>
    /// Yagluth drops the Crown of Yagluth, a helmet that is worn as it drops. It can never be
    /// crafted new, only upgraded at the forge with Black Metal and Yagluth's Torn Spirit.
    /// </summary>
    internal sealed class YagluthModule : IBossModule
    {
        public const string CrownPrefab = "HelmetYagluthCrown";
        public const string CrownToken = "$item_bossspoils_yagluthcrown";
        public const string ProtectionEffectName = "SE_BossSpoils_YagluthProtection";

        private const string CrownBase = "HelmetDrake";
        private const string BlackMetal = "BlackMetal";
        private const string TornSpirit = "YagluthDrop";
        private const string Art = "yagluth_crown";
        private const string MeshPath = "meshes/yagluth/yagluth_crown.vmesh";
        private const string IconPath = "icons/yagluth/yagluth_crown.png";
        private const string GlowName = "bossspoils_glow";

        /// <summary>Faint ember orange around the dropped crown.</summary>
        public static readonly Color FireGlow = new Color(1f, 0.45f, 0.12f);

        public string BossPrefabName => "GoblinKing";

        private YagluthConfig _config;
        private CustomItem _crown;
        private SE_Stats _protection;
        private BossDrop _drop;

        internal YagluthConfig Config => _config;

        public void BindConfig(ConfigFile config)
        {
            _config = YagluthConfig.Bind(config);
            config.SettingChanged += (_, __) => ApplyConfig();
            SynchronizationManager.OnConfigurationSynchronized += (_, __) => ApplyConfig();
        }

        public void CreateContent()
        {
            _protection = CreateProtection();
            CreateCrown();

            _drop = new BossDrop(BossPrefabName, CrownPrefab);
            if (_drop.Attach(_crown.ItemPrefab) && _drop.Entry != null)
            {
                // One crown per kill whatever the world's resource modifier says.
                _drop.Entry.m_dontScale = true;
                _drop.Entry.m_levelMultiplier = false;
            }

            ApplyConfig();
        }

        private static SE_Stats CreateProtection()
        {
            var effect = ScriptableObject.CreateInstance<SE_Stats>();
            effect.name = ProtectionEffectName;
            effect.m_name = "$se_bossspoils_yagluthprotection";
            effect.m_tooltip = "$se_bossspoils_yagluthprotection_tooltip";
            effect.m_icon = ModAssets.LoadSprite(IconPath);
            effect.m_mods = new List<HitData.DamageModPair>
            {
                new HitData.DamageModPair { m_type = HitData.DamageType.Pierce, m_modifier = HitData.DamageModifier.SlightlyResistant },
                new HitData.DamageModPair { m_type = HitData.DamageType.Fire, m_modifier = HitData.DamageModifier.SlightlyResistant },
                new HitData.DamageModPair { m_type = HitData.DamageType.Poison, m_modifier = HitData.DamageModifier.SlightlyResistant },
            };
            ItemManager.Instance.AddStatusEffect(new CustomStatusEffect(effect, false));
            return effect;
        }

        private void CreateCrown()
        {
            // The crown is never crafted: the recipe exists only for upgrades and repairs.
            // Its craft cost is 0 and Recipe.m_noCraftOnlyUpgrade (the game's own flag for
            // upgrade-only recipes) keeps it off the forge's craft tab. Jotunn drops a
            // requirement whose amounts are all 0, so the per-level amounts start at least 1
            // here and ApplyConfig sets the configured values.
            var itemConfig = new ItemConfig
            {
                Name = CrownToken,
                Description = CrownToken + "_description",
                Icons = Icons(IconPath),
                CraftingStation = CraftingStations.Forge,
                RepairStation = CraftingStations.Forge,
                MinStationLevel = _config.StationLevel.Value,
                Requirements = new[]
                {
                    new RequirementConfig(BlackMetal, 0, Math.Max(1, _config.BlackMetalPerUpgrade.Value), true),
                    new RequirementConfig(TornSpirit, 0, Math.Max(1, _config.TornSpiritPerUpgrade.Value), true),
                },
            };

            _crown = new CustomItem(CrownPrefab, CrownBase, itemConfig);
            if (_crown.Recipe?.Recipe != null)
            {
                _crown.Recipe.Recipe.m_noCraftOnlyUpgrade = true;
            }

            // A helmet is worn the way a weapon is held: VisEquipment copies the "attach" child
            // onto the head joint (Head/Helmet_attach) with no offset. The crown is modelled in
            // HelmetDrake's attach space, so the same mesh is the worn and the ground model.
            bool swapped = ItemVisuals.ReplaceGroundModel(_crown.ItemPrefab, MeshPath, new ModelTextures
            {
                Albedo = $"textures/yagluth/{Art}_albedo.png",
                AlbedoFilter = FilterMode.Point,
                Normal = $"textures/yagluth/{Art}_normal.png",
                Emission = $"textures/yagluth/{Art}_emission.png",
                EmissionColor = Color.white * 1.6f,
                Glossiness = 0.45f,
            }, meshInAttachSpace: true);

            if (swapped && _config.GlowLight.Value)
            {
                AddGroundGlow(_crown.ItemPrefab);
            }

            ItemManager.Instance.AddItem(_crown);
        }

        /// <summary>
        /// The light hangs off the item's root, not off the model inside "attach", because the
        /// player wears a copy of "attach": the crown glows on the ground but not on the head.
        /// </summary>
        private static void AddGroundGlow(GameObject prefab)
        {
            MeshRenderer visual = prefab.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r => r.name == ItemVisuals.VisualName);
            Vector3 center = visual != null
                ? prefab.transform.InverseTransformPoint(visual.transform.TransformPoint(visual.GetComponent<MeshFilter>().sharedMesh.bounds.center))
                : Vector3.zero;

            var lightObject = new GameObject(GlowName);
            lightObject.layer = prefab.layer;
            lightObject.transform.SetParent(prefab.transform, false);
            lightObject.transform.localPosition = center + new Vector3(0f, 0.15f, 0f);

            var light = lightObject.AddComponent<Light>();
            light.type = LightType.Point;
            light.color = FireGlow;
            light.range = 1.5f;
            light.intensity = 0.6f;
            light.shadows = LightShadows.None;
            light.renderMode = LightRenderMode.ForceVertex;
        }

        /// <summary>
        /// Pushes the current config onto the live prefab, recipe and drop table.
        /// Runs at start, on local edits and when a server sends its settings.
        /// </summary>
        private void ApplyConfig()
        {
            if (_crown == null)
            {
                return;
            }

            try
            {
                _drop?.Apply(_config.DropEnabled.Value, _config.DropAmount.Value, _config.DropChance.Value, _config.DropOnePerPlayer.Value);

                ItemDrop.ItemData.SharedData shared = _crown.ItemDrop.m_itemData.m_shared;
                shared.m_armor = _config.Armor.Value;
                shared.m_armorPerLevel = _config.ArmorPerLevel.Value;
                shared.m_maxDurability = _config.Durability.Value;
                shared.m_durabilityPerLevel = _config.DurabilityPerLevel.Value;
                shared.m_weight = _config.Weight.Value;
                shared.m_maxQuality = _config.MaxQuality.Value;
                shared.m_movementModifier = 0f;
                shared.m_setName = string.Empty;
                shared.m_setSize = 0;
                shared.m_setStatusEffect = null;
                shared.m_equipStatusEffect = _protection;
                shared.m_damageModifiers = new List<HitData.DamageModPair>();
                // HelmetHairType has no "None": Default leaves the hair as it is (HelmetDrake uses
                // HiddenNeck). The beard stays as HelmetDrake has it, Default.
                shared.m_helmetHideHair = _config.HideHair.Value ? ItemDrop.ItemData.HelmetHairType.Hidden : ItemDrop.ItemData.HelmetHairType.Default;
                shared.m_helmetHideBeard = ItemDrop.ItemData.HelmetHairType.Default;

                Recipe recipe = _crown.Recipe?.Recipe;
                if (recipe == null)
                {
                    return;
                }

                recipe.m_noCraftOnlyUpgrade = true;
                // A disabled recipe is not offered for upgrades, but ObjectDB.GetRecipe still finds
                // it, so the crown can be repaired at the forge either way.
                recipe.m_enabled = _config.UpgradesEnabled.Value && _config.MaxQuality.Value > 1;
                recipe.m_minStationLevel = _config.StationLevel.Value;
                foreach (global::Piece.Requirement requirement in recipe.m_resources ?? Array.Empty<global::Piece.Requirement>())
                {
                    switch (ResourceName(requirement))
                    {
                        case BlackMetal:
                            requirement.m_amount = 0;
                            requirement.m_amountPerLevel = _config.BlackMetalPerUpgrade.Value;
                            break;
                        case TornSpirit:
                            requirement.m_amount = 0;
                            requirement.m_amountPerLevel = _config.TornSpiritPerUpgrade.Value;
                            break;
                    }
                }
            }
            catch (Exception ex)
            {
                Log.Error($"Could not apply Yagluth settings: {ex}");
            }
        }

        private static string ResourceName(global::Piece.Requirement requirement)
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

            GameObject prefab = db.GetItemPrefab(CrownPrefab);
            ItemDrop drop = prefab != null ? prefab.GetComponent<ItemDrop>() : null;
            if (drop == null)
            {
                yield return $"FAIL {CrownPrefab} is not in ObjectDB";
                yield break;
            }

            ItemDrop.ItemData.SharedData shared = drop.m_itemData.m_shared;
            string displayName = Localization.instance != null ? Localization.instance.Localize(shared.m_name) : shared.m_name;
            bool translated = !displayName.StartsWith("$") && !displayName.StartsWith("[");
            yield return $"{(translated ? "PASS" : "FAIL")} {CrownPrefab} is in ObjectDB as \"{displayName}\"";

            bool isHelmet = shared.m_itemType == ItemDrop.ItemData.ItemType.Helmet;
            bool statsOk = isHelmet && Mathf.Approximately(shared.m_armor, _config.Armor.Value)
                           && Mathf.Approximately(shared.m_armorPerLevel, _config.ArmorPerLevel.Value)
                           && shared.m_maxQuality == _config.MaxQuality.Value
                           && shared.m_equipStatusEffect == _protection && shared.m_setStatusEffect == null;
            yield return $"{(statsOk ? "PASS" : "FAIL")} {CrownPrefab}: {shared.m_itemType}, armor {shared.m_armor}+{shared.m_armorPerLevel}/lvl, durability {shared.m_maxDurability}+{shared.m_durabilityPerLevel}/lvl, weight {shared.m_weight}, max quality {shared.m_maxQuality}, own effect {(shared.m_equipStatusEffect != null ? shared.m_equipStatusEffect.name : "none")}";

            ItemDrop.ItemData.HelmetHairType hair = _config.HideHair.Value ? ItemDrop.ItemData.HelmetHairType.Hidden : ItemDrop.ItemData.HelmetHairType.Default;
            yield return $"{(shared.m_helmetHideHair == hair ? "PASS" : "FAIL")} {CrownPrefab}: hair {shared.m_helmetHideHair}, beard {shared.m_helmetHideBeard}";

            bool hasIcon = shared.m_icons != null && shared.m_icons.Length > 0 && shared.m_icons[0] != null;
            bool customIcon = hasIcon && shared.m_icons[0].name.StartsWith(Art);
            yield return ModAssets.Exists(IconPath)
                ? $"{(customIcon ? "PASS" : "FAIL")} {CrownPrefab} icon: {(hasIcon ? shared.m_icons[0].name : "none")}"
                : $"SKIP {CrownPrefab} icon ({IconPath} is not in Assets yet)";

            if (!ModAssets.Exists(MeshPath))
            {
                yield return $"SKIP {CrownPrefab} model ({MeshPath} is not in Assets yet)";
            }
            else
            {
                MeshRenderer visual = prefab.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r => r.name == ItemVisuals.VisualName);
                bool inAttach = visual != null && visual.transform.parent != null && visual.transform.parent.name == "attach";
                yield return $"{(inAttach ? "PASS" : "FAIL")} {CrownPrefab} model is the Blender model, inside \"attach\" so it is also the worn model";

                Material material = visual != null ? visual.sharedMaterial : null;
                bool opaque = material != null && material.renderQueue < 3000 && !material.shader.name.Contains("Particle");
                yield return $"{(opaque ? "PASS" : "FAIL")} {CrownPrefab} model uses an opaque lit shader ({(material != null ? material.shader.name : "none")})";

                Light glow = prefab.GetComponentsInChildren<Light>(true).FirstOrDefault(l => l.name == GlowName);
                bool glowOk = !_config.GlowLight.Value || (glow != null && glow.transform.parent == prefab.transform);
                yield return $"{(glowOk ? "PASS" : "FAIL")} {CrownPrefab} ground glow: {(glow != null ? $"{glow.color} on the root, not on the worn model" : "none")}";
            }

            if (!inWorld)
            {
                yield return "SKIP crown recipe (checked once a world is loaded)";
            }
            else
            {
                var protection = db.GetStatusEffect(ProtectionEffectName.GetStableHashCode()) as SE_Stats;
                bool registered = protection != null && protection.m_icon != null && protection.m_ttl == 0f &&
                                  protection.m_mods.Count == 3 && shared.m_damageModifiers.Count == 0;
                yield return $"{(registered ? "PASS" : "FAIL")} Yagluth's Protection registered with three resistances and no timer";

                Recipe recipe = db.m_recipes.FirstOrDefault(r => r != null && r.m_item != null && r.m_item.name == CrownPrefab);
                if (recipe == null)
                {
                    yield return $"FAIL no recipe for {CrownPrefab}";
                }
                else
                {
                    string station = recipe.m_craftingStation != null ? recipe.m_craftingStation.m_name : "none";
                    string resources = string.Join(", ", recipe.m_resources.Select(r =>
                        $"{(r.m_resItem != null ? r.m_resItem.name : "null")} {r.m_amount}(+{r.m_amountPerLevel}/lvl)"));
                    bool enabledOk = recipe.m_enabled == (_config.UpgradesEnabled.Value && _config.MaxQuality.Value > 1);
                    bool costOk = recipe.m_resources.All(r => r.m_amount == 0)
                                  && PerLevel(recipe, BlackMetal) == _config.BlackMetalPerUpgrade.Value
                                  && PerLevel(recipe, TornSpirit) == _config.TornSpiritPerUpgrade.Value;
                    bool resolved = recipe.m_resources.All(r => r.m_resItem != null && !r.m_resItem.name.StartsWith("JVLmock_"));
                    bool ok = recipe.m_noCraftOnlyUpgrade && station == "$piece_forge" && enabledOk && costOk && resolved
                              && recipe.m_minStationLevel == _config.StationLevel.Value;
                    yield return $"{(ok ? "PASS" : "FAIL")} recipe {CrownPrefab}: upgrade only {recipe.m_noCraftOnlyUpgrade}, enabled {recipe.m_enabled}, station {station} lvl {recipe.m_minStationLevel}, needs {resources}";
                }
            }

            string drops = _drop?.Describe() ?? "not attached";
            bool dropOk = _drop?.Entry != null && _drop.Entry.m_amountMin == (_config.DropEnabled.Value ? _config.DropAmount.Value : 0)
                          && drops.Contains($"{CrownPrefab} x{_config.DropAmount.Value}");
            yield return $"{(dropOk ? "PASS" : "FAIL")} Yagluth drops: {drops}";
        }

        private static int PerLevel(Recipe recipe, string prefab) =>
            recipe.m_resources.FirstOrDefault(r => r.m_resItem != null && r.m_resItem.name == prefab)?.m_amountPerLevel ?? -1;
    }
}
