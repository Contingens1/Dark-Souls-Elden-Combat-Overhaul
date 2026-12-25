"""Does the DLL of the package see the choices of the launcher, whatever the folder is called?

Loads the tester DLL (same code as the release DLL, with a log) into an empty process, from a plain folder and from one with
letters that no single Windows code page has, and reads from its log which settings it found. The game is not needed: the DLL
reads its ini and the Mod Engine 2 config before it looks for the game, and in another program it does nothing more.
  python tools/launcher/test_dll.py --pkg <package> --work <empty folder>
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

LOAD = "import ctypes, os, sys, time; ctypes.WinDLL(sys.argv[1]); time.sleep(3); os._exit(0)"


def run(pkg: Path, d: Path, change: dict[str, str]) -> str:
    shutil.copytree(pkg / "bin", d / "bin")
    shutil.copytree(pkg / "setup", d / "setup")
    ini = d / "bin" / "er_engine.ini"
    t = ini.read_text("utf-8")
    for k, v in change.items():
        t, n = re.subn(rf"(?m)^{k}=\w+", f"{k}={v}", t)
        if n != 1:
            raise SystemExit(f"test_dll.py: {k} is not once in the ini")
    ini.write_text(t, "utf-8")
    code = ("$ErrorActionPreference='Stop'; $PackageDir=$env:ER_PKG; $SetupDir=Join-Path $PackageDir 'setup'; $Version='x'; $ExpectedExeSha='';"
            ". (Join-Path $SetupDir 'lib\\Core.ps1'); function New-MixedGameParam {}; Write-Tomls (Get-OptionStates)")
    env = dict(os.environ, ER_PKG=str(d), MODENGINE_CONFIG=str(d / "ER-Inspired_DSR_Remake_logs.toml"))
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", code], env=env, check=True, capture_output=True)
    subprocess.run([sys.executable, "-c", LOAD, str(d / "bin" / "er_engine_diag.dll")], env=env, check=True, timeout=60)
    log = d / "bin" / "er_engine.log"
    return log.read_text("utf-8", "replace") if log.exists() else ""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pkg", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    a = ap.parse_args()
    bad = []
    seen = {}
    for name in ("plain", "Pr\u00f3ba \u0142atki \u0105\u0119\u015b \u65e5\u672c"):
        d = a.work.resolve() / name
        log = run(a.pkg.resolve(), d, {"gwyn": "0", "Estus": "1", "Stamina": "1", "Jump": "0"})
        config = [re.sub(r"\(.*?\)", "", l) for l in log.splitlines() if l.startswith("config:")]
        seen[name] = config
        for want in ("ArtoriasPhase2=1", "GwynPhase2=0", "Estus=1", "Stamina=1", "Jump=0"):
            if not any(re.search(rf"\b{want}\b", l) for l in config):
                bad.append(f"{name}: the DLL does not see {want}" + ("" if config else " (it found neither its ini nor its log)"))
    if len(set(map(tuple, seen.values()))) != 1:
        bad.append("the settings read by the DLL depend on the name of the folder")
    for b in bad:
        print("FAILED:", b.encode("ascii", "replace").decode())
    if not bad:
        print(f"DLL: OK (reads the choice of the launcher, {len(seen['plain'])} settings lines, the same in a folder with letters outside the code page)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
