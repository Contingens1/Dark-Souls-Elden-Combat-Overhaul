using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;

namespace ErLauncher;

/// <summary>Everything outside the window: texts, the scripts of the package, Steam. The rules of the options are in setup/linux_config.py.</summary>
static class Engine
{
    public const string FileBase = "ER-Inspired_DSR_Remake";
    public const string AppId = "570940";
    static string Env(string name, string other) => Environment.GetEnvironmentVariable(name) is { Length: > 0 } v ? v : other;

    // The folder of the mod = the folder of this file. The variables are for tests on another system.
    public static readonly string Package = Path.GetFullPath(Env("ER_PACKAGE", Path.GetDirectoryName(Environment.ProcessPath) ?? AppContext.BaseDirectory)).TrimEnd('/', '\\');
    public static readonly string Home = Env("HOME", Environment.GetFolderPath(Environment.SpecialFolder.UserProfile));
    static readonly string Bash = Env("ER_BASH", "bash"), Python = Env("ER_PYTHON", "python3");
    public static string Setup(params string[] parts) => Path.Combine([Package, "setup", .. parts]);
    public static string LaunchScript => Path.Combine(Package, $"Launch_{FileBase}.sh");
    public static string LaunchLine => $"\"{LaunchScript}\" %command%";

    // --- Texts ----------------------------------------------------------------------------------------
    static JsonObject texts = new();
    public static JsonObject Options = new();
    public static string Lang = "en";
    public static void Load()
    {
        texts = Read(Setup("texts.json"));
        Options = Read(Setup("options.json"));
    }
    public static JsonObject Read(string path) => JsonNode.Parse(File.ReadAllText(path))!.AsObject();
    public static bool HasText(string key) => texts.ContainsKey(key);
    public static string T(string key, params object[] a)
    {
        var s = Local(texts[key] ?? throw new KeyNotFoundException($"texts.json: no text '{key}'"));
        return a.Length > 0 ? string.Format(s, a) : s;
    }
    public static string Local(JsonNode? both) => (string?)both?[Lang] ?? "";
    public static IEnumerable<JsonNode> List(string key) => Options[key]!.AsArray().Select(x => x!);

    // --- Scripts --------------------------------------------------------------------------------------
    public record Result(int Code, string Out, string Err);
    public static async Task<Result> Run(string exe, IEnumerable<string> args, string? input = null)
    {
        var p = new Process { StartInfo = new(exe) { RedirectStandardOutput = true, RedirectStandardError = true, RedirectStandardInput = true, UseShellExecute = false, CreateNoWindow = true } };
        foreach (var a in args) p.StartInfo.ArgumentList.Add(a);
        p.StartInfo.Environment["PYTHONUTF8"] = "1";
        p.Start();
        var o = p.StandardOutput.ReadToEndAsync(); var e = p.StandardError.ReadToEndAsync();
        if (input != null) await p.StandardInput.WriteAsync(input);
        p.StandardInput.Close();
        await p.WaitForExitAsync();
        return new(p.ExitCode, await o, await e);
    }
    public static Task<Result> Config(string? input, params string[] args) => Run(Python, ["-B", Setup("linux_config.py"), .. args], input);
    public static Task<Result> Script(params string[] args) => Run(Bash, [Setup("Setup.sh"), .. args]);

    // --- What is on this computer ---------------------------------------------------------------------
    public record Mod2(string Path, bool Dsr);
    public class Found
    {
        public List<Mod2> Mod2 = [];
        public string Steam = "", Game = "", Prefix = "";
        public bool Flatpak;
    }
    public static async Task<Found> Find(string? me2 = null)
    {
        List<string> args = ["--find"];
        if (me2 != null) args.AddRange(["--me2", me2]);
        if (Env("ER_STEAM", "") is { Length: > 0 } s) args.AddRange(["--steam", s]);
        var f = new Found();
        foreach (var line in (await Script([.. args])).Out.Split('\n'))
        {
            var i = line.IndexOf('='); if (i < 0) continue;
            var v = line[(i + 1)..].TrimEnd('\r');
            if (OperatingSystem.IsWindows()) v = Regex.Replace(v, @"(^|\|)/([a-z])/", "$1$2:/");   // tests under Git Bash
            switch (line[..i])
            {
                case "me2": f.Mod2.Add(new(v[2..], v[0] == '1')); break;
                case "steam": f.Steam = v; break;
                case "flatpak": f.Flatpak = v == "1"; break;
                case "game": f.Game = v; break;
                case "prefix": f.Prefix = v; break;
            }
        }
        return f;
    }

    static string Placeholder(string file, string name) => Regex.Match(File.ReadAllText(Setup(file)), $@"(?m)^\${name}\s*=\s*'([^']*)'").Groups[1].Value;
    public static string Version => Placeholder("Setup.ps1", "Version");
    public static string Repo => Placeholder("Update.ps1", "Repo");
    public static async Task<string> GameState(string exe)   // ok, other, not_found, unknown: the texts game_*
    {
        if (exe == "") return "not_found";
        try
        {
            await using var f = File.OpenRead(exe);
            return Convert.ToHexString(await SHA256.HashDataAsync(f)).Equals(Placeholder("Setup.ps1", "ExpectedExeSha"), StringComparison.OrdinalIgnoreCase) ? "ok" : "other";
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException) { return "unknown"; }
    }

    public static string PackageError()
    {
        string[] need = ["bin/er_engine.dll", "bin/er_engine.ini", "files/movement", "files/bosses", "setup/layers.json", "setup/options.json", "setup/linux_config.py", "setup/Setup.sh"];
        var missing = need.Where(n => !Path.Exists(Path.Combine(Package, n))).ToArray();
        if (missing.Length > 0) return T("pkg_missing", string.Join(", ", missing));
        return File.Exists(Path.Combine(Package, "DarkSoulsRemastered.exe")) ? T("lx_in_game") : "";
    }
    /// <summary>Mod Engine 2 reads paths through a Windows code page, so letters outside ASCII in a folder name are a risk.</summary>
    public static bool Plain(string path) => path.All(c => c is >= ' ' and <= '~');

    // --- Steam ----------------------------------------------------------------------------------------
    /// <summary>Is our start script in the launch options of the game? Only reads Steam's files; null = cannot tell.</summary>
    public static bool? LineInSteam(string steam)
    {
        var users = Path.Combine(steam, "userdata");
        if (steam == "" || !Directory.Exists(users)) return null;
        bool any = false;
        foreach (var f in Directory.GetDirectories(users).Select(d => Path.Combine(d, "config", "localconfig.vdf")).Where(File.Exists))
        {
            string text; try { text = File.ReadAllText(f); } catch (IOException) { continue; }
            any = true;
            foreach (Match m in Regex.Matches(text, "\"LaunchOptions\"\\s+\"((?:[^\"\\\\]|\\\\.)*)\""))
                if (m.Groups[1].Value.Contains($"Launch_{FileBase}.sh")) return m.Groups[1].Value.Replace("\\\"", "\"").Contains(LaunchScript);
        }
        return any ? false : null;
    }
    public static void StartGame(bool flatpak, string mode)
    {
        var next = Path.Combine(Package, "custom", "next_start");
        if (mode != "") { Directory.CreateDirectory(Path.GetDirectoryName(next)!); File.WriteAllText(next, mode); }
        else if (File.Exists(next)) File.Delete(next);
        var url = $"steam://rungameid/{AppId}";
        if (flatpak) Detach("flatpak", "run", "com.valvesoftware.Steam", url); else if (!Detach("steam", url)) Open(url);
    }
    public static bool Detach(string exe, params string[] args)
    {
        try { var p = new ProcessStartInfo(exe) { UseShellExecute = false, RedirectStandardOutput = true, RedirectStandardError = true }; foreach (var a in args) p.ArgumentList.Add(a); return Process.Start(p) != null; }
        catch (System.ComponentModel.Win32Exception) { return false; }
    }
    public static void Open(string what)   // a page, a folder or a file in the program the desktop has for it
    {
        if (OperatingSystem.IsWindows()) Process.Start(new ProcessStartInfo(what) { UseShellExecute = true }); else Detach("xdg-open", what);
    }

    // --- Shortcut in the menu of programs -------------------------------------------------------------
    static string DesktopFile => Path.Combine(Env("XDG_DATA_HOME", Path.Combine(Home, ".local", "share")), "applications", "er-inspired-dsr-remake.desktop");
    public static bool InMenu { get { try { return File.ReadAllText(DesktopFile).Contains(Package); } catch (IOException) { return false; } } }
    public static void SetInMenu(bool on, Stream icon)
    {
        if (!on) { if (File.Exists(DesktopFile)) File.Delete(DesktopFile); return; }
        var png = Path.Combine(Package, "custom", "launcher.png");
        Directory.CreateDirectory(Path.GetDirectoryName(png)!); Directory.CreateDirectory(Path.GetDirectoryName(DesktopFile)!);
        using (var f = File.Create(png)) icon.CopyTo(f);
        var exe = Path.Combine(Package, "Setup_Linux").Replace("\\", "\\\\").Replace("\"", "\\\"").Replace("$", "\\$").Replace("`", "\\`").Replace("%", "%%");
        File.WriteAllText(DesktopFile, $"[Desktop Entry]\nType=Application\nName=ER-Inspired DSR Remake\nExec=\"{exe}\"\nIcon={png}\nCategories=Game;\nTerminal=false\n");
    }

    // --- New version ----------------------------------------------------------------------------------
    public static async Task<(string Version, string Page)?> NewVersion()
    {
        var repo = Repo; if (repo == "" || repo.StartsWith('{')) return null;
        try
        {
            using var http = new HttpClient { Timeout = TimeSpan.FromSeconds(8) };
            http.DefaultRequestHeaders.UserAgent.ParseAdd("er-inspired-dsr-remake-launcher");
            var list = JsonNode.Parse(await http.GetStringAsync($"https://api.github.com/repos/{repo}/releases?per_page=30"))!.AsArray();
            var best = list.Where(r => !(bool)r!["draft"]!).Select(r => (V: System.Version.TryParse(((string)r!["tag_name"]!).TrimStart('v'), out var v) ? v : null, Page: (string)r["html_url"]!)).Where(x => x.V != null).MaxBy(x => x.V);
            return best.V != null && System.Version.TryParse(Version, out var mine) && best.V > mine ? (best.V.ToString(), best.Page) : null;
        }
        catch (Exception e) when (e is HttpRequestException or TaskCanceledException or System.Text.Json.JsonException) { return null; }
    }
}
