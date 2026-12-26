using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.Primitives;
using Avalonia.Input;
using Avalonia.Interactivity;
using Avalonia.Media.Imaging;
using Avalonia.Threading;
using Avalonia.VisualTree;

namespace ErLauncher;

/// <summary>Works the real window like a player would (--selftest, on a made-up package) and draws it into pictures (--preview).</summary>
static class SelfTest
{
    static int checks;
    static void Assert(bool ok, string what) { checks++; if (!ok) throw new InvalidOperationException("SelfTest: " + what); }
    static T Get<T>(MainWindow w, string name) where T : Control => w.FindControl<T>(name)!;
    static void Click(Control c)
    {
        if (c is ToggleButton t) t.IsChecked = c is RadioButton || t.IsChecked != true;
        c.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
    }
    static async Task Idle(int ms = 0) { if (ms > 0) await Task.Delay(ms); await Dispatcher.UIThread.InvokeAsync(() => { }, DispatcherPriority.Background); }
    static async Task Until(Func<bool> f, string what) { for (var i = 0; i < 400 && !f(); i++) await Task.Delay(50); Assert(f(), what); }

    public static async Task<int> Run(MainWindow w)
    {
        try
        {
            await w.Ready; await Idle();
            var ini = Path.Combine(Engine.Package, "bin", "er_engine.ini"); var toml = Path.Combine(Engine.Package, "custom", Engine.FileBase + ".toml");
            var play = Get<Button>(w, "BtnPlay"); var line = Get<TextBlock>(w, "LineGame"); var steam = Get<Border>(w, "SteamBar"); var keys = Get<Border>(w, "KeysBar");
            Assert(play.IsEnabled, "Mod Engine 2 was not found: " + Get<TextBlock>(w, "Me2Status").Text);
            Assert(steam.IsVisible && !keys.IsVisible, "the first start asks for the line in Steam and nothing else");
            var cards = Get<UniformGrid>(w, "Cards");
            foreach (var lang in new[] { "LangEn", "LangPl" })
            {
                Click(Get<RadioButton>(w, lang));
                Assert((string)play.Content! == Engine.T("btn_play") && Engine.Lang == (lang == "LangPl" ? "pl" : "en"), "language button");
                foreach (var id in cards.Children.Select(c => (string)c.Tag!).ToArray())
                {
                    Click(cards.Children.First(c => (string)c.Tag! == id));
                    Assert(w.Preset == id && w.Differences().Count == 0 && !Get<Border>(w, "CustomBar").IsVisible, "preset " + id);
                    foreach (var o in w.Switches.Keys.ToArray())
                    {
                        if (!w.Switches[o].IsEnabled) continue;
                        Click(w.Switches[o]);
                        Assert(Get<Border>(w, "CustomBar").IsVisible, $"preset {id} + {o}: still shown as the preset");
                        Click(Get<Button>(w, "BtnBack"));
                        Assert(w.Differences().Count == 0, $"preset {id} + {o}: the way back");
                    }
                }
            }
            foreach (var p in new[] { "Mods", "Catalog", "Settings", "Play" }) { Click(Get<RadioButton>(w, "Nav" + p)); await Idle(); Assert(Get<Control>(w, "Page" + p).IsVisible, "page " + p); }

            // saving: the choice reaches the ini, the config and the start script
            foreach (var id in cards.Children.Select(c => (string)c.Tag!).ToArray())
            {
                w.SelectPreset(id);
                Assert(await w.Save(), $"save {id}: {line.Text}");
                Assert(File.ReadAllText(ini).Contains($"Preset={id}") && File.ReadAllText(toml).Contains($"Preset {id}"), $"{id} is not in the files");
            }
            w.SelectPreset("Normal"); w.State["estus"] = false;
            Assert(await w.Save() && File.ReadAllText(toml).Contains("files/player/estus\""), "a single option");
            Assert(File.Exists(Engine.LaunchScript), "no start script");

            // Play without the line in Steam explains it, the button "done" ends that; then the keys come up
            Click(play); await Until(() => line.Text == Engine.T("lx_first_line"), "Play without the line in Steam: " + line.Text);
            Click(Get<Button>(w, "BtnDone")); await Idle();
            Assert(!steam.IsVisible && keys.IsVisible, "the bar stays after the line was set");

            // keys of the game
            var file = GameKeys.PathIn((await Engine.Find()).Prefix); var before = File.ReadAllBytes(file);
            Assert(Get<TextBlock>(w, "KeysTitle").Text == Engine.T("keys_shared_title"), "the default keys of the game");
            Click(Get<Button>(w, "BtnQuickMouse"));
            Assert(GameKeys.Of(GameKeys.Read(file)!, "roll") is [(260, 300)] && Get<TextBlock>(w, "KeysTitle").Text == Engine.T("keys_ok_title", GameKeys.Name(57)), "quick choice, side button");
            foreach (var (k, code) in new[] { (PhysicalKey.C, 46), (PhysicalKey.Tab, 15), (PhysicalKey.ControlLeft, 29), (PhysicalKey.ArrowUp, 200) })
            {
                Click(Get<Button>(w, "BtnRoll")); Assert(w.KeyWait == "roll", "the window does not wait for a key");
                w.RaiseEvent(new KeyEventArgs { RoutedEvent = InputElement.KeyDownEvent, PhysicalKey = k, Key = Key.None, Source = w });
                Assert(GameKeys.Of(GameKeys.Read(file)!, "roll") is [var r] && r == (code, 300), $"{k} -> {code}");
            }
            foreach (var k in new[] { PhysicalKey.F8, PhysicalKey.AudioVolumeUp })
            {
                Click(Get<Button>(w, "BtnRoll")); w.RaiseEvent(new KeyEventArgs { RoutedEvent = InputElement.KeyDownEvent, PhysicalKey = k, Key = Key.None, Source = w });
                Assert(Get<TextBlock>(w, "KeysNote").Text == Engine.T("keys_refused"), $"{k} was accepted");
            }
            w.SetKey("roll", 18); Assert(Get<TextBlock>(w, "KeysNote").Text!.Contains(Engine.T("key_Action")), "no warning for a key with another job");
            w.SetKey("roll", 57);
            Assert(File.ReadAllBytes(file).SequenceEqual(before), "the file of the game changed in other places");
            Assert(File.ReadAllBytes(Path.Combine(Path.GetDirectoryName(file)!, "DarkSoulsKeys_before_launcher.ini")).SequenceEqual(before), "the first keys were not kept");

            // Play goes through Steam (a stand-in in the test); on Windows this would start the real one
            if (OperatingSystem.IsLinux())
            {
                Click(Get<Button>(w, "BtnLogs")); await Until(() => line.Text == Engine.T("lx_started"), "Play: " + line.Text);
                Assert(File.ReadAllText(Path.Combine(Engine.Package, "custom", "next_start")) == "logs", "the start with the log was not asked for");
            }

            // other mods and the catalogue of graphics mods
            var list = Get<ListBox>(w, "ModsList");
            w.AddMod(Path.Combine(Engine.Package, "files", "movement")); Assert(list.Items.Count == 0, "the folder of this mod was accepted as another mod");
            Click(Get<RadioButton>(w, "NavCatalog"));
            foreach (var m in Catalog.Mods)
            {
                var a = Catalog.Archive(m, Catalog.Downloads()); if (a == null) continue;
                await w.AddCatalog(m, a);
                Assert(list.Items.Count > 0 && list.Items.Cast<string>().All(p => Catalog.Entry(p) == m), $"{m["id"]}: not added from {Path.GetFileName(a)}");
                Assert(await w.Save(), $"{m["id"]}: save");
                if (OperatingSystem.IsWindows()) { list.Items.Clear(); continue; }   // the config takes Linux paths only
                Assert(File.ReadAllText(toml).Contains("extra_1"), $"{m["id"]}: not in the config");
                foreach (var d in list.Items.Cast<string>().Where(p => p.EndsWith(".dll"))) Assert(File.ReadAllText(toml).Contains(Path.GetFileName(d)), $"{d}: not in the config");
                list.Items.Clear();
            }
            Assert(await w.Save(), "last save");
            Console.WriteLine($"SelfTest OK: {checks} checks, presets={cards.Children.Count}, options={w.Switches.Count}");
            return 0;
        }
        catch (Exception e) { Console.Error.WriteLine(e); return 1; }
    }

    public static async Task Preview(MainWindow w, string dir, string[] views)
    {
        await w.Ready; await Idle(300);
        Directory.CreateDirectory(dir);
        foreach (var lang in new[] { "pl", "en" })
        {
            w.SetLanguage(lang);
            foreach (var v in views.Length > 0 ? views : ["play", "keys", "options", "mods", "catalog", "settings"])
            {
                w.SetPage(v switch { "mods" => "Mods", "catalog" => "Catalog", "settings" => "Settings", _ => "Play" });
                if (v == "keys") Click(Get<Button>(w, "BtnDone"));
                Get<ToggleButton>(w, "Fold").IsChecked = v == "options";
                await Idle(300);
                Get<ScrollViewer>(w, "PagePlay").Offset = new(0, v == "options" ? 330 : 0);
                await Idle(300);
                var root = Get<Grid>(w, "Root");
                using var b = new RenderTargetBitmap(new((int)root.Bounds.Width, (int)root.Bounds.Height), new(96, 96));
                b.Render(root); b.Save(Path.Combine(dir, $"{v}_{lang}.png"));
            }
        }
    }
}
