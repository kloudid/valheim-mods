using BepInEx.Configuration;
using Jotunn.Extensions;

namespace BossSpoils.Bosses.Eikthyr
{
    /// <summary>
    /// Every number here is a balance guess (see README, "Balance notes").
    /// Synced settings are enforced by the server in multiplayer.
    /// </summary>
    internal sealed class ArmorPieceConfig
    {
        public ConfigEntry<int> LeatherCost;
        public ConfigEntry<int> DeerHidePerUpgrade;
        public ConfigEntry<int> HardAntlerPerUpgrade;
        public ConfigEntry<int> StationLevel;
        public ConfigEntry<int> MaxQuality;
        public ConfigEntry<float> Armor;
        public ConfigEntry<float> ArmorPerLevel;
        public ConfigEntry<float> Durability;
        public ConfigEntry<float> DurabilityPerLevel;
        public ConfigEntry<float> Weight;
        public ConfigEntry<float> MovementModifier;

        public static ArmorPieceConfig Bind(ConfigFile file, string section, float movement)
        {
            return new ArmorPieceConfig
            {
                LeatherCost = file.BindConfig(section, "Mystical Leather cost", 6,
                    "Mystical Leather needed to craft the piece. Eikthyr drops 6 by default, so one kill makes one piece.",
                    true, null, new AcceptableValueRange<int>(1, 60)),
                DeerHidePerUpgrade = file.BindConfig(section, "Deer Hide per upgrade", 4,
                    "Deer Hide needed for each quality upgrade.", true, null, new AcceptableValueRange<int>(0, 50)),
                HardAntlerPerUpgrade = file.BindConfig(section, "Hard Antler per upgrade", 1,
                    "Hard Antler needed for each quality upgrade.", true, null, new AcceptableValueRange<int>(0, 20)),
                StationLevel = file.BindConfig(section, "Workbench level", 2,
                    "Workbench level needed to craft it. Each upgrade needs one level more, like vanilla gear.",
                    true, null, new AcceptableValueRange<int>(1, 5)),
                MaxQuality = file.BindConfig(section, "Max quality", 4,
                    "Highest upgrade level.", true, null, new AcceptableValueRange<int>(1, 4)),
                Armor = file.BindConfig(section, "Armor", 6f,
                    "Armor at quality 1. Leather gives 2, troll leather 6.", true, null, new AcceptableValueRange<float>(0f, 100f)),
                ArmorPerLevel = file.BindConfig(section, "Armor per level", 2f,
                    "Armor added per upgrade.", true, null, new AcceptableValueRange<float>(0f, 20f)),
                Durability = file.BindConfig(section, "Durability", 800f,
                    "Durability at quality 1.", true, null, new AcceptableValueRange<float>(1f, 5000f)),
                DurabilityPerLevel = file.BindConfig(section, "Durability per level", 200f,
                    "Durability added per upgrade.", true, null, new AcceptableValueRange<float>(0f, 2000f)),
                Weight = file.BindConfig(section, "Weight", 4f,
                    "Weight of the piece.", true, null, new AcceptableValueRange<float>(0f, 50f)),
                MovementModifier = file.BindConfig(section, "Movement speed modifier", movement,
                    "Movement speed change while worn: 0.05 is +5%, -0.05 is -5%.", true, null, new AcceptableValueRange<float>(-0.5f, 0.5f)),
            };
        }
    }

    internal sealed class EikthyrConfig
    {
        public ConfigEntry<bool> DropEnabled;
        public ConfigEntry<int> DropAmount;
        public ConfigEntry<float> DropChance;
        public ConfigEntry<bool> DropOnePerPlayer;

        public ArmorPieceConfig Hood;

        public ArmorPieceConfig Tunic;
        public ConfigEntry<bool> TunicLightningResistance;

        public ArmorPieceConfig Pants;
        public ConfigEntry<float> PantsRunStaminaModifier;

        public ConfigEntry<bool> SetBonusEnabled;
        public ConfigEntry<float> SetRunStaminaReduction;
        public ConfigEntry<float> SetJumpStaminaReduction;
        public ConfigEntry<float> SetSpeedBonus;

        public ConfigEntry<bool> GlowLight;

        public static EikthyrConfig Bind(ConfigFile file)
        {
            const string drop = "Eikthyr - Drop";
            const string hood = "Eikthyr - Mystical Leather Hood";
            const string tunic = "Eikthyr - Mystical Leather Tunic";
            const string pants = "Eikthyr - Mystical Leather Pants";
            const string set = "Eikthyr - Set bonus";
            const string visuals = "Eikthyr - Visuals";

            var config = new EikthyrConfig
            {
                DropEnabled = file.BindConfig(drop, "Enabled", true,
                    "Eikthyr drops Mystical Leather.", true),
                DropAmount = file.BindConfig(drop, "Amount", 6,
                    "Mystical Leather dropped per kill.", true, null, new AcceptableValueRange<int>(1, 60)),
                DropChance = file.BindConfig(drop, "Chance", 1f,
                    "Chance of the drop, from 0 to 1.", true, null, new AcceptableValueRange<float>(0f, 1f)),
                DropOnePerPlayer = file.BindConfig(drop, "One stack per player", false,
                    "Drop a full stack for every player nearby instead of one stack per kill.", true),

                Hood = ArmorPieceConfig.Bind(file, hood, 0f),

                Tunic = ArmorPieceConfig.Bind(file, tunic, 0f),
                TunicLightningResistance = file.BindConfig(tunic, "Lightning resistance", true,
                    "The tunic makes its wearer resistant to lightning damage.", true),

                Pants = ArmorPieceConfig.Bind(file, pants, 0.05f),
                PantsRunStaminaModifier = file.BindConfig(pants, "Run stamina modifier", -0.1f,
                    "Change to stamina used while running: -0.1 is 10% less.", true, null, new AcceptableValueRange<float>(-0.9f, 0.9f)),

                SetBonusEnabled = file.BindConfig(set, "Enabled", true,
                    "Wearing the hood, tunic and pants together grants Thunderstag's Stride.", true),
                SetRunStaminaReduction = file.BindConfig(set, "Run stamina reduction", 0.15f,
                    "Thunderstag's Stride: share of run stamina saved, 0.15 is 15% less.", true, null, new AcceptableValueRange<float>(0f, 0.9f)),
                SetJumpStaminaReduction = file.BindConfig(set, "Jump stamina reduction", 0.2f,
                    "Thunderstag's Stride: share of jump stamina saved, 0.2 is 20% less.", true, null, new AcceptableValueRange<float>(0f, 0.9f)),
                SetSpeedBonus = file.BindConfig(set, "Movement speed bonus", 0.1f,
                    "Thunderstag's Stride: extra movement speed, 0.1 is 10% faster.", true, null, new AcceptableValueRange<float>(0f, 0.5f)),

                GlowLight = file.BindConfig(visuals, "Glow on the ground", true,
                    "Dropped Mystical items give off a faint blue light. Takes effect after a restart.", false),
            };

            return config;
        }
    }
}
