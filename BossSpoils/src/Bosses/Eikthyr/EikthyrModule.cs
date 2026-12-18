using System;
using System.Collections.Generic;
using System.Linq;
using BepInEx.Configuration;
using BossSpoils.Core;
using Jotunn.Configs;
using Jotunn.Entities;
using Jotunn.Managers;
using UnityEngine;

namespace BossSpoils.Bosses.Eikthyr
{
    /// <summary>
    /// Eikthyr drops Mystical Leather, which crafts into the Mystical Leather Hood, Tunic
    /// or Pants. Wearing all three grants the Thunderstag's Stride set bonus.
    /// </summary>
    internal sealed class EikthyrModule : IBossModule
    {
        public const string LeatherPrefab = "MysticalLeather";
        public const string TunicPrefab = "ArmorMysticalLeatherChest";
        public const string PantsPrefab = "ArmorMysticalLeatherLegs";
        public const string HoodPrefab = "HelmetMysticalLeatherHood";
        public const int SetSize = 3;
        public const string SetName = "BossSpoils_MysticalLeather";
        public const string SetEffectName = "SE_BossSpoils_Thunderstag";

        private const string DeerHide = "DeerHide";
        private const string HardAntler = "HardAntler";
        /// <summary>The hood is modelled in the helmet attach space measured from this helmet.</summary>
        private const string HoodBase = "HelmetDrake";

        /// <summary>Storm blue, taken from the colour of Eikthyr's lightning.</summary>
        public static readonly Color StormGlow = new Color(0.35f, 0.82f, 1f);

        /// <summary>Re-dye for the worn armor: deep indigo leather with frost-blue highlights.</summary>
        public static readonly DyePalette MysticalDye = new DyePalette
        {
            Shadow = new Color(0.035f, 0.04f, 0.09f),
            Base = new Color(0.16f, 0.2f, 0.36f),
            Highlight = new Color(0.55f, 0.75f, 0.9f),
            Strength = 1f,
        };

        public string BossPrefabName => "Eikthyr";

        private EikthyrConfig _config;
        private CustomItem _leather;
        private CustomItem _tunic;
        private CustomItem _pants;
        private CustomItem _hood;
        private SE_Stats _setEffect;
        private BossDrop _drop;

        public void BindConfig(ConfigFile config)
        {
            _config = EikthyrConfig.Bind(config);
            config.SettingChanged += (_, __) => ApplyConfig();
            SynchronizationManager.OnConfigurationSynchronized += (_, __) => ApplyConfig();
        }

        public void CreateContent()
        {
            CreateLeather();
            _setEffect = CreateSetEffect();
            _tunic = CreateArmorPiece(TunicPrefab, "ArmorLeatherChest", "tunic", _config.Tunic);
            _pants = CreateArmorPiece(PantsPrefab, "ArmorLeatherLegs", "pants", _config.Pants);
            _hood = CreateHood();

            _drop = new BossDrop(BossPrefabName, LeatherPrefab);
            _drop.Attach(_leather.ItemPrefab);

            ApplyConfig();
        }

        private void CreateLeather()
        {
            var itemConfig = new ItemConfig
            {
                Name = "$item_bossspoils_mysticalleather",
                Description = "$item_bossspoils_mysticalleather_description",
                Icons = Icons("icons/eikthyr/mystical_leather.png"),
            };

            _leather = new CustomItem(LeatherPrefab, DeerHide, itemConfig);
            ItemDrop.ItemData.SharedData shared = _leather.ItemDrop.m_itemData.m_shared;
            shared.m_itemType = ItemDrop.ItemData.ItemType.Material;
            shared.m_maxStackSize = 50;
            shared.m_weight = 1f;
            shared.m_teleportable = true;

            bool swapped = ItemVisuals.ReplaceGroundModel(_leather.ItemPrefab, "meshes/eikthyr/mystical_leather.vmesh", new ModelTextures
            {
                Albedo = "textures/eikthyr/mystical_leather_albedo.png",
                Normal = "textures/eikthyr/mystical_leather_normal.png",
                Emission = "textures/eikthyr/mystical_leather_emission.png",
                EmissionColor = Color.white * 2.2f,
                Glossiness = 0.16f,
            });

            if (swapped && _config.GlowLight.Value)
            {
                ItemVisuals.AddGlow(_leather.ItemPrefab, StormGlow, 1.6f, 0.7f);
            }

            ItemManager.Instance.AddItem(_leather);
        }

        private CustomItem CreateArmorPiece(string prefabName, string basePrefab, string kind, ArmorPieceConfig cfg)
        {
            var itemConfig = new ItemConfig
            {
                Name = $"$item_bossspoils_mysticalleather_{kind}",
                Description = $"$item_bossspoils_mysticalleather_{kind}_description",
                Icons = Icons($"icons/eikthyr/mystical_leather_{kind}.png"),
                CraftingStation = CraftingStations.Workbench,
                RepairStation = CraftingStations.Workbench,
                MinStationLevel = cfg.StationLevel.Value,
                Requirements = new[]
                {
                    new RequirementConfig(LeatherPrefab, cfg.LeatherCost.Value, 0, true),
                    new RequirementConfig(DeerHide, 0, cfg.DeerHidePerUpgrade.Value, true),
                    new RequirementConfig(HardAntler, 0, cfg.HardAntlerPerUpgrade.Value, true),
                },
            };

            var item = new CustomItem(prefabName, basePrefab, itemConfig);
            ItemDrop itemDrop = item.ItemDrop;

            ArmorDye.Apply(itemDrop, MysticalDye, "mystical",
                ModAssets.Exists($"textures/eikthyr/{kind}_body_overlay.png")
                    ? ModAssets.LoadTexture($"textures/eikthyr/{kind}_body_overlay.png")
                    : null);

            bool swapped = ItemVisuals.ReplaceGroundModel(item.ItemPrefab, $"meshes/eikthyr/mystical_leather_{kind}.vmesh", new ModelTextures
            {
                Albedo = $"textures/eikthyr/mystical_leather_{kind}_albedo.png",
                Normal = $"textures/eikthyr/mystical_leather_{kind}_normal.png",
                Emission = $"textures/eikthyr/mystical_leather_{kind}_emission.png",
                EmissionColor = Color.white * 1.8f,
                Glossiness = 0.12f,
            });

            if (swapped)
            {
                ItemVisuals.AttachArmor(item.ItemPrefab, $"meshes/eikthyr/mystical_leather_{kind}_worn.vmesh", "stormcrest_" + kind);
                if (_config.GlowLight.Value)
                {
                    ItemVisuals.AddGlow(item.ItemPrefab, StormGlow, 1.4f, 0.5f);
                }
            }

            ItemManager.Instance.AddItem(item);
            return item;
        }

        private CustomItem CreateHood()
        {
            ArmorPieceConfig cfg = _config.Hood;
            var itemConfig = new ItemConfig
            {
                Name = "$item_bossspoils_mysticalleather_hood",
                Description = "$item_bossspoils_mysticalleather_hood_description",
                Icons = Icons("icons/eikthyr/mystical_leather_hood.png"),
                CraftingStation = CraftingStations.Workbench,
                RepairStation = CraftingStations.Workbench,
                MinStationLevel = cfg.StationLevel.Value,
                Requirements = new[]
                {
                    new RequirementConfig(LeatherPrefab, cfg.LeatherCost.Value, 0, true),
                    new RequirementConfig(DeerHide, 0, cfg.DeerHidePerUpgrade.Value, true),
                    new RequirementConfig(HardAntler, 0, cfg.HardAntlerPerUpgrade.Value, true),
                },
            };

            var item = new CustomItem(HoodPrefab, HoodBase, itemConfig);

            // StormcrestHood adds the neck weights when this model is equipped.
            bool swapped = ItemVisuals.ReplaceGroundModel(item.ItemPrefab, "meshes/eikthyr/mystical_leather_hood.vmesh", new ModelTextures
            {
                Albedo = "textures/eikthyr/mystical_leather_hood_albedo.png",
                Normal = "textures/eikthyr/mystical_leather_hood_normal.png",
                Emission = "textures/eikthyr/mystical_leather_hood_emission.png",
                EmissionColor = Color.white * 1.8f,
                Glossiness = 0.12f,
            }, meshInAttachSpace: true);

            if (swapped && _config.GlowLight.Value)
            {
                AddRootGlow(item.ItemPrefab);
            }

            ItemManager.Instance.AddItem(item);
            return item;
        }

        /// <summary>
        /// The light hangs off the item's root, not off the model inside "attach", because the
        /// player wears a copy of "attach": the hood glows on the ground but not on the head.
        /// </summary>
        private static void AddRootGlow(GameObject prefab)
        {
            MeshRenderer visual = prefab.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r => r.name == ItemVisuals.VisualName);
            Vector3 center = visual != null
                ? prefab.transform.InverseTransformPoint(visual.transform.TransformPoint(visual.GetComponent<MeshFilter>().sharedMesh.bounds.center))
                : Vector3.zero;

            var lightObject = new GameObject("bossspoils_glow");
            lightObject.layer = prefab.layer;
            lightObject.transform.SetParent(prefab.transform, false);
            lightObject.transform.localPosition = center + new Vector3(0f, 0.15f, 0f);

            var light = lightObject.AddComponent<Light>();
            light.type = LightType.Point;
            light.color = StormGlow;
            light.range = 1.4f;
            light.intensity = 0.5f;
            light.shadows = LightShadows.None;
            light.renderMode = LightRenderMode.ForceVertex;
        }

        private SE_Stats CreateSetEffect()
        {
            SE_Stats effect = ScriptableObject.CreateInstance<SE_Stats>();
            effect.name = SetEffectName;
            effect.m_name = "$se_bossspoils_thunderstag";
            effect.m_tooltip = "$se_bossspoils_thunderstag_tooltip";
            effect.m_startMessage = "$se_bossspoils_thunderstag_start";
            effect.m_startMessageType = MessageHud.MessageType.TopLeft;
            effect.m_icon = ModAssets.LoadSprite("icons/eikthyr/thunderstag_stride.png")
                            ?? ModAssets.LoadSprite("icons/eikthyr/mystical_leather.png");

            ItemManager.Instance.AddStatusEffect(new CustomStatusEffect(effect, false));
            return effect;
        }

        /// <summary>
        /// Pushes the current config onto the live prefabs, recipes and drop table.
        /// Runs at start, on local edits and when a server sends its settings.
        /// </summary>
        private void ApplyConfig()
        {
            if (_tunic == null || _pants == null || _hood == null)
            {
                return;
            }

            try
            {
                _drop?.Apply(_config.DropEnabled.Value, _config.DropAmount.Value, _config.DropChance.Value, _config.DropOnePerPlayer.Value);

                ApplyPiece(_tunic, _config.Tunic);
                ApplyPiece(_pants, _config.Pants);
                ApplyPiece(_hood, _config.Hood);

                ItemDrop.ItemData.SharedData hood = _hood.ItemDrop.m_itemData.m_shared;
                hood.m_damageModifiers = new List<HitData.DamageModPair>();
                hood.m_equipStatusEffect = null;
                hood.m_helmetHideHair = ItemDrop.ItemData.HelmetHairType.Hidden;
                hood.m_helmetHideBeard = ItemDrop.ItemData.HelmetHairType.Default;

                ItemDrop.ItemData.SharedData tunic = _tunic.ItemDrop.m_itemData.m_shared;
                tunic.m_damageModifiers = _config.TunicLightningResistance.Value
                    ? new List<HitData.DamageModPair>
                    {
                        new HitData.DamageModPair { m_type = HitData.DamageType.Lightning, m_modifier = HitData.DamageModifier.Resistant },
                    }
                    : new List<HitData.DamageModPair>();

                _pants.ItemDrop.m_itemData.m_shared.m_runStaminaModifier = _config.PantsRunStaminaModifier.Value;

                _setEffect.m_runStaminaDrainModifier = -_config.SetRunStaminaReduction.Value;
                _setEffect.m_jumpStaminaUseModifier = -_config.SetJumpStaminaReduction.Value;
                _setEffect.m_speedModifier = _config.SetSpeedBonus.Value;

                foreach (CustomItem piece in new[] { _hood, _tunic, _pants })
                {
                    ItemDrop.ItemData.SharedData shared = piece.ItemDrop.m_itemData.m_shared;
                    bool setOn = _config.SetBonusEnabled.Value;
                    shared.m_setName = setOn ? SetName : string.Empty;
                    shared.m_setSize = setOn ? SetSize : 0;
                    shared.m_setStatusEffect = setOn ? _setEffect : null;
                }
            }
            catch (Exception ex)
            {
                Log.Error($"Could not apply Eikthyr settings: {ex}");
            }
        }

        private static void ApplyPiece(CustomItem item, ArmorPieceConfig cfg)
        {
            ItemDrop.ItemData.SharedData shared = item.ItemDrop.m_itemData.m_shared;
            shared.m_armor = cfg.Armor.Value;
            shared.m_armorPerLevel = cfg.ArmorPerLevel.Value;
            shared.m_maxDurability = cfg.Durability.Value;
            shared.m_durabilityPerLevel = cfg.DurabilityPerLevel.Value;
            shared.m_weight = cfg.Weight.Value;
            shared.m_movementModifier = cfg.MovementModifier.Value;
            shared.m_maxQuality = cfg.MaxQuality.Value;

            Recipe recipe = item.Recipe?.Recipe;
            if (recipe == null)
            {
                return;
            }

            recipe.m_minStationLevel = cfg.StationLevel.Value;
            foreach (Piece.Requirement requirement in recipe.m_resources ?? Array.Empty<Piece.Requirement>())
            {
                switch (ResourceName(requirement))
                {
                    case LeatherPrefab:
                        requirement.m_amount = cfg.LeatherCost.Value;
                        requirement.m_amountPerLevel = 0;
                        break;
                    case DeerHide:
                        requirement.m_amount = 0;
                        requirement.m_amountPerLevel = cfg.DeerHidePerUpgrade.Value;
                        break;
                    case HardAntler:
                        requirement.m_amount = 0;
                        requirement.m_amountPerLevel = cfg.HardAntlerPerUpgrade.Value;
                        break;
                }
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

        internal static bool HasStormcrestHood(Transform root)
        {
            if (root == null) return false;
            Renderer[] visible = root.GetComponentsInChildren<Renderer>()
                .Where(r => r.enabled && (r is MeshRenderer || r is SkinnedMeshRenderer)).ToArray();
            if (visible.Length != 1 || visible[0].name != ItemVisuals.VisualName) return false;

            if (!(visible[0] is SkinnedMeshRenderer skin) || skin.sharedMesh == null) return false;
            var bones = skin.bones;
            var weights = skin.sharedMesh.boneWeights;
            return bones.Length == 2 && bones[0] == root.parent && bones[1]?.name == "Spine2" &&
                   weights.Any(w => w.boneIndex0 == 0 && w.weight0 == 1f) &&
                   weights.Any(w => w.boneIndex0 == 1 && w.weight0 == 1f) &&
                   weights.Any(w => w.weight1 > .2f) &&
                   skin.sharedMaterial?.mainTexture == ModAssets.LoadTexture("textures/eikthyr/mystical_leather_hood_albedo.png");
        }

        public IEnumerable<string> RunSelfTest(bool inWorld)
        {
            ObjectDB db = ObjectDB.instance;
            if (db == null)
            {
                yield return "FAIL ObjectDB is not loaded";
                yield break;
            }

            foreach (string name in new[] { LeatherPrefab, HoodPrefab, TunicPrefab, PantsPrefab })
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
                bool customIcon = hasIcon && shared.m_icons[0].name.StartsWith("mystical_leather");
                yield return $"{(customIcon ? "PASS" : "FAIL")} {name} icon: {(hasIcon ? shared.m_icons[0].name : "none")}";

                MeshRenderer visual = prefab.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r => r.name == ItemVisuals.VisualName);
                yield return $"{(visual != null ? "PASS" : "FAIL")} {name} ground model is the Blender model";

                Material groundMaterial = visual != null ? visual.sharedMaterial : null;
                bool opaque = groundMaterial != null && groundMaterial.renderQueue < 3000 && !groundMaterial.shader.name.Contains("Particle");
                yield return $"{(opaque ? "PASS" : "FAIL")} {name} ground model uses an opaque lit shader ({(groundMaterial != null ? groundMaterial.shader.name : "none")})";
            }

            if (!inWorld)
            {
                yield return "SKIP recipes and set effect (checked once a world is loaded)";
            }

            foreach (string name in inWorld ? new[] { HoodPrefab, TunicPrefab, PantsPrefab } : new string[0])
            {
                Recipe recipe = db.m_recipes.FirstOrDefault(r => r != null && r.m_item != null && r.m_item.name == name);
                if (recipe == null)
                {
                    yield return $"FAIL no recipe for {name}";
                    continue;
                }

                string station = recipe.m_craftingStation != null ? recipe.m_craftingStation.m_name : "none";
                string resources = string.Join(", ", recipe.m_resources.Select(r =>
                    $"{(r.m_resItem != null ? r.m_resItem.name : "null")} {r.m_amount}(+{r.m_amountPerLevel}/lvl)"));
                bool stationOk = station == "$piece_workbench";
                bool leatherOk = recipe.m_resources.Any(r => r.m_resItem != null && r.m_resItem.name == LeatherPrefab && r.m_amount == _config.LeatherCostFor(name));
                bool resolved = recipe.m_resources.All(r => r.m_resItem != null && !r.m_resItem.name.StartsWith("JVLmock_"));
                yield return $"{(stationOk && leatherOk && resolved ? "PASS" : "FAIL")} recipe {name}: station {station} lvl {recipe.m_minStationLevel}, needs {resources}";

                ItemDrop.ItemData.SharedData shared = recipe.m_item.m_itemData.m_shared;
                bool setOk = !_config.SetBonusEnabled.Value || (shared.m_setStatusEffect != null && shared.m_setSize == SetSize);
                yield return $"{(setOk ? "PASS" : "FAIL")} {name}: armor {shared.m_armor}+{shared.m_armorPerLevel}/lvl, set {shared.m_setName} x{shared.m_setSize} -> {(shared.m_setStatusEffect != null ? shared.m_setStatusEffect.name : "none")}";

            }

            if (inWorld)
            {
                StatusEffect registered = db.GetStatusEffect(SetEffectName.GetStableHashCode());
                yield return $"{(registered != null ? "PASS" : "FAIL")} set effect {SetEffectName} registered";
            }

            foreach (string name in new[] { TunicPrefab, PantsPrefab })
            {
                GameObject prefab = db.GetItemPrefab(name);
                ItemDrop.ItemData.SharedData shared = prefab?.GetComponent<ItemDrop>()?.m_itemData.m_shared;
                bool dyed = shared?.m_armorMaterial != null && shared.m_armorMaterial.name.EndsWith("_armor");
                yield return $"{(dyed ? "PASS" : "FAIL")} {name}: worn material {(shared?.m_armorMaterial != null ? shared.m_armorMaterial.name : "none")}";
                var worn = prefab?.transform.Find("attach_skin")?.GetComponentsInChildren<SkinnedMeshRenderer>(true)
                    .FirstOrDefault(r => r.enabled && r.name.StartsWith("stormcrest_"));
                bool fitted = worn != null && worn.sharedMaterial != null && worn.sharedMesh != null && worn.sharedMesh.bindposes.Length > 0;
                yield return $"{(fitted ? "PASS" : "FAIL")} {name}: fitted Stormcrest mesh on attach_skin";
            }

            string drops = _drop?.Describe() ?? "not attached";
            bool dropOk = _drop?.Entry != null && _drop.Entry.m_amountMin == _config.DropAmount.Value
                          && drops.Contains($"{LeatherPrefab} x{_config.DropAmount.Value}");
            yield return $"{(dropOk ? "PASS" : "FAIL")} Eikthyr drops: {drops}";
        }
    }

    internal static class EikthyrConfigExtensions
    {
        public static int LeatherCostFor(this EikthyrConfig config, string prefab) =>
            prefab == EikthyrModule.TunicPrefab ? config.Tunic.LeatherCost.Value
            : prefab == EikthyrModule.HoodPrefab ? config.Hood.LeatherCost.Value
            : config.Pants.LeatherCost.Value;
    }
}
