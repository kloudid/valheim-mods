using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using BepInEx.Configuration;
using HarmonyLib;
using BossSpoils.Bosses.Bonemass;
using BossSpoils.Bosses.Eikthyr;
using BossSpoils.Bosses.Elder;
using BossSpoils.Bosses.Moder;
using BossSpoils.Core;
using Jotunn.Managers;
using UnityEngine;

namespace BossSpoils.Diagnostics
{
    /// <summary>
    /// Developer end-to-end test. With "Developer / Run in-game test" on, the game
    /// skips the menu, opens a throwaway local world (BossSpoilsTest) with a
    /// throwaway character, and then plays the mod through:
    ///   kill Eikthyr -> check the drop -> pick it up -> craft the tunic at a level 2
    ///   workbench -> kill again -> craft the pants -> upgrade the tunic -> equip both
    ///   -> check armor and the set bonus,
    /// taking screenshots along the way. Results are logged as "[E2E] PASS/FAIL" and
    /// written with the screenshots to BossSpoils/dumps/e2e.
    /// Never enable this on a character or world you care about.
    /// </summary>
    internal static class InGameTest
    {
        private const string TestName = "BossSpoilsTest";

        private static ConfigEntry<bool> _enabled;
        private static ConfigEntry<bool> _quitAfter;
        private static bool _started;
        private static bool _finished;

        /// <summary>Longest the in-world test may take before it is stopped and reported as failed.</summary>
        private const float TimeLimitSeconds = 12f * 60f;
        private static readonly List<string> Results = new List<string>();

        private static string OutputFolder => Path.Combine(ModAssets.PluginDirectory, "dumps", "e2e");

        public static void Bind(ConfigFile config)
        {
            _enabled = config.Bind("Developer", "Run in-game test", false,
                "DEVELOPER ONLY. On start, load the throwaway world and character 'BossSpoilsTest' and run the automated in-game test.");
            _quitAfter = config.Bind("Developer", "Quit after in-game test", true,
                "Close the game when the automated in-game test finishes.");

            ItemManager.OnItemsRegisteredFejd += () =>
            {
                if (_enabled.Value && !_started)
                {
                    _started = true;
                    Plugin.Instance.StartCoroutine(StartTestWorld());
                }
            };
        }

        private static IEnumerator StartTestWorld()
        {
            yield return new WaitForSeconds(3f);
            Directory.CreateDirectory(OutputFolder);
            foreach (string old in Directory.GetFiles(OutputFolder))
            {
                File.Delete(old);
            }

            Log.Message("[E2E] starting test world " + TestName);
            // Start from scratch every run: a new character and a new world with a fixed
            // seed, so leftovers from an earlier run can't change the results.
            var profile = new PlayerProfile(TestName, FileHelpers.FileSource.Local);
            profile.SetName("Tester");
            profile.m_firstSpawn = false;
            profile.Save();
            Game.SetProfile(profile.GetFilename(), FileHelpers.FileSource.Local);

            World.RemoveWorld(TestName, FileHelpers.FileSource.Local);
            var world = new World(TestName, "BossSpoils") { m_fileSource = FileHelpers.FileSource.Local };
            world.SaveWorldFWLData(System.DateTime.Now);
            ZNet.m_onlineBackend = OnlineBackendType.Steamworks;
            ZNet.SetServer(true, false, false, world.m_name, "", world);
            ZNet.ResetServerHost();
            // OnWorldStart sets this; the scene loader waits for it before leaving the menu.
            FejdStartup.instance.m_startingWorld = true;
            FejdStartup.instance.TransitionToMainScene();

            Plugin.Instance.StartCoroutine(RunGuarded());
            Plugin.Instance.StartCoroutine(Watchdog());
        }

        /// <summary>
        /// Runs the test so that an exception in any step is reported as a FAIL instead of
        /// silently stopping the coroutine: results.txt is still written and the game still quits.
        /// </summary>
        private static IEnumerator RunGuarded()
        {
            yield return Guard(RunInWorld(), "in-game test");
            if (!_finished)
            {
                Finish();
            }
        }

        /// <summary>
        /// Steps a coroutine by hand so exceptions can be caught (C# can't try/catch around a
        /// yield). Nested steps are guarded the same way, so a step that throws is logged as a
        /// FAIL and the step that called it carries on.
        /// </summary>
        private static IEnumerator Guard(IEnumerator routine, string step)
        {
            while (true)
            {
                object current;
                try
                {
                    if (!routine.MoveNext())
                    {
                        yield break;
                    }
                    current = routine.Current;
                }
                catch (System.Exception ex)
                {
                    Check(false, $"{step} threw {ex.GetType().Name}: {ex.Message}");
                    Log.Error(ex.ToString());
                    yield break;
                }

                if (current is IEnumerator nested)
                {
                    yield return Guard(nested, StepName(nested, step));
                }
                else
                {
                    yield return current;
                }
            }
        }

        /// <summary>Compiler-made iterator names look like "&lt;CraftingScreenshot&gt;d__12".</summary>
        private static string StepName(IEnumerator routine, string fallback)
        {
            string name = routine.GetType().Name;
            int open = name.IndexOf('<');
            int close = name.IndexOf('>');
            return open >= 0 && close > open ? name.Substring(open + 1, close - open - 1) : fallback;
        }

        /// <summary>Ends a test that hangs, so an unattended run always writes results and quits.</summary>
        private static IEnumerator Watchdog()
        {
            float deadline = Time.realtimeSinceStartup + TimeLimitSeconds;
            while (!_finished && Time.realtimeSinceStartup < deadline)
            {
                yield return new WaitForSecondsRealtime(5f);
            }
            if (!_finished)
            {
                Check(false, $"the in-game test finished within {TimeLimitSeconds / 60f:0} minutes");
                Finish();
            }
        }

        private static IEnumerator RunInWorld()
        {
            float timeout = Time.realtimeSinceStartup + 300f;
            while ((Player.m_localPlayer == null || Player.m_localPlayer.InIntro() || ZNetScene.instance == null)
                   && Time.realtimeSinceStartup < timeout)
            {
                yield return new WaitForSeconds(1f);
            }

            if (Player.m_localPlayer == null)
            {
                Check(false, "local player spawned");
                Finish();
                yield break;
            }

            Check(true, "local player spawned");
            yield return new WaitForSeconds(6f);

            Player player = Player.m_localPlayer;
            player.SetGodMode(true);
            player.m_noPlacementCost = false;
            SetTimeOfDay(0.5f);
            EnvMan.instance.SetForceEnvironment("Clear");
            Hud.instance.m_userHidden = true;
            yield return new WaitForSeconds(1f);

            // Self-test with a real world ObjectDB.
            foreach (string line in SelfTest.Run(Plugin.Instance.Modules, "e2e", inWorld: true).Where(l => l.Contains("PASS") || l.Contains("FAIL") || l.Contains("SKIP")))
            {
                Results.Add(line);
            }

            yield return StageGroundShots(player, "",
                new[] { EikthyrModule.TunicPrefab, EikthyrModule.LeatherPrefab, EikthyrModule.PantsPrefab },
                new[] { "tunic", "leather", "pants" });

            // ---- Eikthyr
            // First kill: Mystical Leather for the tunic.
            yield return KillEikthyrAndCollect(player, 1);
            yield return BuildWorkbench(player);
            yield return CraftingScreenshot(player, _workbench, EikthyrModule.TunicPrefab);
            yield return Craft(player, EikthyrModule.TunicPrefab, upgrade: false);

            // Second kill: Mystical Leather for the pants.
            yield return KillEikthyrAndCollect(player, 2);
            yield return Craft(player, EikthyrModule.PantsPrefab, upgrade: false);

            // Upgrade the tunic to quality 2 (needs Deer Hide, Hard Antler and workbench level 3).
            player.GetInventory().AddItem("DeerHide", 4, 1, 0, 0L, "", false, true);
            yield return Craft(player, EikthyrModule.TunicPrefab, upgrade: true);

            yield return EquipAndCheck(player);
            yield return ArmorShots(player);
            yield return InventoryShot(player, "inventory");

            // ---- The Elder
            yield return StageGroundShots(player, "elder_",
                new[] { ElderModule.RootsPrefab, ElderModule.MacePrefab },
                new[] { "roots", "mace" });
            yield return KillElderAndCollect(player);
            yield return BuildForge(player);
            player.GetInventory().AddItem("Bronze", 10, 1, 0, 0L, "", false, true);
            player.GetInventory().AddItem("FineWood", 10, 1, 0, 0L, "", false, true);
            yield return CraftingScreenshot(player, _forge, ElderModule.MacePrefab);
            yield return Craft(player, ElderModule.MacePrefab, upgrade: false, _forge, RootsToken, "Roots");
            yield return EquipWeaponAndCheck(player, "$item_bossspoils_rootboundmace", "Rootbound Mace",
                "meshes/elder/rootbound_mace.vmesh", "the held mace shows the Rootbound model and not the iron mace");
            yield return WeaponShots(player, "mace");
            yield return RootedOnHit(player);
            yield return InventoryShot(player, "inventory_elder");

            // ---- Bonemass
            yield return StageGroundShots(player, "bonemass_",
                new[] { BonemassModule.FragmentsPrefab, BonemassModule.SwordPrefab },
                new[] { "fragments", "sword" });
            yield return KillBonemassAndCollect(player);
            yield return UpgradeForge(player);
            player.GetInventory().AddItem("Iron", 15, 1, 0, 0L, "", false, true);
            player.GetInventory().AddItem("BoneFragments", 10, 1, 0, 0L, "", false, true);
            yield return CraftingScreenshot(player, _forge, BonemassModule.SwordPrefab);
            yield return Craft(player, BonemassModule.SwordPrefab, upgrade: false, _forge, FragmentsToken, "Legendary Bone Fragments");
            yield return EquipWeaponAndCheck(player, "$item_bossspoils_bonesword", "Bone Sword",
                "meshes/bonemass/bone_sword.vmesh", "the held sword shows the Bone Sword model and not the iron sword");
            yield return WeaponShots(player, "sword");
            yield return SpiritOnHit(player);
            LogForge("after the Bone Sword hit test");
            yield return InventoryShot(player, "inventory_bonemass");

            // ---- Moder
            yield return StageGroundShots(player, "moder_",
                new[] { ModerModule.TunicPrefab, ModerModule.LeatherPrefab, ModerModule.TrousersPrefab, ModerModule.HelmetPrefab },
                new[] { "tunic", "leather", "trousers", "helmet" });
            LogForge("after the Moder ground shots");
            yield return KillModerAndCollect(player);
            LogForge("after killing Moder");
            ModerConfig moder = Plugin.Instance.Modules.OfType<ModerModule>().First().Config;
            DragonPieceConfig[] pieces = { moder.Tunic, moder.Trousers, moder.Helmet };
            player.GetInventory().AddItem("Silver", pieces.Sum(p => p.SilverCost.Value), 1, 0, 0L, "", false, true);
            player.GetInventory().AddItem("WolfPelt", pieces.Sum(p => p.WolfPeltCost.Value), 1, 0, 0L, "", false, true);
            yield return EnsureForgeLevel(player, pieces.Max(p => p.StationLevel.Value), "the Dragon armor");
            yield return CraftingScreenshot(player, _forge, ModerModule.TunicPrefab);
            foreach (string piece in new[] { ModerModule.TunicPrefab, ModerModule.TrousersPrefab, ModerModule.HelmetPrefab })
            {
                yield return Craft(player, piece, upgrade: false, _forge, DragonLeatherToken, "Dragon Leather");
            }
            yield return DragonSetChecks(player, moder);
            yield return InventoryShot(player, "inventory_moder");

            Finish();
        }

        private const string LeatherToken = "$item_bossspoils_mysticalleather";
        private const string RootsToken = "$item_bossspoils_elderroots";
        private const string FragmentsToken = "$item_bossspoils_legendarybonefragments";
        private const string DragonLeatherToken = "$item_bossspoils_dragonleather";

        // ------------------------------------------------------------------ steps

        private static IEnumerator StageGroundShots(Player player, string prefix, string[] prefabs, string[] labels)
        {
            Vector3 forward = Flat(player.transform.forward);
            Vector3 right = Vector3.Cross(Vector3.up, forward);
            Vector3 center = player.transform.position + forward * 4f;

            // A small wooden stage so bumpy terrain and grass don't hide the models.
            var stage = new List<GameObject>();
            float floorY = float.MinValue;
            var tiles = new List<Vector3>();
            for (int x = -1; x <= 1; x++)
            {
                for (int z = -1; z <= 0; z++)
                {
                    Vector3 tile = center + right * (x * 2f) + forward * (z * 2f + 1f);
                    tiles.Add(tile);
                    floorY = Mathf.Max(floorY, GroundY(tile));
                }
            }
            floorY += 0.05f;
            foreach (Vector3 tile in tiles)
            {
                stage.Add(Spawn("wood_floor", new Vector3(tile.x, floorY, tile.z), Quaternion.LookRotation(forward)));
            }
            yield return new WaitForSeconds(1f);

            // Items are spread left to right across the stage, 1.1 m apart.
            float dropY = floorY + 0.5f;
            var spawned = new List<GameObject>();
            for (int i = 0; i < prefabs.Length; i++)
            {
                float side = (i - (prefabs.Length - 1) / 2f) * 1.1f;
                float depth = prefabs.Length == 3 && i == 1 ? 0.2f : 0f;
                spawned.Add(Spawn(prefabs[i], At(center + right * side + forward * depth, dropY), Quaternion.LookRotation(forward)));
            }
            yield return new WaitForSeconds(4f);

            Vector3 look = At(center, floorY + 0.1f);
            FreeCamera(look - forward * 2.4f + Vector3.up * 1.7f, look);
            yield return new WaitForSeconds(1.5f);
            yield return Screenshot(prefix + "ground_day");

            SetTimeOfDay(0.0f);
            yield return new WaitForSeconds(2.5f);
            yield return Screenshot(prefix + "ground_night");
            SetTimeOfDay(0.5f);

            for (int i = 0; i < spawned.Count; i++)
            {
                Vector3 close = look;
                float back = 0.9f;
                Renderer[] shown = spawned[i] != null
                    ? spawned[i].GetComponentsInChildren<Renderer>(false).Where(r => r.enabled && !(r is ParticleSystemRenderer)).ToArray()
                    : new Renderer[0];
                if (shown.Length > 0)
                {
                    Bounds b = shown[0].bounds;
                    foreach (Renderer r in shown.Skip(1))
                    {
                        b.Encapsulate(r.bounds);
                    }
                    close = b.center;
                    // Long items (the sword) need the camera further back to fit.
                    back = Mathf.Max(0.9f, b.size.magnitude * 0.9f);
                }
                FreeCamera(close - forward * back + Vector3.up * (0.8f * back / 0.9f), close);
                yield return new WaitForSeconds(1.5f);
                yield return Screenshot($"{prefix}ground_{labels[i]}_closeup");
            }

            EndFreeCamera();

            foreach (GameObject go in spawned.Concat(stage).Where(g => g != null))
            {
                ZNetScene.instance.Destroy(go);
            }
            yield return new WaitForSeconds(0.5f);
        }

        private static IEnumerator KillEikthyrAndCollect(Player player, int round)
        {
            Vector3 forward = Flat(player.transform.forward);
            Vector3 right = Vector3.Cross(Vector3.up, forward);
            return KillBossAndCollect(player, $"round {round}", "Eikthyr", player.transform.position + forward * 9f - right * 4f,
                EikthyrModule.LeatherPrefab, LeatherToken, "Mystical Leather", 6,
                new[] { "HardAntler", "TrophyEikthyr" }, round == 1 ? "eikthyr_drop" : null);
        }

        private static IEnumerator KillElderAndCollect(Player player)
        {
            Vector3 forward = Flat(player.transform.forward);
            Vector3 right = Vector3.Cross(Vector3.up, forward);
            int expected = Plugin.Instance.Modules.OfType<ElderModule>().First().Config.DropAmount.Value;
            return KillBossAndCollect(player, "elder", "gd_king", player.transform.position + forward * 12f + right * 6f,
                ElderModule.RootsPrefab, RootsToken, "Roots", expected,
                new[] { "TrophyTheElder", "CryptKey" }, "elder_drop", cameraFromPlayerSide: true);
        }

        private static IEnumerator KillBonemassAndCollect(Player player)
        {
            Vector3 forward = Flat(player.transform.forward);
            Vector3 right = Vector3.Cross(Vector3.up, forward);
            int expected = Plugin.Instance.Modules.OfType<BonemassModule>().First().Config.DropAmount.Value;
            return KillBossAndCollect(player, "bonemass", "Bonemass", player.transform.position + forward * 12f - right * 8f,
                BonemassModule.FragmentsPrefab, FragmentsToken, "Legendary Bone Fragments", expected,
                new[] { "TrophyBonemass", "Wishbone" }, "bonemass_drop", cameraFromPlayerSide: true);
        }

        private static IEnumerator KillModerAndCollect(Player player)
        {
            // Moder flies; spawned on the ground and killed at once, the body falls where she stood.
            Vector3 forward = Flat(player.transform.forward);
            Vector3 right = Vector3.Cross(Vector3.up, forward);
            int expected = Plugin.Instance.Modules.OfType<ModerModule>().First().Config.DropAmount.Value;
            return KillBossAndCollect(player, "moder", "Dragon", player.transform.position + forward * 16f + right * 10f,
                ModerModule.LeatherPrefab, DragonLeatherToken, "Dragon Leather", expected,
                new[] { "DragonTear", "TrophyDragonQueen" }, "moder_drop", cameraFromPlayerSide: true);
        }

        private static IEnumerator KillBossAndCollect(Player player, string label, string bossPrefab, Vector3 bossPos,
            string itemPrefab, string itemToken, string itemName, int expected, string[] others, string screenshot,
            bool cameraFromPlayerSide = false)
        {
            Vector3 forward = Flat(player.transform.forward);
            Vector3 right = Vector3.Cross(Vector3.up, forward);
            var existing = new HashSet<ItemDrop>(Object.FindObjectsByType<ItemDrop>(FindObjectsSortMode.None));

            GameObject boss = SpawnOnGround(bossPrefab, bossPos, Quaternion.LookRotation(-forward));
            yield return new WaitForSeconds(2f);

            Character character = boss != null ? boss.GetComponent<Character>() : null;
            Check(character != null, $"{label}: {bossPrefab} spawned");
            if (character == null)
            {
                yield break;
            }

            character.SetHealth(0f);
            float killTime = Time.time;

            // The boss's drops fall out of its ragdoll when the body fades, some
            // seconds after the kill, so wait for them instead of counting at once.
            List<ItemDrop> drops = new List<ItemDrop>();
            float until = Time.time + 60f;
            float firstSeen = -1f;
            while (Time.time < until)
            {
                yield return new WaitForSeconds(1f);
                drops = Object.FindObjectsByType<ItemDrop>(FindObjectsSortMode.None)
                    .Where(d => !existing.Contains(d) && Vector3.Distance(d.transform.position, bossPos) < 40f)
                    .ToList();
                if (firstSeen < 0f && Count(drops, itemPrefab) > 0)
                {
                    firstSeen = Time.time;
                    Log.Info($"[E2E] {label}: {itemName} appeared {Time.time - killTime:0}s after the kill");
                }
                if (firstSeen > 0f && Time.time - firstSeen > 4f)
                {
                    break;
                }
            }

            int found = Count(drops, itemPrefab);
            string otherText = string.Join(", ", others.Select(o => $"{Count(drops, o)} {o}"));
            Check(found == expected, $"{label}: {bossPrefab} dropped {found} {itemName} (expected {expected}), {otherText}");

            if (screenshot != null)
            {
                List<Vector3> spots = drops.Where(d => d != null && Utils.GetPrefabName(d.gameObject) == itemPrefab)
                    .Select(d => d.transform.position).ToList();
                Vector3 pile = spots.Count > 0
                    ? spots.Aggregate(Vector3.zero, (a, b) => a + b) / spots.Count
                    : bossPos;
                // The Elder falls near the standing stones, so look at its drops from the open
                // spawn circle instead of from behind them.
                Vector3 toPlayer = Flat(player.transform.position - pile);
                Vector3 cam = cameraFromPlayerSide ? pile + toPlayer * 3.2f : pile - forward * 3f + right * 1.2f;
                cam.y = Mathf.Max(GroundY(cam), pile.y) + 2.2f;
                if (cameraFromPlayerSide)
                {
                    cam = ClearViewOf(pile, toPlayer, 3.2f, 2.2f);
                }
                FreeCamera(cam, pile);
                yield return new WaitForSeconds(1.5f);
                yield return Screenshot(screenshot);
                EndFreeCamera();
            }

            Inventory inventory = player.GetInventory();
            int before = inventory.CountItems(itemToken);
            foreach (ItemDrop drop in drops.Where(d => d != null))
            {
                player.Pickup(drop.gameObject, false, false);
            }
            yield return new WaitForSeconds(1f);
            int after = inventory.CountItems(itemToken);
            Check(after - before == expected, $"{label}: picked up {after - before} {itemName} into the inventory");
        }
        /// <summary>
        /// A camera spot looking at target with nothing in the way (the Elder's
        /// altar is ringed by standing stones). Tries directions around the target,
        /// starting with preferred, then higher spots.
        /// </summary>
        private static Vector3 ClearViewOf(Vector3 target, Vector3 preferred, float distance, float height)
        {
            Vector3 aim = target + Vector3.up * 0.2f;
            foreach (float lift in new[] { height, height * 1.8f, height * 3f })
            {
                for (int i = 0; i < 12; i++)
                {
                    float angle = (i % 2 == 0 ? 1 : -1) * ((i + 1) / 2) * 30f;
                    Vector3 dir = Quaternion.Euler(0f, angle, 0f) * preferred;
                    Vector3 cam = target + dir * distance;
                    cam.y = Mathf.Max(GroundY(cam), target.y) + lift;
                    bool blocked = Physics.RaycastAll(cam, aim - cam, Vector3.Distance(cam, aim))
                        .Any(h => Vector3.Distance(h.point, aim) > 0.8f
                            && h.collider.GetComponentInParent<ItemDrop>() == null
                            && h.collider.GetComponentInParent<Character>() == null);
                    if (!blocked)
                    {
                        return cam;
                    }
                }
            }
            return target + preferred * distance + Vector3.up * height * 3f;
        }

        private static CraftingStation _workbench;

        private static IEnumerator BuildWorkbench(Player player)
        {
            Vector3 forward = Flat(player.transform.forward);
            Vector3 right = Vector3.Cross(Vector3.up, forward);
            Vector3 pos = player.transform.position + right * 3f;

            GameObject bench = SpawnOnGround("piece_workbench", pos, Quaternion.LookRotation(-right));
            yield return new WaitForSeconds(1f);
            SpawnOnGround("piece_workbench_ext1", pos + forward * 2f, Quaternion.LookRotation(-right));
            SpawnOnGround("piece_workbench_ext2", pos - forward * 2f, Quaternion.LookRotation(-right));
            yield return new WaitForSeconds(3f);

            _workbench = bench != null ? bench.GetComponent<CraftingStation>() : null;
            if (_workbench != null)
            {
                _workbench.m_craftRequireRoof = false;
                // The test player stands a few metres away; let the bench be used from there.
                _workbench.m_useDistance = 10f;
                player.SetCraftingStation(_workbench);
            }

            int level = _workbench != null ? _workbench.GetLevel(true) : 0;
            Check(level >= 3, $"workbench built at level {level} (need 2 to craft, 3 to upgrade once)");
        }

        private static IEnumerator CraftingScreenshot(Player player, CraftingStation station, string prefab)
        {
            InventoryGui gui = InventoryGui.instance;
            string stationName = station != null ? Utils.GetPrefabName(station.gameObject) : "station";
            // Open the station the way a player does, by interacting with it.
            if (station != null)
            {
                station.Interact(player, false, false);
            }
            yield return new WaitForSeconds(1f);
            Check(InventoryGui.IsVisible() && player.GetCurrentCraftingStation() == station, $"using the {stationName} opens the crafting menu");
            gui.OnTabCraftPressed();
            yield return new WaitForSeconds(0.5f);
            int index = gui.m_availableRecipes.FindIndex(r => r.Recipe != null && r.Recipe.m_item != null && r.Recipe.m_item.name == prefab);
            Check(index >= 0, $"{prefab} is listed at the {stationName}");
            if (index >= 0)
            {
                gui.SetRecipe(index, true);
            }
            yield return new WaitForSeconds(0.8f);
            yield return Screenshot("crafting_" + prefab);
            gui.Hide();
            yield return new WaitForSeconds(0.5f);
        }

        private static IEnumerator Craft(Player player, string prefab, bool upgrade,
            CraftingStation craftingStation = null, string materialToken = LeatherToken, string materialName = "Mystical Leather")
        {
            craftingStation = craftingStation ?? _workbench;
            Recipe recipe = ObjectDB.instance.m_recipes.FirstOrDefault(r => r.m_item != null && r.m_item.name == prefab);
            Inventory inventory = player.GetInventory();
            string token = recipe != null ? recipe.m_item.m_itemData.m_shared.m_name : "?";
            ItemDrop.ItemData existing = upgrade ? inventory.GetAllItems().FirstOrDefault(i => i.m_shared.m_name == token) : null;
            int quality = upgrade && existing != null ? existing.m_quality + 1 : 1;

            player.SetCraftingStation(craftingStation);
            player.UpdateKnownRecipesList();
            bool known = recipe != null && player.IsRecipeKnown(recipe.m_item.m_itemData.m_shared.m_name);
            bool station = recipe != null && player.RequiredCraftingStation(recipe, quality, true);
            bool haveMaterials = recipe != null && player.HaveRequirements(recipe, false, quality, 1);
            Check(known && station && haveMaterials,
                $"{prefab} q{quality}: recipe known={known}, station ok={station}, materials ok={haveMaterials}");

            int materialBefore = inventory.CountItems(materialToken);
            InventoryGui gui = InventoryGui.instance;
            gui.m_craftRecipe = recipe;
            gui.m_craftUpgradeItem = existing;
            gui.m_craftVariant = 0;
            gui.DoCrafting(player);
            gui.m_craftRecipe = null;
            gui.m_craftUpgradeItem = null;
            yield return new WaitForSeconds(0.5f);

            ItemDrop.ItemData crafted = inventory.GetAllItems().FirstOrDefault(i => i.m_shared.m_name == token && i.m_quality == quality);
            int materialUsed = materialBefore - inventory.CountItems(materialToken);
            Check(crafted != null, $"{prefab} q{quality} {(upgrade ? "upgraded" : "crafted")}, used {materialUsed} {materialName}");
        }

        private static IEnumerator EquipAndCheck(Player player)
        {
            Inventory inventory = player.GetInventory();
            // Take off the starting rags so only the Mystical set counts.
            player.UnequipAllItems();
            yield return new WaitForSeconds(0.5f);
            foreach (ItemDrop.ItemData item in inventory.GetAllItems()
                         .Where(i => i.m_shared.m_name.StartsWith("$item_bossspoils_mysticalleather_")).ToList())
            {
                player.EquipItem(item, true);
            }
            yield return new WaitForSeconds(1.5f);

            float armor = player.GetBodyArmor();
            float expected = (6f + 2f) + 6f;
            Check(Mathf.Approximately(armor, expected), $"body armor with tunic q2 + pants q1 is {armor} (expected {expected})");

            bool setActive = player.GetSEMan().HaveStatusEffect(EikthyrModule.SetEffectName.GetStableHashCode());
            Check(setActive, "Thunderstag's Stride set bonus is active with both pieces on");
            StatusEffect stride = player.GetSEMan().GetStatusEffect(EikthyrModule.SetEffectName.GetStableHashCode());
            float strideSpeed = stride is SE_Stats strideStats ? strideStats.m_speedModifier : 0f;
            Check(Mathf.Approximately(strideSpeed, 0.1f), $"Thunderstag's Stride gives {strideSpeed:+0%;-0%} movement speed (expected +10%)");

            float movement = player.GetEquipmentMovementModifier();
            Check(movement > 0.04f, $"movement modifier with the pants is {movement:+0.00;-0.00}");
        }

        private static IEnumerator ArmorShots(Player player, string prefix = "armor")
        {
            Vector3 forward = Flat(player.transform.forward);
            Vector3 right = Vector3.Cross(Vector3.up, forward);
            Vector3 chest = player.transform.position + Vector3.up * 1.1f;

            FreeCamera(chest + forward * 2.6f + Vector3.up * 0.3f, chest);
            yield return new WaitForSeconds(2f);
            yield return Screenshot(prefix + "_front");

            FreeCamera(chest + (forward + right).normalized * 2.4f + Vector3.up * 0.4f, chest);
            yield return new WaitForSeconds(2f);
            yield return Screenshot(prefix + "_three_quarter");

            FreeCamera(chest - forward * 2.6f + Vector3.up * 0.3f, chest);
            yield return new WaitForSeconds(2f);
            yield return Screenshot(prefix + "_back");
            EndFreeCamera();
        }

        private static IEnumerator InventoryShot(Player player, string name)
        {
            InventoryGui.instance.Show(null, 1);
            yield return new WaitForSeconds(1.5f);
            yield return Screenshot(name);
            InventoryGui.instance.Hide();
        }

        private static CraftingStation _forge;

        private static IEnumerator BuildForge(Player player)
        {
            Vector3 forward = Flat(player.transform.forward);
            Vector3 right = Vector3.Cross(Vector3.up, forward);
            Vector3 pos = player.transform.position - right * 3.5f;

            GameObject forge = SpawnOnGround("forge", pos, Quaternion.LookRotation(right));
            yield return new WaitForSeconds(1f);
            // Forge extensions must stand within 2 m of the forge.
            GameObject ext = SpawnOnGround("forge_ext1", pos + forward * 1.5f, Quaternion.LookRotation(right));
            yield return new WaitForSeconds(3f);

            _forge = forge != null ? forge.GetComponent<CraftingStation>() : null;
            if (_forge != null)
            {
                _forge.m_craftRequireRoof = false;
                _forge.m_useDistance = 10f;
                // Extensions are re-counted every 2 s; count them now.
                _forge.m_updateExtensionTimer = 2f;
                player.SetCraftingStation(_forge);
            }

            StationExtension extension = ext != null ? ext.GetComponent<StationExtension>() : null;
            if (extension != null && _forge != null)
            {
                Log.Info($"[E2E] forge_ext1 connects to {extension.m_craftingStation?.m_name} within {extension.m_maxStationDistance} m, " +
                         $"it is {Vector3.Distance(extension.transform.position, _forge.transform.position):0.0} m from the forge");
            }

            int level = _forge != null ? _forge.GetLevel(true) : 0;
            Check(_forge != null && _forge.m_name == "$piece_forge" && level >= 2, $"forge built at level {level} (need 2 for the Rootbound Mace)");
        }

        private static IEnumerator UpgradeForge(Player player)
        {
            if (_forge == null)
            {
                Check(false, "a forge to upgrade");
                yield break;
            }

            Vector3 forward = Flat(player.transform.forward);
            Vector3 right = Vector3.Cross(Vector3.up, forward);
            // The first extension stands 1.5 m in front of the forge; this one goes behind it.
            // Placed on the ground: SpawnOnGround leaves 0.25 m of air, and a piece without
            // support breaks after a while, which took the forge back to level 2 mid-test.
            Vector3 extPos = _forge.transform.position - forward * 1.5f;
            Spawn("forge_ext2", At(extPos, GroundY(extPos)), Quaternion.LookRotation(right));
            yield return new WaitForSeconds(3f);
            _forge.m_updateExtensionTimer = 2f;
            int level = _forge.GetLevel(true);
            Check(level >= 3, $"forge upgraded to level {level} (need 3 for the Bone Sword)");
        }

        private static void LogForge(string when)
        {
            if (_forge == null)
            {
                Log.Info($"[E2E] forge {when}: gone");
                return;
            }
            _forge.m_updateExtensionTimer = 2f;
            string extensions = string.Join(", ", _forge.GetExtensions().Where(e => e != null).Select(e =>
                $"{Utils.GetPrefabName(e.gameObject)} {Vector3.Distance(e.transform.position, _forge.transform.position):0.0} m"));
            Log.Info($"[E2E] forge {when}: level {_forge.GetLevel(true)}, extensions {extensions}");
        }

        /// <summary>
        /// Makes sure the forge still has its level before a later craft: logs the extensions it
        /// counts and puts the anvils back if something broke them since they were built.
        /// </summary>
        private static IEnumerator EnsureForgeLevel(Player player, int needed, string what)
        {
            if (_forge == null)
            {
                Check(false, $"a forge for {what}");
                yield break;
            }

            _forge.m_updateExtensionTimer = 2f;
            int level = _forge.GetLevel(true);
            string extensions = string.Join(", ", _forge.GetExtensions().Where(e => e != null).Select(e =>
                $"{Utils.GetPrefabName(e.gameObject)} {Vector3.Distance(e.transform.position, _forge.transform.position):0.0} m"));
            Log.Info($"[E2E] forge is level {level} before {what}; extensions: {extensions}");
            if (level < needed)
            {
                Vector3 forward = Flat(player.transform.forward);
                Vector3 right = Vector3.Cross(Vector3.up, forward);
                Log.Warning($"[E2E] forge lost its level since it was built; adding forge_ext2 again");
                Vector3 extPos = _forge.transform.position - forward * 1.5f;
                Spawn("forge_ext2", At(extPos, GroundY(extPos)), Quaternion.LookRotation(right));
                yield return new WaitForSeconds(3f);
                _forge.m_updateExtensionTimer = 2f;
                level = _forge.GetLevel(true);
            }
            player.SetCraftingStation(_forge);
            Check(level >= needed, $"forge is level {level} for {what} (need {needed})");
        }

        private static IEnumerator EquipWeaponAndCheck(Player player, string token, string displayName, string meshPath, string modelCheck)
        {
            Inventory inventory = player.GetInventory();
            ItemDrop.ItemData weapon = inventory.GetAllItems().FirstOrDefault(i => i.m_shared.m_name == token);
            if (weapon == null)
            {
                Check(false, $"{displayName} is in the inventory to equip");
                yield break;
            }

            player.EquipItem(weapon, true);
            yield return new WaitForSeconds(1.5f);
            Check(player.GetRightItem() == weapon, $"{displayName} is held in the right hand");

            GameObject held = player.GetComponent<VisEquipment>().m_rightItemInstance;
            bool meshShipped = ModAssets.Exists(meshPath);
            MeshRenderer visual = held != null
                ? held.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r => r.name == ItemVisuals.VisualName)
                : null;
            if (meshShipped)
            {
                bool vanillaHidden = held != null && held.GetComponentsInChildren<MeshRenderer>(false)
                    .All(r => r == visual || !r.enabled);
                Check(visual != null && visual.enabled && visual.gameObject.activeInHierarchy && vanillaHidden, modelCheck);
            }
            else
            {
                Skip($"held {displayName} model ({meshPath} is not in Assets yet)");
            }
        }

        private static IEnumerator WeaponShots(Player player, string prefix)
        {
            Vector3 forward = Flat(player.transform.forward);
            Vector3 right = Vector3.Cross(Vector3.up, forward);
            Vector3 chest = player.transform.position + Vector3.up * 1.1f;
            GameObject held = player.GetComponent<VisEquipment>().m_rightItemInstance;
            Renderer heldRenderer = held != null
                ? held.GetComponentsInChildren<MeshRenderer>(false).FirstOrDefault(r => r.enabled)
                : null;
            Vector3 grip = heldRenderer != null ? heldRenderer.bounds.center : chest;

            FreeCamera(chest + forward * 2.4f + Vector3.up * 0.2f, chest);
            yield return new WaitForSeconds(2f);
            yield return Screenshot(prefix + "_held_front");

            FreeCamera(chest + right * 2.4f + Vector3.up * 0.2f, chest);
            yield return new WaitForSeconds(2f);
            yield return Screenshot(prefix + "_held_side");

            // At 1.2 m the player was not in the shot (the game seems to hide the local player when the camera is close); 1.8 m works.
            FreeCamera(grip + (forward + right).normalized * 1.8f + Vector3.up * 0.3f, grip);
            yield return new WaitForSeconds(2f);
            yield return Screenshot(prefix + "_held_closeup");
            EndFreeCamera();
        }

        private static IEnumerator RootedOnHit(Player player)
        {
            Vector3 forward = Flat(player.transform.forward);
            int rootedHash = ElderModule.RootedEffectName.GetStableHashCode();
            ItemDrop.ItemData mace = player.GetRightItem();
            if (mace == null || mace.m_shared.m_attackStatusEffect == null)
            {
                Check(false, "the held mace has an on-hit status effect");
                yield break;
            }

            // Make the roll certain for the test; the shared data is restored afterwards.
            float chance = mace.m_shared.m_attackStatusEffectChance;
            mace.m_shared.m_attackStatusEffectChance = 1f;

            GameObject go = SpawnOnGround("Boar", player.transform.position + forward * 1.6f, Quaternion.LookRotation(-forward));
            yield return new WaitForSeconds(1f);
            Character boar = go != null ? go.GetComponent<Character>() : null;
            if (boar == null)
            {
                Check(false, "a boar spawned to hit");
                mace.m_shared.m_attackStatusEffectChance = chance;
                yield break;
            }

            // Keep it still and alive so the effect can be checked after the hit.
            BaseAI ai = boar.GetComponent<BaseAI>();
            if (ai != null)
            {
                ai.enabled = false;
            }
            boar.SetMaxHealth(5000f);
            boar.SetHealth(5000f);
            yield return new WaitForSeconds(0.5f);

            player.SetLookDir((boar.transform.position - player.transform.position).normalized);
            float before = boar.GetHealth();
            bool started = player.StartAttack(boar, false);
            float until = Time.time + 4f;
            while (Time.time < until && !boar.GetSEMan().HaveStatusEffect(rootedHash))
            {
                yield return new WaitForSeconds(0.1f);
            }
            float damage = before - boar.GetHealth();
            Check(started && damage > 0f, $"a swing of the Rootbound Mace hits the boar for {damage:0.#}");

            StatusEffect rooted = boar.GetSEMan().GetStatusEffect(rootedHash);
            Check(rooted != null, $"the hit roots the boar ({(rooted != null ? rooted.name : "no effect")})");

            float speed = 1f;
            boar.GetSEMan().ApplyStatusEffectSpeedMods(ref speed, forward);
            float slow = Plugin.Instance.Modules.OfType<ElderModule>().First().Config.RootedSlow.Value;
            Check(Mathf.Abs(speed - (1f - slow)) < 0.01f, $"a rooted boar moves at {speed:0.##}x speed (expected {1f - slow:0.##}x)");

            if (rooted != null)
            {
                FreeCamera(boar.transform.position + (forward * -1f + Vector3.Cross(Vector3.up, forward)).normalized * 3f + Vector3.up * 1.8f,
                    boar.transform.position + Vector3.up * 0.5f);
                yield return new WaitForSeconds(1f);
                yield return Screenshot("rooted_boar");
                EndFreeCamera();
            }

            mace.m_shared.m_attackStatusEffectChance = chance;
            ZNetScene.instance.Destroy(boar.gameObject);
            yield return new WaitForSeconds(0.5f);
        }

        private static IEnumerator SpiritOnHit(Player player)
        {
            ItemDrop.ItemData sword = player.GetRightItem();
            if (sword == null || sword.m_shared.m_name != "$item_bossspoils_bonesword")
            {
                Check(false, "the Bone Sword is held for the hit test");
                yield break;
            }

            // By now the forge and its anvils stand beside the player, and a melee swing
            // stops at the first thing it meets, so face a direction with nothing in the way.
            Quaternion facing = player.transform.rotation;
            Vector3 forward = ClearSwingDirection(player);
            player.transform.rotation = Quaternion.LookRotation(forward);
            player.SetLookDir(forward);

            GameObject go = SpawnOnGround("Boar", player.transform.position + forward * 1.6f, Quaternion.LookRotation(-forward));
            yield return new WaitForSeconds(1f);
            Character boar = go != null ? go.GetComponent<Character>() : null;
            if (boar == null)
            {
                Check(false, "a boar spawned to hit");
                yield break;
            }

            BaseAI ai = boar.GetComponent<BaseAI>();
            if (ai != null)
            {
                ai.enabled = false;
            }
            boar.SetMaxHealth(5000f);
            boar.SetHealth(5000f);
            yield return new WaitForSeconds(0.5f);
            // Record the hit as the game builds it, before the boar's resistances apply.
            HitRecorder.Target = boar;
            HitRecorder.Hit = null;
            foreach (string name in new[] { "SwordIron", "MaceIron", BonemassModule.SwordPrefab })
            {
                Attack a = ObjectDB.instance.GetItemPrefab(name)?.GetComponent<ItemDrop>()?.m_itemData.m_shared.m_attack;
                if (a != null)
                {
                    Log.Info($"[E2E] {name} attack: range {a.m_attackRange}, height {a.m_attackHeight}, offset {a.m_attackOffset}, angle {a.m_attackAngle}, ray width {a.m_attackRayWidth}, max Y angle {a.m_maxYAngle}, hit terrain {a.m_hitTerrain}");
                }
            }


            bool started = false;
            for (int swing = 1; swing <= 3 && HitRecorder.Hit == null; swing++)
            {
                player.SetLookDir(forward);
                yield return new WaitForSeconds(0.3f);
                started |= player.StartAttack(boar, false);
                float until = Time.time + 2.5f;
                while (Time.time < until && HitRecorder.Hit == null)
                {
                    yield return new WaitForSeconds(0.1f);
                }
                Log.Info($"[E2E] sword swing {swing}: started={started}, boar {Vector3.Distance(player.transform.position, boar.transform.position):0.00} m away, {boar.transform.position.y - player.transform.position.y:0.00} m up, health {boar.GetHealth():0.#}/5000, hit recorded={HitRecorder.Hit != null}");
            }
            HitData hit = HitRecorder.Hit;
            HitRecorder.Target = null;

            float slash = hit != null ? hit.m_damage.m_slash : 0f;
            float spirit = hit != null ? hit.m_damage.m_spirit : 0f;
            Check(started && hit != null && slash > 0f, $"a swing of the Bone Sword hits the boar (slash {slash:0.#})");
            // Skill and randomness scale every damage type by the same factor, so the
            // spirit-to-slash ratio must match the sword's.
            float expected = sword.GetDamage().m_spirit / Mathf.Max(0.01f, sword.GetDamage().m_slash);
            float ratio = spirit / Mathf.Max(0.01f, slash);
            Check(spirit > 0f && Mathf.Abs(ratio - expected) < 0.01f,
                $"the hit carries spirit damage {spirit:0.#} (spirit/slash {ratio:0.##}, expected {expected:0.##}; boar takes spirit as {boar.GetDamageModifier(HitData.DamageType.Spirit)})");

            ZNetScene.instance.Destroy(boar.gameObject);
            yield return new WaitForSeconds(0.5f);
            // Later steps lay things out from the player's facing (the ground-shot stage), so
            // turn back to keep them clear of the forge.
            player.transform.rotation = facing;
            player.SetLookDir(facing * Vector3.forward);
        }

        /// <summary>
        /// Dragon armor: equips the three pieces and checks armor, the Dragon's Tide set bonus,
        /// its speed bonus, the worn helmet model, and (against a swing without the set) the
        /// slash bonus and the attack stamina saving.
        /// </summary>
        private static IEnumerator DragonSetChecks(Player player, ModerConfig config)
        {
            Inventory inventory = player.GetInventory();
            ItemDrop.ItemData sword = inventory.GetAllItems().FirstOrDefault(i => i.m_shared.m_name == "$item_bossspoils_bonesword");
            string[] tokens = { "$item_bossspoils_dragontunic", "$item_bossspoils_dragonpants", "$item_bossspoils_dragonhelmet" };
            int setHash = ModerModule.SetEffectName.GetStableHashCode();

            // A swing without the set first, wearing nothing but the sword.
            player.UnequipAllItems();
            yield return new WaitForSeconds(0.5f);
            if (sword != null)
            {
                player.EquipItem(sword, true);
            }
            yield return new WaitForSeconds(1f);
            // Damage carries a random skill roll; pin it so the two swings can be compared.
            SkillRoll.Pinned = true;
            yield return MeasureSwing(player, "without the set");
            float slashWithout = _swingSlash;
            float staminaWithout = _swingStamina;

            // Humanoid.EquipItem refuses while an attack is still playing out.
            float idle = Time.time + 6f;
            while (Time.time < idle && player.InAttack())
            {
                yield return new WaitForSeconds(0.1f);
            }
            // Equip at once rather than through the equip queue, which waits out each piece's
            // equip time one after another.
            foreach (ItemDrop.ItemData item in inventory.GetAllItems().Where(i => tokens.Contains(i.m_shared.m_name)).ToList())
            {
                player.EquipItem(item, false);
            }
            yield return new WaitForSeconds(1.5f);
            string worn = string.Join(", ", inventory.GetAllItems().Where(i => i.m_equipped).Select(i => i.m_shared.m_name));
            Log.Info($"[E2E] wearing: {worn}");
            Check(tokens.All(tk => inventory.GetAllItems().Any(i => i.m_equipped && i.m_shared.m_name == tk)),
                "the Dragon Tunic, Trousers and Helmet are all equipped");

            float armor = player.GetBodyArmor();
            float expectedArmor = config.Tunic.Armor.Value + config.Trousers.Armor.Value + config.Helmet.Armor.Value;
            Check(Mathf.Approximately(armor, expectedArmor), $"body armor with the Dragon Tunic, Trousers and Helmet is {armor} (expected {expectedArmor})");

            bool setActive = player.GetSEMan().HaveStatusEffect(setHash);
            Check(setActive, "Dragon's Tide set bonus is active with all three pieces on");

            float speed = 1f;
            player.GetSEMan().ApplyStatusEffectSpeedMods(ref speed, Flat(player.transform.forward));
            float expectedSpeed = 1f + config.SetSpeedBonus.Value;
            Check(Mathf.Abs(speed - expectedSpeed) < 0.001f, $"Dragon's Tide moves the player at {speed:0.###}x speed (expected {expectedSpeed:0.###}x)");

            VisEquipment vis = player.GetComponent<VisEquipment>();
            GameObject helmet = vis.m_helmetItemInstance;
            if (ModAssets.Exists("meshes/moder/dragon_helmet.vmesh"))
            {
                MeshRenderer visual = helmet != null
                    ? helmet.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r => r.name == ItemVisuals.VisualName)
                    : null;
                bool vanillaHidden = helmet != null && helmet.GetComponentsInChildren<MeshRenderer>(false).All(r => r == visual || !r.enabled);
                Check(visual != null && visual.enabled && visual.gameObject.activeInHierarchy && vanillaHidden,
                    $"the worn helmet shows the Dragon Helmet model on {(helmet != null && helmet.transform.parent != null ? helmet.transform.parent.name : "nothing")}");
            }
            else
            {
                Skip("worn Dragon Helmet model (meshes/moder/dragon_helmet.vmesh is not in Assets yet)");
            }

            yield return MeasureSwing(player, "with the set");
            SkillRoll.Pinned = false;

            float slashRatio = _swingSlash / Mathf.Max(0.01f, slashWithout);
            float expectedSlash = 1f + config.SetSlashBonus.Value;
            Check(slashWithout > 0f && Mathf.Abs(slashRatio - expectedSlash) < 0.01f,
                $"Dragon's Tide raises slash damage {slashWithout:0.#} -> {_swingSlash:0.#} (x{slashRatio:0.###}, expected x{expectedSlash:0.###})");

            float staminaRatio = _swingStamina / Mathf.Max(0.01f, staminaWithout);
            float expectedStamina = 1f - config.SetAttackStaminaReduction.Value;
            Check(staminaWithout > 0f && Mathf.Abs(staminaRatio - expectedStamina) < 0.01f,
                $"Dragon's Tide lowers attack stamina {staminaWithout:0.##} -> {_swingStamina:0.##} (x{staminaRatio:0.###}, expected x{expectedStamina:0.###})");

            if (sword != null)
            {
                player.UnequipItem(sword, false);
            }
            yield return new WaitForSeconds(1f);
            yield return ArmorShots(player, "dragon_armor");

            Transform head = vis.m_helmet;
            if (head != null)
            {
                Vector3 forward = Flat(player.transform.forward);
                Vector3 right = Vector3.Cross(Vector3.up, forward);
                FreeCamera(head.position + (forward + right * 0.7f).normalized * 1.8f + Vector3.up * 0.15f, head.position);
                yield return new WaitForSeconds(2f);
                yield return Screenshot("dragon_helmet_closeup");
                EndFreeCamera();
            }
        }

        private static float _swingSlash;
        private static float _swingStamina;

        /// <summary>
        /// One swing of the held weapon at a still boar. Records the hit as the game builds it
        /// (before the boar's resistances) and the stamina the swing spends.
        /// </summary>
        private static IEnumerator MeasureSwing(Player player, string label)
        {
            _swingSlash = 0f;
            _swingStamina = 0f;
            Quaternion facing = player.transform.rotation;
            Vector3 forward = ClearSwingDirection(player);
            player.transform.rotation = Quaternion.LookRotation(forward);
            player.SetLookDir(forward);

            GameObject go = SpawnOnGround("Boar", player.transform.position + forward * 1.6f, Quaternion.LookRotation(-forward));
            yield return new WaitForSeconds(1f);
            Character boar = go != null ? go.GetComponent<Character>() : null;
            if (boar == null)
            {
                Check(false, $"a boar spawned to hit {label}");
                yield break;
            }

            BaseAI ai = boar.GetComponent<BaseAI>();
            if (ai != null)
            {
                ai.enabled = false;
            }
            boar.SetMaxHealth(5000f);
            boar.SetHealth(5000f);
            // Let any earlier attack chain run out so this is a first swing.
            yield return new WaitForSeconds(3f);

            HitRecorder.Target = boar;
            HitRecorder.Hit = null;
            StaminaRecorder.Target = player;
            bool started = false;
            float swingStamina = -1f;
            for (int swing = 1; swing <= 3 && HitRecorder.Hit == null; swing++)
            {
                if (swing > 1)
                {
                    yield return new WaitForSeconds(3f);
                }
                // An attack started while a weapon is still being drawn is queued, not swung.
                float ready = Time.time + 5f;
                while (Time.time < ready && ((player.GetRightItem() != null && player.IsEquipActionQueued(player.GetRightItem())) || player.InAttack()))
                {
                    yield return new WaitForSeconds(0.1f);
                }
                // The boar can drift (pushed by the player or sliding downhill): put it back
                // 1.6 m in front before every swing so a retry is a fair second try.
                Vector3 spot = player.transform.position + forward * 1.6f;
                if (ZoneSystem.instance != null && ZoneSystem.instance.GetSolidHeight(spot, out float ground))
                {
                    spot.y = ground;
                }
                boar.transform.position = spot;
                if (boar.GetComponent<Rigidbody>() is Rigidbody body)
                {
                    body.position = spot;
                    body.linearVelocity = Vector3.zero;
                }
                player.SetLookDir(forward);
                yield return new WaitForSeconds(0.3f);
                StaminaRecorder.First = -1f;
                bool thisSwing = player.StartAttack(boar, false);
                started |= thisSwing;
                float until = Time.time + 2.5f;
                while (Time.time < until && HitRecorder.Hit == null)
                {
                    yield return new WaitForSeconds(0.1f);
                }
                swingStamina = StaminaRecorder.First;
                Log.Info($"[E2E] swing {label} {swing}: started={thisSwing}, boar {Vector3.Distance(player.transform.position, boar.transform.position):0.00} m away, health {boar.GetHealth():0.#}/5000, hit recorded={HitRecorder.Hit != null}, stamina {swingStamina:0.###}");
            }
            HitData hit = HitRecorder.Hit;
            HitRecorder.Target = null;
            StaminaRecorder.Target = null;

            _swingSlash = hit != null ? hit.m_damage.m_slash : 0f;
            _swingStamina = Mathf.Max(0f, swingStamina);
            Log.Info($"[E2E] swing {label}: started={started}, slash {_swingSlash:0.##}, pierce {(hit != null ? hit.m_damage.m_pierce : 0f):0.##}, stamina {_swingStamina:0.###}");
            Check(started && hit != null && _swingSlash > 0f && _swingStamina > 0f,
                $"a Bone Sword swing {label} hits the boar (slash {_swingSlash:0.#}, stamina {_swingStamina:0.##})");

            ZNetScene.instance.Destroy(boar.gameObject);
            yield return new WaitForSeconds(0.5f);
            player.transform.rotation = facing;
            player.SetLookDir(facing * Vector3.forward);
        }

        /// <summary>Test only: while pinned, the random skill roll on damage is always 1.</summary>
        [HarmonyPatch(typeof(Skills), nameof(Skills.GetRandomSkillFactor))]
        private static class SkillRoll
        {
            public static bool Pinned;

            private static void Postfix(ref float __result)
            {
                if (Pinned)
                {
                    __result = 1f;
                }
            }
        }

        /// <summary>Test only: keeps the first stamina cost one player pays.</summary>
        [HarmonyPatch(typeof(Player), nameof(Player.UseStamina))]
        private static class StaminaRecorder
        {
            public static Player Target;
            public static float First = -1f;

            private static void Prefix(Player __instance, float v)
            {
                if (Target != null && __instance == Target && First < 0f && v > 0f)
                {
                    First = v;
                }
            }
        }

        /// <summary>
        /// A level direction from the player with nothing solid within 3 m at swing height across
        /// the whole 90 degree arc of a sword swing, so the swing neither stops on nor breaks the
        /// forge and its extensions standing nearby.
        /// </summary>
        private static Vector3 ClearSwingDirection(Player player)
        {
            Vector3 start = Flat(player.transform.forward);
            for (int i = 0; i < 16; i++)
            {
                Vector3 dir = Quaternion.Euler(0f, i * 22.5f, 0f) * start;
                bool blocked = new[] { -50f, -25f, 0f, 25f, 50f }.Any(arc => new[] { 0.5f, 1f }.Any(h =>
                    Physics.RaycastAll(player.transform.position + Vector3.up * h, Quaternion.Euler(0f, arc, 0f) * dir, 3f)
                    .Any(hit => hit.collider.GetComponentInParent<Character>() == null
                                && hit.collider.GetComponentInParent<ItemDrop>() == null
                                && hit.collider.GetComponentInParent<Heightmap>() == null)));
                if (!blocked)
                {
                    Log.Info($"[E2E] hit test faces {i * 22.5f} degrees from the player's facing");
                    return dir;
                }
            }
            Log.Warning("[E2E] no direction is clear for a whole swing arc; facing forward");
            return start;
        }

        /// <summary>Test only: keeps a copy of the next hit on one character.</summary>
        [HarmonyPatch(typeof(Character), nameof(Character.Damage))]
        private static class HitRecorder
        {
            public static Character Target;
            public static HitData Hit;

            private static void Prefix(Character __instance, HitData hit)
            {
                if (Target != null && __instance == Target && Hit == null)
                {
                    Hit = hit.Clone();
                }
            }
        }

        // ------------------------------------------------------------------ helpers

        private static void Skip(string what)
        {
            Results.Add("SKIP " + what);
            Log.Info("[E2E] SKIP " + what);
        }

        private static void Finish()
        {
            if (_finished)
            {
                return;
            }
            _finished = true;
            int failed = Results.Count(r => r.Contains("FAIL"));
            int passed = Results.Count(r => r.Contains("PASS"));
            int skipped = Results.Count(r => r.Contains("SKIP"));
            string summary = $"[E2E] finished: {passed} passed, {failed} failed" + (skipped > 0 ? $", {skipped} skipped" : "");
            Results.Add(summary);
            if (failed == 0) Log.Message(summary); else Log.Error(summary);

            Directory.CreateDirectory(OutputFolder);
            File.WriteAllText(Path.Combine(OutputFolder, "results.txt"), string.Join("\n", Results), Encoding.UTF8);

            if (_quitAfter.Value)
            {
                Plugin.Instance.StartCoroutine(QuitSoon());
            }
        }

        private static IEnumerator QuitSoon()
        {
            yield return new WaitForSeconds(2f);
            Application.Quit();
        }

        private static void Check(bool ok, string what)
        {
            string line = $"{(ok ? "PASS" : "FAIL")} {what}";
            Results.Add(line);
            if (ok) Log.Info("[E2E] " + line); else Log.Warning("[E2E] " + line);
        }

        private static int Count(IEnumerable<ItemDrop> drops, string prefab) =>
            drops.Where(d => d != null && Utils.GetPrefabName(d.gameObject) == prefab).Sum(d => d.m_itemData.m_stack);

        private static Vector3 Flat(Vector3 v)
        {
            v.y = 0f;
            return v.sqrMagnitude < 0.001f ? Vector3.forward : v.normalized;
        }

        private static GameObject SpawnOnGround(string prefabName, Vector3 pos, Quaternion rotation) =>
            Spawn(prefabName, At(pos, GroundY(pos) + 0.25f), rotation);

        private static GameObject Spawn(string prefabName, Vector3 pos, Quaternion rotation)
        {
            GameObject prefab = ZNetScene.instance.GetPrefab(prefabName);
            if (prefab == null)
            {
                Log.Warning($"[E2E] prefab {prefabName} not found");
                return null;
            }
            return Object.Instantiate(prefab, pos, rotation);
        }

        private static float GroundY(Vector3 pos) => ZoneSystem.instance.GetSolidHeight(pos);

        private static Vector3 At(Vector3 pos, float y) => new Vector3(pos.x, y, pos.z);

        private static void SetTimeOfDay(float fraction)
        {
            EnvMan.instance.m_debugTimeOfDay = true;
            EnvMan.instance.m_debugTime = fraction;
        }

        private static GameObject _cameraTarget;

        private static void FreeCamera(Vector3 position, Vector3 lookAt)
        {
            GameCamera cam = GameCamera.instance;
            if (!cam.m_freeFly)
            {
                cam.ToggleFreeFly();
            }

            if (_cameraTarget == null)
            {
                _cameraTarget = new GameObject("bossspoils_camera_target");
            }
            _cameraTarget.transform.position = lookAt;

            cam.m_freeFlySmooth = 0.05f;
            cam.m_freeFlyVel = Vector3.zero;
            cam.m_freeFlyLockon = null;
            cam.m_freeFlyTarget = _cameraTarget.transform;
            cam.m_freeFlyTargetOffset = Vector3.zero;
            cam.transform.position = position;
            Vector3 dir = (lookAt - position).normalized;
            cam.m_freeFlyYaw = Mathf.Atan2(dir.x, dir.z) * Mathf.Rad2Deg;
            cam.m_freeFlyPitch = -Mathf.Asin(dir.y) * Mathf.Rad2Deg;
            cam.transform.rotation = Quaternion.LookRotation(dir, Vector3.up);
        }

        private static void EndFreeCamera()
        {
            GameCamera cam = GameCamera.instance;
            cam.m_freeFlyTarget = null;
            if (cam.m_freeFly)
            {
                cam.ToggleFreeFly();
            }
        }

        private static IEnumerator Screenshot(string name)
        {
            yield return new WaitForEndOfFrame();
            Texture2D shot = ScreenCapture.CaptureScreenshotAsTexture();
            string path = Path.Combine(OutputFolder, name + ".png");
            File.WriteAllBytes(path, shot.EncodeToPNG());
            Object.Destroy(shot);
            Log.Info($"[E2E] screenshot {path}");
        }
    }
}
