using System;
using System.Collections.Generic;
using System.Linq;
using BepInEx.Configuration;
using BossSpoils.Core;
using Jotunn.Configs;
using Jotunn.Entities;
using Jotunn.Managers;
using UnityEngine;

namespace BossSpoils.Bosses.Fader
{
    /// <summary>
    /// Fader drops the Emerald Flame Staff, a Staff of Embers whose green fireballs burn and
    /// poison. It can never be crafted new, only upgraded at the galdr table with Flametal and
    /// Fader's own drop.
    /// </summary>
    internal sealed class FaderModule : IBossModule
    {
        public const string StaffPrefab = "StaffEmeraldFlame";
        public const string StaffToken = "$item_bossspoils_emeraldflamestaff";
        public const string ProjectilePrefab = "projectile_bossspoils_emeraldflame";

        private const string StaffBase = "StaffFireball";
        private const string Flametal = "FlametalNew";
        private const string FaderDrop = "FaderDrop";
        private const string Art = "emerald_flame_staff";
        private const string MeshPath = "meshes/fader/emerald_flame_staff.vmesh";
        private const string IconPath = "icons/fader/emerald_flame_staff.png";
        private const string GlowName = "bossspoils_glow";
        private const string CloneSuffix = "_bossspoils_emerald";

        /// <summary>Centre of the emerald flame between Cindermaw's horns in attach space.</summary>
        internal static readonly Vector3 FlameCentre = new Vector3(0f, 0f, 0.91f);

        /// <summary>Green of the flames, fireball and lights.</summary>
        public static readonly Color FlameGreen = new Color(0.2f, 1f, 0.45f);

        /// <summary>Green light of the staff lying on the ground.</summary>
        public static readonly Color EmeraldGlow = new Color(0.25f, 1f, 0.45f);

        public string BossPrefabName => "Fader";

        private FaderConfig _config;
        private CustomItem _staff;
        private BossDrop _drop;
        private readonly Dictionary<GameObject, GameObject> _tintedEffects = new Dictionary<GameObject, GameObject>();

        internal FaderConfig Config => _config;

        public void BindConfig(ConfigFile config)
        {
            _config = FaderConfig.Bind(config);
            config.SettingChanged += (_, __) => ApplyConfig();
            SynchronizationManager.OnConfigurationSynchronized += (_, __) => ApplyConfig();
        }

        public void CreateContent()
        {
            CreateStaff();

            _drop = new BossDrop(BossPrefabName, StaffPrefab);
            if (_drop.Attach(_staff.ItemPrefab) && _drop.Entry != null)
            {
                // One staff per kill whatever the world's resource modifier says.
                _drop.Entry.m_dontScale = true;
                _drop.Entry.m_levelMultiplier = false;
            }

            ApplyConfig();
        }

        private void CreateStaff()
        {
            // Upgrade only, like the Poison Fang: a craft cost of 0 and Recipe.m_noCraftOnlyUpgrade
            // keep it off the craft tab. Jotunn drops a requirement whose amounts are all 0, so the
            // per-level amounts start at least 1 here and ApplyConfig sets the configured values.
            var itemConfig = new ItemConfig
            {
                Name = StaffToken,
                Description = StaffToken + "_description",
                Icons = Icons(IconPath),
                CraftingStation = CraftingStations.GaldrTable,
                RepairStation = CraftingStations.GaldrTable,
                MinStationLevel = _config.StationLevel.Value,
                Requirements = new[]
                {
                    new RequirementConfig(Flametal, 0, Math.Max(1, _config.FlametalPerUpgrade.Value), true),
                    new RequirementConfig(FaderDrop, 0, Math.Max(1, _config.FaderDropPerUpgrade.Value), true),
                },
            };

            // A clone keeps the Staff of Embers' fireball cast, its secondary bash, weight and durability.
            _staff = new CustomItem(StaffPrefab, StaffBase, itemConfig);
            if (_staff.Recipe?.Recipe != null)
            {
                _staff.Recipe.Recipe.m_noCraftOnlyUpgrade = true;
            }

            GameObject prefab = _staff.ItemPrefab;
            Transform attach = prefab.transform.Find("attach");
            bool meshShipped = ModAssets.Exists(MeshPath);

            // The head light, flare and embers hang under the vanilla mesh child, which is
            // switched off with the vanilla model. Keep them on "attach" first.
            if (attach != null && meshShipped)
            {
                foreach (Transform effects in attach.GetComponentsInChildren<Transform>(true)
                             .Where(t => t.name == "effects" && t.parent != attach && t.parent.GetComponent<MeshRenderer>() != null).ToList())
                {
                    effects.SetParent(attach, true);
                }
            }

            // The staff is modelled in StaffFireball's attach space: the same mesh is the held
            // and the ground model.
            bool swapped = ItemVisuals.ReplaceGroundModel(prefab, MeshPath, new ModelTextures
            {
                Albedo = $"textures/fader/{Art}_albedo.png",
                AlbedoFilter = FilterMode.Point,
                Normal = $"textures/fader/{Art}_normal.png",
                Emission = $"textures/fader/{Art}_emission.png",
                // Preserve contrast between the flame facets and the skull's inset eyes.
                EmissionColor = new Color(0.72f, 0.9f, 0.76f),
                Glossiness = 0.45f,
            }, meshInAttachSpace: true);

            // Keep the flames, embers and light between the horns.
            if (attach != null)
            {
                foreach (Transform effect in attach.GetComponentsInChildren<Transform>(true)
                             .Where(t => (t.GetComponent<ParticleSystem>() != null || t.GetComponent<Light>() != null)
                                         && !IsUpgraderGlow(attach, t)).ToList())
                {
                    if (swapped)
                    {
                        effect.position = attach.TransformPoint(FlameCentre);
                    }
                    Tint(effect.gameObject, false);
                    // Green reads far brighter than the vanilla orange: dim the held light so it
                    // does not wash the player green.
                    if (effect.GetComponent<Light>() is Light headLight)
                    {
                        headLight.intensity *= 0.16f;
                        headLight.range *= 0.45f;
                    }
                    // The head flames are additive and green reads brighter: smaller and fainter.
                    foreach (ParticleSystem flame in effect.GetComponents<ParticleSystem>())
                    {
                        ParticleSystem.MainModule main = flame.main;
                        main.startSizeMultiplier *= 0.54f;
                        main.startColor = Faded(main.startColor, 0.38f);
                    }
                }
            }
            // The dropped-item sparkle on the root.
            if (prefab.GetComponent<ParticleSystem>() is ParticleSystem sparkle)
            {
                TintParticles(sparkle);
            }

            if (swapped && _config.GlowLight.Value)
            {
                AddGroundGlow(prefab);
            }

            ItemDrop.ItemData.SharedData shared = _staff.ItemDrop.m_itemData.m_shared;
            CreateFireball(shared.m_attack);
            if (shared.m_attack != null)
            {
                TintEffectList(shared.m_attack.m_startEffect);
                TintEffectList(shared.m_attack.m_triggerEffect);
                TintEffectList(shared.m_attack.m_hitEffect);
            }

            ItemManager.Instance.AddItem(_staff);
        }

        private static bool IsUpgraderGlow(Transform attach, Transform t)
        {
            for (Transform p = t; p != null && p != attach; p = p.parent)
            {
                if (p.name == "UpgraderGlow")
                {
                    return true;
                }
            }
            return false;
        }

        /// <summary>
        /// The Staff of Embers fires staff_fireball_projectile. The Emerald Flame Staff fires a green
        /// copy of it, with green copies of its explosion. The projectile copies the staff's
        /// damage when it is fired (Projectile.Setup), so the damage numbers live on the staff.
        /// </summary>
        private void CreateFireball(Attack attack)
        {
            GameObject baseProjectile = attack?.m_attackProjectile;
            if (baseProjectile == null)
            {
                Log.Warning($"{StaffPrefab}: the fireball keeps the vanilla look (no projectile).");
                return;
            }

            GameObject projectile = PrefabManager.Instance.CreateClonedPrefab(ProjectilePrefab, baseProjectile);
            Tint(projectile, true);
            if (projectile.GetComponent<Projectile>() is Projectile flight)
            {
                TintEffectList(flight.m_hitEffects);
                TintEffectList(flight.m_hitWaterEffects);
            }
            PrefabManager.Instance.AddPrefab(new CustomPrefab(projectile, false));
            attack.m_attackProjectile = projectile;
        }

        /// <summary>Swaps each effect in the list for a green copy (one copy per vanilla prefab).</summary>
        private void TintEffectList(EffectList list)
        {
            if (list?.m_effectPrefabs == null)
            {
                return;
            }
            foreach (EffectList.EffectData effect in list.m_effectPrefabs)
            {
                if (effect?.m_prefab == null)
                {
                    continue;
                }
                if (!_tintedEffects.TryGetValue(effect.m_prefab, out GameObject green))
                {
                    if (!effect.m_prefab.GetComponentsInChildren<ParticleSystem>(true).Any() && !effect.m_prefab.GetComponentsInChildren<Light>(true).Any())
                    {
                        // A sound or camera shake: nothing to colour.
                        _tintedEffects[effect.m_prefab] = effect.m_prefab;
                        continue;
                    }
                    green = PrefabManager.Instance.CreateClonedPrefab(effect.m_prefab.name + CloneSuffix, effect.m_prefab);
                    Tint(green, true);
                    PrefabManager.Instance.AddPrefab(new CustomPrefab(green, false));
                    _tintedEffects[effect.m_prefab] = green;
                }
                effect.m_prefab = green;
            }
        }

        /// <summary>Turns every particle system, light and plain mesh material under root green.</summary>
        private static void Tint(GameObject root, bool meshes)
        {
            foreach (ParticleSystem ps in root.GetComponentsInChildren<ParticleSystem>(true))
            {
                TintParticles(ps);
            }
            foreach (Light light in root.GetComponentsInChildren<Light>(true))
            {
                light.color = Green(light.color);
            }
            foreach (Renderer renderer in root.GetComponentsInChildren<Renderer>(true))
            {
                if (renderer is ParticleSystemRenderer || renderer is TrailRenderer || renderer is LineRenderer || (meshes && renderer is MeshRenderer))
                {
                    renderer.sharedMaterials = renderer.sharedMaterials.Select(TintMaterial).ToArray();
                }
                if (renderer is TrailRenderer trail)
                {
                    trail.colorGradient = Green(trail.colorGradient);
                }
                if (renderer is LineRenderer line)
                {
                    line.colorGradient = Green(line.colorGradient);
                }
            }
        }

        private static void TintParticles(ParticleSystem ps)
        {
            ParticleSystem.MainModule main = ps.main;
            main.startColor = Green(main.startColor);
            ParticleSystem.ColorOverLifetimeModule overLife = ps.colorOverLifetime;
            if (overLife.enabled)
            {
                overLife.color = Green(overLife.color);
            }
            ParticleSystem.ColorBySpeedModule bySpeed = ps.colorBySpeed;
            if (bySpeed.enabled)
            {
                bySpeed.color = Green(bySpeed.color);
            }
            ParticleSystem.TrailModule trails = ps.trails;
            if (trails.enabled)
            {
                trails.colorOverLifetime = Green(trails.colorOverLifetime);
                trails.colorOverTrail = Green(trails.colorOverTrail);
            }
        }

        private static Material TintMaterial(Material material)
        {
            if (material == null)
            {
                return null;
            }
            var green = new Material(material) { name = material.name + CloneSuffix };
            // Every colour the shader has, not only the common names: some vanilla fire shaders
            // carry their orange in other properties.
            Shader shader = green.shader;
            for (int i = 0; shader != null && i < shader.GetPropertyCount(); i++)
            {
                if (shader.GetPropertyType(i) == UnityEngine.Rendering.ShaderPropertyType.Color)
                {
                    string property = shader.GetPropertyName(i);
                    green.SetColor(property, Green(green.GetColor(property)));
                }
            }
            // An orange texture under a green tint stays brownish; a stronger, purer green pulls
            // it over to green.
            if (green.HasProperty("_MainTex") && green.GetTexture("_MainTex") != null)
            {
                foreach (string property in new[] { "_Color", "_TintColor" })
                {
                    if (green.HasProperty(property))
                    {
                        Color c = green.GetColor(property);
                        green.SetColor(property, new Color(0f, Mathf.Max(c.g, 0.8f), c.b * 0.4f, c.a));
                    }
                }
            }
            return green;
        }

        private static ParticleSystem.MinMaxGradient Faded(ParticleSystem.MinMaxGradient g, float alpha)
        {
            if (g.mode == ParticleSystemGradientMode.Color)
            {
                Color c = g.color;
                return new ParticleSystem.MinMaxGradient(new Color(c.r, c.g, c.b, c.a * alpha));
            }
            if (g.mode == ParticleSystemGradientMode.TwoColors)
            {
                Color a = g.colorMin, b = g.colorMax;
                return new ParticleSystem.MinMaxGradient(new Color(a.r, a.g, a.b, a.a * alpha), new Color(b.r, b.g, b.b, b.a * alpha));
            }
            return g;
        }

        /// <summary>Keeps a colour's brightness and alpha and makes it the flame green.</summary>
        private static Color Green(Color c)
        {
            float v = Mathf.Max(c.r, Mathf.Max(c.g, c.b));
            return new Color(FlameGreen.r * v, FlameGreen.g * v, FlameGreen.b * v, c.a);
        }

        private static Gradient Green(Gradient g)
        {
            if (g == null)
            {
                return null;
            }
            var green = new Gradient { mode = g.mode };
            green.SetKeys(g.colorKeys.Select(k => new GradientColorKey(Green(k.color), k.time)).ToArray(), g.alphaKeys);
            return green;
        }

        private static ParticleSystem.MinMaxGradient Green(ParticleSystem.MinMaxGradient g)
        {
            switch (g.mode)
            {
                case ParticleSystemGradientMode.Color:
                    return new ParticleSystem.MinMaxGradient(Green(g.color));
                case ParticleSystemGradientMode.TwoColors:
                    return new ParticleSystem.MinMaxGradient(Green(g.colorMin), Green(g.colorMax));
                case ParticleSystemGradientMode.Gradient:
                    return new ParticleSystem.MinMaxGradient(Green(g.gradient));
                case ParticleSystemGradientMode.TwoGradients:
                    return new ParticleSystem.MinMaxGradient(Green(g.gradientMin), Green(g.gradientMax));
                case ParticleSystemGradientMode.RandomColor:
                    var random = new ParticleSystem.MinMaxGradient(Green(g.gradient)) { mode = ParticleSystemGradientMode.RandomColor };
                    return random;
                default:
                    return g;
            }
        }

        /// <summary>
        /// The light hangs off the item's root, not off the model inside "attach", so it only
        /// shows while the staff lies on the ground.
        /// </summary>
        private static void AddGroundGlow(GameObject prefab)
        {
            Transform attach = prefab.transform.Find("attach");
            Vector3 flame = attach != null ? prefab.transform.InverseTransformPoint(attach.TransformPoint(FlameCentre)) : Vector3.zero;

            var lightObject = new GameObject(GlowName);
            lightObject.layer = prefab.layer;
            lightObject.transform.SetParent(prefab.transform, false);
            lightObject.transform.localPosition = flame + new Vector3(0f, 0.15f, 0f);

            var light = lightObject.AddComponent<Light>();
            light.type = LightType.Point;
            light.color = EmeraldGlow;
            light.range = 2f;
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
            if (_staff == null)
            {
                return;
            }

            try
            {
                _drop?.Apply(_config.DropEnabled.Value, _config.DropAmount.Value, _config.DropChance.Value, _config.DropOnePerPlayer.Value);

                ItemDrop.ItemData.SharedData shared = _staff.ItemDrop.m_itemData.m_shared;
                // Fire and poison only: the Staff of Embers' 120 blunt is dropped.
                shared.m_damages.m_blunt = 0f;
                shared.m_damagesPerLevel.m_blunt = 0f;
                shared.m_damages.m_fire = _config.Fire.Value;
                shared.m_damagesPerLevel.m_fire = _config.FirePerLevel.Value;
                shared.m_damages.m_poison = _config.Poison.Value;
                shared.m_damagesPerLevel.m_poison = _config.PoisonPerLevel.Value;
                shared.m_maxQuality = _config.MaxQuality.Value;
                if (shared.m_attack != null)
                {
                    shared.m_attack.m_attackEitr = _config.Eitr.Value;
                }

                Recipe recipe = _staff.Recipe?.Recipe;
                if (recipe == null)
                {
                    return;
                }

                recipe.m_noCraftOnlyUpgrade = true;
                // A disabled recipe is not offered for upgrades, but ObjectDB.GetRecipe still finds
                // it, so the staff can be repaired at the galdr table either way.
                recipe.m_enabled = _config.UpgradesEnabled.Value && _config.MaxQuality.Value > 1;
                recipe.m_minStationLevel = _config.StationLevel.Value;
                foreach (global::Piece.Requirement requirement in recipe.m_resources ?? Array.Empty<global::Piece.Requirement>())
                {
                    switch (ResourceName(requirement))
                    {
                        case Flametal:
                            requirement.m_amount = 0;
                            requirement.m_amountPerLevel = _config.FlametalPerUpgrade.Value;
                            break;
                        case FaderDrop:
                            requirement.m_amount = 0;
                            requirement.m_amountPerLevel = _config.FaderDropPerUpgrade.Value;
                            break;
                    }
                }
            }
            catch (Exception ex)
            {
                Log.Error($"Could not apply Fader settings: {ex}");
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

            GameObject prefab = db.GetItemPrefab(StaffPrefab);
            ItemDrop drop = prefab != null ? prefab.GetComponent<ItemDrop>() : null;
            if (drop == null)
            {
                yield return $"FAIL {StaffPrefab} is not in ObjectDB";
                yield break;
            }

            ItemDrop.ItemData.SharedData shared = drop.m_itemData.m_shared;
            string displayName = Localization.instance != null ? Localization.instance.Localize(shared.m_name) : shared.m_name;
            bool translated = !displayName.StartsWith("$") && !displayName.StartsWith("[");
            yield return $"{(translated ? "PASS" : "FAIL")} {StaffPrefab} is in ObjectDB as \"{displayName}\"";

            Attack cast = shared.m_attack;
            bool fires = cast != null && cast.m_attackType == Attack.AttackType.Projectile && cast.m_attackProjectile != null;
            bool statsOk = shared.m_skillType == Skills.SkillType.ElementalMagic && fires
                           && shared.m_damages.m_blunt == 0f
                           && Mathf.Approximately(shared.m_damages.m_fire, _config.Fire.Value)
                           && Mathf.Approximately(shared.m_damages.m_poison, _config.Poison.Value)
                           && Mathf.Approximately(shared.m_damagesPerLevel.m_fire, _config.FirePerLevel.Value)
                           && Mathf.Approximately(shared.m_damagesPerLevel.m_poison, _config.PoisonPerLevel.Value)
                           && Mathf.Approximately(cast.m_attackEitr, _config.Eitr.Value)
                           && shared.m_maxQuality == _config.MaxQuality.Value;
            yield return $"{(statsOk ? "PASS" : "FAIL")} {StaffPrefab}: {shared.m_skillType}, blunt {shared.m_damages.m_blunt}, fire {shared.m_damages.m_fire}+{shared.m_damagesPerLevel.m_fire}/lvl, poison {shared.m_damages.m_poison}+{shared.m_damagesPerLevel.m_poison}/lvl, eitr {cast?.m_attackEitr}, max quality {shared.m_maxQuality}, fires {cast?.m_attackProjectile?.name ?? "nothing"}";

            GameObject fireball = cast?.m_attackProjectile;
            bool green = fireball != null && fireball.name == ProjectilePrefab
                         && fireball.GetComponentsInChildren<Light>(true).All(l => l.color.g > l.color.r * 2f);
            yield return $"{(green ? "PASS" : "FAIL")} {StaffPrefab} fires {(fireball != null ? fireball.name : "nothing")} with green lights, hit effects " +
                         $"{string.Join(", ", fireball?.GetComponent<Projectile>()?.m_hitEffects?.m_effectPrefabs?.Where(e => e?.m_prefab != null).Select(e => e.m_prefab.name) ?? Enumerable.Empty<string>())}";

            bool hasIcon = shared.m_icons != null && shared.m_icons.Length > 0 && shared.m_icons[0] != null;
            bool customIcon = hasIcon && shared.m_icons[0].name.StartsWith(Art);
            yield return ModAssets.Exists(IconPath)
                ? $"{(customIcon ? "PASS" : "FAIL")} {StaffPrefab} icon: {(hasIcon ? shared.m_icons[0].name : "none")}"
                : $"SKIP {StaffPrefab} icon ({IconPath} is not in Assets yet)";

            if (!ModAssets.Exists(MeshPath))
            {
                yield return $"SKIP {StaffPrefab} model ({MeshPath} is not in Assets yet)";
            }
            else
            {
                Transform attach = prefab.transform.Find("attach");
                MeshRenderer visual = prefab.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r => r.name == ItemVisuals.VisualName);
                bool inAttach = visual != null && visual.transform.parent == attach;
                yield return $"{(inAttach ? "PASS" : "FAIL")} {StaffPrefab} model is the Blender model, inside \"attach\" so it is also the held model";

                List<Light> headLights = attach != null
                    ? attach.GetComponentsInChildren<Light>(true).Where(l => !IsUpgraderGlow(attach, l.transform)).ToList()
                    : new List<Light>();
                bool headOk = headLights.Count > 0 && headLights.All(l =>
                    Vector3.Distance(attach.InverseTransformPoint(l.transform.position), FlameCentre) < 0.01f && l.color.g > l.color.r * 2f);
                yield return $"{(headOk ? "PASS" : "FAIL")} {StaffPrefab} green head light is between the horns: " +
                             string.Join(", ", headLights.Select(l => $"{l.name} {l.color} at {attach.InverseTransformPoint(l.transform.position)}"));

                Light glow = prefab.GetComponentsInChildren<Light>(true).FirstOrDefault(l => l.name == GlowName);
                bool glowOk = !_config.GlowLight.Value || (glow != null && glow.transform.parent == prefab.transform);
                yield return $"{(glowOk ? "PASS" : "FAIL")} {StaffPrefab} ground glow: {(glow != null ? $"{glow.color} on the root" : "none")}";
            }

            if (!inWorld)
            {
                yield return "SKIP Emerald Flame Staff recipe (checked once a world is loaded)";
            }
            else
            {
                Recipe recipe = db.m_recipes.FirstOrDefault(r => r != null && r.m_item != null && r.m_item.name == StaffPrefab);
                if (recipe == null)
                {
                    yield return $"FAIL no recipe for {StaffPrefab}";
                }
                else
                {
                    string station = recipe.m_craftingStation != null ? recipe.m_craftingStation.m_name : "none";
                    string resources = string.Join(", ", recipe.m_resources.Select(r =>
                        $"{(r.m_resItem != null ? r.m_resItem.name : "null")} {r.m_amount}(+{r.m_amountPerLevel}/lvl)"));
                    bool enabledOk = recipe.m_enabled == (_config.UpgradesEnabled.Value && _config.MaxQuality.Value > 1);
                    bool costOk = recipe.m_resources.All(r => r.m_amount == 0)
                                  && PerLevel(recipe, Flametal) == _config.FlametalPerUpgrade.Value
                                  && PerLevel(recipe, FaderDrop) == _config.FaderDropPerUpgrade.Value;
                    bool resolved = recipe.m_resources.All(r => r.m_resItem != null && !r.m_resItem.name.StartsWith("JVLmock_"));
                    bool ok = recipe.m_noCraftOnlyUpgrade && station == "$piece_magetable" && enabledOk && costOk && resolved
                              && recipe.m_minStationLevel == _config.StationLevel.Value;
                    yield return $"{(ok ? "PASS" : "FAIL")} recipe {StaffPrefab}: upgrade only {recipe.m_noCraftOnlyUpgrade}, enabled {recipe.m_enabled}, station {station} lvl {recipe.m_minStationLevel}, needs {resources}";
                }
            }

            string drops = _drop?.Describe() ?? "not attached";
            bool dropOk = _drop?.Entry != null && _drop.Entry.m_dontScale
                          && _drop.Entry.m_amountMin == (_config.DropEnabled.Value ? _config.DropAmount.Value : 0)
                          && drops.Contains($"{StaffPrefab} x{_config.DropAmount.Value}");
            yield return $"{(dropOk ? "PASS" : "FAIL")} Fader drops: {drops}";
        }

        private static int PerLevel(Recipe recipe, string prefab) =>
            recipe.m_resources.FirstOrDefault(r => r.m_resItem != null && r.m_resItem.name == prefab)?.m_amountPerLevel ?? -1;
    }
}
