using BepInEx.Configuration;
using Jotunn.Extensions;

namespace BossSpoils.Bosses.Bonemass
{
    /// <summary>
    /// Every number here is a balance guess (see README, "Balance notes").
    /// Synced settings are enforced by the server in multiplayer.
    /// </summary>
    internal sealed class BonemassConfig
    {
        public ConfigEntry<bool> DropEnabled;
        public ConfigEntry<int> DropAmount;
        public ConfigEntry<float> DropChance;
        public ConfigEntry<bool> DropOnePerPlayer;

        public ConfigEntry<int> FragmentsCost;
        public ConfigEntry<int> IronCost;
        public ConfigEntry<int> BoneFragmentsCost;
        public ConfigEntry<int> FragmentsPerUpgrade;
        public ConfigEntry<int> IronPerUpgrade;
        public ConfigEntry<int> BoneFragmentsPerUpgrade;
        public ConfigEntry<int> StationLevel;
        public ConfigEntry<int> MaxQuality;

        public ConfigEntry<float> Slash;
        public ConfigEntry<float> SlashPerLevel;
        public ConfigEntry<float> Spirit;
        public ConfigEntry<float> SpiritPerLevel;
        public ConfigEntry<float> Durability;
        public ConfigEntry<float> DurabilityPerLevel;
        public ConfigEntry<float> Weight;

        public ConfigEntry<bool> GlowLight;

        public static BonemassConfig Bind(ConfigFile file)
        {
            const string drop = "Bonemass - Drop";
            const string sword = "Bonemass - Bone Sword";
            const string visuals = "Bonemass - Visuals";

            return new BonemassConfig
            {
                DropEnabled = file.BindConfig(drop, "Enabled", true,
                    "Bonemass drops Legendary Bone Fragments.", true),
                DropAmount = file.BindConfig(drop, "Amount", 5,
                    "Legendary Bone Fragments dropped per kill.", true, null, new AcceptableValueRange<int>(1, 60)),
                DropChance = file.BindConfig(drop, "Chance", 1f,
                    "Chance of the drop, from 0 to 1.", true, null, new AcceptableValueRange<float>(0f, 1f)),
                DropOnePerPlayer = file.BindConfig(drop, "One stack per player", false,
                    "Drop a full stack for every player nearby instead of one stack per kill.", true),

                FragmentsCost = file.BindConfig(sword, "Legendary Bone Fragments cost", 5,
                    "Legendary Bone Fragments needed to craft the sword. Bonemass drops 5 by default, so one kill makes one sword.",
                    true, null, new AcceptableValueRange<int>(1, 60)),
                IronCost = file.BindConfig(sword, "Iron cost", 15,
                    "Iron needed to craft the sword.", true, null, new AcceptableValueRange<int>(0, 100)),
                BoneFragmentsCost = file.BindConfig(sword, "Bone Fragments cost", 10,
                    "Ordinary Bone Fragments needed to craft the sword.", true, null, new AcceptableValueRange<int>(0, 100)),
                FragmentsPerUpgrade = file.BindConfig(sword, "Legendary Bone Fragments per upgrade", 1,
                    "Legendary Bone Fragments needed for each quality upgrade.", true, null, new AcceptableValueRange<int>(0, 20)),
                IronPerUpgrade = file.BindConfig(sword, "Iron per upgrade", 5,
                    "Iron needed for each quality upgrade.", true, null, new AcceptableValueRange<int>(0, 100)),
                BoneFragmentsPerUpgrade = file.BindConfig(sword, "Bone Fragments per upgrade", 5,
                    "Ordinary Bone Fragments needed for each quality upgrade.", true, null, new AcceptableValueRange<int>(0, 100)),
                StationLevel = file.BindConfig(sword, "Forge level", 3,
                    "Forge level needed to craft it. Each upgrade needs one level more, like vanilla gear.",
                    true, null, new AcceptableValueRange<int>(1, 7)),
                MaxQuality = file.BindConfig(sword, "Max quality", 4,
                    "Highest upgrade level.", true, null, new AcceptableValueRange<int>(1, 4)),

                Slash = file.BindConfig(sword, "Slash damage", 70f,
                    "Slash damage at quality 1. The Iron Sword has 55.", true, null, new AcceptableValueRange<float>(0f, 500f)),
                SlashPerLevel = file.BindConfig(sword, "Slash damage per level", 6f,
                    "Slash damage added per upgrade.", true, null, new AcceptableValueRange<float>(0f, 100f)),
                Spirit = file.BindConfig(sword, "Spirit damage", 20f,
                    "Spirit damage at quality 1. Spirit hurts the undead: skeletons, draugr and ghosts.",
                    true, null, new AcceptableValueRange<float>(0f, 500f)),
                SpiritPerLevel = file.BindConfig(sword, "Spirit damage per level", 5f,
                    "Spirit damage added per upgrade.", true, null, new AcceptableValueRange<float>(0f, 100f)),
                Durability = file.BindConfig(sword, "Durability", 200f,
                    "Durability at quality 1. Same as the Iron Sword.", true, null, new AcceptableValueRange<float>(1f, 5000f)),
                DurabilityPerLevel = file.BindConfig(sword, "Durability per level", 50f,
                    "Durability added per upgrade. Same as the Iron Sword.", true, null, new AcceptableValueRange<float>(0f, 2000f)),
                Weight = file.BindConfig(sword, "Weight", 0.8f,
                    "Weight of the sword. The Iron Sword weighs 0.8.", true, null, new AcceptableValueRange<float>(0f, 50f)),

                GlowLight = file.BindConfig(visuals, "Glow on the ground", true,
                    "Dropped Legendary Bone Fragments give off a faint sickly green light. Takes effect after a restart.", false),
            };
        }
    }
}
