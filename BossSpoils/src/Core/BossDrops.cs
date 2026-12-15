using System.Linq;
using Jotunn.Managers;
using UnityEngine;

namespace BossSpoils.Core
{
    /// <summary>
    /// Adds an extra entry to a boss's vanilla CharacterDrop table. The drop
    /// entry is kept so its amount and chance can follow config changes
    /// (including values synced from a dedicated server).
    /// </summary>
    internal sealed class BossDrop
    {
        public string BossPrefabName { get; }
        public string ItemPrefabName { get; }
        public CharacterDrop.Drop Entry { get; private set; }

        public BossDrop(string bossPrefabName, string itemPrefabName)
        {
            BossPrefabName = bossPrefabName;
            ItemPrefabName = itemPrefabName;
        }

        public bool Attach(GameObject itemPrefab)
        {
            GameObject boss = PrefabManager.Instance.GetPrefab(BossPrefabName);
            if (boss == null)
            {
                Log.Error($"Boss prefab '{BossPrefabName}' was not found; its extra drop is not added.");
                return false;
            }

            CharacterDrop characterDrop = boss.GetComponent<CharacterDrop>();
            if (characterDrop == null)
            {
                Log.Error($"Boss prefab '{BossPrefabName}' has no CharacterDrop component.");
                return false;
            }

            Entry = characterDrop.m_drops.FirstOrDefault(d => d.m_prefab != null && d.m_prefab.name == ItemPrefabName);
            if (Entry == null)
            {
                // Behave like the boss's own material drop (e.g. Eikthyr's Hard Antler)
                // so world modifiers such as "more resources" treat both the same way.
                CharacterDrop.Drop template = characterDrop.m_drops.FirstOrDefault(d =>
                    d.m_prefab != null && !d.m_prefab.name.StartsWith("Trophy"));

                Entry = new CharacterDrop.Drop
                {
                    m_prefab = itemPrefab,
                    m_amountMin = 1,
                    m_amountMax = 1,
                    m_chance = 1f,
                    m_onePerPlayer = false,
                    m_levelMultiplier = template?.m_levelMultiplier ?? false,
                    m_levelMultiplierNotAmount = template?.m_levelMultiplierNotAmount ?? false,
                    m_dontScale = template?.m_dontScale ?? false,
                };
                characterDrop.m_drops.Add(Entry);
            }

            Log.Info($"Added {ItemPrefabName} to {BossPrefabName}'s drops.");
            return true;
        }

        public void Apply(bool enabled, int amount, float chance, bool onePerPlayer)
        {
            if (Entry == null)
            {
                return;
            }

            Entry.m_amountMin = enabled ? amount : 0;
            Entry.m_amountMax = enabled ? amount : 0;
            Entry.m_chance = enabled ? Mathf.Clamp01(chance) : 0f;
            Entry.m_onePerPlayer = onePerPlayer;
        }

        /// <summary>Describes the drop as it currently is on the live boss prefab, for the self-test.</summary>
        public string Describe()
        {
            GameObject boss = PrefabManager.Instance.GetPrefab(BossPrefabName);
            CharacterDrop characterDrop = boss != null ? boss.GetComponent<CharacterDrop>() : null;
            if (characterDrop == null)
            {
                return $"{BossPrefabName}: no CharacterDrop";
            }

            return string.Join(", ", characterDrop.m_drops
                .Where(d => d.m_prefab != null)
                .Select(d => $"{d.m_prefab.name} x{d.m_amountMin}-{d.m_amountMax} @{d.m_chance:0.##}"));
        }
    }
}
