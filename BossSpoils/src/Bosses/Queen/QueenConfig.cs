using BepInEx.Configuration;
using Jotunn.Extensions;

namespace BossSpoils.Bosses.Queen
{
    /// <summary>Settings for the Queen's Poison Fang. Every number is configurable (see README).</summary>
    internal sealed class QueenConfig
    {
        public ConfigEntry<bool> DropEnabled;
        public ConfigEntry<int> DropAmount;
        public ConfigEntry<float> DropChance;
        public ConfigEntry<bool> DropOnePerPlayer;

        public ConfigEntry<float> Pierce;
        public ConfigEntry<float> PiercePerLevel;
        public ConfigEntry<float> Poison;
        public ConfigEntry<float> PoisonPerLevel;
        public ConfigEntry<int> MaxQuality;

        public ConfigEntry<bool> UpgradesEnabled;
        public ConfigEntry<int> CarapacePerUpgrade;
        public ConfigEntry<int> MajesticCarapacePerUpgrade;
        public ConfigEntry<int> StationLevel;

        public ConfigEntry<bool> GlowLight;

        public static QueenConfig Bind(ConfigFile file)
        {
            const string drop = "The Queen - Drop";
            const string spear = "The Queen - Poison Fang";
            const string upgrades = "The Queen - Poison Fang upgrades";
            const string visuals = "The Queen - Visuals";

            return new QueenConfig
            {
                DropEnabled = file.BindConfig(drop, "Enabled", true,
                    "The Queen drops the Poison Fang, ready to use.", true),
                DropAmount = file.BindConfig(drop, "Amount", 1,
                    "Poison Fangs dropped per kill.", true, null, new AcceptableValueRange<int>(1, 5)),
                DropChance = file.BindConfig(drop, "Chance", 1f,
                    "Chance of the drop, from 0 to 1.", true, null, new AcceptableValueRange<float>(0f, 1f)),
                DropOnePerPlayer = file.BindConfig(drop, "One per player", false,
                    "Drop a Poison Fang for every player nearby instead of one per kill.", true),

                Pierce = file.BindConfig(spear, "Pierce damage", 130f,
                    "Pierce damage at quality 1. The Carapace Spear does 115.", true, null, new AcceptableValueRange<float>(0f, 500f)),
                PiercePerLevel = file.BindConfig(spear, "Pierce damage per level", 6f,
                    "Pierce damage added per upgrade. Same as the Carapace Spear.", true, null, new AcceptableValueRange<float>(0f, 50f)),
                Poison = file.BindConfig(spear, "Poison damage", 35f,
                    "Poison damage at quality 1, dealt over time.", true, null, new AcceptableValueRange<float>(0f, 500f)),
                PoisonPerLevel = file.BindConfig(spear, "Poison damage per level", 3f,
                    "Poison damage added per upgrade.", true, null, new AcceptableValueRange<float>(0f, 50f)),
                MaxQuality = file.BindConfig(spear, "Max quality", 4,
                    "Highest upgrade level. 1 means it cannot be upgraded.", true, null, new AcceptableValueRange<int>(1, 4)),

                UpgradesEnabled = file.BindConfig(upgrades, "Enabled", true,
                    "The Poison Fang can be upgraded at the black forge. It can never be crafted new; only the Queen drops it. " +
                    "When off, it keeps its quality and can still be repaired at the black forge.", true),
                CarapacePerUpgrade = file.BindConfig(upgrades, "Carapace per upgrade", 5,
                    "Carapace per upgrade level. Like vanilla gear the cost grows with the level: " +
                    "5 to reach quality 2, 10 for quality 3, 15 for quality 4.", true, null, new AcceptableValueRange<int>(0, 100)),
                MajesticCarapacePerUpgrade = file.BindConfig(upgrades, "Majestic Carapace per upgrade", 2,
                    "Majestic Carapace (the Queen's own drop) per upgrade level, growing the same way: 2, 4, 6.",
                    true, null, new AcceptableValueRange<int>(0, 20)),
                StationLevel = file.BindConfig(upgrades, "Black forge level", 1,
                    "Base black forge level, as for the Carapace Spear. Quality 2 needs this plus 1, quality 4 this plus 3.",
                    true, null, new AcceptableValueRange<int>(1, 4)),

                GlowLight = file.BindConfig(visuals, "Glow on the ground", true,
                    "A dropped Poison Fang gives off a faint sickly green light. It does not glow in the hand. Takes effect after a restart.", false),
            };
        }
    }
}
