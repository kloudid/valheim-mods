using System;
using System.Collections.Generic;
using System.Linq;
using BossSpoils.Bosses;
using BossSpoils.Core;
using Jotunn.Entities;
using Jotunn.Managers;

namespace BossSpoils.Diagnostics
{
    /// <summary>
    /// Checks that every boss module's items, recipes, set effects and drops made
    /// it into the game. Runs automatically on the main menu and when a world
    /// loads, and on demand with the bossspoils_selftest console command.
    /// Results go to BepInEx/LogOutput.log as "[SelfTest] PASS/FAIL ..." lines.
    /// </summary>
    internal static class SelfTest
    {
        public static void Register(IReadOnlyList<IBossModule> modules)
        {
            ItemManager.OnItemsRegisteredFejd += () => Run(modules, "main menu", inWorld: false);
            ItemManager.OnItemsRegistered += () => Run(modules, "world", inWorld: true);
        }

        public static List<string> Run(IEnumerable<IBossModule> modules, string context, bool inWorld)
        {
            var lines = new List<string>();
            foreach (IBossModule module in modules)
            {
                try
                {
                    lines.AddRange(module.RunSelfTest(inWorld).Select(l => $"{module.BossPrefabName}: {l}"));
                }
                catch (Exception ex)
                {
                    lines.Add($"{module.BossPrefabName}: FAIL self-test threw {ex}");
                }
            }

            int failures = lines.Count(l => l.Contains(": FAIL"));
            foreach (string line in lines)
            {
                if (line.Contains(": FAIL"))
                {
                    Log.Warning("[SelfTest] " + line);
                }
                else
                {
                    Log.Info("[SelfTest] " + line);
                }
            }

            string summary = $"[SelfTest] {context}: {lines.Count - failures} passed, {failures} failed";
            if (failures == 0)
            {
                Log.Message(summary);
            }
            else
            {
                Log.Error(summary);
            }

            lines.Add(summary);
            return lines;
        }
    }

    internal sealed class SelfTestCommand : ConsoleCommand
    {
        private readonly IReadOnlyList<IBossModule> _modules;

        public SelfTestCommand(IReadOnlyList<IBossModule> modules) => _modules = modules;

        public override string Name => "bossspoils_selftest";
        public override string Help => "Boss Spoils: check that boss drops, items and recipes are loaded";

        public override void Run(string[] args)
        {
            foreach (string line in SelfTest.Run(_modules, "console", inWorld: Player.m_localPlayer != null))
            {
                Console.instance.Print(line);
            }
        }
    }
}
