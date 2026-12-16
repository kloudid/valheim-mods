using BepInEx.Configuration;
using Jotunn.Extensions;

namespace BossSpoils.Bosses.Elder
{
    /// <summary>
    /// Every number here is a balance guess (see README, "Balance notes").
    /// Synced settings are enforced by the server in multiplayer.
    /// </summary>
    internal sealed class ElderConfig
    {
        public ConfigEntry<bool> DropEnabled;
        public ConfigEntry<int> DropAmount;
        public ConfigEntry<float> DropChance;
        public ConfigEntry<bool> DropOnePerPlayer;

        public ConfigEntry<int> RootsCost;
        public ConfigEntry<int> BronzeCost;
        public ConfigEntry<int> FineWoodCost;
        public ConfigEntry<int> RootsPerUpgrade;
        public ConfigEntry<int> BronzePerUpgrade;
        public ConfigEntry<int> FineWoodPerUpgrade;
        public ConfigEntry<int> StationLevel;
        public ConfigEntry<int> MaxQuality;

        public ConfigEntry<float> Blunt;
        public ConfigEntry<float> BluntPerLevel;
        public ConfigEntry<float> Poison;
        public ConfigEntry<float> PoisonPerLevel;
        public ConfigEntry<float> Durability;
        public ConfigEntry<float> DurabilityPerLevel;
        public ConfigEntry<float> Weight;

        public ConfigEntry<bool> RootedEnabled;
        public ConfigEntry<float> RootedChance;
        public ConfigEntry<float> RootedSlow;
        public ConfigEntry<float> RootedDuration;

        public ConfigEntry<bool> GlowLight;

        public static ElderConfig Bind(ConfigFile file)
        {
            const string drop = "The Elder - Drop";
            const string mace = "The Elder - Rootbound Mace";
            const string rooted = "The Elder - Rooted";
            const string visuals = "The Elder - Visuals";

            return new ElderConfig
            {
                DropEnabled = file.BindConfig(drop, "Enabled", true,
                    "The Elder drops Roots.", true),
                DropAmount = file.BindConfig(drop, "Amount", 5,
                    "Roots dropped per kill.", true, null, new AcceptableValueRange<int>(1, 60)),
                DropChance = file.BindConfig(drop, "Chance", 1f,
                    "Chance of the drop, from 0 to 1.", true, null, new AcceptableValueRange<float>(0f, 1f)),
                DropOnePerPlayer = file.BindConfig(drop, "One stack per player", false,
                    "Drop a full stack for every player nearby instead of one stack per kill.", true),

                RootsCost = file.BindConfig(mace, "Roots cost", 5,
                    "Roots needed to craft the mace. The Elder drops 5 by default, so one kill makes one mace.",
                    true, null, new AcceptableValueRange<int>(1, 60)),
                BronzeCost = file.BindConfig(mace, "Bronze cost", 10,
                    "Bronze needed to craft the mace.", true, null, new AcceptableValueRange<int>(0, 100)),
                FineWoodCost = file.BindConfig(mace, "Fine Wood cost", 10,
                    "Fine Wood needed to craft the mace.", true, null, new AcceptableValueRange<int>(0, 100)),
                RootsPerUpgrade = file.BindConfig(mace, "Roots per upgrade", 1,
                    "Roots needed for each quality upgrade.", true, null, new AcceptableValueRange<int>(0, 20)),
                BronzePerUpgrade = file.BindConfig(mace, "Bronze per upgrade", 5,
                    "Bronze needed for each quality upgrade.", true, null, new AcceptableValueRange<int>(0, 100)),
                FineWoodPerUpgrade = file.BindConfig(mace, "Fine Wood per upgrade", 4,
                    "Fine Wood needed for each quality upgrade.", true, null, new AcceptableValueRange<int>(0, 100)),
                StationLevel = file.BindConfig(mace, "Forge level", 2,
                    "Forge level needed to craft it. Each upgrade needs one level more, like vanilla gear.",
                    true, null, new AcceptableValueRange<int>(1, 7)),
                MaxQuality = file.BindConfig(mace, "Max quality", 4,
                    "Highest upgrade level.", true, null, new AcceptableValueRange<int>(1, 4)),

                Blunt = file.BindConfig(mace, "Blunt damage", 75f,
                    "Blunt damage at quality 1. The Iron Mace has 55.", true, null, new AcceptableValueRange<float>(0f, 500f)),
                BluntPerLevel = file.BindConfig(mace, "Blunt damage per level", 6f,
                    "Blunt damage added per upgrade.", true, null, new AcceptableValueRange<float>(0f, 100f)),
                Poison = file.BindConfig(mace, "Poison damage", 18f,
                    "Poison damage at quality 1, from the thorny roots.", true, null, new AcceptableValueRange<float>(0f, 500f)),
                PoisonPerLevel = file.BindConfig(mace, "Poison damage per level", 4f,
                    "Poison damage added per upgrade.", true, null, new AcceptableValueRange<float>(0f, 100f)),
                Durability = file.BindConfig(mace, "Durability", 200f,
                    "Durability at quality 1.", true, null, new AcceptableValueRange<float>(1f, 5000f)),
                DurabilityPerLevel = file.BindConfig(mace, "Durability per level", 50f,
                    "Durability added per upgrade.", true, null, new AcceptableValueRange<float>(0f, 2000f)),
                Weight = file.BindConfig(mace, "Weight", 2f,
                    "Weight of the mace. The Iron Mace weighs 2.", true, null, new AcceptableValueRange<float>(0f, 50f)),

                RootedEnabled = file.BindConfig(rooted, "Enabled", true,
                    "Hits from the Rootbound Mace can root enemies, slowing them down.", true),
                RootedChance = file.BindConfig(rooted, "Chance", 0.25f,
                    "Chance per hit to root the enemy, from 0 to 1.", true, null, new AcceptableValueRange<float>(0f, 1f)),
                RootedSlow = file.BindConfig(rooted, "Slow", 0.4f,
                    "How much a rooted enemy is slowed: 0.4 is 40% slower.", true, null, new AcceptableValueRange<float>(0f, 0.95f)),
                RootedDuration = file.BindConfig(rooted, "Duration", 4f,
                    "Seconds an enemy stays rooted.", true, null, new AcceptableValueRange<float>(0.5f, 30f)),

                GlowLight = file.BindConfig(visuals, "Glow on the ground", true,
                    "Dropped Roots give off a faint green light. Takes effect after a restart.", false),
            };
        }
    }
}
