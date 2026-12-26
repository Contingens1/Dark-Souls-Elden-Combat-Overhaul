using Avalonia;

namespace ErLauncher;

static class Program
{
    // Setup_Linux                  the window
    // Setup_Linux --preview DIR    pictures of every page (work with a display, also xvfb); --selftest clicks through the window
    [STAThread]
    public static int Main(string[] args)
    {
        try { return Build().StartWithClassicDesktopLifetime(args); }
        catch (Exception e) when (e is not OutOfMemoryException)
        {
            // No display, a missing X11 library: say what works without a window.
            Console.Error.WriteLine($"The window could not be opened / Nie udalo sie otworzyc okna: {e.Message}");
            Console.Error.WriteLine($"Without a window / bez okna:  bash \"{Path.Combine(Engine.Package, "setup", "Setup.sh")}\" --help");
            return 1;
        }
    }

    static AppBuilder Build() => AppBuilder.Configure<App>().UsePlatformDetect().WithInterFont().LogToTrace();
}
