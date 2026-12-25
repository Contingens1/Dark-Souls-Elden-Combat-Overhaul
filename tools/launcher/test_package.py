"""Proves that the choices of the launcher change what the game loads, and nothing else.

Works on a copy of a built package in a folder with spaces and Polish letters. For every case it makes the choice with the
package's own Core.ps1 (as the window does), reads the written Mod Engine 2 config and works out which file the game gets
for every path (the first folder that has it). Checks:
  - Normal and Easy, with every mix of the original camera / Estus / jump, load byte for byte the same files as the last
    release with one boss folder (--old),
  - each boss or enemy off: its files are gone, its AI script and its GameParam rows are the game's own, the rest is
    untouched (scripts and rows compared one by one through SoulsFormats); the same for --random mixed choices,
  - the ini: the DLL sees exactly the chosen switches, every other line stays as it was,
  - setup/linux_config.py gives the same config and the same GameParam for every case.

  python tools/launcher/test_package.py --pkg <package> --old <older package> --work <empty folder> [--random 40] [--sf-dir ..]
About a minute; in two halves side by side: --only "^old_" and --only "^(?!old_)" (each with its own --work).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import shutil
import subprocess
import sys
import tomllib
import zlib
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from split_package import GAME, PARAM_REL, SCRIPT_TABLES, entries, row_bytes  # noqa: E402
from sfbridge import DEFAULT_SF_DIR, load_soulsformats  # noqa: E402

BASE = "ER-Inspired_DSR_Remake"
# Written by hand on purpose, not taken from modules.json: what must disappear with the option (files), which script of a
# shared map script file must be the game's again, which GameParam rows must be the game's again.
OPTIONS = {
    "artorias": (r"chr/c4100\.|script/m12_01", {}, {"npcparam.param": {410000}, "speffectvfxparam.param": {*range(220, 232), 241}}),
    "capra": (r"chr/c2240\.", {}, {}),
    "gaping": (r"chr/c5260\.|script/m10_00", {}, {}),
    "centipede": (r"chr/c5200\.", {}, {}),
    "gwyn": (r"chr/c5370\.|event/m18_00", {"script/m18_00_00_00.luabnd.dcx": "537000_battle.lua"},
             {"npcparam.param": {537000}, "speffectvfxparam.param": {206, 207, 208}}),
    "asylum": (r"chr/c2232\.|sfx/frpg_sfxbnd_m18_01", {"script/m18_01_00_00.luabnd.dcx": "223200_battle.lua"}, {}),
    "stray": (r"chr/c2230\.", {"script/m18_01_00_00.luabnd.dcx": "223000_battle.lua"}, {}),
    "kaiden": (r"chr/c4050\.|mapstudio/m18_00", {}, {}),
    "gwynfrey": (r"c4720\.|m15_01_00_00", {}, {}),
    "devonia": (r"c5800\.|m15_00_00_00|obj/o5402", {}, {}),
    "ordovis": (r"c5810\.|m12_00_00_0", {}, {}),
    "dragonslayer": (r"c3160\.|m10_01_00_00|remo/scn100198", {}, {}),
    "firesage": (r"c3910\.|m14_01_00_00|remo/scn140199", {}, {}),
}
SHARED = {  # file -> it is loaded when any of these is on
    "sfx/frpg_sfxbnd_commoneffects.ffxbnd.dcx": {"gwynfrey", "devonia", "ordovis", "dragonslayer", "firesage"},
    "script/m18_00_00_00.luabnd.dcx": {"gwyn", "kaiden"},
    "script/m18_01_00_00.luabnd.dcx": {"asylum", "stray"},
}
# Option -> what the DLL must read: key, value on, value off.
INI = {
    "roll": [("Roll|OmniRoll", "1", "0"), ("Roll|RollBuffer", "1", "0")], "attackturn": [("Roll|AttackFaceTarget", "1", "0")],
    "sprint": [("Roll|LockOnSprintFree", "1", "0"), ("Roll|LockOnSprint", "1", "0")], "lockon": [("Original|LockOn", "0", "1")],
    "turnfix": [("Fixes|LockTurnLoop", "1", "0")], "camera": [("Original|Camera", "0", "1")], "camerapush": [("Camera|PushOut", "0", "1")],
    "jump": [("Original|Jump", "0", "1")], "jumpdirs": [("Jump|LockOnDirections", "1", "0")], "landing": [("Jump|LandToRun", "1", "0")],
    "wallclip": [("Jump|WallClip", "1", "0")], "attackspeed": [("Original|AttackSpeed", "0", "1")], "estus": [("Original|Estus", "0", "1")],
    "pickup": [("Original|Pickup", "0", "1")], "stamina": [("Original|Stamina", "0", "1")], "falldamage": [("Original|FallDamage", "0", "1")],
    "tempo": [("Bosses|BossTempo", "1", "0")],
}
errors: list[str] = []


def check(ok: bool, what: str) -> None:
    if not ok:
        errors.append(what)
        print("  FAILED:", what)


@lru_cache(None)
def digest(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


@lru_cache(None)
def tree(d: Path) -> dict[str, Path]:
    if not d.is_dir():
        raise SystemExit(f"the config names a folder that does not exist: {d}")
    return {f.relative_to(d).as_posix().lower(): f for f in d.rglob("*") if f.is_file()}


def folders(toml: Path) -> list[str]:
    return [m["path"] for m in tomllib.loads(toml.read_text("utf-8"))["extension"]["mod_loader"]["mods"] if m["enabled"]]


def loaded(pkg: Path, toml: Path, custom: Path | None = None) -> dict[str, Path]:
    """path -> the file the game gets (first folder wins)."""
    out: dict[str, Path] = {}
    for f in folders(toml):
        files = {PARAM_REL.lower(): custom} if f == "custom/params" else tree(pkg / f)
        for k, v in files.items():
            out.setdefault(k, v)
    return out


def ini_lines(p: Path) -> dict[str, str]:
    out, sec = {}, ""
    for line in p.read_text("utf-8-sig").splitlines():
        m = re.match(r"^\[(.+)\]$", line.strip())
        if m:
            sec = m.group(1)
        m = re.match(r"^([^;=]+?)\s*=\s*(.*)$", line.strip())
        if m:
            out[f"{sec}|{m.group(1)}"] = m.group(2)
    return out


def powershell(*args) -> str:
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", *map(str, args)], capture_output=True)
    if r.returncode:
        raise SystemExit(f"{args[0]}: exit {r.returncode}\n{(r.stdout + r.stderr).decode('utf-8', 'replace')}")
    return r.stdout.decode("utf-8", "replace")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pkg", type=Path, required=True)
    ap.add_argument("--old", type=Path, help="older package with one files/bosses folder (0.5.12)")
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--random", type=int, default=40)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--only", default="", help="only the cases whose name matches this pattern (to run parts side by side)")
    ap.add_argument("--game", type=Path, default=GAME)
    ap.add_argument("--sf-dir", default=DEFAULT_SF_DIR)
    a = ap.parse_args()
    sf = load_soulsformats(a.sf_dir)
    work = a.work.resolve()
    if work.exists() and any(work.iterdir()):
        raise SystemExit(f"--work must be empty: {work}")
    pkg = work / "Próba łatki ąęś" / a.pkg.resolve().name
    shutil.copytree(a.pkg.resolve(), pkg)
    layers = json.loads((pkg / "setup" / "layers.json").read_text("utf-8"))
    content = layers["content"]
    unknown = set(content) - set(OPTIONS)
    if unknown:
        raise SystemExit(f"test_package.py does not know the options {sorted(unknown)}: add them to OPTIONS")
    clean = ini_lines(pkg / "bin" / "er_engine.ini")
    movement = [o for o in INI if INI[o][0][0] in clean]
    presets = {p["id"]: p["off"] for p in json.loads((pkg / "setup" / "options.json").read_text("utf-8"))["presets"]}

    cases = [{"name": f"preset_{p}", "preset": p} for p in presets]
    mixes = [[o for o, b in zip(("camera", "estus", "jump"), bits) if b] for bits in [(x & 1, x & 2, x & 4) for x in range(8)]]
    cases += [{"name": f"old_{p}_{'_'.join(m) or 'none'}", "preset": p, "off": m} for p in ("Normal", "Easy") for m in mixes]
    cases += [{"name": f"without_{o}", "preset": "Normal", "off": [o]} for o in [*content, *movement] if o != "wallclip"]
    cases += [{"name": f"only_{o}", "preset": "Easy", "on": [o]} for o in content]
    rnd = random.Random(a.seed)
    for i in range(a.random):
        ids = [*content, *movement]
        off = [o for o in ids if rnd.random() < rnd.choice((0.2, 0.5, 0.8))]
        cases.append({"name": f"random_{i:02d}", "preset": rnd.choice(list(presets)), "off": off, "on": [o for o in ids if o not in off]})
    # Settings of a 0.5.12 user: no [Content] choices, the old switches, one of them covering several options.
    cases += [{"name": "ini_easy_estus", "ini": {"Launcher|Preset": "Easy", "Original|Estus": "1", "Original|LockOnRoll": "1"}},
              {"name": "ini_unknown_preset", "ini": {"Launcher|Preset": "Whatever"}}]
    cases = [c for c in cases if re.search(a.only, c["name"])]
    names = {c["name"] for c in cases}
    (work / "cases.json").write_text(json.dumps(cases), "utf-8")
    powershell(HERE / "run_cases.ps1", "-Pkg", pkg, "-Cases", work / "cases.json", "-Out", work / "out")

    game_param = entries(sf, a.game / PARAM_REL)
    full = {k: v for d in [pkg / l["path"] for l in layers["layers"] if not l.get("none")] for k, v in tree(d).items()}
    full_param = entries(sf, pkg / "files/params/bosses_cam_er" / PARAM_REL)
    full_scripts = {k: entries(sf, full[k]) for k in SHARED if k.startswith("script/")}
    game_scripts = {k: entries(sf, a.game / k) for k in full_scripts}
    rows = lru_cache(None)(lambda d: row_bytes(d))
    param_cache: dict[str, dict] = {}
    mixed = 0
    for c in cases:
        n = c["name"]
        d = work / "out" / n
        st = json.loads((d / "states.json").read_text("utf-8-sig"))
        custom = d / "gameparam.dcx"
        got = loaded(pkg, d / f"{BASE}.toml", custom)
        text = [(d / f"{BASE}{s}.toml").read_text("utf-8").splitlines() for s in ("", "_logs")]
        check(text[0][2:] == [l.replace("er_engine_diag.dll", "er_engine.dll") for l in text[1][2:]], f"{n}: the two configs differ")
        # files
        for o in content:
            pat = re.compile(OPTIONS[o][0])
            mine = {k: v for k, v in full.items() if pat.search(k)}
            if st[o]:
                check(all(k in got and digest(got[k]) == digest(v) for k, v in mine.items() if k not in SHARED), f"{n}: files of {o} are missing")
            else:
                check(not [k for k in mine if k in got and k not in SHARED], f"{n}: files of {o} are still loaded")
        for k, who in SHARED.items():
            check((k in got) == any(st[o] for o in who), f"{n}: {k}")
        for k, ours in full_scripts.items():
            if k not in got:
                continue
            e = entries(sf, got[k])
            back = {OPTIONS[o][1][k] for o in content if not st[o] and k in OPTIONS[o][1]}
            check(e == {s: (game_scripts[k][s] if s in back else v) for s, v in ours.items()}, f"{n}: scripts in {k}")
        known = "|".join(OPTIONS[o][0] for o in content)
        rest = [k for k in got if not re.search(known, k) and k not in SHARED and k != PARAM_REL.lower()]
        check(all(got[k].is_relative_to(pkg / "files/movement") or got[k].is_relative_to(pkg / "files/player") for k in rest), f"{n}: other files changed")
        # GameParam, row by row
        gp = got[PARAM_REL.lower()]
        mixed += gp == custom
        key = digest(gp)
        if key not in param_cache:
            param_cache[key] = entries(sf, gp)
        e = param_cache[key]
        back = {("lockcamparam.param", i) for i, _ in rows(game_param["lockcamparam.param"])} if not st["camera"] else set()
        back |= {(t, i) for o in content if not st[o] for t, ids in OPTIONS[o][2].items() for i in ids}
        any_boss = any(st[o] for o in content)
        for t, data in full_param.items():
            want, have, van = rows(data), rows(e[t]), rows(game_param[t])
            for r in want:
                w = van[r] if (t, r[0]) in back else want[r]
                if r not in have and not any_boss and r not in van:
                    continue   # the ready file without bosses has no rows of the bosses at all
                if have.get(r) != w:
                    check(False, f"{n}: GameParam {t} row {r[0]}")
                    break
        # ini
        ini = ini_lines(d / "er_engine.ini")
        if c.get("preset"):
            for o in movement:
                for key_, on, off in INI[o]:
                    check(ini[key_] == (on if st[o] else off), f"{n}: ini {key_}={ini[key_]} with {o}={st[o]}")
            wanted = {k for o in movement for k, _, _ in INI[o]} | {f"Content|{o}" for o in content} | {"Launcher|Preset"}
            check(set(ini) == set(clean) and all(ini[k] == clean[k] for k in clean if k not in wanted), f"{n}: other ini values changed")
        # Linux
        shutil.copyfile(d / "er_engine.ini", pkg / "bin" / "er_engine.ini")
        r = subprocess.run([sys.executable, "-B", str(pkg / "setup" / "linux_config.py"), "entries"], capture_output=True)
        lin = r.stdout.decode("utf-8").replace("\r", "").splitlines()
        check(r.returncode == 0 and lin == [l for l in text[0] if l.startswith("    { enabled")], f"{n}: linux_config.py gives another config")
        check((pkg / "bin" / "er_engine.ini").read_bytes() == (d / "er_engine.ini").read_bytes(), f"{n}: linux_config.py changed the ini")
        if gp == custom:
            f = pkg / "custom" / "params" / PARAM_REL
            check(zlib.decompress(f.read_bytes()[0x4C:]) == zlib.decompress(custom.read_bytes()[0x4C:]), f"{n}: linux_config.py gives another GameParam")
            shutil.rmtree(pkg / "custom")
    if "ini_easy_estus" in names:
        st = json.loads((work / "out" / "ini_easy_estus" / "states.json").read_text("utf-8-sig"))
        check(not any(st[o] for o in [*content, "estus", "roll", "sprint", "attackturn"]) and st["jump"] and st["camera"], "settings of a 0.5.12 user (Easy, original Estus and rolls)")
    if "preset_Normal" in names:
        st = json.loads((work / "out" / "preset_Normal" / "states.json").read_text("utf-8-sig"))
        check(all(v for k, v in st.items() if k != "wallclip"), "preset Normal is not the whole mod")

    if a.old and any(n.startswith("old_") for n in names):
        old = a.old.resolve()
        ini = old / "bin" / "er_engine.ini"
        keep = ini.read_bytes()
        try:
            for p in ("Normal", "Easy"):
                for m in mixes:
                    if f"old_{p}_{'_'.join(m) or 'none'}" not in names:
                        continue
                    t = re.sub(r"(?m)^Preset=\w+", f"Preset={p}", keep.decode("utf-8"))
                    for o in ("Camera", "Estus", "Jump"):
                        t = re.sub(rf"(?m)^{o}=\d", f"{o}={int(o.lower() in m)}", t)
                    ini.write_bytes(t.encode("utf-8"))
                    powershell(old / "setup" / "Setup.ps1", "-WriteConfigOnly")
                    was = loaded(old, old / f"{BASE}.toml")
                    n = f"old_{p}_{'_'.join(m) or 'none'}"
                    now = loaded(pkg, work / "out" / n / f"{BASE}.toml", work / "out" / n / "gameparam.dcx")
                    diff = [k for k in was.keys() | now.keys() if k not in was or k not in now or digest(was[k]) != digest(now[k])]
                    diff = [k for k in diff if k != "menu/menu.drb.dcx"]   # holds the version number
                    check(not diff, f"{n}: not the files of {old.name}: {diff[:4]}")
        finally:
            ini.write_bytes(keep)
        print(f"{len(mixes) * 2} choices compared with {old.name}: same files, byte for byte" if not errors else "")
    shutil.rmtree(pkg.parent)
    print(f"{len(cases)} choices, {mixed} of them with a GameParam made on this computer: " + (f"{len(errors)} ERRORS" if errors else "all OK"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
