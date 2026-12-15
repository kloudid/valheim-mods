using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using BepInEx.Configuration;
using BossSpoils.Bosses.Eikthyr;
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

            Plugin.Instance.StartCoroutine(RunInWorld());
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
            foreach (string line in SelfTest.Run(Plugin.Instance.Modules, "e2e", inWorld: true).Where(l => l.Contains("PASS") || l.Contains("FAIL")))
            {
                Results.Add(line);
            }

            yield return StageGroundShots(player);

            // First kill: Mystical Leather for the tunic.
            yield return KillEikthyrAndCollect(player, 1);
            yield return BuildWorkbench(player);
            yield return CraftingScreenshot(player, EikthyrModule.TunicPrefab);
            yield return Craft(player, EikthyrModule.TunicPrefab, upgrade: false);

            // Second kill: Mystical Leather for the pants.
            yield return KillEikthyrAndCollect(player, 2);
            yield return Craft(player, EikthyrModule.PantsPrefab, upgrade: false);

            // Upgrade the tunic to quality 2 (needs Deer Hide, Hard Antler and workbench level 3).
            player.GetInventory().AddItem("DeerHide", 4, 1, 0, 0L, "", false, true);
            yield return Craft(player, EikthyrModule.TunicPrefab, upgrade: true);

            yield return EquipAndCheck(player);
            yield return ArmorShots(player);
            yield return InventoryShot(player);

            Finish();
        }

        // ------------------------------------------------------------------ steps

        private static IEnumerator StageGroundShots(Player player)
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

            float dropY = floorY + 0.5f;
            var spawned = new List<GameObject>
            {
                Spawn(EikthyrModule.TunicPrefab, At(center - right * 1.1f, dropY), Quaternion.LookRotation(forward)),
                Spawn(EikthyrModule.LeatherPrefab, At(center + forward * 0.2f, dropY), Quaternion.LookRotation(forward)),
                Spawn(EikthyrModule.PantsPrefab, At(center + right * 1.1f, dropY), Quaternion.LookRotation(forward)),
            };
            yield return new WaitForSeconds(4f);

            Vector3 look = At(center, floorY + 0.1f);
            FreeCamera(look - forward * 2.4f + Vector3.up * 1.7f, look);
            yield return new WaitForSeconds(1.5f);
            yield return Screenshot("ground_day");

            SetTimeOfDay(0.0f);
            yield return new WaitForSeconds(2.5f);
            yield return Screenshot("ground_night");
            SetTimeOfDay(0.5f);

            string[] names = { "ground_tunic_closeup", "ground_leather_closeup", "ground_pants_closeup" };
            for (int i = 0; i < spawned.Count; i++)
            {
                Vector3 close = spawned[i] != null ? spawned[i].transform.position : look;
                FreeCamera(close - forward * 0.9f + Vector3.up * 0.8f, close);
                yield return new WaitForSeconds(1.5f);
                yield return Screenshot(names[i]);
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
            Vector3 bossPos = player.transform.position + forward * 9f - right * 4f;
            var existing = new HashSet<ItemDrop>(Object.FindObjectsByType<ItemDrop>(FindObjectsSortMode.None));

            GameObject boss = SpawnOnGround("Eikthyr", bossPos, Quaternion.LookRotation(-forward));
            yield return new WaitForSeconds(2f);

            Character character = boss != null ? boss.GetComponent<Character>() : null;
            Check(character != null, $"round {round}: Eikthyr spawned");
            if (character == null)
            {
                yield break;
            }

            character.SetHealth(0f);
            float killTime = Time.time;

            // The boss's drops fall out of its ragdoll when the body fades, some
            // seconds after the kill, so wait for them instead of counting at once.
            const int expected = 6;
            List<ItemDrop> drops = new List<ItemDrop>();
            float until = Time.time + 60f;
            float firstSeen = -1f;
            while (Time.time < until)
            {
                yield return new WaitForSeconds(1f);
                drops = Object.FindObjectsByType<ItemDrop>(FindObjectsSortMode.None)
                    .Where(d => !existing.Contains(d) && Vector3.Distance(d.transform.position, bossPos) < 40f)
                    .ToList();
                if (firstSeen < 0f && Count(drops, EikthyrModule.LeatherPrefab) > 0)
                {
                    firstSeen = Time.time;
                    Log.Info($"[E2E] round {round}: Mystical Leather appeared {Time.time - killTime:0}s after the kill");
                }
                if (firstSeen > 0f && Time.time - firstSeen > 4f)
                {
                    break;
                }
            }

            int leather = Count(drops, EikthyrModule.LeatherPrefab);
            int antler = Count(drops, "HardAntler");
            int trophy = Count(drops, "TrophyEikthyr");
            Check(leather == expected, $"round {round}: Eikthyr dropped {leather} Mystical Leather (expected {expected}), {antler} Hard Antler, {trophy} trophy");

            if (round == 1)
            {
                List<Vector3> leatherSpots = drops.Where(d => d != null && Utils.GetPrefabName(d.gameObject) == EikthyrModule.LeatherPrefab)
                    .Select(d => d.transform.position).ToList();
                Vector3 pile = leatherSpots.Count > 0
                    ? leatherSpots.Aggregate(Vector3.zero, (a, b) => a + b) / leatherSpots.Count
                    : bossPos;
                Vector3 cam = pile - forward * 3f + right * 1.2f;
                cam.y = Mathf.Max(GroundY(cam), pile.y) + 2.2f;
                FreeCamera(cam, pile);
                yield return new WaitForSeconds(1.5f);
                yield return Screenshot("eikthyr_drop");
                EndFreeCamera();
            }

            Inventory inventory = player.GetInventory();
            int before = inventory.CountItems("$item_bossspoils_mysticalleather");
            foreach (ItemDrop drop in drops.Where(d => d != null))
            {
                player.Pickup(drop.gameObject, false, false);
            }
            yield return new WaitForSeconds(1f);
            int after = inventory.CountItems("$item_bossspoils_mysticalleather");
            Check(after - before == expected, $"round {round}: picked up {after - before} Mystical Leather into the inventory");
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

        private static IEnumerator CraftingScreenshot(Player player, string prefab)
        {
            InventoryGui gui = InventoryGui.instance;
            // Open the workbench the way a player does, by interacting with it.
            if (_workbench != null)
            {
                _workbench.Interact(player, false, false);
            }
            yield return new WaitForSeconds(1f);
            Check(InventoryGui.IsVisible() && player.GetCurrentCraftingStation() == _workbench, "using the workbench opens the crafting menu");
            gui.OnTabCraftPressed();
            yield return new WaitForSeconds(0.5f);
            int index = gui.m_availableRecipes.FindIndex(r => r.Recipe != null && r.Recipe.m_item != null && r.Recipe.m_item.name == prefab);
            Check(index >= 0, $"{prefab} is listed at the workbench");
            if (index >= 0)
            {
                gui.SetRecipe(index, true);
            }
            yield return new WaitForSeconds(0.8f);
            yield return Screenshot("crafting_" + prefab);
            gui.Hide();
            yield return new WaitForSeconds(0.5f);
        }

        private static IEnumerator Craft(Player player, string prefab, bool upgrade)
        {
            Recipe recipe = ObjectDB.instance.m_recipes.FirstOrDefault(r => r.m_item != null && r.m_item.name == prefab);
            Inventory inventory = player.GetInventory();
            string token = recipe != null ? recipe.m_item.m_itemData.m_shared.m_name : "?";
            ItemDrop.ItemData existing = upgrade ? inventory.GetAllItems().FirstOrDefault(i => i.m_shared.m_name == token) : null;
            int quality = upgrade && existing != null ? existing.m_quality + 1 : 1;

            player.SetCraftingStation(_workbench);
            player.UpdateKnownRecipesList();
            bool known = recipe != null && player.IsRecipeKnown(recipe.m_item.m_itemData.m_shared.m_name);
            bool station = recipe != null && player.RequiredCraftingStation(recipe, quality, true);
            bool haveMaterials = recipe != null && player.HaveRequirements(recipe, false, quality, 1);
            Check(known && station && haveMaterials,
                $"{prefab} q{quality}: recipe known={known}, station ok={station}, materials ok={haveMaterials}");

            int leatherBefore = inventory.CountItems("$item_bossspoils_mysticalleather");
            InventoryGui gui = InventoryGui.instance;
            gui.m_craftRecipe = recipe;
            gui.m_craftUpgradeItem = existing;
            gui.m_craftVariant = 0;
            gui.DoCrafting(player);
            gui.m_craftRecipe = null;
            gui.m_craftUpgradeItem = null;
            yield return new WaitForSeconds(0.5f);

            ItemDrop.ItemData crafted = inventory.GetAllItems().FirstOrDefault(i => i.m_shared.m_name == token && i.m_quality == quality);
            int leatherUsed = leatherBefore - inventory.CountItems("$item_bossspoils_mysticalleather");
            Check(crafted != null, $"{prefab} q{quality} {(upgrade ? "upgraded" : "crafted")}, used {leatherUsed} Mystical Leather");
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
            float expected = (4f + 2f) + 4f;
            Check(Mathf.Approximately(armor, expected), $"body armor with tunic q2 + pants q1 is {armor} (expected {expected})");

            bool setActive = player.GetSEMan().HaveStatusEffect(EikthyrModule.SetEffectName.GetStableHashCode());
            Check(setActive, "Thunderstag's Stride set bonus is active with both pieces on");

            float movement = player.GetEquipmentMovementModifier();
            Check(movement > 0.04f, $"movement modifier with the pants is {movement:+0.00;-0.00}");
        }

        private static IEnumerator ArmorShots(Player player)
        {
            Vector3 forward = Flat(player.transform.forward);
            Vector3 right = Vector3.Cross(Vector3.up, forward);
            Vector3 chest = player.transform.position + Vector3.up * 1.1f;

            FreeCamera(chest + forward * 2.6f + Vector3.up * 0.3f, chest);
            yield return new WaitForSeconds(2f);
            yield return Screenshot("armor_front");

            FreeCamera(chest + (forward + right).normalized * 2.4f + Vector3.up * 0.4f, chest);
            yield return new WaitForSeconds(2f);
            yield return Screenshot("armor_three_quarter");

            FreeCamera(chest - forward * 2.6f + Vector3.up * 0.3f, chest);
            yield return new WaitForSeconds(2f);
            yield return Screenshot("armor_back");
            EndFreeCamera();
        }

        private static IEnumerator InventoryShot(Player player)
        {
            InventoryGui.instance.Show(null, 1);
            yield return new WaitForSeconds(1.5f);
            yield return Screenshot("inventory");
            InventoryGui.instance.Hide();
        }

        // ------------------------------------------------------------------ helpers

        private static void Finish()
        {
            int failed = Results.Count(r => r.Contains("FAIL"));
            string summary = $"[E2E] finished: {Results.Count - failed} passed, {failed} failed";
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
