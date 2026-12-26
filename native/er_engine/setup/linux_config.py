#!/usr/bin/env python3
"""Options of the mod for Setup.sh (Linux): the same rules as setup/lib/Core.ps1, from the same options.json and layers.json.

  python3 setup/linux_config.py show                          the preset and every option, on or off
  python3 setup/linux_config.py set [--preset ID] [--on A,B] [--off C,D]    choose (saved in bin/er_engine.ini)
  python3 setup/linux_config.py entries                       the "mods" lines of the Mod Engine 2 config; writes the
                                                              GameParam of a mixed choice into custom/params
  python3 setup/linux_config.py dlls                          DLLs of other mods for the same config
For the window (Setup_Linux):
  python3 setup/linux_config.py json                          choice, presets and saved settings as JSON
  python3 setup/linux_config.py apply                         saves {"preset", "states", "more"} read as JSON from stdin
  python3 setup/linux_config.py conflicts DIR --off A,B       files of another mod that this mod also replaces;
                                                              --off = every option that is off in the window
Standard library only. Other mods ([Launcher] ExtraMods): only Linux paths count, a list made on Windows is left alone.
"""
import argparse
import hashlib
import json
import re
import struct
import sys
import zlib
from pathlib import Path

SETUP = Path(__file__).resolve().parent
PKG = SETUP.parent
INI = PKG / "bin" / "er_engine.ini"
GAMEPARAM = "param/GameParam/GameParam.parambnd.dcx"
CATALOG = json.loads((SETUP / "options.json").read_text("utf-8"))
LAYERS = json.loads((SETUP / "layers.json").read_text("utf-8"))


def read_ini():
    out, sec = {}, ""
    for line in INI.read_text("utf-8-sig").splitlines():
        t = line.strip()
        m = re.match(r"^\[(.+)\]$", t)
        if m:
            sec = m.group(1)
            continue
        m = re.match(r"^([^;=]+?)\s*=\s*(.*)$", t)
        if m:
            out.setdefault(f"{sec}|{m.group(1)}", m.group(2).strip())
    return out


def write_ini(values):
    lines, sec, left = INI.read_text("utf-8-sig").splitlines(), "", dict(values)
    for i, line in enumerate(lines):
        t = line.strip()
        m = re.match(r"^\[(.+)\]$", t)
        if m:
            sec = m.group(1)
            continue
        m = re.match(r"^([^;=]+?)\s*=", t)
        if m and f"{sec}|{m.group(1)}" in values:
            lines[i] = f"{m.group(1)}={values[f'{sec}|{m.group(1)}']}"
            left.pop(f"{sec}|{m.group(1)}", None)
    for k, v in left.items():
        sec, key = k.split("|", 1)
        if f"[{sec}]" not in [l.strip() for l in lines]:
            while lines and not lines[-1].strip():
                lines.pop()
            lines += ["", f"[{sec}]", f"{key}={v}"]
            continue
        start = [l.strip() for l in lines].index(f"[{sec}]")
        end = next((i for i in range(start + 1, len(lines)) if re.match(r"^\[.+\]$", lines[i].strip())), len(lines))
        while end > start + 1 and not lines[end - 1].strip():
            end -= 1
        lines.insert(end, f"{key}={v}")
    INI.write_bytes(("\r\n".join(lines) + "\r\n").encode("utf-8"))


def options():
    ini = read_ini()
    return [o for o in CATALOG["options"] if (o["kind"] == "ini" and o["key"] in ini) or (o["kind"] == "content" and o["id"] in LAYERS["content"])]


def preset():
    want = read_ini().get("Launcher|Preset", "Normal").lower()
    return next((p for p in CATALOG["presets"] if p["id"].lower() == want), CATALOG["presets"][0])


def preset_states(p):
    return {o["id"]: not (o.get("default") is False or o["id"] in p["off"] or "@" + o["group"] in p["off"]) for o in options()}


def states():
    ini, want, out = read_ini(), preset_states(preset()), {}
    for o in options():
        i = o["id"]
        if o["kind"] == "content":
            out[i] = {"1": True, "0": False}.get(ini.get(f"Content|{i}"), want[i])
            continue
        v = ini.get(o["key"], "")
        if o.get("master") and ini.get(o["master"]) == "1":
            out[i] = False
        elif o.get("explicit") and v not in (o["on"], o["off"]):
            out[i] = want[i]
        elif o["on"] == "0":
            out[i] = v == "0"
        else:
            out[i] = v != "0"
    return out


def extra_mods():
    return [Path(x) for x in (s.strip() for s in read_ini().get("Launcher|ExtraMods", "").split("|")) if x.startswith("/")]


def wine_path(p):   # a Linux path as the game sees it under Proton, as a TOML string
    s = "Z:" + str(p).replace("/", "\\")
    return f"'{s}'" if "'" not in s else '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def save(new, p, more=None):
    ini, was, want = read_ini(), states(), preset_states(p)
    vals = {"Launcher|Preset": p["id"], **(more or {})}
    opts = options()
    for o in opts:
        i = o["id"]
        if o["kind"] == "content":
            vals[f"Content|{i}"] = "auto" if new[i] == want[i] else str(int(new[i]))
            continue
        changed = new[i] != was[i]
        if o.get("master") and ini.get(o["master"]) == "1":
            changed = any(new[s["id"]] != was[s["id"]] for s in opts if s.get("master") == o["master"])
            if changed:
                vals[o["master"]] = "0"
        if changed or (o.get("explicit") and ini.get(o["key"]) not in (o["on"], o["off"])):
            for k in [o["key"], *o.get("also", [])]:
                vals[k] = o["on"] if new[i] else o["off"]
    vals = {k: v for k, v in vals.items() if ini.get(k) != v}
    if vals:
        write_ini(vals)


def holds(c, st):
    return (all(st.get(i) for i in c.get("all", [])) and not any(st.get(i) for i in c.get("none", []))
            and (not c.get("any") or any(st.get(i) for i in c["any"])))


def mixed_gameparam(off):
    sw = json.loads((PKG / LAYERS["params"]["switches"]).read_text("utf-8"))
    dcx = (PKG / sw["base"] / GAMEPARAM).read_bytes()
    raw = bytearray(zlib.decompress(dcx[0x4C:]))
    if hashlib.sha256(raw).hexdigest() != sw["sha256"]:
        raise SystemExit("GameParam: the package file is not the one the switches were made for")
    for g in off:
        for at, on, game in sw["off"][g]:
            on, game = bytes.fromhex(on), bytes.fromhex(game)
            if raw[at:at + len(on)] != on:
                raise SystemExit(f"GameParam: unexpected bytes at {at} ({g})")
            raw[at:at + len(on)] = game
    z = zlib.compress(bytes(raw), 9)
    out = PKG / "custom" / "params" / GAMEPARAM
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(dcx[:0x20] + struct.pack(">I", len(z)) + dcx[0x24:0x4C] + z)


def entries(st, write=True):   # name, folder, note, last (after the player's other mods)
    out = []
    player = {(False, False): "estus_jump", (False, True): "estus", (True, False): "jump"}.get((st["estus"], st["jump"]))
    if player:
        out.append(("player", f"files/player/{player}", "", False))
    off = [g for g in LAYERS["params"]["groups"] if not st[g]]
    ready = next((v["path"] for v in LAYERS["params"]["ready"] if v["off"] == off and holds(v, st)), None)
    if not ready and write:
        mixed_gameparam(off)
    out.append(("params", ready or "custom/params", "", False))
    out += [(re.sub("^files/bosses/_?", "", l["path"]).replace("/", "_"), l["path"], l.get("note", ""), False) for l in LAYERS["layers"] if holds(l, st) and not l.get("last")]
    out.append(("movement", "files/movement", "", False))
    out += [(re.sub("^files/bosses/_?", "", l["path"]).replace("/", "_"), l["path"], l.get("note", ""), True) for l in LAYERS["layers"] if holds(l, st) and l.get("last")]
    return out


def folder_files(d):
    return {f.relative_to(d).as_posix().lower(): f.relative_to(d).as_posix() for f in Path(d).rglob("*") if f.is_file()}


def conflicts(d, st):
    ours = set()
    for _, path, _, last in entries(st, write=False):
        if not last:
            ours |= {GAMEPARAM.lower()} if path == "custom/params" else set(folder_files(PKG / path))
    return sorted(real for low, real in folder_files(d).items() if low in ours)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["show", "set", "entries", "dlls", "json", "apply", "conflicts"])
    ap.add_argument("dir", nargs="?")
    ap.add_argument("--preset")
    ap.add_argument("--on", default="")
    ap.add_argument("--off", default="")
    a = ap.parse_args()
    if a.what == "set":
        p, st = preset(), states()
        if a.preset:
            p = next((x for x in CATALOG["presets"] if x["id"].lower() == a.preset.lower()), None)
            if not p:
                raise SystemExit(f"unknown preset {a.preset}; choose from: {', '.join(x['id'] for x in CATALOG['presets'])}")
            st = preset_states(p)
        for ids, v in ((a.on, True), (a.off, False)):
            for i in filter(None, ids.split(",")):
                if i not in st:
                    raise SystemExit(f"unknown option {i}; choose from: {', '.join(st)}")
                st[i] = v
        save(st, p)
    if a.what == "apply":
        want = json.load(sys.stdin)
        st = states()
        st.update({k: bool(v) for k, v in want["states"].items() if k in st})
        save(st, next(p for p in CATALOG["presets"] if p["id"] == want["preset"]), want.get("more"))
        return
    st = states()
    if a.what == "entries":
        save(st, preset())   # values that follow the preset (boss tempo) get written out
        out = entries(st)
        ours = lambda name, path, note, last: f'    {{ enabled = true, name = "er_inspired_{name}", path = "../{path}" }},' + (f"  # {note}" if note else "")
        for e in out:
            if not e[3]:
                print(ours(*e))
        for n, d in enumerate((x for x in extra_mods() if x.is_dir()), 1):
            print(f'    {{ enabled = true, name = "extra_{n}", path = {wine_path(d)} }},')
        for e in out:
            if e[3]:
                print(ours(*e))
    elif a.what == "dlls":
        for f in extra_mods():
            if f.suffix.lower() == ".dll" and f.is_file():
                print(f"    {wine_path(f)},")
    elif a.what == "json":
        print(json.dumps({"preset": preset()["id"], "states": st, "presets": {p["id"]: preset_states(p) for p in CATALOG["presets"]}, "ini": read_ini()}))
    elif a.what == "conflicts":
        print("\n".join(conflicts(a.dir, {i: i not in a.off.split(",") for i in st})))
    else:
        p = preset()
        changed = [i for i, v in st.items() if v != preset_states(p)[i]]
        print(f"Preset {p['id']}" + (f", changed: {', '.join(changed)}" if changed else ""))
        for o in options():
            print(f"  [{'x' if st[o['id']] else ' '}] {o['id']:<13} {o['title']['en']}")


if __name__ == "__main__":
    main()
