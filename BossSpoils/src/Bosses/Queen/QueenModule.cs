using System;
using System.Collections.Generic;
using System.Linq;
using BepInEx.Configuration;
using BossSpoils.Core;
using Jotunn.Configs;
using Jotunn.Entities;
using Jotunn.Managers;
using UnityEngine;

namespace BossSpoils.Bosses.Queen
{
    /// <summary>
    /// The Queen drops the Poison Fang, a spear with pierce and poison damage that is ready to use
    /// as it drops. It can never be crafted new, only upgraded at the black forge with Carapace
    /// and the Queen's Majestic Carapace.
    /// </summary>
    internal sealed class QueenModule : IBossModule
    {
        public const string SpearPrefab = "SpearPoisonFang";
        public const string SpearToken = "$item_bossspoils_poisonfang";
        public const string ProjectilePrefab = "projectile_bossspoils_poisonfang";

        private const string SpearBase = "SpearCarapace";
        private const string Carapace = "Carapace";
        private const string MajesticCarapace = "QueenDrop";
        private const string Art = "poison_fang";
        private const string MeshPath = "meshes/queen/poison_fang.vmesh";
        private const string IconPath = "icons/queen/poison_fang.png";
        private const string GlowName = "bossspoils_glow";

        /// <summary>Faint sickly green, the colour of the Queen's venom.</summary>
        public static readonly Color VenomGlow = new Color(0.45f, 1f, 0.25f);

        public string BossPrefabName => "SeekerQueen";

        private QueenConfig _config;
        private CustomItem _spear;
        private BossDrop _drop;

        internal QueenConfig Config => _config;

        public void BindConfig(ConfigFile config)
        {
            _config = QueenConfig.Bind(config);
            config.SettingChanged += (_, __) => ApplyConfig();
            SynchronizationManager.OnConfigurationSynchronized += (_, __) => ApplyConfig();
        }

        public void CreateContent()
        {
            CreateSpear();

            _drop = new BossDrop(BossPrefabName, SpearPrefab);
            if (_drop.Attach(_spear.ItemPrefab) && _drop.Entry != null)
            {
                // One spear per kill whatever the world's resource modifier says.
                _drop.Entry.m_dontScale = true;
                _drop.Entry.m_levelMultiplier = false;
            }

            ApplyConfig();
        }

        private void CreateSpear()
        {
            // Upgrade only, like the Crown of Yagluth: a craft cost of 0 and the game's own
            // Recipe.m_noCraftOnlyUpgrade flag keep it off the black forge's craft tab. Jotunn
            // drops a requirement whose amounts are all 0, so the per-level amounts start at
            // least 1 here and ApplyConfig sets the configured values.
            var itemConfig = new ItemConfig
            {
                Name = SpearToken,
                Description = SpearToken + "_description",
                Icons = Icons(IconPath),
                CraftingStation = CraftingStations.BlackForge,
                RepairStation = CraftingStations.BlackForge,
                MinStationLevel = _config.StationLevel.Value,
                Requirements = new[]
                {
                    new RequirementConfig(Carapace, 0, Math.Max(1, _config.CarapacePerUpgrade.Value), true),
                    new RequirementConfig(MajesticCarapace, 0, Math.Max(1, _config.MajesticCarapacePerUpgrade.Value), true),
                },
            };

            // A clone keeps the Carapace Spear's stab and throw (projectile_wolffang), its
            // weight, durability, block and knockback.
            _spear = new CustomItem(SpearPrefab, SpearBase, itemConfig);
            if (_spear.Recipe?.Recipe != null)
            {
                _spear.Recipe.Recipe.m_noCraftOnlyUpgrade = true;
            }

            // The Carapace Spear's mesh child also holds a demister field. Keep it on "attach"
            // before that child is switched off with the vanilla mesh.
            Transform attach = _spear.ItemPrefab.transform.Find("attach");
            bool meshShipped = ModAssets.Exists(MeshPath);
            if (attach != null && meshShipped)
            {
                foreach (ParticleSystemForceField field in attach.GetComponentsInChildren<ParticleSystemForceField>(true)
                             .Where(f => f.GetComponent<Demister>() != null && f.transform.parent != attach).ToList())
                {
                    field.transform.SetParent(attach, true);
                }
            }

            // The spear is modelled in SpearCarapace's attach space: the attach child goes into the
            // hand with no offset, so the same mesh is the held and the ground model.
            bool swapped = ItemVisuals.ReplaceGroundModel(_spear.ItemPrefab, MeshPath, new ModelTextures
            {
                Albedo = $"textures/queen/{Art}_albedo.png",
                Normal = $"textures/queen/{Art}_normal.png",
                Emission = $"textures/queen/{Art}_emission.png",
                EmissionColor = Color.white * 1.6f,
                Glossiness = 0.4f,
            }, meshInAttachSpace: true);

            if (swapped && _config.GlowLight.Value)
            {
                AddGroundGlow(_spear.ItemPrefab);
            }

            if (swapped)
            {
                CreateThrownSpear();
            }

            ItemManager.Instance.AddItem(_spear);
        }

        /// <summary>
        /// The Carapace Spear's throw fires projectile_wolffang, which carries its own Fang Spear
        /// mesh and cannot take the thrown item's look (m_canChangeVisuals is off). The Poison
        /// Fang throws a copy of it that shows the Poison Fang model instead.
        /// </summary>
        private void CreateThrownSpear()
        {
            Attack throwAttack = _spear.ItemDrop.m_itemData.m_shared.m_secondaryAttack;
            GameObject baseProjectile = throwAttack?.m_attackProjectile;
            MeshRenderer model = _spear.ItemPrefab.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r => r.name == ItemVisuals.VisualName);
            if (baseProjectile == null || model == null)
            {
                Log.Warning($"{SpearPrefab}: the thrown spear keeps the vanilla look (no projectile or no model).");
                return;
            }

            GameObject projectile = PrefabManager.Instance.CreateClonedPrefab(ProjectilePrefab, baseProjectile);
            MeshRenderer[] vanilla = projectile.GetComponentsInChildren<MeshRenderer>(true);
            // The root can sit on a layer the camera does not draw; the vanilla model's layer is drawn.
            int layer = vanilla.Length > 0 ? vanilla[0].gameObject.layer : projectile.layer;
            Log.Info($"{ProjectilePrefab}: root layer {LayerMask.LayerToName(projectile.layer)}, model layer {LayerMask.LayerToName(layer)}");
            // The projectile flies along +Z with the point at its front (projectile_wolffang's
            // point is at z +0.146). The model is in the hand's attach space, point towards -Z, so
            // it is turned round and moved back to put its point where the vanilla point is.
            // The vanilla spear object itself takes our mesh: the game shows, hides and moves the
            // projectile's own visual, and a separate new child was never drawn in flight.
            Mesh mesh = model.GetComponent<MeshFilter>().sharedMesh;
            const float vanillaPointZ = 0.146f;
            MeshRenderer visual = vanilla.FirstOrDefault(r => r.GetComponent<MeshFilter>() != null);
            foreach (MeshRenderer renderer in vanilla.Where(r => r != visual))
            {
                renderer.gameObject.SetActive(false);
            }
            if (visual == null)
            {
                var holder = new GameObject(ItemVisuals.VisualName) { layer = layer };
                holder.transform.SetParent(projectile.transform, false);
                holder.AddComponent<MeshFilter>();
                visual = holder.AddComponent<MeshRenderer>();
            }
            visual.gameObject.name = ItemVisuals.VisualName;
            visual.transform.localRotation = Quaternion.Euler(0f, 180f, 0f);
            visual.transform.localPosition = new Vector3(0f, 0f, vanillaPointZ + mesh.bounds.min.z);
            visual.transform.localScale = Vector3.one;
            visual.GetComponent<MeshFilter>().sharedMesh = mesh;
            visual.sharedMaterials = model.sharedMaterials;
            visual.enabled = true;

            PrefabManager.Instance.AddPrefab(new CustomPrefab(projectile, false));
            throwAttack.m_attackProjectile = projectile;
        }

        /// <summary>
        /// The light hangs off the item's root, not off the model inside "attach", because the
        /// hand holds a copy of "attach": the spear glows on the ground but not in the hand.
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
            light.color = VenomGlow;
            light.range = 1.8f;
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
            if (_spear == null)
            {
                return;
            }

            try
            {
                _drop?.Apply(_config.DropEnabled.Value, _config.DropAmount.Value, _config.DropChance.Value, _config.DropOnePerPlayer.Value);

                ItemDrop.ItemData.SharedData shared = _spear.ItemDrop.m_itemData.m_shared;
                shared.m_damages.m_pierce = _config.Pierce.Value;
                shared.m_damagesPerLevel.m_pierce = _config.PiercePerLevel.Value;
                shared.m_damages.m_poison = _config.Poison.Value;
                shared.m_damagesPerLevel.m_poison = _config.PoisonPerLevel.Value;
                shared.m_maxQuality = _config.MaxQuality.Value;

                Recipe recipe = _spear.Recipe?.Recipe;
                if (recipe == null)
                {
                    return;
                }

                recipe.m_noCraftOnlyUpgrade = true;
                // A disabled recipe is not offered for upgrades, but ObjectDB.GetRecipe still finds
                // it, so the spear can be repaired at the black forge either way.
                recipe.m_enabled = _config.UpgradesEnabled.Value && _config.MaxQuality.Value > 1;
                recipe.m_minStationLevel = _config.StationLevel.Value;
                foreach (global::Piece.Requirement requirement in recipe.m_resources ?? Array.Empty<global::Piece.Requirement>())
                {
                    switch (ResourceName(requirement))
                    {
                        case Carapace:
                            requirement.m_amount = 0;
                            requirement.m_amountPerLevel = _config.CarapacePerUpgrade.Value;
                            break;
                        case MajesticCarapace:
                            requirement.m_amount = 0;
                            requirement.m_amountPerLevel = _config.MajesticCarapacePerUpgrade.Value;
                            break;
                    }
                }
            }
            catch (Exception ex)
            {
                Log.Error($"Could not apply Queen settings: {ex}");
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

            GameObject prefab = db.GetItemPrefab(SpearPrefab);
            ItemDrop drop = prefab != null ? prefab.GetComponent<ItemDrop>() : null;
            if (drop == null)
            {
                yield return $"FAIL {SpearPrefab} is not in ObjectDB";
                yield break;
            }

            ItemDrop.ItemData.SharedData shared = drop.m_itemData.m_shared;
            string displayName = Localization.instance != null ? Localization.instance.Localize(shared.m_name) : shared.m_name;
            bool translated = !displayName.StartsWith("$") && !displayName.StartsWith("[");
            yield return $"{(translated ? "PASS" : "FAIL")} {SpearPrefab} is in ObjectDB as \"{displayName}\"";

            bool thrown = shared.m_secondaryAttack != null && shared.m_secondaryAttack.m_attackType == Attack.AttackType.Projectile
                          && shared.m_secondaryAttack.m_attackProjectile != null;
            bool statsOk = shared.m_skillType == Skills.SkillType.Spears && thrown
                           && Mathf.Approximately(shared.m_damages.m_pierce, _config.Pierce.Value)
                           && Mathf.Approximately(shared.m_damages.m_poison, _config.Poison.Value)
                           && Mathf.Approximately(shared.m_damagesPerLevel.m_pierce, _config.PiercePerLevel.Value)
                           && Mathf.Approximately(shared.m_damagesPerLevel.m_poison, _config.PoisonPerLevel.Value)
                           && shared.m_maxQuality == _config.MaxQuality.Value;
            yield return $"{(statsOk ? "PASS" : "FAIL")} {SpearPrefab}: {shared.m_skillType}, pierce {shared.m_damages.m_pierce}+{shared.m_damagesPerLevel.m_pierce}/lvl, poison {shared.m_damages.m_poison}+{shared.m_damagesPerLevel.m_poison}/lvl, durability {shared.m_maxDurability}+{shared.m_durabilityPerLevel}/lvl, weight {shared.m_weight}, block {shared.m_blockPower}, max quality {shared.m_maxQuality}, attacks {shared.m_attack?.m_attackAnimation}/{shared.m_secondaryAttack?.m_attackAnimation} (throws {shared.m_secondaryAttack?.m_attackProjectile?.name ?? "nothing"})";

            bool hasIcon = shared.m_icons != null && shared.m_icons.Length > 0 && shared.m_icons[0] != null;
            bool customIcon = hasIcon && shared.m_icons[0].name.StartsWith(Art);
            yield return ModAssets.Exists(IconPath)
                ? $"{(customIcon ? "PASS" : "FAIL")} {SpearPrefab} icon: {(hasIcon ? shared.m_icons[0].name : "none")}"
                : $"SKIP {SpearPrefab} icon ({IconPath} is not in Assets yet)";

            if (!ModAssets.Exists(MeshPath))
            {
                yield return $"SKIP {SpearPrefab} model ({MeshPath} is not in Assets yet)";
            }
            else
            {
                MeshRenderer visual = prefab.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r => r.name == ItemVisuals.VisualName);
                bool inAttach = visual != null && visual.transform.parent != null && visual.transform.parent.name == "attach";
                yield return $"{(inAttach ? "PASS" : "FAIL")} {SpearPrefab} model is the Blender model, inside \"attach\" so it is also the held model";

                Material material = visual != null ? visual.sharedMaterial : null;
                bool opaque = material != null && material.renderQueue < 3000 && !material.shader.name.Contains("Particle");
                yield return $"{(opaque ? "PASS" : "FAIL")} {SpearPrefab} model uses an opaque lit shader ({(material != null ? material.shader.name : "none")})";

                Light glow = prefab.GetComponentsInChildren<Light>(true).FirstOrDefault(l => l.name == GlowName);
                bool glowOk = !_config.GlowLight.Value || (glow != null && glow.transform.parent == prefab.transform);
                yield return $"{(glowOk ? "PASS" : "FAIL")} {SpearPrefab} ground glow: {(glow != null ? $"{glow.color} on the root, not on the held model" : "none")}";

                GameObject thrownPrefab = shared.m_secondaryAttack?.m_attackProjectile;
                bool thrownOk = thrownPrefab != null && thrownPrefab.name == ProjectilePrefab
                                && thrownPrefab.GetComponentsInChildren<MeshRenderer>(false).All(r => r.name == ItemVisuals.VisualName)
                                && thrownPrefab.GetComponentsInChildren<MeshRenderer>(false).Any();
                yield return $"{(thrownOk ? "PASS" : "FAIL")} {SpearPrefab} throws {(thrownPrefab != null ? thrownPrefab.name : "nothing")}, which shows the Poison Fang model";

                Transform attach = prefab.transform.Find("attach");
                bool demister = attach != null && attach.GetComponentsInChildren<Demister>(false).Any();
                yield return $"{(demister ? "PASS" : "FAIL")} {SpearPrefab} keeps the Carapace Spear's demister on the held model";
            }

            if (!inWorld)
            {
                yield return "SKIP Poison Fang recipe (checked once a world is loaded)";
            }
            else
            {
                Recipe recipe = db.m_recipes.FirstOrDefault(r => r != null && r.m_item != null && r.m_item.name == SpearPrefab);
                if (recipe == null)
                {
                    yield return $"FAIL no recipe for {SpearPrefab}";
                }
                else
                {
                    string station = recipe.m_craftingStation != null ? recipe.m_craftingStation.m_name : "none";
                    string resources = string.Join(", ", recipe.m_resources.Select(r =>
                        $"{(r.m_resItem != null ? r.m_resItem.name : "null")} {r.m_amount}(+{r.m_amountPerLevel}/lvl)"));
                    bool enabledOk = recipe.m_enabled == (_config.UpgradesEnabled.Value && _config.MaxQuality.Value > 1);
                    bool costOk = recipe.m_resources.All(r => r.m_amount == 0)
                                  && PerLevel(recipe, Carapace) == _config.CarapacePerUpgrade.Value
                                  && PerLevel(recipe, MajesticCarapace) == _config.MajesticCarapacePerUpgrade.Value;
                    bool resolved = recipe.m_resources.All(r => r.m_resItem != null && !r.m_resItem.name.StartsWith("JVLmock_"));
                    bool ok = recipe.m_noCraftOnlyUpgrade && station == "$piece_blackforge" && enabledOk && costOk && resolved
                              && recipe.m_minStationLevel == _config.StationLevel.Value;
                    yield return $"{(ok ? "PASS" : "FAIL")} recipe {SpearPrefab}: upgrade only {recipe.m_noCraftOnlyUpgrade}, enabled {recipe.m_enabled}, station {station} lvl {recipe.m_minStationLevel}, needs {resources}";
                }
            }

            string drops = _drop?.Describe() ?? "not attached";
            bool dropOk = _drop?.Entry != null && _drop.Entry.m_dontScale
                          && _drop.Entry.m_amountMin == (_config.DropEnabled.Value ? _config.DropAmount.Value : 0)
                          && drops.Contains($"{SpearPrefab} x{_config.DropAmount.Value}");
            yield return $"{(dropOk ? "PASS" : "FAIL")} the Queen drops: {drops}";
        }

        private static int PerLevel(Recipe recipe, string prefab) =>
            recipe.m_resources.FirstOrDefault(r => r.m_resItem != null && r.m_resItem.name == prefab)?.m_amountPerLevel ?? -1;
    }
}
