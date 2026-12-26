using System.Text.Json.Nodes;
using Avalonia;
using Avalonia.Automation;
using Avalonia.Controls;
using Avalonia.Controls.Shapes;
using Avalonia.Input;
using Avalonia.Input.Platform;
using Avalonia.Interactivity;
using Avalonia.Layout;
using Avalonia.Media;
using Avalonia.Platform;
using Avalonia.Platform.Storage;
using static ErLauncher.Engine;

namespace ErLauncher;

public partial class MainWindow : Window
{
    static readonly Dictionary<string, string> Icons = new()
    {
        ["flame"] = "M20,3 C23,12 33,17 32,27 C31,34 26,37 20,37 C14,37 8,34 8,26 C8,19 13,17 14,11 C17,13 18,16 18,18 C21,14 21,8 20,3 Z M20,24 C22,28 25,29 24.5,32 C24,35 22,37 20,37 C17.5,37 15.5,35 15.5,32 C15.5,29 19,28 20,24 Z",
        ["shield"] = "M20,4 L33,9 L33,19 C33,28 27,33 20,37 C13,33 7,28 7,19 L7,9 Z M20,10 L20,30 M13,17 L27,17",
        ["crown"] = "M6,31 L6,12 L13,20 L20,7 L27,20 L34,12 L34,31 Z M6,35 L34,35",
        ["roll"] = "M22,7 A3.4,3.4 0 1 1 28.8,7 A3.4,3.4 0 1 1 22,7 Z M22,13 L16.5,23 L24,27.5 L22.5,36 M16.5,23 L13,30 L5,30.5 M22,13 L29,18 L34,15 M22,13 L14,13.5 L10.5,19 M2,14 L7,14 M1,20 L5,20",
    };
    internal readonly Dictionary<string, bool> State = [];
    readonly Dictionary<string, Dictionary<string, bool>> presets = [];
    internal readonly Dictionary<string, CheckBox> Switches = [];
    internal string Preset = "Normal";
    JsonObject ini = [];
    string saved = "", langChoice = "auto", packageError = "", game = "";
    Found found = new();
    Mod2? me2;
    bool searching = true, working, lineConfirmed;
    internal string KeyWait = "";
    (string Brush, string Text)? keyNote;
    readonly Dictionary<string, (string Brush, string Text)> catNote = [];
    string catBusy = "";
    internal Task Ready = Task.CompletedTask;
    static string LineMark => System.IO.Path.Combine(Package, "custom", "steam_line_set");

    public MainWindow()
    {
        InitializeComponent();
        VersionText.Text = "v" + Engine.Version;
        SteamLine.Text = LaunchLine;
        Handlers();
        Ready = Start();
    }

    async Task Start()
    {
        SetLanguage("auto");
        packageError = PackageError();
        if (packageError == "")
        {
            try
            {
                var r = await Config(null, "json");
                if (r.Code != 0) throw new InvalidOperationException(r.Err.Trim().Split('\n').Last());
                var j = JsonNode.Parse(r.Out)!;
                Preset = (string)j["preset"]!;
                foreach (var (k, v) in j["states"]!.AsObject()) State[k] = (bool)v!;
                foreach (var (p, s) in j["presets"]!.AsObject()) presets[p] = s!.AsObject().ToDictionary(x => x.Key, x => (bool)x.Value!);
                ini = j["ini"]!.AsObject();
            }
            catch (System.ComponentModel.Win32Exception) { packageError = T("lx_no_python"); }
            catch (Exception e) when (e is InvalidOperationException or System.Text.Json.JsonException) { packageError = T("silent_error", e.Message); }
        }
        saved = StateText();
        langChoice = Ini("Launcher|Language", "auto");
        lineConfirmed = File.Exists(LineMark) && File.ReadAllText(LineMark) == LaunchScript;
        ChkUpdate.IsChecked = Ini("Update|CheckForUpdates", "1") != "0";
        ChkPanel.IsChecked = Ini("Debug|Panel", "0") == "1";
        ChkMenu.IsChecked = InMenu;
        foreach (var e in Ini("Launcher|ExtraMods", "").Split('|').Select(x => x.Trim()).Where(x => x.StartsWith('/') || (OperatingSystem.IsWindows() && x != ""))) ModsList.Items.Add(e);
        SetLanguage(langChoice);
        if (packageError != "") { searching = false; UpdateMe2(); return; }
        await Search();
        game = found.Steam == "" ? "no_steam" : await GameState(found.Game);
        UpdateGameLine(); UpdateKeys(); UpdateSteam();
        if (ChkUpdate.IsChecked == true && await NewVersion() is { } n) { BtnNew.Content = T("lx_new", n.Version); BtnNew.Tag = n.Page; BtnNew.IsVisible = true; }
    }
    string Ini(string key, string other) => (string?)ini[key] is { Length: > 0 } v ? v : other;
    string StateText() => string.Join(';', State.OrderBy(x => x.Key).Select(x => $"{x.Key}={x.Value}")) + ";" + Preset;
    IBrush Brush(string key) => (IBrush)Application.Current!.Resources[key]!;
    static TextBlock Text(string text, double size, IBrush brush, bool wrap = true) => new() { Text = text, FontSize = size, Foreground = brush, TextWrapping = wrap ? TextWrapping.Wrap : TextWrapping.NoWrap };
    FontFamily Serif => (FontFamily)Application.Current!.Resources["Serif"]!;

    // --- Texts and generated parts ---------------------------------------------------------------------
    internal void SetLanguage(string choice)
    {
        langChoice = choice;
        Lang = choice is "pl" or "en" ? choice : (Environment.GetEnvironmentVariable("LC_ALL") ?? Environment.GetEnvironmentVariable("LC_MESSAGES") ?? Environment.GetEnvironmentVariable("LANG") ?? "").StartsWith("pl") ? "pl" : "en";
        (Lang == "pl" ? LangPl : LangEn).IsChecked = true;
        UpdateTexts();
    }
    void UpdateTexts()
    {
        foreach (var (c, k) in new (ContentControl, string)[] { (NavPlay, "nav_play"), (NavMods, "nav_mods"), (NavCatalog, "nav_catalog"), (NavSettings, "nav_settings"), (BtnPlay, "btn_play"), (BtnSave, "btn_save"), (BtnFixMe2, "btn_fix_me2"),
            (BtnAddDir, "mods_add_dir"), (BtnAddDll, "mods_add_dll"), (BtnUp, "mods_up"), (BtnDown, "mods_down"), (BtnDel, "mods_del"), (BtnBrowse, "btn_browse"), (BtnFind, "btn_find"), (BtnGetMe2, "btn_get_me2"), (NavHelp, "nav_help"), (ChkUpdate, "lx_chk_update"), (ChkMenu, "lx_menu"),
            (BtnCoop, "btn_coop"), (BtnCoopHelp, "btn_coop_help"), (ChkPanel, "chk_panel"), (BtnLogs, "btn_logs"), (BtnIni, "btn_ini"), (BtnFolder, "btn_folder"), (BtnCopy, "lx_copy"), (BtnDone, "lx_done"), (BtnSteamShow, "lx_show") }) c.Content = T(k);
        foreach (var (t, k) in new (TextBlock, string)[] { (PlayTitle, "play_title"), (FoldText, "fold"), (ModsTitle, "mods_title"), (ModsIntro, "mods_intro"), (ModsEmpty, "mods_empty"), (SetTitle, "set_title"), (Me2Intro, "me2_intro"), (StartTitle, "start_title"),
            (CoopTitle, "coop_title"), (CoopText, "coop_text"), (TestTitle, "test_title"), (TestText, "test_text"), (SteamTitle, "lx_steam_title"), (SteamText, "lx_steam_text") }) t.Text = T(k);
        BuildCards(); BuildOptions();
        UpdateView(); UpdateMe2(); UpdateMods();
    }
    void BuildCards()
    {
        Cards.Children.Clear();
        foreach (var p in List("presets"))
        {
            var id = (string)p["id"]!;
            var icon = new Canvas { Width = 40, Height = 40, HorizontalAlignment = HorizontalAlignment.Left, Margin = new(-3, 0, 0, 8) };
            icon.Children.Add(new Avalonia.Controls.Shapes.Path { Data = Geometry.Parse(Icons[(string)p["icon"]!]), Stroke = Brush("Gold"), StrokeThickness = 1.7, StrokeJoin = PenLineJoin.Round, StrokeLineCap = PenLineCap.Round });
            var title = Text(Local(p["title"]), 18, Brush("Text")); title.FontFamily = Serif;
            var body = Text(Local(p["text"]), 12.5, Brush("Muted")); body.LineHeight = 17.5; body.Margin = new(0, 6, 0, 0);
            var card = new RadioButton { Tag = id, Margin = new(6, 0), MinHeight = 196, Content = new StackPanel { Children = { icon, title, body } } };
            card.Classes.Add("card");
            AutomationProperties.SetName(card, Local(p["title"]));
            card.Click += (_, _) => SelectPreset(id);
            Cards.Children.Add(card);
        }
    }
    IEnumerable<JsonNode> Real => List("options").Where(o => (string)o["kind"]! != "always" && State.ContainsKey((string)o["id"]!));
    static string Id(JsonNode o) => (string)o["id"]!;
    void BuildOptions()
    {
        OptionsPanel.Children.Clear(); Switches.Clear();
        foreach (var g in List("groups"))
        {
            var gid = Id(g);
            var mine = List("options").Where(o => (string)o["group"]! == gid && ((string)o["kind"]! == "always" || State.ContainsKey(Id(o)))).ToList();
            if (mine.All(o => (string)o["kind"]! == "always")) continue;
            var links = new StackPanel { Orientation = Orientation.Horizontal, [DockPanel.DockProperty] = Dock.Right };
            foreach (var on in new[] { true, false })
            {
                var b = new Button { Content = T(on ? "all_on" : "all_off"), Margin = new(14, 0, 0, 0), FontSize = 12 }; b.Classes.Add("link");
                b.Click += (_, _) => { foreach (var o in Real.Where(o => (string)o["group"]! == gid)) State[Id(o)] = on; UpdateView(); };
                links.Children.Add(b);
            }
            var head = Text(Local(g["title"]), 17, Brush("GoldHi")); head.FontFamily = Serif;
            OptionsPanel.Children.Add(new DockPanel { Margin = new(2, 18, 2, 6), Children = { links, head } });
            var list = new StackPanel();
            foreach (var o in mine) list.Children.Add(OptionRow(o, o != mine[0]));
            OptionsPanel.Children.Add(new Border { CornerRadius = new(4), BorderThickness = new(1), Background = Brush("Panel"), BorderBrush = Brush("Line"), Child = list });
        }
    }
    Control OptionRow(JsonNode o, bool line)
    {
        var always = (string)o["kind"]! == "always"; var id = Id(o);
        var first = new DockPanel();
        if (always || (string?)o["place"] != null)
        {
            var place = Text((string?)o["place"] ?? T("always_on"), 12, Brush("Muted"), false);
            place.VerticalAlignment = VerticalAlignment.Center; place.Margin = new(12, 0, 0, 0); DockPanel.SetDock(place, Dock.Right);
            first.Children.Add(place);
        }
        var title = Text(Local(o["title"]), 13.5, Brush("Text")); title.FontWeight = FontWeight.SemiBold;
        first.Children.Add(title);
        var text = Text(Local(o["text"]), 12.5, Brush("Muted")); text.LineHeight = 17; text.Margin = new(0, 2, 0, 0);
        var texts = new StackPanel { Children = { first, text } };
        var row = new Border { Padding = new(16, 10, 18, 10), BorderBrush = Brush("Line"), BorderThickness = new(0, line ? 1 : 0, 0, 0) };
        if (always) { texts.Margin = new(50, 0, 0, 0); row.Child = texts; return row; }
        var c = new CheckBox { Content = texts };
        if ((string?)o["parent"] is { } parent)
        {
            c.Margin = new(32, 0, 0, 0);
            ToolTip.SetTip(c, T("needs", Local(List("options").First(x => Id(x) == parent)["title"])));
        }
        AutomationProperties.SetName(c, Local(o["title"]));
        c.Click += (_, _) => { State[id] = c.IsChecked == true; UpdateView(); };
        Switches[id] = c;
        row.Child = c;
        return row;
    }

    // --- Choice ----------------------------------------------------------------------------------------
    internal void SelectPreset(string id) { Preset = id; if (presets.TryGetValue(id, out var s)) foreach (var (k, v) in s) State[k] = v; UpdateView(); }
    internal List<string> Differences() => presets.TryGetValue(Preset, out var want)
        ? [.. Real.Where(o => State[Id(o)] != want[Id(o)] && !((string?)o["parent"] is { } p && !State.GetValueOrDefault(p))).Select(Id)] : [];
    void UpdateView()
    {
        var diff = Differences();
        var name = Local(List("presets").First(p => Id(p) == Preset)["title"]);
        foreach (var c in Cards.Children.Cast<RadioButton>()) c.IsChecked = diff.Count == 0 && (string)c.Tag! == Preset;
        foreach (var o in Real)
        {
            Switches[Id(o)].IsChecked = State[Id(o)];
            Switches[Id(o)].IsEnabled = (string?)o["parent"] is not { } p || State.GetValueOrDefault(p);
        }
        CustomBar.IsVisible = diff.Count > 0;
        if (diff.Count > 0)
        {
            var names = diff.Take(3).Select(i => T(State[i] ? "custom_on" : "custom_off", Local(Real.First(o => Id(o) == i)["title"]))).ToList();
            var n = diff.Count;
            if (n > 3) names.Add(T("custom_more", n - 3));
            var form = n == 1 ? "custom_one" : n % 10 is >= 2 and <= 4 && n % 100 is < 12 or > 14 ? "custom_few" : "custom_many";
            CustomText.Text = T("custom", T(form, name, n), string.Join(", ", names));
            BtnBack.Content = T("back", name);
        }
        Summary.Children.Clear();
        int on = 0, all = 0;
        foreach (var g in List("groups"))
        {
            var mine = Real.Where(o => (string)o["group"]! == Id(g) && ((bool?)o["default"] != false || State[Id(o)])).ToList();   // extras count only when they are on
            if (mine.Count == 0) continue;
            var n = mine.Count(o => State[Id(o)] && Switches[Id(o)].IsEnabled);
            on += n; all += mine.Count;
            var count = Text($"{n}/{mine.Count}", 12.5, Brush("Muted"), false); count.Margin = new(7, 0, 0, 0);
            Summary.Children.Add(new StackPanel
            {
                Orientation = Orientation.Horizontal, Margin = new(2, 0, 12, 4),
                Children = { new Ellipse { Width = 7, Height = 7, Margin = new(0, 1, 8, 0), VerticalAlignment = VerticalAlignment.Center, Fill = Brush(n > 0 ? "Gold" : "Line") }, Text(Local(g["title"]), 12.5, Brush(n > 0 ? "Text" : "Muted"), false), count },
            });
        }
        FoldCount.Text = T("fold_count", on, all);
        if (saved != StateText()) UpdateGameLine();
        UpdateMods(); UpdateKeys(); UpdateSteam(); UpdateCatalog();
    }
    internal void SetPage(string page)
    {
        foreach (var (n, p, b) in new (string, Control, RadioButton)[] { ("Play", PagePlay, NavPlay), ("Mods", PageMods, NavMods), ("Catalog", PageCatalog, NavCatalog), ("Settings", PageSettings, NavSettings) }) { p.IsVisible = n == page; b.IsChecked = n == page; }
        if (page == "Catalog") UpdateCatalog();
    }

    // --- Mod Engine 2, the game, Steam -----------------------------------------------------------------
    async Task Search()
    {
        searching = true; UpdateMe2();
        found = await Find();
        searching = false;
        if (found.Mod2.Count > 0) Me2Path.Text = found.Mod2[0].Path;   // remembered folder first, then builds that know this game
        await CheckMe2();
        if (found.Mod2.Count > 1) Me2Status.Text += " " + T("me2_more", found.Mod2.Count);
    }
    int check;
    async Task CheckMe2()
    {
        var mine = ++check; var path = (Me2Path.Text ?? "").Trim();
        var r = path == "" ? null : found.Mod2.FirstOrDefault(m => m.Path == path) ?? (await Find(path)).Mod2.FirstOrDefault();
        if (mine != check) return;
        me2 = r; UpdateMe2();
    }
    void UpdateMe2()
    {
        var color = searching ? "Muted" : me2 == null ? "Bad" : me2.Dsr ? "Good" : "Warn";
        Me2Status.Text = searching ? T("me2_searching") : me2 != null ? T(me2.Dsr ? "me2_ok" : "me2_not_dsr", me2.Path) : string.IsNullOrWhiteSpace(Me2Path.Text) ? T("me2_none") : Directory.Exists(Me2Path.Text) ? T("me2_no_exe", "modengine2_launcher.exe") : T("me2_no_folder", Me2Path.Text);
        Me2Status.Foreground = Brush(color); DotMe2.Fill = Brush(color);
        LineMe2.Text = T(searching ? "line_me2_search" : me2 == null ? "line_me2_none" : me2.Dsr ? "line_me2_ok" : "line_me2_warn");
        BtnFixMe2.IsVisible = !searching && me2?.Dsr != true;
        foreach (var b in new[] { BtnPlay, BtnSave, BtnLogs, BtnCoop }) b.IsEnabled = me2 != null && packageError == "" && !working;
        UpdateGameLine();
    }
    internal void Say(string text, string brush) { LineGame.Text = text; LineGame.Foreground = Brush(brush); }
    void UpdateGameLine()
    {
        if (packageError != "") { Say(packageError, "Bad"); DotGame.Fill = Brush("Bad"); return; }
        if (!Plain(Package)) { Say(T("lx_letters", Package), "Warn"); DotGame.Fill = Brush("Warn"); return; }
        if (me2 != null && !Plain(me2.Path)) { Say(T("lx_letters", me2.Path), "Warn"); DotGame.Fill = Brush("Warn"); return; }
        if (game == "") { Say(T("game_checking"), "Muted"); return; }
        if (found.Flatpak && !lineConfirmed) { Say(T("lx_flatpak", $"flatpak override --user --filesystem=\"{Package}\" com.valvesoftware.Steam"), "Warn"); DotGame.Fill = Brush("Warn"); return; }
        if (found.Game != "" && found.Prefix == "") { Say(T("lx_no_prefix"), "Warn"); DotGame.Fill = Brush("Warn"); return; }
        Say(T("game_" + game) + " " + T("offline"), "Muted");
        DotGame.Fill = Brush(game == "ok" ? "Good" : game == "other" ? "Warn" : "Muted");
    }
    /// <summary>The line in Steam: seen in Steam's own settings, or the player says it is there.</summary>
    bool LineSet => LineInSteam(found.Steam) == true || lineConfirmed;
    bool showLine;
    void UpdateSteam() => SteamBar.IsVisible = packageError == "" && !searching && (showLine || !LineSet);

    // --- Keys of the jump and the roll -----------------------------------------------------------------
    string KeysFile => GameKeys.PathIn(found.Prefix);
    static bool GameRuns() => System.Diagnostics.Process.GetProcesses().Any(p => { try { return p.ProcessName.StartsWith("DarkSoulsRemas", StringComparison.OrdinalIgnoreCase); } catch (InvalidOperationException) { return false; } });
    internal void SetKey(string what, int code)
    {
        KeyWait = "";
        if (GameRuns()) keyNote = ("Warn", T("keys_running"));
        else if (code == 0) keyNote = ("Bad", T("keys_refused"));
        else
            try
            {
                GameKeys.Write(KeysFile, what, code);
                var uses = GameKeys.Uses(GameKeys.Read(KeysFile)!, code);
                keyNote = uses.Count > 0 ? ("Warn", T("keys_also", GameKeys.Name(code), string.Join(", ", uses))) : ("Good", T("keys_saved"));
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException) { keyNote = ("Bad", T("keys_failed", e.Message)); }
        UpdateKeys();
    }
    void WaitForKey(string what)
    {
        if (GameRuns()) keyNote = ("Warn", T("keys_running")); else { keyNote = null; KeyWait = what; }
        UpdateKeys();
    }
    internal void UpdateKeys()
    {
        KeysBar.IsVisible = State.GetValueOrDefault("jump") && !SteamBarFirst;
        if (!KeysBar.IsVisible) return;
        var keys = GameKeys.Read(KeysFile);
        List<(int Code, int Mod)> Of(string w) => keys != null ? GameKeys.Of(keys, w) : [(57, 300)];
        string Names(string w) => Of(w) is { Count: > 0 } l ? string.Join(" / ", l.Select(k => (k.Mod != 300 ? GameKeys.Name(k.Mod) + " + " : "") + GameKeys.Name(k.Code))) : T("keys_none");
        var both = Of("jump").Where(Of("roll").Contains).ToList();
        var shared = both.Count > 0 || Of("jump").Count == 0;       // the same question as in GameJumpKey (er_engine.cpp): then the jump is on J
        KeysTitle.Text = shared ? T("keys_shared_title") : T("keys_ok_title", Names("jump"));
        KeysText.Text = KeyWait != "" ? T("keys_press") : keys == null ? T("keys_no_file") : both.Count > 0 ? T("keys_shared", GameKeys.Name(both[0].Code)) : shared ? T("keys_no_jump") : T("keys_ok");
        BtnRoll.Content = KeyWait == "roll" ? T("keys_wait") : T("keys_roll", Names("roll"));
        BtnJump.Content = KeyWait == "jump" ? T("keys_wait") : T("keys_jump", Names("jump"));
        BtnRoll.IsEnabled = BtnJump.IsEnabled = keys != null;
        KeysQuick.IsVisible = both.Count > 0 && keys != null && KeyWait == "";
        KeysQuickText.Text = T("keys_quick"); BtnQuickMouse.Content = GameKeys.Name(260); BtnQuickCtrl.Content = GameKeys.Name(29);
        KeysNote.IsVisible = keyNote != null && KeyWait == "";
        if (keyNote is { } n) { KeysNote.Text = n.Text; KeysNote.Foreground = Brush(n.Brush); }
        KeysBar.BorderBrush = Brush(shared ? "Gold" : "Line");
    }
    bool SteamBarFirst => !searching && !LineSet && packageError == "";   // one thing at a time: first the line in Steam

    // --- Other mods ------------------------------------------------------------------------------------
    internal async void UpdateMods()
    {
        ModsEmpty.IsVisible = ModsList.Items.Count == 0;
        var sel = ModsList.SelectedItem as string ?? "";
        if (sel == "") { Note(ModsList.Items.Count > 0 ? T("mods_pick") : "", "Muted"); return; }
        if (sel.EndsWith(".dll", StringComparison.OrdinalIgnoreCase)) { if (File.Exists(sel)) Note(T("mods_dll"), "Muted"); else Note(T("mods_no_file", sel), "Bad"); return; }
        if (!Directory.Exists(sel)) { Note(T("mods_no_folder", sel), "Bad"); return; }
        var hits = await Conflicts(sel);
        if (ModsList.SelectedItem as string != sel) return;
        if (hits.Length == 0) Note(T("mods_clear"), "Good");
        else Note(T("mods_conflict", hits.Length, string.Join(", ", hits.Take(5)) + (hits.Length > 5 ? T("mods_and_more", hits.Length - 5) : "")), "Warn");
        void Note(string t, string b) { ModsNote.Text = t; ModsNote.Foreground = Brush(b); }
    }
    async Task<string[]> Conflicts(string dir) => (await Config(null, "conflicts", dir, "--off", string.Join(',', State.Where(x => !x.Value).Select(x => x.Key).Append("-")))).Out.Split('\n', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
    internal void AddMod(string path)
    {
        var full = System.IO.Path.GetFullPath(path).TrimEnd('/', '\\');
        if (full == Package || new[] { "bin", "files", "setup", "custom" }.Any(d => (full + System.IO.Path.DirectorySeparatorChar).StartsWith(System.IO.Path.Combine(Package, d) + System.IO.Path.DirectorySeparatorChar))) { ModsNote.Text = T("mods_own"); ModsNote.Foreground = Brush("Bad"); return; }
        if (!ModsList.Items.Contains(full)) ModsList.Items.Add(full);
        ModsList.SelectedItem = full; UpdateMods();
    }
    void MoveMod(int d)
    {
        int i = ModsList.SelectedIndex, j = i + d;
        if (i < 0 || j < 0 || j >= ModsList.Items.Count) return;
        var item = ModsList.Items[i]; ModsList.Items.RemoveAt(i); ModsList.Items.Insert(j, item); ModsList.SelectedIndex = j;
    }

    // --- Graphics mods ---------------------------------------------------------------------------------
    List<string> CatItems(JsonNode m) => [.. ModsList.Items.Cast<string>().Where(p => Catalog.Entry(p) is { } e && Id(e) == Id(m))];
    internal async void UpdateCatalog()
    {
        if (!PageCatalog.IsVisible) return;
        CatalogPanel.Children.Clear();
        CatalogPanel.Children.Add(new TextBlock { Text = T("nav_catalog"), Classes = { "h1" }, Margin = new(0, 0, 0, 8) });
        CatalogPanel.Children.Add(new TextBlock { Text = T("cat_intro"), Classes = { "small" }, Margin = new(0, 0, 0, 14) });
        var downloads = Catalog.Downloads();
        foreach (var m in Catalog.Mods.OrderBy(x => (int)x["place"]!))
        {
            var id = Id(m); var items = CatItems(m); var archive = items.Count > 0 ? null : Catalog.Archive(m, downloads);
            var title = Text((string)m["name"]!, 17, Brush("GoldHi")); title.FontFamily = Serif;
            var text = Text(Local(m["text"]), 13, Brush("Text")); text.Margin = new(0, 5, 0, 0); text.LineHeight = 18;
            var note = Text(Local(m["note"]), 12.5, Brush("Muted")); note.Margin = new(0, 4, 0, 0); note.LineHeight = 17;
            var (brush, state) = catBusy == id ? ("Gold", T("cat_busy")) : items.Count > 0 ? ("Good", T("cat_added")) : catNote.TryGetValue(id, out var x) ? x : archive != null ? ("Gold", T("cat_found", System.IO.Path.GetFileName(archive))) : ("Muted", T("cat_step1"));
            var line = Text(state, 12.5, Brush(brush)); line.Margin = new(0, 9, 0, 10);
            var row = new WrapPanel();
            void Add(string key, Action click, bool link = false) { var b = new Button { Content = T(key), Margin = new(0, 0, 10, 0), VerticalAlignment = VerticalAlignment.Center, IsEnabled = catBusy == "" }; if (link) b.Classes.Add("link"); b.Click += (_, _) => click(); row.Children.Add(b); }
            if (items.Count > 0) Add("cat_remove", () => { foreach (var i in CatItems(m)) ModsList.Items.Remove(i); catNote.Remove(id); UpdateMods(); UpdateCatalog(); });
            else
            {
                if (archive != null) Add("cat_add", () => _ = AddCatalog(m, archive));
                Add("cat_open", () => Engine.Open((string)m["url"]!));
                Add("cat_file", async () => { if (await PickFile("cat_file", "Nexus Mods", ["*.zip", "*.7z", "*.rar"]) is { } p) await AddCatalog(m, p); }, true);
                Add("cat_dir", async () => { if (await PickFolder("cat_dir") is { } p) await AddCatalog(m, p); }, true);
            }
            CatalogPanel.Children.Add(new Border { Classes = { "box" }, Child = new StackPanel { Children = { title, text, note, line, row } } });
            if (items.FirstOrDefault(Directory.Exists) is { } dir && await Conflicts(dir) is { Length: > 0 } hits) line.Text += " " + T("cat_common", hits.Length);
        }
        var foot = Text(T("cat_foot"), 12, Brush("Muted")); foot.Margin = new(2, 4, 0, 0); foot.LineHeight = 17;
        CatalogPanel.Children.Add(foot);
    }
    internal async Task AddCatalog(JsonNode m, string pick)
    {
        var id = Id(m); catNote.Remove(id);
        try
        {
            if (!Directory.Exists(pick))
            {
                catBusy = id; UpdateCatalog();
                pick = await Catalog.Unpack(pick, id);
                if (pick == "") { catNote[id] = ("Bad", T("lx_no_unpack")); return; }
            }
            var (root, dlls, error) = Catalog.Resolve(m, pick);
            if (error != "") { catNote[id] = ("Bad", error); return; }
            AddMod(root); foreach (var d in dlls) AddMod(d);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException) { catNote[id] = ("Bad", T("cat_failed", e.Message)); }
        finally { catBusy = ""; UpdateCatalog(); }
    }

    // --- Saving and starting ---------------------------------------------------------------------------
    internal async Task<bool> Save(string coop = "")
    {
        if (me2 == null || working) return false;
        working = true; UpdateMe2();
        try
        {
            var more = new JsonObject
            {
                ["Launcher|ExtraMods"] = string.Join('|', ModsList.Items.Cast<string>()), ["Launcher|Language"] = langChoice,
                ["Update|CheckForUpdates"] = ChkUpdate.IsChecked == true ? "1" : "0", ["Debug|Panel"] = ChkPanel.IsChecked == true ? "1" : "0",
            };
            var states = new JsonObject(); foreach (var (k, v) in State) states[k] = v;
            var r = await Config(new JsonObject { ["preset"] = Preset, ["states"] = states, ["more"] = more }.ToJsonString(), "apply");
            if (r.Code == 0)
            {
                List<string> args = ["--me2", me2.Path];
                if (coop != "") args.AddRange(["--coop", coop]);
                r = await Script([.. args]);
            }
            if (r.Code is not (0 or 2)) { Say(T("save_failed", (r.Err + r.Out).Trim().Split('\n').Last(l => l.Trim() != "").Trim()), "Bad"); return false; }
            SetInMenu(ChkMenu.IsChecked == true, AssetLoader.Open(new Uri("avares://Setup_Linux/Assets/launcher.png")));
            saved = StateText();
            Say(T("saved"), "Good");
            return true;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or System.ComponentModel.Win32Exception) { Say(T("save_failed", e.Message), "Bad"); return false; }
        finally { working = false; var (t, f) = (LineGame.Text, LineGame.Foreground); UpdateMe2(); (LineGame.Text, LineGame.Foreground) = (t, f); }
    }
    async Task Play(string mode)
    {
        if (!await Save()) return;
        if (!LineSet) { SetPage("Play"); UpdateSteam(); SteamBar.BringIntoView(); Say(T("lx_first_line"), "Warn"); return; }
        if (found.Steam == "") { Say(T("game_no_steam"), "Warn"); return; }
        StartGame(found.Flatpak, mode);
        Say(T("lx_started"), "Good");
    }
    async Task Coop()
    {
        var toml = System.IO.Path.Combine(Package, "custom", FileBase + "_coop.toml");
        if (!File.Exists(toml))
        {
            if (await PickFolder("lx_coop_pick") is not { } dir || !await Save(dir)) return;
        }
        else   // the co-op config must follow the current choice: the folder of ds1sc.dll is in it
        {
            var m = System.Text.RegularExpressions.Regex.Match(File.ReadAllText(toml), "\"Z:([^\"]+)/ds1sc\\.dll\"");
            if (!await Save(m.Success ? m.Groups[1].Value : "")) return;
        }
        await Play("coop");
    }
    async Task<string?> PickFolder(string title) => (await StorageProvider.OpenFolderPickerAsync(new FolderPickerOpenOptions { Title = T(title) })).FirstOrDefault()?.TryGetLocalPath();
    async Task<string?> PickFile(string title, string kind, string[] patterns) => (await StorageProvider.OpenFilePickerAsync(new FilePickerOpenOptions { Title = T(title), FileTypeFilter = [new(kind) { Patterns = patterns }] })).FirstOrDefault()?.TryGetLocalPath();

    void Handlers()
    {
        foreach (var (b, p) in new[] { (NavPlay, "Play"), (NavMods, "Mods"), (NavCatalog, "Catalog"), (NavSettings, "Settings") }) b.Click += (_, _) => SetPage(p);
        LangPl.Click += (_, _) => SetLanguage("pl"); LangEn.Click += (_, _) => SetLanguage("en");
        Fold.IsCheckedChanged += (_, _) => OptionsPanel.IsVisible = Fold.IsChecked == true;
        BtnBack.Click += (_, _) => SelectPreset(Preset);
        BtnSave.Click += async (_, _) => await Save();
        BtnPlay.Click += async (_, _) => await Play(""); BtnLogs.Click += async (_, _) => await Play("logs"); BtnCoop.Click += async (_, _) => await Coop();
        BtnCopy.Click += async (_, _) => { if (Clipboard is { } c) { await c.SetTextAsync(LaunchLine); BtnCopy.Content = T("lx_copied"); } SteamLine.SelectAll(); };
        BtnDone.Click += (_, _) => { Directory.CreateDirectory(System.IO.Path.GetDirectoryName(LineMark)!); File.WriteAllText(LineMark, LaunchScript); lineConfirmed = true; showLine = false; UpdateSteam(); UpdateKeys(); UpdateGameLine(); };
        BtnSteamShow.Click += (_, _) => { showLine = true; SetPage("Play"); UpdateSteam(); SteamBar.BringIntoView(); };
        BtnFixMe2.Click += (_, _) => SetPage("Settings");
        BtnFind.Click += async (_, _) => { if (!searching) await Search(); };
        BtnBrowse.Click += async (_, _) => { if (await PickFolder("browse_me2") is { } p) Me2Path.Text = p; };
        Me2Path.TextChanged += async (_, _) => { if (!searching) await CheckMe2(); };
        BtnNew.Click += (_, _) => Engine.Open((string)BtnNew.Tag!);
        BtnIni.Click += (_, _) => Engine.Open(System.IO.Path.Combine(Package, "bin", "er_engine.ini")); BtnFolder.Click += (_, _) => Engine.Open(Package);
        BtnCoopHelp.Click += (_, _) => Engine.Open(Manual("#coop")); NavHelp.Click += (_, _) => Engine.Open(Manual());
        BtnGetMe2.Click += (_, _) => Engine.Open("https://www.nexusmods.com/darksoulsremastered/mods/790");
        ModsList.SelectionChanged += (_, _) => UpdateMods();
        BtnAddDir.Click += async (_, _) => { if (await PickFolder("mods_pick_dir") is { } p) AddMod(p); };
        BtnAddDll.Click += async (_, _) => { if (await PickFile("mods_pick_dll", "DLL", ["*.dll", "*.DLL"]) is { } p) AddMod(p); };
        BtnUp.Click += (_, _) => MoveMod(-1); BtnDown.Click += (_, _) => MoveMod(1);
        BtnDel.Click += (_, _) => { if (ModsList.SelectedIndex >= 0) ModsList.Items.RemoveAt(ModsList.SelectedIndex); UpdateMods(); };
        BtnRoll.Click += (_, _) => WaitForKey("roll"); BtnJump.Click += (_, _) => WaitForKey("jump");
        BtnQuickMouse.Click += (_, _) => SetKey("roll", 260); BtnQuickCtrl.Click += (_, _) => SetKey("roll", 29);
        AddHandler(KeyDownEvent, (_, e) => { if (KeyWait == "") return; e.Handled = true; if (e.Key == Key.Escape) { KeyWait = ""; UpdateKeys(); } else SetKey(KeyWait, GameKeys.Code(e.PhysicalKey)); }, RoutingStrategies.Tunnel);
        AddHandler(PointerPressedEvent, (_, e) =>
        {
            if (KeyWait == "") return;
            var code = e.GetCurrentPoint(this).Properties.PointerUpdateKind switch { PointerUpdateKind.MiddleButtonPressed => 258, PointerUpdateKind.XButton1Pressed => 259, PointerUpdateKind.XButton2Pressed => 260, _ => 0 };
            if (code != 0) { e.Handled = true; SetKey(KeyWait, code); } else { KeyWait = ""; UpdateKeys(); }   // left and right attack and block in the game
        }, RoutingStrategies.Tunnel);
        Activated += (_, _) => { if (searching) return; UpdateSteam(); UpdateKeys(); UpdateCatalog(); };   // back from Steam, the game or the browser
        Deactivated += (_, _) => { if (KeyWait != "") { KeyWait = ""; UpdateKeys(); } };
    }
    static string Manual(string part = "") => new Uri(System.IO.Path.Combine(Package, "setup", "docs", $"Manual_{Lang.ToUpperInvariant()}.html")).AbsoluteUri + part;
}
