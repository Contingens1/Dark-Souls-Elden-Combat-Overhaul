#!/usr/bin/env python3
"""The Linux window (native/launcher_linux) and setup/Setup.sh on a made-up computer: Steam, the game, a Proton prefix, Mod Engine 2
and downloads are stand-ins in a temp folder. Runs on Linux (also under xvfb) and, with Git Bash, on Windows.

  python tools/launcher/test_linux.py --launcher <Setup_Linux> [--pkg <package>] [--work DIR] [--shots DIR]

Without --pkg the package is a stand-in too: setup/ of the repo with the lists of tools/launcher/linux_fixture (no game files).
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SETUP = REPO / "native" / "er_engine" / "setup"
FIX = Path(__file__).resolve().parent / "linux_fixture"
WIN = os.name == "nt"
GP = "param/GameParam/GameParam.parambnd.dcx"
KEYS = """[META]
FILE_VERSION = 18

[KEYBOARD_AND_MOUSE]
ACTION_Move_Forward = 17
ACTION_Move_Forward_mod = 300
ACTION_Action_BackStep = 57
ACTION_Action_BackStep_mod = 300
ACTION_Action_Jump = 57
ACTION_Action_Jump_mod = 300
ACTION_Action_Action = 18
ACTION_Action_Action_mod = 300

[KEYBOARD_AND_MOUSE_ALT]
ACTION_Action_BackStep = 300
ACTION_Action_BackStep_mod = 300
ACTION_Action_Jump = 300
ACTION_Action_Jump_mod = 300
"""


def put(path, data=b""):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
    return path


def stand_in_package(dst, exe_sha):
    shutil.copytree(SETUP, dst / "setup", ignore=shutil.ignore_patterns("__pycache__", "seamless-coop"))
    for f in ("Setup.ps1", "Update.ps1"):
        t = (dst / "setup" / f).read_text("utf-8-sig")
        put(dst / "setup" / f, t.replace("{VERSION}", "9.9.9").replace("{EXE_SHA256}", exe_sha))   # {REPO} stays: no network
    put(dst / "setup" / "Setup.sh", (SETUP / "Setup.sh").read_bytes().replace(b"\r\n", b"\n"))
    shutil.copy2(FIX / "layers.json", dst / "setup")
    shutil.copytree(FIX, dst / "bin", ignore=lambda d, n: [x for x in n if x != "er_engine.ini"])
    for d in ("er_engine.dll", "er_engine_diag.dll"):
        put(dst / "bin" / d, b"x")
    layers = json.loads((FIX / "layers.json").read_text("utf-8"))
    raw = b"stand-in"
    dcx = b"\0" * 0x4C + zlib.compress(raw)
    for v in layers["params"]["ready"]:
        put(dst / v["path"] / GP, dcx)
    put(dst / layers["params"]["switches"], json.dumps({"base": layers["params"]["ready"][0]["path"], "sha256": hashlib.sha256(raw).hexdigest(), "off": {g: [] for g in layers["params"]["groups"]}}))
    put(dst / "Setup.bat", b"")
    for name in ("Launch_with_logs.bat", "ER-Inspired_DSR_Remake_logs.toml"):   # left by 0.7.2: Setup.sh takes them away
        put(dst / name, "ER-Inspired")
    for p in [x["path"] for x in layers["layers"]] + ["files/movement"] + [f"files/player/{x}" for x in ("estus", "jump", "estus_jump")]:
        put(dst / p / "chr" / "stand_in.txt")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--launcher", required=True)
    ap.add_argument("--pkg")
    ap.add_argument("--work")
    ap.add_argument("--shots")
    ap.add_argument("--only-lab", action="store_true", help="only make the stand-in computer in --work and leave it")
    a = ap.parse_args()
    work = Path(a.work or tempfile.mkdtemp(prefix="er linux ")).resolve()
    shutil.rmtree(work, ignore_errors=True)
    home, tools = work / "home", work / "bin"
    exe = b"stand-in for the game"
    pkg = home / "Games" / "ER-Inspired_DSR_Remake_v9.9.9"
    if a.pkg:
        shutil.copytree(a.pkg, pkg)
    else:
        stand_in_package(pkg, hashlib.sha256(exe).hexdigest())
    steam = home / ".local" / "share" / "Steam"
    game = put(steam / "steamapps/common/DARK SOULS REMASTERED/DarkSoulsRemastered.exe", exe)
    put(steam / "steamapps/appmanifest_570940.acf", '"AppState"\n{\n\t"appid"\t\t"570940"\n\t"installdir"\t\t"DARK SOULS REMASTERED"\n}\n')
    put(steam / "steamapps/libraryfolders.vdf", '"libraryfolders"\n{\n}\n')
    put(steam / "userdata/1/config/localconfig.vdf", '"UserLocalConfigStore"\n{\n\t"apps"\n\t{\n\t\t"570940"\n\t\t{\n\t\t\t"LastPlayed"\t\t"1"\n\t\t}\n\t}\n}\n')
    put(steam / "steamapps/compatdata/570940/pfx/drive_c/users/steamuser/AppData/Local/FromSoftware/NBGI/DarkSouls/DarkSoulsKeys.ini", KEYS.replace("\n", "\r\n"))
    me2 = home / "Games" / "ModEngine2"
    put(me2 / "modengine2_launcher.exe", b"MZ")
    put(me2 / "launchmod_darksoulsremastered.bat")
    downloads = home / "Pobrane"
    put(home / ".config/user-dirs.dirs", 'XDG_DOWNLOAD_DIR="$HOME/Pobrane"\n')
    downloads.mkdir(parents=True)
    for m in json.loads((pkg / "setup/mods_catalog.json").read_text("utf-8"))["mods"]:
        with zipfile.ZipFile(downloads / f"{m['name']}-{m['nexus_id']}-1-0-1712345678.zip", "w") as z:
            for f in dict.fromkeys([m["marker"], *m["dlls"]]):
                z.writestr(f"Some folder/inner/{f}", m["id"])
    log = work / "steam.log"
    env = {**os.environ, "HOME": str(home), "ER_PACKAGE": str(pkg), "LANG": "pl_PL.UTF-8", "LC_ALL": "", "XDG_DATA_HOME": str(home / ".local/share"), "PYTHONUTF8": "1"}
    bash = "bash"
    if WIN:
        bash = env["ER_BASH"] = r"C:\Program Files\Git\bin\bash.exe"
        env["ER_PYTHON"] = sys.executable
        put(tools / "python3", f'#!/usr/bin/env bash\nexec "{Path(sys.executable).as_posix()}" "$@"\n')
    else:
        put(tools / "steam", f'#!/bin/sh\necho "$@" >> "{log}"\n').chmod(0o755)
    tools.mkdir(exist_ok=True)
    env["PATH"] = str(tools) + os.pathsep + env["PATH"]
    if a.only_lab:
        return
    say = lambda what: print(what, flush=True)
    launcher = str(Path(a.launcher).resolve())
    if a.shots:
        subprocess.run([launcher, "--preview", str(Path(a.shots).resolve())], env=env, check=True, timeout=120)
        shutil.rmtree(pkg / "custom", ignore_errors=True)   # the pictures press "It is there"
        say(f"pictures: {len(list(Path(a.shots).glob('*.png')))}")
    r = subprocess.run([launcher, "--selftest"], env=env, capture_output=True, text=True, encoding="utf-8", timeout=280)
    say(r.stdout.strip())
    if r.returncode:
        raise SystemExit(r.stderr)
    assert "SelfTest OK" in r.stdout, "the window did not end its test"

    # the start script gets Steam's command line
    script = pkg / "Launch_ER-Inspired_DSR_Remake.sh"
    steam_cmd = ["/x/reaper", "SteamLaunch", "AppId=570940", "--", "/x/proton", "waitforexitandrun", str(game)]
    dry = lambda *o: subprocess.run([bash, script.as_posix(), *o, "--dry-run", *steam_cmd], env=env, capture_output=True, text=True, encoding="utf-8").stdout
    nxt = pkg / "custom/next_start"
    if not WIN:
        assert os.access(script, os.X_OK), "the start script cannot be executed"
        assert log.read_text().strip() == "steam://rungameid/570940", "Play did not ask Steam for the game: " + log.read_text()
        assert nxt.read_text() == "logs" and "_logs.toml" in dry(), "the start with the log"
    nxt.unlink(missing_ok=True)
    out = dry()
    assert "modengine2_launcher.exe" in out and "Remake.toml" in out and "_logs" not in out and "waitforexitandrun" in out, out
    put(nxt, "logs")
    assert "_logs.toml" in dry(), "one start with the log"
    os.utime(nxt, (1, 1))
    assert "_logs" not in dry(), "an old request still counts"
    r = subprocess.run([bash, (pkg / "setup/Setup.sh").as_posix(), "--me2", me2.as_posix(), "--preset", "Easy"], env=env, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0 and "%command%" in r.stdout and "Preset Easy" in (pkg / "custom/ER-Inspired_DSR_Remake.toml").read_text("utf-8"), r.stdout + r.stderr
    for f in (pkg / "custom").glob("*.toml"):   # every folder and DLL named in a config must be there, seen from the config
        t = f.read_text("utf-8")   # no tomllib: it is missing in the Python of Ubuntu 22.04
        names = re.findall(r'path = "([^"]+)"', t) + re.findall(r'(?m)^    "([^"]+)",$', t)
        assert len(names) > 5 and all((f.parent / x).exists() for x in names if x.startswith("../")) and any(x.startswith("../files/") for x in names), f"{f.name}: {names}"
    say("test_linux OK: window, start script, Setup.sh without a window" + (" (Windows: without starting Steam)" if WIN else ""))
    shutil.rmtree(work, ignore_errors=True)


main()
