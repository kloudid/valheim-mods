using BepInEx.Configuration;
using Jotunn.Extensions;

namespace BossSpoils.Bosses.Fader
{
    /// <summary>Settings for Fader's Emerald Flame Staff. Every number is configurable (see README).</summary>
    internal sealed class FaderConfig
    {
        public ConfigEntry<bool> DropEnabled;
        public ConfigEntry<int> DropAmount;
        public ConfigEntry<float> DropChance;
        public ConfigEntry<bool> DropOnePerPlayer;

        public ConfigEntry<float> Fire;
        public ConfigEntry<float> FirePerLevel;
        public ConfigEntry<float> Poison;
        public ConfigEntry<float> PoisonPerLevel;
        public ConfigEntry<float> Eitr;
        public ConfigEntry<int> MaxQuality;

        public ConfigEntry<bool> UpgradesEnabled;
        public ConfigEntry<int> FlametalPerUpgrade;
        public ConfigEntry<int> FaderDropPerUpgrade;
        public ConfigEntry<int> StationLevel;

        public ConfigEntry<bool> GlowLight;

        public static FaderConfig Bind(ConfigFile file)
        {
            const string drop = "Fader - Drop";
            const string staff = "Fader - Emerald Flame Staff";
            const string upgrades = "Fader - Emerald Flame Staff upgrades";
            const string visuals = "Fader - Visuals";

            return new FaderConfig
            {
                DropEnabled = file.BindConfig(drop, "Enabled", true,
                    "Fader drops the Emerald Flame Staff, ready to use.", true),
                DropAmount = file.BindConfig(drop, "Amount", 1,
                    "Emerald Flame Staffs dropped per kill.", true, null, new AcceptableValueRange<int>(1, 5)),
                DropChance = file.BindConfig(drop, "Chance", 1f,
                    "Chance of the drop, from 0 to 1.", true, null, new AcceptableValueRange<float>(0f, 1f)),
                DropOnePerPlayer = file.BindConfig(drop, "One per player", false,
                    "Drop a staff for every player nearby instead of one per kill.", true),

                Fire = file.BindConfig(staff, "Fire damage", 180f,
                    "Fire damage of each fireball at quality 1. The Staff of Embers does 120 fire and 120 blunt; this staff does no blunt.",
                    true, null, new AcceptableValueRange<float>(0f, 1000f)),
                FirePerLevel = file.BindConfig(staff, "Fire damage per level", 10f,
                    "Fire damage added per upgrade.", true, null, new AcceptableValueRange<float>(0f, 100f)),
                Poison = file.BindConfig(staff, "Poison damage", 60f,
                    "Poison damage of each fireball at quality 1, dealt over time.", true, null, new AcceptableValueRange<float>(0f, 1000f)),
                PoisonPerLevel = file.BindConfig(staff, "Poison damage per level", 4f,
                    "Poison damage added per upgrade.", true, null, new AcceptableValueRange<float>(0f, 100f)),
                Eitr = file.BindConfig(staff, "Eitr per shot", 45f,
                    "Eitr used by each fireball. The Staff of Embers uses 35.", true, null, new AcceptableValueRange<float>(0f, 200f)),
                MaxQuality = file.BindConfig(staff, "Max quality", 4,
                    "Highest upgrade level. 1 means it cannot be upgraded.", true, null, new AcceptableValueRange<int>(1, 4)),

                UpgradesEnabled = file.BindConfig(upgrades, "Enabled", true,
                    "The staff can be upgraded at the galdr table. It can never be crafted new; only Fader drops it. " +
                    "When off, it keeps its quality and can still be repaired at the galdr table.", true),
                FlametalPerUpgrade = file.BindConfig(upgrades, "Flametal per upgrade", 5,
                    "Flametal (FlametalNew) per upgrade level. Like vanilla gear the cost grows with the level: " +
                    "5 to reach quality 2, 10 for quality 3, 15 for quality 4.", true, null, new AcceptableValueRange<int>(0, 100)),
                FaderDropPerUpgrade = file.BindConfig(upgrades, "Fader drop per upgrade", 1,
                    "Fader's own drop (FaderDrop) per upgrade level, growing the same way: 1, 2, 3.",
                    true, null, new AcceptableValueRange<int>(0, 20)),
                StationLevel = file.BindConfig(upgrades, "Galdr table level", 1,
                    "Base galdr table level. Quality 2 needs this plus 1, quality 4 this plus 3.",
                    true, null, new AcceptableValueRange<int>(1, 4)),

                GlowLight = file.BindConfig(visuals, "Glow on the ground", true,
                    "A dropped Emerald Flame Staff gives off a green light. Takes effect after a restart.", false),
            };
        }
    }
}
