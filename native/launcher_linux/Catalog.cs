using System.IO.Compression;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;

namespace ErLauncher;

/// <summary>Graphics mods of other authors (setup/mods_catalog.json): the player downloads them, this finds, unpacks and checks. As setup/lib/ModCatalog.ps1.</summary>
static class Catalog
{
    public static readonly List<JsonNode> Mods = File.Exists(Engine.Setup("mods_catalog.json")) ? [.. Engine.Read(Engine.Setup("mods_catalog.json"))["mods"]!.AsArray().Select(x => x!)] : [];
    static readonly string UserDir = Path.Combine(Engine.Package, "mods_user");
    static string[] Dlls(JsonNode m) => [.. m["dlls"]!.AsArray().Select(x => (string)x!)];
    static string Slash(string p) => p.Replace('\\', '/');

    public static string Downloads()
    {
        if (Environment.GetEnvironmentVariable("ER_DOWNLOADS") is { Length: > 0 } d) return d;
        var dirs = Path.Combine(Engine.Home, ".config", "user-dirs.dirs");
        if (File.Exists(dirs) && Regex.Match(File.ReadAllText(dirs), "(?m)^XDG_DOWNLOAD_DIR=\"(.+)\"") is { Success: true } m) return m.Groups[1].Value.Replace("$HOME", Engine.Home);
        return Path.Combine(Engine.Home, "Downloads");
    }
    /// <summary>Newest archive (or unpacked folder) of a mod in Downloads. Names on Nexus: "name-modid-version-unixtime.zip".</summary>
    public static string? Archive(JsonNode m, string dir)
    {
        if (!Directory.Exists(dir)) return null;
        var rx = new Regex($@"-{m["nexus_id"]}-.*\d{{9,}}( ?\(\d+\))?(\.(zip|7z|rar))?$", RegexOptions.IgnoreCase);
        return Directory.EnumerateFileSystemEntries(dir).Where(f => rx.Match(Path.GetFileName(f)) is { Success: true } x && (Directory.Exists(f) || x.Groups[3].Success)).MaxBy(File.GetLastWriteTimeUtc);
    }
    /// <summary>The mod folder inside a folder: the shortest path that ends with the marker file. Error = a text for the player.</summary>
    public static (string Root, List<string> Dlls, string Error) Resolve(JsonNode m, string dir)
    {
        var marker = (string)m["marker"]!;
        var hit = Directory.EnumerateFiles(dir, "*", new EnumerationOptions { RecurseSubdirectories = true, MaxRecursionDepth = 8, IgnoreInaccessible = true })
            .Where(f => Slash(f).EndsWith("/" + marker, StringComparison.OrdinalIgnoreCase)).MinBy(f => f.Length);
        if (hit == null) return ("", [], Engine.T("cat_not_this", (string)m["name"]!));
        var root = hit[..(hit.Length - marker.Length - 1)];
        var dlls = new List<string>();
        foreach (var d in Dlls(m))
        {
            var p = Directory.EnumerateFiles(root, "*", SearchOption.AllDirectories).FirstOrDefault(f => Slash(Path.GetRelativePath(root, f)).Equals(d, StringComparison.OrdinalIgnoreCase));
            if (p == null) return ("", [], Engine.T("cat_no_file", d));
            dlls.Add(p);
        }
        return (root, dlls, "");
    }
    public static JsonNode? Entry(string path) => Mods.FirstOrDefault(m => path.EndsWith(".dll", StringComparison.OrdinalIgnoreCase)
        ? Dlls(m).Any(d => Slash(path).EndsWith("/" + d, StringComparison.OrdinalIgnoreCase))
        : Directory.Exists(path) && File.Exists(Path.Combine(path, (string)m["marker"]!)));

    /// <summary>Unpacks into mods_user/id.new and only then takes the place of the older copy; "" = nothing here can unpack it.</summary>
    public static async Task<string> Unpack(string archive, string id)
    {
        var dir = Path.Combine(UserDir, id); var tmp = dir + ".new";
        if (Directory.Exists(tmp)) Directory.Delete(tmp, true);
        Directory.CreateDirectory(tmp);
        var ok = false;
        if (archive.EndsWith(".zip", StringComparison.OrdinalIgnoreCase))
            try { await Task.Run(() => ZipFile.ExtractToDirectory(archive, tmp)); ok = true; } catch (InvalidDataException) { }
        foreach (var (exe, args) in new (string, string[])[] { ("bsdtar", ["-xf", archive, "-C", tmp]), ("7z", ["x", "-y", "-o" + tmp, archive]), ("7zz", ["x", "-y", "-o" + tmp, archive]), ("unar", ["-q", "-o", tmp, archive]) })
        {
            if (ok) break;
            try { ok = (await Engine.Run(exe, args)).Code == 0; } catch (System.ComponentModel.Win32Exception) { }   // not installed
        }
        if (!ok) { Directory.Delete(tmp, true); return ""; }
        if (Directory.Exists(dir)) Directory.Delete(dir, true);
        Directory.Move(tmp, dir);
        return dir;
    }
}
