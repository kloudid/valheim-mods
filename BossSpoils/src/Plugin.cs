using System.Collections.Generic;
using BepInEx;
using BossSpoils.Bosses;
using BossSpoils.Bosses.Eikthyr;
using BossSpoils.Bosses.Bonemass;
using BossSpoils.Bosses.Elder;
using BossSpoils.Bosses.Fader;
using BossSpoils.Bosses.Moder;
using BossSpoils.Bosses.Queen;
using BossSpoils.Bosses.Yagluth;
using BossSpoils.Core;
using BossSpoils.Diagnostics;
using HarmonyLib;
using Jotunn.Managers;
using Jotunn.Utils;

namespace BossSpoils
{
    /// <summary>
    /// Boss Spoils: every Valheim boss drops an extra, boss-themed crafting material
    /// that turns into a small set of unique gear. Each boss lives in its own module
    /// under Bosses/ so they can be added one at a time.
    /// </summary>
    [BepInPlugin(ModGuid, ModName, ModVersion)]
    [BepInDependency(Jotunn.Main.ModGuid, "2.30.0")]
    [NetworkCompatibility(CompatibilityLevel.EveryoneMustHaveMod, VersionStrictness.Minor)]
    public class Plugin : BaseUnityPlugin
    {
        public const string ModGuid = "kloudid.BossSpoils";
        public const string ModName = "Boss Spoils";
        public const string ModVersion = "0.8.20";

        internal static Plugin Instance { get; private set; }

        private readonly List<IBossModule> _modules = new List<IBossModule>();
        internal IReadOnlyList<IBossModule> Modules => _modules;
        private Harmony _harmony;

        private void Awake()
        {
            Instance = this;
            Log.Init(Logger);
            ModAssets.Init(Info.Location);

            LocalizationLoader.LoadAll();

            _modules.Add(new EikthyrModule());
            _modules.Add(new ElderModule());
            _modules.Add(new BonemassModule());
            _modules.Add(new ModerModule());
            _modules.Add(new YagluthModule());
            _modules.Add(new QueenModule());
            _modules.Add(new FaderModule());

            foreach (IBossModule module in _modules)
            {
                module.BindConfig(Config);
            }

            // Vanilla prefabs (bosses, armor, materials) can only be cloned once the
            // game has loaded them, which Jotunn signals with this event.
            PrefabManager.OnVanillaPrefabsAvailable += OnVanillaPrefabsAvailable;

            SelfTest.Register(_modules);

            var dumpOnMenu = Config.Bind("Developer", "Dump reference data on main menu", false,
                "Writes the player body mesh, bones and vanilla armor textures to BossSpoils/dumps each time the main menu loads. Only needed to make new armor art.");
            ItemManager.OnItemsRegisteredFejd += () =>
            {
                if (dumpOnMenu.Value)
                {
                    DumpCommand.DumpAll();
                }
            };
            InGameTest.Bind(Config);
            CommandManager.Instance.AddConsoleCommand(new SelfTestCommand(_modules));
            CommandManager.Instance.AddConsoleCommand(new DumpCommand());

            _harmony = new Harmony(ModGuid);
            _harmony.PatchAll(typeof(Plugin).Assembly);

            Log.Info($"{ModName} {ModVersion} loaded with {_modules.Count} boss module(s).");
        }

        private void OnVanillaPrefabsAvailable()
        {
            PrefabManager.OnVanillaPrefabsAvailable -= OnVanillaPrefabsAvailable;

            foreach (IBossModule module in _modules)
            {
                try
                {
                    module.CreateContent();
                }
                catch (System.Exception ex)
                {
                    Log.Error($"Boss module '{module.BossPrefabName}' failed to create its content: {ex}");
                }
            }
        }

        private void OnDestroy()
        {
            _harmony?.UnpatchSelf();
        }
    }
}
