using BepInEx.Configuration;
using Jotunn.Extensions;

namespace BossSpoils.Bosses.Moder
{
    /// <summary>One piece of Dragon armor. Every number is configurable (see README).</summary>
    internal sealed class DragonPieceConfig
    {
        public ConfigEntry<int> LeatherCost;
        public ConfigEntry<int> SilverCost;
        public ConfigEntry<int> WolfPeltCost;
        public ConfigEntry<int> LeatherPerUpgrade;
        public ConfigEntry<int> SilverPerUpgrade;
        public ConfigEntry<int> StationLevel;
        public ConfigEntry<int> MaxQuality;
        public ConfigEntry<float> Armor;
        public ConfigEntry<float> ArmorPerLevel;
        public ConfigEntry<float> Durability;
        public ConfigEntry<float> DurabilityPerLevel;
        public ConfigEntry<float> Weight;
        public ConfigEntry<float> MovementModifier;

        public static DragonPieceConfig Bind(ConfigFile file, string section, float weight)
        {
            return new DragonPieceConfig
            {
                LeatherCost = file.BindConfig(section, "Dragon Leather cost", 5,
                    "Dragon Leather needed to craft the piece. Moder drops 15 by default, enough for all three pieces.",
                    true, null, new AcceptableValueRange<int>(1, 60)),
                SilverCost = file.BindConfig(section, "Silver cost", 10,
                    "Silver needed to craft the piece.", true, null, new AcceptableValueRange<int>(0, 100)),
                WolfPeltCost = file.BindConfig(section, "Wolf Pelt cost", 2,
                    "Wolf Pelts needed to craft the piece.", true, null, new AcceptableValueRange<int>(0, 50)),
                LeatherPerUpgrade = file.BindConfig(section, "Dragon Leather per upgrade", 1,
                    "Dragon Leather needed for each quality upgrade.", true, null, new AcceptableValueRange<int>(0, 20)),
                SilverPerUpgrade = file.BindConfig(section, "Silver per upgrade", 5,
                    "Silver needed for each quality upgrade.", true, null, new AcceptableValueRange<int>(0, 100)),
                StationLevel = file.BindConfig(section, "Forge level", 3,
                    "Forge level needed to craft it. Each upgrade needs one level more, like vanilla gear.",
                    true, null, new AcceptableValueRange<int>(1, 7)),
                MaxQuality = file.BindConfig(section, "Max quality", 4,
                    "Highest upgrade level.", true, null, new AcceptableValueRange<int>(1, 4)),
                Armor = file.BindConfig(section, "Armor", 30f,
                    "Armor at quality 1. Wolf armor gives 20.", true, null, new AcceptableValueRange<float>(0f, 200f)),
                ArmorPerLevel = file.BindConfig(section, "Armor per level", 2f,
                    "Armor added per upgrade.", true, null, new AcceptableValueRange<float>(0f, 20f)),
                Durability = file.BindConfig(section, "Durability", 1000f,
                    "Durability at quality 1. Same as Wolf armor.", true, null, new AcceptableValueRange<float>(1f, 5000f)),
                DurabilityPerLevel = file.BindConfig(section, "Durability per level", 200f,
                    "Durability added per upgrade. Same as Wolf armor.", true, null, new AcceptableValueRange<float>(0f, 2000f)),
                Weight = file.BindConfig(section, "Weight", weight,
                    "Weight of the piece. Same as the matching Wolf piece.", true, null, new AcceptableValueRange<float>(0f, 50f)),
                MovementModifier = file.BindConfig(section, "Movement speed modifier", 0f,
                    "Movement speed change while worn: -0.05 is -5% (vanilla Wolf armor has -0.05 on the chest and legs).",
                    true, null, new AcceptableValueRange<float>(-0.5f, 0.5f)),
            };
        }
    }

    internal sealed class ModerConfig
    {
        public ConfigEntry<bool> DropEnabled;
        public ConfigEntry<int> DropAmount;
        public ConfigEntry<float> DropChance;
        public ConfigEntry<bool> DropOnePerPlayer;

        public DragonPieceConfig Tunic;
        public DragonPieceConfig Trousers;
        public DragonPieceConfig Helmet;

        public ConfigEntry<bool> SetBonusEnabled;
        public ConfigEntry<float> SetSpeedBonus;
        public ConfigEntry<float> SetSlashBonus;
        public ConfigEntry<float> SetPierceBonus;
        public ConfigEntry<float> SetAttackStaminaReduction;

        public ConfigEntry<bool> GlowLight;

        public static ModerConfig Bind(ConfigFile file)
        {
            const string drop = "Moder - Drop";
            const string set = "Moder - Set bonus";
            const string visuals = "Moder - Visuals";

            return new ModerConfig
            {
                DropEnabled = file.BindConfig(drop, "Enabled", true,
                    "Moder drops Dragon Leather.", true),
                DropAmount = file.BindConfig(drop, "Amount", 15,
                    "Dragon Leather dropped per kill.", true, null, new AcceptableValueRange<int>(1, 60)),
                DropChance = file.BindConfig(drop, "Chance", 1f,
                    "Chance of the drop, from 0 to 1.", true, null, new AcceptableValueRange<float>(0f, 1f)),
                DropOnePerPlayer = file.BindConfig(drop, "One stack per player", false,
                    "Drop a full stack for every player nearby instead of one stack per kill.", true),

                Tunic = DragonPieceConfig.Bind(file, "Moder - Dragon Tunic", 15f),
                Trousers = DragonPieceConfig.Bind(file, "Moder - Dragon Trousers", 15f),
                Helmet = DragonPieceConfig.Bind(file, "Moder - Dragon Helmet", 3f),

                SetBonusEnabled = file.BindConfig(set, "Enabled", true,
                    "Wearing the Dragon Tunic, Trousers and Helmet together grants Dragon's Tide.", true),
                SetSpeedBonus = file.BindConfig(set, "Movement speed bonus", 0.15f,
                    "Dragon's Tide: extra movement speed, 0.15 is 15% faster.", true, null, new AcceptableValueRange<float>(0f, 0.5f)),
                SetSlashBonus = file.BindConfig(set, "Slash damage bonus", 0.15f,
                    "Dragon's Tide: extra slash damage on your attacks, 0.15 is 15% more.", true, null, new AcceptableValueRange<float>(0f, 1f)),
                SetPierceBonus = file.BindConfig(set, "Pierce damage bonus", 0.15f,
                    "Dragon's Tide: extra pierce damage on your attacks, 0.15 is 15% more.", true, null, new AcceptableValueRange<float>(0f, 1f)),
                SetAttackStaminaReduction = file.BindConfig(set, "Attack stamina reduction", 0.1f,
                    "Dragon's Tide: share of attack stamina saved, 0.1 is 10% less.", true, null, new AcceptableValueRange<float>(0f, 0.9f)),

                GlowLight = file.BindConfig(visuals, "Glow on the ground", true,
                    "Dropped Dragon Leather gives off a faint icy blue light. Takes effect after a restart.", false),
            };
        }
    }
}
