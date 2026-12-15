using System.IO;
using Jotunn.Entities;
using Jotunn.Managers;

namespace BossSpoils.Core
{
    /// <summary>
    /// Loads Localization/&lt;Language&gt;.json from the plugin folder. File names are
    /// Valheim language names (English.json, German.json ...). English is the fallback.
    /// </summary>
    internal static class LocalizationLoader
    {
        public static void LoadAll()
        {
            string folder = Path.Combine(ModAssets.PluginDirectory, "Localization");
            if (!Directory.Exists(folder))
            {
                Log.Error($"Localization folder is missing: {folder}");
                return;
            }

            CustomLocalization localization = LocalizationManager.Instance.GetLocalization();
            foreach (string file in Directory.GetFiles(folder, "*.json"))
            {
                string language = Path.GetFileNameWithoutExtension(file);
                localization.AddJsonFile(language, File.ReadAllText(file));
                Log.Debug($"Loaded {language} translations.");
            }
        }
    }
}
