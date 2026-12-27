"""Proves that the choices of the launcher change what the game loads, and nothing else.

Works on a copy of a built package in a folder with spaces and Polish letters. For every case it makes the choice with the
package's own Core.ps1 (as the window does), reads the written Mod Engine 2 config and works out which file the game gets
for every path (the first folder that has it). Checks:
  - Normal and Easy, with every mix of the original camera / Estus / jump, load byte for byte the same files as the last
    release with one boss folder (--old),
  - each boss or enemy off: its files are gone, its AI script, its GameParam rows and its entries in shared maps and map
    events are the game's own, the rest is untouched (compared one by one through SoulsFormats); the same for --random
    mixed choices,
  - new items of the player are in every choice, because they stay in the save (rows of the GameParam, model),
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
from map_mixes import emevd_plain, msb_plain, numbers  # noqa: E402
from split_package import GAME, PARAM_REL, entries, row_bytes  # noqa: E402
from sfbridge import DEFAULT_SF_DIR, load_soulsformats  # noqa: E402

BASE = "ER-Inspired_DSR_Remake"
# Written by hand on purpose, not taken from modules.json: what must disappear with the option (files) and which GameParam
# rows must be the game's again.
OPTIONS = {
    "artorias": (r"chr/c4100\.|script/m12_01", {"npcparam.param": {410000}, "speffectvfxparam.param": {*range(220, 232), 241}}),
    "capra": (r"chr/c2240\.", {"atkparam_npc.param": {*range(224000, 224007)}}),
    "capra_arena": (r"^map/m10_01_00_00/", {}),
    "gaping": (r"chr/c5260\.|script/m10_00", {}),
    "centipede": (r"chr/c5200\.", {"bullet.param": {52003}}),
    "gwyn": (r"chr/c5370\.|event/m18_00",
             {"npcparam.param": {537000}, "speffectvfxparam.param": {206, 207, 208}}),
    "asylum": (r"chr/c2232\.|sfx/frpg_sfxbnd_m18_01", {}),
    "stray": (r"chr/c2230\.", {"bullet.param": {22300, 22301, 22305, 22306}}),
    "ornstein_smough": (r"$^", {}),
    "taurus": (r"chr/c2250\.", {"atkparam_npc.param": {225001, 225003, 225005, 225009, 225013, 225015, 225017, 225026}}),
    "pinwheel": (r"script/m13_00", {"npcparam.param": {332000}}),
    "waves": (r"chr/(c2360|c5220|c5250|c5271|c5290|c5390)\.", {"bullet.param": {23600, 32321, 32330, 52201, 52711, 52805, 52806, 52908, 53900}}),
    "kaiden": (r"chr/c4050\.", {}),
    "gwynfrey": (r"c4720\.|mapstudio/m15_01", {}),
    "devonia": (r"c5800\.|m15_00_00_00|obj/o5402", {}),
    "ordovis": (r"c5810\.|m12_00_00_0", {}),
    "dragonslayer": (r"c3160\.|remo/scn100198", {}),
    "firesage": (r"c3910\.|remo/scn140199", {}),
    "demon_prince": (r"c5020\.|^map/m14_01_00_00/m0010b1a14", {}),
    "bonfire_izalith": (r"^script/talk/m14_01", {}),
    "izalith_light": (r"^param/drawparam/a14_", {}),
}
NO_ROWS = {"capra_arena", "bonfire_izalith", "izalith_light"}   # need nothing in the GameParam
# Files of several options: entries that belong to each (names; for events the ID, or a number in a line of the start event).
# An option whose entries are not in this package's file has no part in it.
MAPS = {
    "script/m18_00_00_00.luabnd.dcx": {"gwyn": r"537000_battle", "kaiden": r"405000_"},
    "script/m18_01_00_00.luabnd.dcx": {"asylum": r"223200_battle", "stray": r"223000_battle"},
    "script/m10_01_00_00.luabnd.dcx": {"dragonslayer": r"316000_", "capra": r"224000_battle", "kaiden": r"405000_"},
    "script/m14_01_00_00.luabnd.dcx": {"firesage": r"391000_|391010_", "demon_prince": r"50200\d_"},
    "script/m15_01_00_00.luabnd.dcx": {"gwynfrey": r"472000_", "ornstein_smough": r"527100_battle|236001_battle"},
    "map/mapstudio/m18_00_00_00.msb": {"kaiden": r"c4050|c2790_0005"},
    "map/mapstudio/m10_01_00_00.msb": {"dragonslayer": r"c3160|c2550_001[1-5]", "capra_arena": r"arena torch|c2240_0000|c3340_000[3478]|中ボス2 (BGM領域|戦闘開始)", "kaiden": r"c4050"},
    "map/mapstudio/m14_01_00_00.msb": {"firesage": r"c3910|c2231|o4360_001[234]|o4362_0013|o4611_10|o4840_30", "demon_prince": r"c5020|c2240_0000|c2250_000[3-9]|h108[89]B1", "centipede": r"h0062B1|h1062B1", "bonfire_izalith": r"1411965|o0200_0007|c1000_0007"},
    "event/m10_01_00_00.emevd.dcx": {"dragonslayer": r"^110107(80|91)$|^11010880$|start.*\b11010(880|896|900)\b", "capra": r"\b11015597\b",
                                     "capra_arena": r"^11015372$", "kaiden": r"start.*\b405000\b"},
    "event/m15_01_00_00.emevd.dcx": {"ornstein_smough": r"^11515396$", "gwynfrey": r"\b11510880\b"},
    "event/m14_01_00_00.emevd.dcx": {"firesage": r"^11415342$", "demon_prince": r"\b1141088\d\b|^11410800$|start.*\b141045\d\b", "centipede": r"\b11415346\b",
                                     "bonfire_izalith": r"start.*\b1411965\b"},
}
SHARED = {  # file -> it is loaded when any of these is on
    **{f"map/m14_01_00_00/{k}14_01_00_00.hkx{e}": {"demon_prince", "centipede"} for k in "hl" for e in ("bhd", "bdt")},   # two floors without lava: Demon Prince, Centipede Demon
    "sfx/frpg_sfxbnd_commoneffects.ffxbnd.dcx": {"gwynfrey", "devonia", "ordovis", "dragonslayer", "firesage", "demon_prince", "stray", "waves"},
}
# New items of the player: table -> (first, last) row. They stay in the save, so every choice, Easy too, must load all of their
# rows and files. An item with no row in the package is not in it yet; its reward belongs to the boss who gives it.
ITEMS = {
    "Ring of the Crucible": ({"equipparamaccessory.param": (151, 151), "speffectparam.param": (2400, 2401), "itemlotparam.param": (5810, 5810)}, []),
    "Crucible Tremor": ({"equipparamgoods.param": (5920, 5920), "equipmtrlsetparam.param": (5920, 5920), "magic.param": (5920, 5920), "bullet.param": (12900, 12900),
                         "atkparam_pc.param": (592000, 592000), "itemlotparam.param": (5920, 5920), "shoplineupparam.param": (10067, 10067)}, []),
    "Axe of Gwynfrey": ({"equipparamweapon.param": (754000, 754005), "behaviorparam_pc.param": (103205000, 103205999), "atkparam_pc.param": (3205000, 3205999),
                        "itemlotparam.param": (4720, 4720)}, ["parts/wp_a_0755.partsbnd.dcx"]),
}
# An item that the older package (--old) did not have may change these files, and only its own rows of the GameParam.
NEW_ITEM_FILES = r"^msg/[a-z]+/item\.msgbnd\.dcx$|^menu/menu_0\.tpf\.dcx$"
NEW_ITEM_REWARD = {"Axe of Gwynfrey": r"^event/m15_01_00_00\.emevd\.dcx$"}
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
    return [m["path"].removeprefix("../") for m in tomllib.loads(toml.read_text("utf-8"))["extension"]["mod_loader"]["mods"] if m["enabled"]]


def loaded(pkg: Path, toml: Path, custom: Path | None = None) -> dict[str, Path]:
    """path -> the file the game gets (first folder wins)."""
    out: dict[str, Path] = {}
    for f in folders(toml):
        files = {PARAM_REL.lower(): custom} if f == "custom/params" else tree(pkg / f)
        for k, v in files.items():
            out.setdefault(k, v)
    return out


def map_entries(sf, k: str, p: Path) -> dict[str, object]:
    """Entries of a script binder, a map or an event file, by a name the patterns of MAPS can match."""
    if k.endswith(".luabnd.dcx"):
        return {n: v for n, v in entries(sf, p).items() if n.endswith(".lua")}   # goal name tables may hold more than is in use
    if k.endswith(".msb"):
        return {f"{s}/{t}/{n}/{i}": v for (s, t, n, i), v in msb_plain(sf, p).items()}
    out: dict[str, object] = {}
    for i, ev in emevd_plain(sf, p).items():
        if i not in (0, 50):
            out[str(i)] = ev
            continue
        for line in ev[1]:   # start events: every line for itself
            key = f"start {i}: {line[0]}/{line[1]} " + " ".join(str(x) for x in sorted(numbers(line)))
            out[key] = out.get(key, 0) + 1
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
    owned: dict[str, dict[str, set[str]]] = {}   # shared file -> option -> its entries in this package
    full_map, game_map, map_cache = {}, {}, {}
    for k, who in MAPS.items():
        if k not in full:
            continue
        full_map[k], game_map[k] = map_entries(sf, k, full[k]), map_entries(sf, k, a.game / k)
        diff = {e for e in full_map[k].keys() | game_map[k].keys() if full_map[k].get(e) != game_map[k].get(e)}
        owned[k] = {o: m for o, pat in who.items() if o in content and (m := {e for e in diff if re.search(pat, e)})}
        lost = diff - set().union(*owned[k].values())
        check(not lost and sum(map(len, owned[k].values())) == len(diff), f"{k}: entries without one owner in this test: {sorted(lost)[:5]}")
    rows = lru_cache(None)(lambda d: row_bytes(d))
    param_cache: dict[str, dict] = {}
    items: dict[str, dict[str, dict]] = {}   # item -> table -> its rows in this package
    for item, (tables, files) in ITEMS.items():
        mine = {t: {r: v for r, v in rows(full_param[t]).items() if lo <= r[0] <= hi and r not in rows(game_param[t])} for t, (lo, hi) in tables.items()}
        there = [f for f in files if (pkg / "files/movement" / f).is_file()]
        if not any(mine.values()) and not there:
            print(f"{item}: not in this package")
            continue
        check(all(mine.values()) and there == files, f"{item}: only a part of it is in the package (tables without its rows: {[t for t, m in mine.items() if not m]}, files: {there})")
        items[item] = mine
    print("in every choice: " + ", ".join(items))
    mixed = 0
    for c in cases:
        n = c["name"]
        d = work / "out" / n
        st = json.loads((d / "states.json").read_text("utf-8-sig"))
        custom = d / "gameparam.dcx"
        got = loaded(pkg, d / f"{BASE}.toml", custom)
        text = [(d / f"{BASE}{s}.toml").read_text("utf-8").splitlines() for s in ("", "_logs")]
        check(text[0][2:] == [l.replace("er_engine_diag.dll", "er_engine.dll") for l in text[1][2:]], f"{n}: the two configs differ")
        used = [m["name"] for m in tomllib.loads("\n".join(text[0]))["extension"]["mod_loader"]["mods"]]
        check(len(set(used)) == len(used), f"{n}: two folders with the same name in the config")
        # files
        for o in content:
            pat = re.compile(OPTIONS[o][0])
            mine = {k: v for k, v in full.items() if pat.search(k)}
            if st[o]:
                check(all(k in got and digest(got[k]) == digest(v) for k, v in mine.items() if k not in SHARED and k not in MAPS), f"{n}: files of {o} are missing")
            else:
                check(not [k for k in mine if k in got and k not in SHARED and k not in MAPS], f"{n}: files of {o} are still loaded")
        for k, who in SHARED.items():
            check((k in got) == any(st.get(o) for o in who), f"{n}: {k}")
        for k, who in owned.items():
            check((k in got) == any(st[o] for o in who), f"{n}: {k}")
            if k not in got:
                continue
            key = digest(got[k])
            if key not in map_cache:
                map_cache[key] = map_entries(sf, k, got[k])
            e = map_cache[key]
            for name in full_map[k].keys() | game_map[k].keys() | e.keys():
                on = any(st[o] for o, m in who.items() if name in m)
                ok = e.get(name) == (full_map if on else game_map)[k].get(name)
                if not ok and k.startswith("script/") and name not in game_map[k]:
                    continue   # an added script of an option that is off is never started
                if not ok:
                    check(False, f"{n}: {k}: {name}")
                    break
        known = "|".join(OPTIONS[o][0] for o in content)
        rest = [k for k in got if not re.search(known, k) and k not in SHARED and k not in MAPS and k != PARAM_REL.lower()]
        check(all(got[k].is_relative_to(pkg / "files/movement") or got[k].is_relative_to(pkg / "files/player") for k in rest), f"{n}: other files changed")
        # GameParam, row by row
        gp = got[PARAM_REL.lower()]
        mixed += gp == custom
        key = digest(gp)
        if key not in param_cache:
            param_cache[key] = entries(sf, gp)
        e = param_cache[key]
        back = {("lockcamparam.param", i) for i, _ in rows(game_param["lockcamparam.param"])} if not st["camera"] else set()
        back |= {(t, i) for o in content if not st[o] for t, ids in OPTIONS[o][1].items() for i in ids}
        for item, tables in items.items():
            check(all(rows(e[t]).get(r) == v for t, m in tables.items() for r, v in m.items()), f"{n}: rows of {item} are missing")
            check(all(f in got and got[f].is_relative_to(pkg / "files/movement") for f in ITEMS[item][1]), f"{n}: files of {item} are missing")
        any_boss = any(st[o] for o in content if o not in NO_ROWS)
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
        check(not any(st[o] for o in [*(set(content) - {"bonfire_izalith", "izalith_light"}), "tempo", "estus", "roll", "sprint", "attackturn"]) and st["jump"] and st["camera"], "settings of a 0.5.12 user (Easy, original Estus and rolls)")
    if "preset_Normal" in names:
        st = json.loads((work / "out" / "preset_Normal" / "states.json").read_text("utf-8-sig"))
        check(all(v for k, v in st.items() if k != "wallclip"), "preset Normal is not the whole mod")

    if a.old:
        old = a.old.resolve()
        ini = old / "bin" / "er_engine.ini"
        keep = ini.read_bytes()
        compared, by_entry = 0, set()
        old_param = entries(sf, old / "files/params/bosses_cam_er" / PARAM_REL)
        new_items = [i for i, m in items.items() if any(r not in rows(old_param[t]) for t, x in m.items() for r in x)]
        may = re.compile("|".join([NEW_ITEM_FILES, *(NEW_ITEM_REWARD.get(i, r"$^") for i in new_items), *(re.escape(f) for i in new_items for f in ITEMS[i][1])]))
        may_rows = {(t, r) for i in new_items for t, m in items[i].items() for r in m}

        @lru_cache(None)
        def only_new_rows(a_: Path, b_: Path) -> bool:
            x, y = entries(sf, a_), entries(sf, b_)
            return x.keys() == y.keys() and all((t, r) in may_rows and r not in rows(x[t]) for t in x if x[t] != y[t]
                                                for r in rows(x[t]).keys() | rows(y[t]).keys() if rows(x[t]).get(r) != rows(y[t]).get(r))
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
                    was = loaded(old, next(f for f in (old / "custom" / f"{BASE}.toml", old / f"{BASE}.toml") if f.exists()))
                    n = f"old_{p}_{'_'.join(m) or 'none'}"
                    now = loaded(pkg, work / "out" / n / f"{BASE}.toml", work / "out" / n / "gameparam.dcx")
                    diff = [k for k in was.keys() | now.keys() if k not in was or k not in now or digest(was[k]) != digest(now[k])]
                    diff = [k for k in diff if k != "menu/menu.drb.dcx"]   # holds the version number
                    diff = [k for k in diff if not (k in was and k not in now and digest(was[k]) == digest(a.game / k))]   # the game's own file
                    alike = [k for k in diff if k in MAPS and k in was and k in now and map_entries(sf, k, was[k]) == map_entries(sf, k, now[k])]
                    by_entry |= set(alike)
                    diff = [k for k in diff if k not in alike]
                    if new_items:
                        diff = [k for k in diff if not may.search(k) and not (k == PARAM_REL.lower() and only_new_rows(was[k], now[k]))]
                    check(not diff, f"{n}: not the files of {old.name}: {diff[:4]}")
                    compared += 1
        finally:
            ini.write_bytes(keep)
        if new_items:
            print(f"new since {old.name}: {', '.join(new_items)} (only their own files and rows may differ)")
        print(f"{compared} choices compared with {old.name}: " + ("see the errors" if errors else "same files, byte for byte" + (f" (same entries, other bytes: {', '.join(sorted(by_entry))})" if by_entry else "")))
        check(compared == sum(n.startswith("old_") for n in names), "not every choice was compared with the older package")
    shutil.rmtree(pkg.parent)
    print(f"{len(cases)} choices, {mixed} of them with a GameParam made on this computer: " + (f"{len(errors)} ERRORS" if errors else "all OK"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
