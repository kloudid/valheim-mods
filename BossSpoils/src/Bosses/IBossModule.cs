using System.Collections.Generic;
using BepInEx.Configuration;

namespace BossSpoils.Bosses
{
    /// <summary>
    /// One boss's extra drop and the gear made from it. Add a new boss by
    /// implementing this and registering it in Plugin.Awake.
    /// </summary>
    internal interface IBossModule
    {
        /// <summary>Vanilla prefab name of the boss, e.g. "Eikthyr".</summary>
        string BossPrefabName { get; }

        /// <summary>Bind this boss's settings. Called once from Plugin.Awake.</summary>
        void BindConfig(ConfigFile config);

        /// <summary>Create items, recipes, status effects and the extra drop. Vanilla prefabs are loaded.</summary>
        void CreateContent();

        /// <summary>
        /// Checks the content landed in the game correctly. Each line starts with PASS, FAIL or SKIP.
        /// On the main menu Jotunn only copies items, so recipes and status effects are checked in a world.
        /// </summary>
        IEnumerable<string> RunSelfTest(bool inWorld);
    }
}
