using System.Text;
using System.Text.RegularExpressions;
using Avalonia.Input;

namespace ErLauncher;

/// <summary>Keys of the jump and the roll in the game's own settings: the same rules as setup/lib/GameKeys.ps1 (see there).</summary>
static class GameKeys
{
    const int None = 300;
    static readonly Dictionary<string, string> Rows = new() { ["roll"] = "ACTION_Action_BackStep", ["jump"] = "ACTION_Action_Jump" };
    public static string PathIn(string prefix) => prefix == "" ? "" : Path.Combine(prefix, "drive_c", "users", "steamuser", "AppData", "Local", "FromSoftware", "NBGI", "DarkSouls", "DarkSoulsKeys.ini");

    /// <summary>Row -> code, second keys as ALT|row; null when the game has not written the file yet.</summary>
    public static Dictionary<string, int>? Read(string path)
    {
        if (!File.Exists(path)) return null;
        var keys = new Dictionary<string, int>(); var sec = "";
        foreach (var l in File.ReadAllLines(path, Encoding.Latin1))
        {
            if (Regex.Match(l, @"^\s*\[(.+)\]") is { Success: true } s) sec = s.Groups[1].Value;
            else if (sec is "KEYBOARD_AND_MOUSE" or "KEYBOARD_AND_MOUSE_ALT" && Regex.Match(l, @"^\s*(ACTION_\w+)\s*=\s*(\d+)") is { Success: true } m)
                keys[(sec.EndsWith("_ALT") ? "ALT|" : "") + m.Groups[1].Value] = int.Parse(m.Groups[2].Value);
        }
        return Rows.Values.All(keys.ContainsKey) ? keys : null;
    }
    public static List<(int Code, int Mod)> Of(Dictionary<string, int> keys, string what)
    {
        var r = new List<(int, int)>();
        foreach (var p in new[] { "", "ALT|" })
            if (keys.TryGetValue(p + Rows[what], out var c) && c != None) r.Add((c, keys.GetValueOrDefault(p + Rows[what] + "_mod", None)));
        return r;
    }
    /// <summary>The key becomes the only one of the action; the rest of the file stays byte for byte. One copy of the first state is kept.</summary>
    public static void Write(string path, string what, int code)
    {
        var text = Encoding.Latin1.GetString(File.ReadAllBytes(path));
        foreach (var (sec, value) in new[] { ("KEYBOARD_AND_MOUSE", code), ("KEYBOARD_AND_MOUSE_ALT", None) })
        {
            var m = Regex.Match(text, $@"(?s)\[{sec}\].*?(?=\n\s*\[|$)");
            if (!m.Success && sec.EndsWith("_ALT")) continue;
            var part = m.Value;
            foreach (var (row, v) in new[] { (Rows[what], value), (Rows[what] + "_mod", None) })
            {
                var re = new Regex($@"(?m)^(\s*{row}\s*=\s*)\d+");
                if (re.Matches(part).Count != 1) throw new InvalidDataException($"DarkSoulsKeys.ini: {row}");
                part = re.Replace(part, "${1}" + v);
            }
            text = text[..m.Index] + part + text[(m.Index + m.Length)..];
        }
        var keep = Path.Combine(Path.GetDirectoryName(path)!, "DarkSoulsKeys_before_launcher.ini");
        if (!File.Exists(keep)) File.Copy(path, keep);
        File.WriteAllBytes(path, Encoding.Latin1.GetBytes(text));
    }
    /// <summary>What else the game does with this key (its menus do not count).</summary>
    public static List<string> Uses(Dictionary<string, int> keys, int code)
    {
        var r = new List<string>();
        foreach (var k in keys.Keys.Order())
        {
            var row = k.Replace("ALT|", "");
            if (Regex.IsMatch(row, "_mod$|_MenuCtrl_|_Move_Walk") || Rows.ContainsValue(row)) continue;
            var t = "key_" + Regex.Replace(row, "^ACTION_[A-Za-z]+_", "");
            var mod = keys.GetValueOrDefault(k + "_mod", None);
            if (Engine.HasText(t) && ((keys[k] == code && mod == None) || mod == code) && !r.Contains(Engine.T(t))) r.Add(Engine.T(t));
        }
        return r;
    }

    // DirectInput codes = places on the keyboard, so the physical key decides, whatever the layout.
    static readonly Dictionary<PhysicalKey, int> Codes = Build();
    static Dictionary<PhysicalKey, int> Build()
    {
        var d = new Dictionary<PhysicalKey, int>
        {
            [PhysicalKey.Minus] = 12, [PhysicalKey.Equal] = 13, [PhysicalKey.Backspace] = 14, [PhysicalKey.Tab] = 15, [PhysicalKey.BracketLeft] = 26, [PhysicalKey.BracketRight] = 27,
            [PhysicalKey.Enter] = 28, [PhysicalKey.ControlLeft] = 29, [PhysicalKey.Semicolon] = 39, [PhysicalKey.Quote] = 40, [PhysicalKey.Backquote] = 41, [PhysicalKey.ShiftLeft] = 42,
            [PhysicalKey.Backslash] = 43, [PhysicalKey.Comma] = 51, [PhysicalKey.Period] = 52, [PhysicalKey.Slash] = 53, [PhysicalKey.ShiftRight] = 54, [PhysicalKey.AltLeft] = 56,
            [PhysicalKey.Space] = 57, [PhysicalKey.CapsLock] = 58, [PhysicalKey.NumPad7] = 71, [PhysicalKey.NumPad8] = 72, [PhysicalKey.NumPad9] = 73, [PhysicalKey.NumPad4] = 75,
            [PhysicalKey.NumPad5] = 76, [PhysicalKey.NumPad6] = 77, [PhysicalKey.NumPad1] = 79, [PhysicalKey.NumPad2] = 80, [PhysicalKey.NumPad3] = 81, [PhysicalKey.NumPad0] = 82,
            [PhysicalKey.ControlRight] = 157, [PhysicalKey.Home] = 199, [PhysicalKey.ArrowUp] = 200, [PhysicalKey.PageUp] = 201, [PhysicalKey.ArrowLeft] = 203, [PhysicalKey.ArrowRight] = 205,
            [PhysicalKey.End] = 207, [PhysicalKey.ArrowDown] = 208, [PhysicalKey.PageDown] = 209, [PhysicalKey.Insert] = 210, [PhysicalKey.Delete] = 211,
        };
        for (var i = 0; i < 10; i++) d[i == 9 ? PhysicalKey.Digit0 : PhysicalKey.Digit1 + i] = 2 + i;
        foreach (var (row, first) in new[] { ("QWERTYUIOP", 16), ("ASDFGHJKL", 30), ("ZXCVBNM", 44) })
            for (var i = 0; i < row.Length; i++) d[Enum.Parse<PhysicalKey>(row[i].ToString())] = first + i;
        return d;
    }
    public static int Code(PhysicalKey k) => Codes.GetValueOrDefault(k);
    public static string Name(int code)
    {
        if (Engine.HasText($"keyname_{code}")) return Engine.T($"keyname_{code}");
        const string us = "1234567890-=";
        if (code is >= 2 and <= 13) return us[code - 2].ToString();
        var k = Codes.FirstOrDefault(x => x.Value == code).Key;
        return k switch
        {
            PhysicalKey.None => Engine.T("key_unknown", code), PhysicalKey.BracketLeft => "[", PhysicalKey.BracketRight => "]", PhysicalKey.Semicolon => ";", PhysicalKey.Quote => "'",
            PhysicalKey.Backquote => "`", PhysicalKey.Backslash => "\\", PhysicalKey.Comma => ",", PhysicalKey.Period => ".", PhysicalKey.Slash => "/", _ => k.ToString(),
        };
    }
}
