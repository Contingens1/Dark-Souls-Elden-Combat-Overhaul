using Avalonia;
using Avalonia.Controls.ApplicationLifetimes;
using Avalonia.Markup.Xaml;

namespace ErLauncher;

public class App : Application
{
    public override void Initialize() => AvaloniaXamlLoader.Load(this);
    public override void OnFrameworkInitializationCompleted()
    {
        if (ApplicationLifetime is IClassicDesktopStyleApplicationLifetime d)
        {
            Engine.Load();
            var w = new MainWindow();
            d.MainWindow = w;
            var a = d.Args ?? [];
            if (a.Contains("--selftest")) w.Opened += async (_, _) => d.Shutdown(await SelfTest.Run(w));
            else if (Array.IndexOf(a, "--preview") is >= 0 and var i) w.Opened += async (_, _) => { await SelfTest.Preview(w, a[i + 1], a.Skip(i + 2).ToArray()); d.Shutdown(); };
        }
        base.OnFrameworkInitializationCompleted();
    }
}
