using BepInEx.Logging;

namespace BossSpoils.Core
{
    internal static class Log
    {
        private static ManualLogSource _source;

        public static void Init(ManualLogSource source) => _source = source;

        public static void Debug(string message) => _source?.LogDebug(message);
        public static void Info(string message) => _source?.LogInfo(message);
        public static void Message(string message) => _source?.LogMessage(message);
        public static void Warning(string message) => _source?.LogWarning(message);
        public static void Error(string message) => _source?.LogError(message);
    }
}
