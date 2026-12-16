using BepInEx.Configuration;
using Jotunn.Extensions;

namespace BossSpoils.Bosses.Yagluth
{
    /// <summary>Settings for Yagluth's crown. Every number is configurable (see README).</summary>
    internal sealed class YagluthConfig
    {
        public ConfigEntry<bool> DropEnabled;
        public ConfigEntry<int> DropAmount;
        public ConfigEntry<float> DropChance;
        public ConfigEntry<bool> DropOnePerPlayer;

        public ConfigEntry<float> Armor;
        public ConfigEntry<float> ArmorPerLevel;
        public ConfigEntry<float> Durability;
        public ConfigEntry<float> DurabilityPerLevel;
        public ConfigEntry<float> Weight;
        public ConfigEntry<int> MaxQuality;

        public ConfigEntry<bool> UpgradesEnabled;
        public ConfigEntry<int> BlackMetalPerUpgrade;
        public ConfigEntry<int> TornSpiritPerUpgrade;
        public ConfigEntry<int> StationLevel;

        public ConfigEntry<bool> GlowLight;
        public ConfigEntry<bool> HideHair;

        public static YagluthConfig Bind(ConfigFile file)
        {
            const string drop = "Yagluth - Drop";
            const string crown = "Yagluth - Crown of Yagluth";
            const string upgrades = "Yagluth - Crown upgrades";
            const string visuals = "Yagluth - Visuals";

            return new YagluthConfig
            {
                DropEnabled = file.BindConfig(drop, "Enabled", true,
                    "Yagluth drops the Crown of Yagluth, ready to wear.", true),
                DropAmount = file.BindConfig(drop, "Amount", 1,
                    "Crowns dropped per kill.", true, null, new AcceptableValueRange<int>(1, 5)),
                DropChance = file.BindConfig(drop, "Chance", 1f,
                    "Chance of the drop, from 0 to 1.", true, null, new AcceptableValueRange<float>(0f, 1f)),
                DropOnePerPlayer = file.BindConfig(drop, "One per player", false,
                    "Drop a crown for every player nearby instead of one per kill.", true),

                Armor = file.BindConfig(crown, "Armor", 35f,
                    "Armor at quality 1. The Padded Helmet gives 26.", true, null, new AcceptableValueRange<float>(0f, 200f)),
                ArmorPerLevel = file.BindConfig(crown, "Armor per level", 2f,
                    "Armor added per upgrade. Same as the Padded Helmet.", true, null, new AcceptableValueRange<float>(0f, 20f)),
                Durability = file.BindConfig(crown, "Durability", 1000f,
                    "Durability at quality 1. Same as the Padded Helmet.", true, null, new AcceptableValueRange<float>(1f, 5000f)),
                DurabilityPerLevel = file.BindConfig(crown, "Durability per level", 200f,
                    "Durability added per upgrade. Same as the Padded Helmet.", true, null, new AcceptableValueRange<float>(0f, 2000f)),
                Weight = file.BindConfig(crown, "Weight", 3f,
                    "Weight of the crown. Same as the Padded Helmet.", true, null, new AcceptableValueRange<float>(0f, 50f)),
                MaxQuality = file.BindConfig(crown, "Max quality", 4,
                    "Highest upgrade level. 1 means the crown cannot be upgraded.", true, null, new AcceptableValueRange<int>(1, 4)),

                UpgradesEnabled = file.BindConfig(upgrades, "Enabled", true,
                    "The crown can be upgraded at the forge. It can never be crafted new; only Yagluth drops it. " +
                    "When off, the crown keeps its quality and can still be repaired at the forge.", true),
                BlackMetalPerUpgrade = file.BindConfig(upgrades, "Black Metal per upgrade", 5,
                    "Black Metal per upgrade level. Like vanilla gear the cost grows with the level: " +
                    "5 to reach quality 2, 10 for quality 3, 15 for quality 4.", true, null, new AcceptableValueRange<int>(0, 100)),
                TornSpiritPerUpgrade = file.BindConfig(upgrades, "Torn Spirit per upgrade", 1,
                    "Torn Spirit (Yagluth's own drop) per upgrade level, growing the same way: 1, 2, 3.",
                    true, null, new AcceptableValueRange<int>(0, 20)),
                StationLevel = file.BindConfig(upgrades, "Forge level", 1,
                    "Base forge level, as for the Padded Helmet. Quality 2 needs this plus 1, quality 4 this plus 3.",
                    true, null, new AcceptableValueRange<int>(1, 4)),

                GlowLight = file.BindConfig(visuals, "Glow on the ground", true,
                    "A dropped crown gives off a faint ember-orange light. It does not glow while worn. Takes effect after a restart.", false),
                HideHair = file.BindConfig(visuals, "Hide hair", false,
                    "Hide the wearer's hair under the crown. Off by default: a crown sits on the hair.", false),
            };
        }
    }
}
