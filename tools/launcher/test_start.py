"""Does a start of the game reach Mod Engine 2 and the DLL with the choice of the launcher, whatever the folders are called?

Runs the real start files of the package (normal, with the log, Seamless Co-op) with a stand-in for modengine2_launcher.exe that
only writes down its own path and arguments. Those must be plain ASCII and must exist: Mod Engine 2 reads them through the
Windows code page and drops the whole mod without a message when a letter is lost (seen in the game on 2026-12-25). Then it
loads the tester DLL from the folder Mod Engine 2 got, into an empty process, and reads from its log which settings it found.
The game is not needed.
  python tools/launcher/test_start.py --pkg <package> --work <empty folder>
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LOAD = "import ctypes, os, sys, time; ctypes.WinDLL(sys.argv[1]); time.sleep(3); os._exit(0)"
STAND_IN = """using System; using System.IO; using System.Reflection;
class P { static void Main(string[] a) {
  File.WriteAllLines(Environment.GetEnvironmentVariable("ER_TEST_OUT"), new[] { Assembly.GetExecutingAssembly().Location, string.Join("\\n", a) }); } }"""
# the last names are shorter than their 8.3 names (cmd.exe has a bug there)
FOLDERS = {"plain": "plain", "polish": "Pr\u00f3ba \u0142atki \u0105\u0119\u015b", "short": "\u017c", "signs": "za\u017c\u00f3\u0142\u0107 & (x) !", "japanese": "\u65e5\u672c"}
errors: list[str] = []


def check(ok: bool, what: str) -> None:
    if not ok:
        errors.append(what)


def powershell(code: str, env: dict[str, str]) -> None:
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", "$ErrorActionPreference='Stop'; " + code], env=env, capture_output=True)
    if r.returncode:
        raise SystemExit("test_start.py: " + r.stderr.decode("ascii", "replace")[-1500:])


def one(pkg: Path, stand_in: Path, d: Path, case: str) -> list[str]:
    root, me2, other, coop = d / "mod", d / "me2", d / "inny m\u00f3d", d / "co\u00f3p"
    for f in ("bin", "setup"):
        shutil.copytree(pkg / f, root / f)
    for f in pkg.glob("*.bat"):
        shutil.copy2(f, root)
    (root / "files" / "movement").mkdir(parents=True)
    me2.mkdir()
    shutil.copy2(stand_in, me2 / "modengine2_launcher.exe")
    (other / "msg").mkdir(parents=True)
    (coop / "SeamlessCoop").mkdir(parents=True)
    for f in ("ds1sc.dll", "ds1sc_settings.ini"):
        (coop / "SeamlessCoop" / f).write_bytes(b"")
    ini = root / "bin" / "er_engine.ini"
    t = ini.read_text("utf-8")
    for k, v in {"gwyn": "0", "Estus": "1", "Stamina": "1", "Jump": "0", "CheckForUpdates": "0"}.items():
        t, n = re.subn(rf"(?m)^{k}=\w+", f"{k}={v}", t)
        if n != 1:
            raise SystemExit(f"test_start.py: {k} is not once in the ini")
    ini.write_text(t, "utf-8")
    out = d / "args.txt"
    env = dict(os.environ, ER_PKG=str(root), ER_ME2=str(me2), ER_OTHER=str(other), ER_TEST_OUT=str(out))
    powershell("$PackageDir=$env:ER_PKG; $SetupDir=Join-Path $PackageDir 'setup'; $Version='x'; $ExpectedExeSha=''; . (Join-Path $SetupDir 'lib\\Core.ps1');"
               " function New-MixedGameParam {}; function Get-ExtraMods { return , @($env:ER_OTHER) }; Write-ModFiles $env:ER_ME2", env)
    coop_ps = f'powershell -NoProfile -ExecutionPolicy Bypass -File "{root}\\setup\\Setup-SeamlessCoop.ps1" -SeamlessCoopPath "{coop}"'
    config = None
    for name, cmd in (("normal", f'cmd /s /c ""{root}\\Launch_ER-Inspired_DSR_Remake.bat""'), ("coop", coop_ps), ("logs", f'cmd /s /c ""{root}\\setup\\Launch_with_logs.bat""')):
        out.unlink(missing_ok=True)
        subprocess.run(cmd, env=env, capture_output=True, stdin=subprocess.DEVNULL, timeout=60)
        if not out.exists():
            check(False, f"{case}, {name}: Mod Engine 2 was not started")
            continue
        exe, *args = out.read_text("utf-8").splitlines()
        config = Path(args[-1])
        check(args[:3] == ["-t", "dsr", "-c"], f"{case}, {name}: arguments {args}")
        check(exe.isascii() and str(config).isascii(), f"{case}, {name}: Mod Engine 2 gets a path it cannot read")
        check(config.is_file(), f"{case}, {name}: the config given to Mod Engine 2 does not exist")
        if not config.is_file():
            continue
        c = tomllib.loads(config.read_text("utf-8"))
        full = [x for x in [m["path"] for m in c["extension"]["mod_loader"]["mods"]] + c["modengine"]["external_dlls"] if Path(x).is_absolute()]
        check(len(full) == (2 if name == "coop" else 1), f"{case}, {name}: full paths in the config: {len(full)}")
        check(all(x.isascii() and Path(x).exists() for x in full), f"{case}, {name}: another mod or ds1sc.dll by a path Mod Engine 2 cannot read")
    if not config or not config.is_file():
        return []
    # the DLL by the path Mod Engine 2 makes of it: the folder of the config + the entry in it
    dll = next(x for x in tomllib.loads(config.read_text("utf-8"))["modengine"]["external_dlls"] if x.startswith("../"))
    subprocess.run([sys.executable, "-c", LOAD, os.path.join(config.parent, dll)], env=dict(env, MODENGINE_CONFIG=str(config)), check=True, timeout=60)
    log = root / "bin" / "er_engine.log"
    lines = [re.sub(r" \(.*", "", x) for x in log.read_text("utf-8", "replace").splitlines() if x.startswith("config:")] if log.exists() else []
    for want in ("ArtoriasPhase2=1", "GwynPhase2=0", "Estus=1", "Stamina=1", "Jump=0"):
        check(any(re.search(rf"\b{want}\b", x) for x in lines), f"{case}: the DLL does not see {want}" + ("" if lines else " (no log next to it)"))
    return lines


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pkg", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    a = ap.parse_args()
    work = a.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    stand_in = work / "stand_in.exe"
    powershell("Add-Type -TypeDefinition $env:ER_CODE -OutputAssembly $env:ER_EXE -OutputType ConsoleApplication", dict(os.environ, ER_CODE=STAND_IN, ER_EXE=str(stand_in)))
    with ThreadPoolExecutor() as pool:
        jobs = {case: pool.submit(one, a.pkg.resolve(), stand_in, work / name, case) for case, name in FOLDERS.items()}
    seen = {case: j.result() for case, j in jobs.items()}
    check(len(set(map(tuple, seen.values()))) == 1, "the settings read by the DLL depend on the name of the folder")
    for e in errors:
        print("FAILED:", e.encode("ascii", "replace").decode())
    if not errors:
        print(f"Start: OK ({len(seen)} folder names, 3 ways to start: Mod Engine 2 gets readable paths, the DLL reads the choice, {len(seen['plain'])} settings lines)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
