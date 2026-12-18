using System;
using System.Collections.Generic;
using System.Linq;
using BepInEx.Configuration;
using BossSpoils.Core;
using Jotunn.Configs;
using Jotunn.Entities;
using Jotunn.Managers;
using UnityEngine;

namespace BossSpoils.Bosses.Moder
{
    /// <summary>
    /// Moder drops Dragon Leather, which is forged with Silver and Wolf Pelts into the
    /// Dragon Tunic, Trousers and Helmet. Wearing all three grants Dragon's Tide.
    /// </summary>
    internal sealed class ModerModule : IBossModule
    {
        public const string LeatherPrefab = "DragonLeather";
        public const string TunicPrefab = "ArmorDragonChest";
        public const string TrousersPrefab = "ArmorDragonLegs";
        public const string HelmetPrefab = "HelmetDragon";
        public const string SetName = "BossSpoils_Dragon";
        public const string SetEffectName = "SE_BossSpoils_DragonsTide";

        private const string LeatherBase = "WolfPelt";
        private const string TunicBase = "ArmorLeatherChest";
        private const string TrousersBase = "ArmorLeatherLegs";
        private const string HelmetBase = "HelmetDrake";
        private const string Silver = "Silver";
        private const string WolfPelt = "WolfPelt";

        /// <summary>Faint icy blue, the colour of Moder's frost breath.</summary>
        public static readonly Color IceGlow = new Color(0.55f, 0.85f, 1f);

        /// <summary>Re-dye for the worn tunic and trousers: pale frost-blue scale leather.</summary>
        public static readonly DyePalette DragonDye = new DyePalette
        {
            Shadow = new Color(0.05f, 0.07f, 0.11f),
            Base = new Color(0.36f, 0.46f, 0.58f),
            Highlight = new Color(0.82f, 0.92f, 1f),
            Strength = 1f,
        };

        /// <summary>Prefab, its config, and the file name of its art (icons, meshes, textures).</summary>
        private sealed class Piece
        {
            public string Prefab;
            public string Art;
            public string Overlay;
            public DragonPieceConfig Config;
            public CustomItem Item;
        }

        public string BossPrefabName => "Dragon";

        private ModerConfig _config;
        private CustomItem _leather;
        private List<Piece> _pieces = new List<Piece>();
        private SE_Stats _setEffect;
        private BossDrop _drop;

        internal ModerConfig Config => _config;

        public void BindConfig(ConfigFile config)
        {
            _config = ModerConfig.Bind(config);
            config.SettingChanged += (_, __) => ApplyConfig();
            SynchronizationManager.OnConfigurationSynchronized += (_, __) => ApplyConfig();
        }

        public void CreateContent()
        {
            CreateLeather();
            _setEffect = CreateSetEffect();

            _pieces = new List<Piece>
            {
                new Piece { Prefab = TunicPrefab, Art = "dragon_tunic", Overlay = "tunic", Config = _config.Tunic },
                new Piece { Prefab = TrousersPrefab, Art = "dragon_pants", Overlay = "pants", Config = _config.Trousers },
                new Piece { Prefab = HelmetPrefab, Art = "dragon_helmet", Config = _config.Helmet },
            };
            foreach (Piece piece in _pieces)
            {
                piece.Item = CreatePiece(piece);
            }

            _drop = new BossDrop(BossPrefabName, LeatherPrefab);
            _drop.Attach(_leather.ItemPrefab);

            ApplyConfig();
        }

        private void CreateLeather()
        {
            var itemConfig = new ItemConfig
            {
                Name = "$item_bossspoils_dragonleather",
                Description = "$item_bossspoils_dragonleather_description",
                Icons = Icons("icons/moder/dragon_leather.png"),
            };

            _leather = new CustomItem(LeatherPrefab, LeatherBase, itemConfig);
            ItemDrop.ItemData.SharedData shared = _leather.ItemDrop.m_itemData.m_shared;
            shared.m_itemType = ItemDrop.ItemData.ItemType.Material;
            shared.m_maxStackSize = 50;
            shared.m_weight = 1f;
            shared.m_teleportable = true;

            bool swapped = ItemVisuals.ReplaceGroundModel(_leather.ItemPrefab, "meshes/moder/dragon_leather.vmesh", Textures("dragon_leather", 2f, 0.2f));
            if (swapped && _config.GlowLight.Value)
            {
                ItemVisuals.AddGlow(_leather.ItemPrefab, IceGlow, 1.5f, 0.6f);
            }

            ItemManager.Instance.AddItem(_leather);
        }

        private CustomItem CreatePiece(Piece piece)
        {
            DragonPieceConfig cfg = piece.Config;
            var itemConfig = new ItemConfig
            {
                Name = $"$item_bossspoils_{piece.Art.Replace("_", string.Empty)}",
                Description = $"$item_bossspoils_{piece.Art.Replace("_", string.Empty)}_description",
                Icons = Icons($"icons/moder/{piece.Art}.png"),
                CraftingStation = CraftingStations.Forge,
                RepairStation = CraftingStations.Forge,
                MinStationLevel = cfg.StationLevel.Value,
                Requirements = new[]
                {
                    new RequirementConfig(LeatherPrefab, cfg.LeatherCost.Value, cfg.LeatherPerUpgrade.Value, true),
                    new RequirementConfig(Silver, cfg.SilverCost.Value, cfg.SilverPerUpgrade.Value, true),
                    new RequirementConfig(WolfPelt, cfg.WolfPeltCost.Value, 0, true),
                },
            };

            string basePrefab = piece.Prefab == TunicPrefab ? TunicBase : piece.Prefab == TrousersPrefab ? TrousersBase : HelmetBase;
            var item = new CustomItem(piece.Prefab, basePrefab, itemConfig);

            if (piece.Overlay != null)
            {
                // Painted leather covers the joints beneath the skinned scales.
                string overlay = $"textures/moder/{piece.Overlay}_body_overlay.png";
                ArmorDye.Apply(item.ItemDrop, DragonDye, "dragon",
                    ModAssets.Exists(overlay) ? ModAssets.LoadTexture(overlay) : null);
                if (ItemVisuals.ReplaceGroundModel(item.ItemPrefab, $"meshes/moder/{piece.Art}.vmesh", Textures(piece.Art, 1.6f, 0.2f)))
                {
                    ItemVisuals.AttachArmor(item.ItemPrefab, $"meshes/moder/{piece.Art}_worn.vmesh", "rimefang_" + piece.Overlay);
                }
            }
            else
            {
                // A helmet is worn the way a weapon is held: VisEquipment copies the "attach" child
                // onto the head joint (Head/Helmet_attach) with no offset. The model is made in
                // HelmetDrake's attach space, so the same mesh is the worn and the ground model.
                ItemVisuals.ReplaceGroundModel(item.ItemPrefab, $"meshes/moder/{piece.Art}.vmesh", Textures(piece.Art, 1.6f, 0.3f), meshInAttachSpace: true);
            }

            ItemManager.Instance.AddItem(item);
            return item;
        }

        private static ModelTextures Textures(string art, float emission, float glossiness) => new ModelTextures
        {
            Albedo = $"textures/moder/{art}_albedo.png",
            AlbedoFilter = FilterMode.Point,
            Normal = $"textures/moder/{art}_normal.png",
            Emission = $"textures/moder/{art}_emission.png",
            EmissionColor = Color.white * emission,
            Glossiness = glossiness,
        };

        private SE_Stats CreateSetEffect()
        {
            SE_Stats effect = ScriptableObject.CreateInstance<SE_Stats>();
            effect.name = SetEffectName;
            effect.m_name = "$se_bossspoils_dragonstide";
            effect.m_tooltip = "$se_bossspoils_dragonstide_tooltip";
            effect.m_startMessage = "$se_bossspoils_dragonstide_start";
            effect.m_startMessageType = MessageHud.MessageType.TopLeft;
            effect.m_icon = ModAssets.LoadSprite("icons/moder/dragons_tide.png")
                            ?? ModAssets.LoadSprite("icons/moder/dragon_leather.png");

            ItemManager.Instance.AddStatusEffect(new CustomStatusEffect(effect, false));
            return effect;
        }

        /// <summary>
        /// Pushes the current config onto the live prefabs, recipes, set effect and drop table.
        /// Runs at start, on local edits and when a server sends its settings.
        /// </summary>
        private void ApplyConfig()
        {
            if (_pieces.Count == 0 || _pieces.Any(p => p.Item == null))
            {
                return;
            }

            try
            {
                _drop?.Apply(_config.DropEnabled.Value, _config.DropAmount.Value, _config.DropChance.Value, _config.DropOnePerPlayer.Value);

                // SE_Stats in this game version (checked in assembly_valheim):
                //  m_speedModifier            SEMan.ApplyStatusEffectSpeedMods: speed += base * mod
                //  m_percentigeDamageModifiers SEMan.ModifyAttack from Attack.DoMeleeAttack and projectile
                //                              and area attacks: damage *= 1 + mod, every skill
                //  m_attackStaminaUseModifier  Attack.GetAttackStamina: stamina += base * mod
                _setEffect.m_speedModifier = _config.SetSpeedBonus.Value;
                _setEffect.m_percentigeDamageModifiers = new HitData.DamageTypes
                {
                    m_slash = _config.SetSlashBonus.Value,
                    m_pierce = _config.SetPierceBonus.Value,
                };
                _setEffect.m_attackStaminaUseModifier = -_config.SetAttackStaminaReduction.Value;

                bool setOn = _config.SetBonusEnabled.Value;
                foreach (Piece piece in _pieces)
                {
                    ApplyPiece(piece.Item, piece.Config);
                    ItemDrop.ItemData.SharedData shared = piece.Item.ItemDrop.m_itemData.m_shared;
                    shared.m_setName = setOn ? SetName : string.Empty;
                    shared.m_setSize = setOn ? _pieces.Count : 0;
                    shared.m_setStatusEffect = setOn ? _setEffect : null;
                    shared.m_equipStatusEffect = null;
                    shared.m_damageModifiers = new List<HitData.DamageModPair>();
                }
            }
            catch (Exception ex)
            {
                Log.Error($"Could not apply Moder settings: {ex}");
            }
        }

        private static void ApplyPiece(CustomItem item, DragonPieceConfig cfg)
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
            foreach (global::Piece.Requirement requirement in recipe.m_resources ?? Array.Empty<global::Piece.Requirement>())
            {
                switch (ResourceName(requirement))
                {
                    case LeatherPrefab:
                        requirement.m_amount = cfg.LeatherCost.Value;
                        requirement.m_amountPerLevel = cfg.LeatherPerUpgrade.Value;
                        break;
                    case Silver:
                        requirement.m_amount = cfg.SilverCost.Value;
                        requirement.m_amountPerLevel = cfg.SilverPerUpgrade.Value;
                        break;
                    case WolfPelt:
                        requirement.m_amount = cfg.WolfPeltCost.Value;
                        requirement.m_amountPerLevel = 0;
                        break;
                }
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

        internal DragonPieceConfig ConfigFor(string prefab) =>
            prefab == TunicPrefab ? _config.Tunic : prefab == TrousersPrefab ? _config.Trousers : _config.Helmet;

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
            var art = new Dictionary<string, string>
            {
                { LeatherPrefab, "dragon_leather" }, { TunicPrefab, "dragon_tunic" },
                { TrousersPrefab, "dragon_pants" }, { HelmetPrefab, "dragon_helmet" },
            };
            foreach (string name in art.Keys)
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
                yield return ModAssets.Exists($"icons/moder/{art[name]}.png")
                    ? $"{(customIcon ? "PASS" : "FAIL")} {name} icon: {(hasIcon ? shared.m_icons[0].name : "none")}"
                    : $"SKIP {name} icon (icons/moder/{art[name]}.png is not in Assets yet)";

                if (!ModAssets.Exists($"meshes/moder/{art[name]}.vmesh"))
                {
                    yield return $"SKIP {name} ground model (meshes/moder/{art[name]}.vmesh is not in Assets yet)";
                    continue;
                }

                MeshRenderer visual = prefab.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r => r.name == ItemVisuals.VisualName);
                yield return $"{(visual != null ? "PASS" : "FAIL")} {name} ground model is the Blender model";

                Material groundMaterial = visual != null ? visual.sharedMaterial : null;
                bool opaque = groundMaterial != null && groundMaterial.renderQueue < 3000 && !groundMaterial.shader.name.Contains("Particle");
                yield return $"{(opaque ? "PASS" : "FAIL")} {name} ground model uses an opaque lit shader ({(groundMaterial != null ? groundMaterial.shader.name : "none")})";
            }

            foreach (string name in new[] { TunicPrefab, TrousersPrefab, HelmetPrefab })
            {
                ItemDrop.ItemData.SharedData shared = db.GetItemPrefab(name)?.GetComponent<ItemDrop>()?.m_itemData.m_shared;
                if (shared == null)
                {
                    continue;
                }

                DragonPieceConfig cfg = ConfigFor(name);
                bool setOk = !_config.SetBonusEnabled.Value || (shared.m_setStatusEffect != null && shared.m_setSize == 3 && shared.m_setName == SetName);
                bool statsOk = Mathf.Approximately(shared.m_armor, cfg.Armor.Value) && shared.m_equipStatusEffect == null;
                yield return $"{(setOk && statsOk ? "PASS" : "FAIL")} {name}: armor {shared.m_armor}+{shared.m_armorPerLevel}/lvl, durability {shared.m_maxDurability}+{shared.m_durabilityPerLevel}/lvl, weight {shared.m_weight}, set {shared.m_setName} x{shared.m_setSize} -> {(shared.m_setStatusEffect != null ? shared.m_setStatusEffect.name : "none")}, own effect {(shared.m_equipStatusEffect != null ? shared.m_equipStatusEffect.name : "none")}";

                if (name != HelmetPrefab)
                {
                    bool dyed = shared.m_armorMaterial != null && shared.m_armorMaterial.name.EndsWith("_armor");
                    var worn = db.GetItemPrefab(name).transform.Find("attach_skin")?.GetComponentsInChildren<SkinnedMeshRenderer>(true)
                        .FirstOrDefault(r => r.enabled && r.name == (name == TunicPrefab ? "rimefang_tunic" : "rimefang_pants"));
                    bool fitted = worn?.sharedMaterial != null && worn.sharedMesh != null && worn.sharedMesh.bindposes.Length > 0;
                    yield return $"{(fitted ? "PASS" : "FAIL")} {name}: fitted Rimefang mesh on attach_skin";
                    yield return $"{(dyed ? "PASS" : "FAIL")} {name}: worn material {(shared.m_armorMaterial != null ? shared.m_armorMaterial.name : "none")}";
                }
            }

            bool statsSet = _setEffect != null
                            && Mathf.Approximately(_setEffect.m_speedModifier, _config.SetSpeedBonus.Value)
                            && Mathf.Approximately(_setEffect.m_percentigeDamageModifiers.m_slash, _config.SetSlashBonus.Value)
                            && Mathf.Approximately(_setEffect.m_percentigeDamageModifiers.m_pierce, _config.SetPierceBonus.Value)
                            && Mathf.Approximately(_setEffect.m_attackStaminaUseModifier, -_config.SetAttackStaminaReduction.Value);
            yield return $"{(statsSet ? "PASS" : "FAIL")} {SetEffectName}: speed {_setEffect?.m_speedModifier:+0.##}, slash {_setEffect?.m_percentigeDamageModifiers.m_slash:+0.##}, pierce {_setEffect?.m_percentigeDamageModifiers.m_pierce:+0.##}, attack stamina {_setEffect?.m_attackStaminaUseModifier:+0.##;-0.##}";

            if (!inWorld)
            {
                yield return "SKIP recipes and set effect registration (checked once a world is loaded)";
            }
            else
            {
                StatusEffect registered = db.GetStatusEffect(SetEffectName.GetStableHashCode());
                yield return $"{(registered != null ? "PASS" : "FAIL")} set effect {SetEffectName} registered";

                foreach (string name in new[] { TunicPrefab, TrousersPrefab, HelmetPrefab })
                {
                    Recipe recipe = db.m_recipes.FirstOrDefault(r => r != null && r.m_item != null && r.m_item.name == name);
                    if (recipe == null)
                    {
                        yield return $"FAIL no recipe for {name}";
                        continue;
                    }

                    DragonPieceConfig cfg = ConfigFor(name);
                    string station = recipe.m_craftingStation != null ? recipe.m_craftingStation.m_name : "none";
                    string resources = string.Join(", ", recipe.m_resources.Select(r =>
                        $"{(r.m_resItem != null ? r.m_resItem.name : "null")} {r.m_amount}(+{r.m_amountPerLevel}/lvl)"));
                    bool stationOk = station == "$piece_forge" && recipe.m_minStationLevel == cfg.StationLevel.Value;
                    bool amountsOk = Needs(recipe, LeatherPrefab, cfg.LeatherCost.Value)
                                     && Needs(recipe, Silver, cfg.SilverCost.Value)
                                     && Needs(recipe, WolfPelt, cfg.WolfPeltCost.Value);
                    bool resolved = recipe.m_resources.All(r => r.m_resItem != null && !r.m_resItem.name.StartsWith("JVLmock_"));
                    yield return $"{(stationOk && amountsOk && resolved ? "PASS" : "FAIL")} recipe {name}: station {station} lvl {recipe.m_minStationLevel}, needs {resources}";
                }
            }

            string drops = _drop?.Describe() ?? "not attached";
            bool dropOk = _drop?.Entry != null && _drop.Entry.m_amountMin == _config.DropAmount.Value
                          && drops.Contains($"{LeatherPrefab} x{_config.DropAmount.Value}");
            yield return $"{(dropOk ? "PASS" : "FAIL")} Moder drops: {drops}";
        }

        private static bool Needs(Recipe recipe, string prefab, int amount) =>
            recipe.m_resources.Any(r => r.m_resItem != null && r.m_resItem.name == prefab && r.m_amount == amount);
    }
}
