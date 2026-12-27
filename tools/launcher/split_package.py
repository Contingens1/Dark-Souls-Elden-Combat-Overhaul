"""Splits an assembled release package into one Mod Engine 2 folder per launcher option.

build_release.ps1 first puts the boss files together in files\\bosses and the GameParam variants in files\\params, as it
always did; this step then moves every file of files\\bosses into the folder of the option that owns it, so that the
launcher switches a boss off by leaving its folder out of the .toml. The owners are in tools\\launcher\\modules.json.

Result (relative to the package):
  files\\bosses\\<option>\\...            the files only that option needs
  files\\bosses\\_effects\\sfx\\...        effects shared by the ported enemies (only added entries, loaded when any is on)
  files\\bosses\\_scripts\\<map>_<who>\\   map AI scripts shared by several options, one prebuilt file per mix: the scripts of an
                                       option that is off are the game's own again; the same for the map layouts
                                       (_maps) and the map events (_events), see map_mixes.py
  files\\params\\switches.json           what each option changes in the game's own GameParam rows, as byte patches for the
                                       decompressed file of the full variant (used only for mixes without a ready file)
  setup\\layers.json                    the folders above with their conditions, read by Setup.ps1 and setup\\linux_config.py

Checks (any failure stops the build): every file has exactly one owner; the shared effects change no entry of the game;
every changed script and every changed GameParam row of the game has an owner; each byte patch gives exactly the game's
rows for the option that is off and nothing else (read back through SoulsFormats).

  python tools/launcher/split_package.py --pkg <package folder> [--game <DSR folder>] [--sf-dir <SoulsFormats folder>]
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import itertools
import json
import ntpath
import struct
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from map_mixes import SCRIPT_TABLES, MixError, binder_entries, check_ends, open_shared  # noqa: E402
from sfbridge import DEFAULT_SF_DIR, load_soulsformats  # noqa: E402

GAME = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED")
PARAM_REL = "param/GameParam/GameParam.parambnd.dcx"
DCX_HEADER = 0x4C


class BuildError(SystemExit):
    pass


def fail(msg: str):
    raise BuildError(f"split_package: {msg}")


def inflate(path: Path) -> bytes:
    d = path.read_bytes()
    if d[:4] != b"DCX\0" or d[0x28:0x2C] != b"DFLT":
        fail(f"{path} is not a DCX DFLT file")
    return zlib.decompress(d[DCX_HEADER:])


def entries(sf, path: Path) -> dict[str, bytes]:
    try:
        return binder_entries(sf, path)
    except MixError as e:
        fail(str(e))


def row_table(d: bytes) -> tuple[dict[tuple[int, int], int], int]:
    """(row ID, which one of the rows with that ID) -> offset of its data, and the row size (DS1 PARAM: 12-byte row
    headers from 0x30). The game itself has a few IDs twice in one param."""
    count = struct.unpack_from("<H", d, 0x0A)[0]
    heads = [struct.unpack_from("<iII", d, 0x30 + 12 * i) for i in range(count)]
    offs = sorted({o for _, o, _ in heads} | {struct.unpack_from("<I", d, 0)[0]})
    size = min(b - a for a, b in zip(offs, offs[1:]))
    rows: dict[tuple[int, int], int] = {}
    for i, o, _ in heads:
        n = 0
        while (i, n) in rows:
            n += 1
        rows[i, n] = o
    return rows, size


def row_bytes(d: bytes) -> dict[tuple[int, int], bytes]:
    rows, size = row_table(d)
    return {k: d[o:o + size] for k, o in rows.items()}


def id_set(spec: str, rows) -> set[int]:
    if spec == "*":
        return {i for i, _ in rows}
    out: set[int] = set()
    for part in spec.split(","):
        a, _, b = part.strip().partition("-")
        out |= set(range(int(a), int(b or a) + 1))
    return out


def open_maps(sf, bosses: Path, game: Path, mods: dict) -> dict:
    """The files of "shared_maps": rel -> the opened file, its owners that change something of the game (a mix per
    combination) and those that only add scripts of their own (any mix serves them). Options marked "optional" that this
    package has nothing of are dropped, so one modules.json serves packages with more and with less content."""
    shared = {}
    for rel, rules in mods["shared_maps"].items():
        if not (bosses / rel).is_file():
            fail(f"shared file {rel} is not in files/bosses")
        try:
            shared[rel] = open_shared(sf, bosses / rel, game / rel, rules)
        except MixError as e:
            fail(f"{rel}: {e}")
    rels = [p.relative_to(bosses).as_posix().lower() for p in bosses.rglob("*") if p.is_file()]
    for name, m in list(mods["options"].items()):
        has = any(fnmatch.fnmatchcase(r, pat.lower()) for pat in m.get("files", []) for r in rels)
        if m.get("optional") and not has and not any(name in s.active for s in shared.values()):
            del mods["options"][name]
            print(f"  {name}: not in this package")
    for m in mods["shared_files"].values():
        m["any"] = [o for o in m["any"] if o in mods["options"]]
    return {rel: (s, s.active, s.passive) for rel, s in shared.items()}


def split_files(pkg: Path, mods: dict, shared: dict) -> list[dict]:
    bosses = pkg / "files" / "bosses"
    rels = sorted(p.relative_to(bosses).as_posix() for p in bosses.rglob("*") if p.is_file())
    owners: dict[str, list[str]] = {r: [] for r in rels}
    for scope, prefix in (("options", ""), ("shared_files", "_")):
        for name, m in mods[scope].items():
            for pat in m.get("files", []):
                hit = [r for r in rels if fnmatch.fnmatchcase(r.lower(), pat.lower())]
                if not hit:
                    fail(f"{name}: no file matches {pat}")
                for r in hit:
                    owners[r].append(prefix + name)
    for r, (_, active, passive) in shared.items():
        who = active + passive
        owners[r].append(who[0] if len(who) == 1 else "*mix" if who else "nobody")
    for r in [r for r, o in owners.items() if o == ["nobody"]]:   # the package holds the game's own file
        print(f"  {r}: nothing changed, left out")
        (bosses / r).unlink()
        shared.pop(r)
        del owners[r]
    bad = [f"{r} -> {o or 'nobody'}" for r, o in owners.items() if len(o) != 1]
    if bad:
        fail("files without exactly one owner in modules.json:\n  " + "\n  ".join(bad))
    for r, (o,) in owners.items():
        if o == "*mix":
            continue
        dst = bosses / o / r
        dst.parent.mkdir(parents=True, exist_ok=True)
        (bosses / r).rename(dst)
        shared.pop(r, None)
    layers = [{"path": f"files/bosses/{n}", "all": [n], **({"note": m["note"]} if "note" in m else {}), **({"last": True} if m.get("last") else {})}
              for n, m in mods["options"].items() if (bosses / n).is_dir()]
    layers += [{"path": f"files/bosses/_{n}", "any": m["any"]} for n, m in mods["shared_files"].items()]
    return layers


def check_added_only(sf, pkg: Path, game: Path, mods: dict) -> None:
    for name, m in mods["shared_files"].items():
        for f in sorted((pkg / "files" / "bosses" / f"_{name}").rglob("*.*")):
            if not f.is_file() or f.suffix.lower() == ".hkxbdt":   # read together with its .hkxbhd
                continue
            rel = f.relative_to(pkg / "files" / "bosses" / f"_{name}")
            ours, game_e = entries(sf, f), entries(sf, game / rel)
            changed = [k for k in game_e if ours.get(k) != game_e[k]]
            if changed:
                fail(f"{rel}: changes entries of the game ({changed[:5]}), so it cannot be loaded for one enemy only")
            print(f"  _{name}: {rel.as_posix()}: {len(ours) - len(game_e)} entries added, none of the game's changed")


def check_own_scripts(sf, pkg: Path, game: Path, mods: dict) -> None:
    """Scripts that only one option owns must not change another boss of the same map."""
    bosses = pkg / "files" / "bosses"
    for name, m in mods["options"].items():
        for f in sorted((bosses / name).rglob("*.luabnd.dcx")):
            rel = f.relative_to(bosses / name)
            ours, game_e = entries(sf, f), entries(sf, game / rel)
            changed = [k for k in game_e if ours.get(k) != game_e[k] and not k.endswith(SCRIPT_TABLES)]
            own = [ntpath.basename(p).split(".")[0][1:] for p in m.get("files", []) if p.startswith("chr/c")] + m.get("scripts", [])   # "scripts": AI ids of a boss whose chr file the option does not change
            stray = [k for k in changed if not any(k.startswith(c) for c in own)]
            if stray:
                fail(f"{rel}: option {name} changes scripts of the game that belong to nobody: {stray}")


def split_maps(pkg: Path, shared: dict) -> list[dict]:
    bosses = pkg / "files" / "bosses"
    layers: list[dict] = []
    for rel, (file, active, passive) in shared.items():
        src = bosses / rel
        kind = {"script": "_scripts", "event": "_events", "map": "_maps"}[rel.split("/")[0]]
        tag = Path(rel).name[:6]
        count = 0
        try:
            check_ends(file, src, bosses / "_check.tmp")
            for n in range(len(active), -1, -1):
                for on in itertools.combinations(active, n):
                    if not on and not passive:
                        continue
                    root = bosses / kind / (tag + "_" + ("_".join(on) if on else "added"))
                    (root / rel).parent.mkdir(parents=True, exist_ok=True)
                    file.write(set(on), root / rel)
                    layer = {"path": root.relative_to(pkg).as_posix()}
                    layer |= {"all": list(on)} if on else {"any": passive}
                    if len(on) < len(active):
                        layer["none"] = [o for o in active if o not in on]
                    layers.append(layer)
                    count += 1
        except MixError as e:
            fail(f"{rel}: {e}")
        src.unlink()
        print(f"  {rel}: {count} prebuilt mixes of {', '.join(active + passive)}")
    return layers


def param_switches(sf, pkg: Path, game: Path, mods: dict) -> dict:
    p = mods["params"]
    base = pkg / "files" / "params" / p["base"] / PARAM_REL
    raw = inflate(base)
    ours, game_e = entries(sf, base), entries(sf, game / PARAM_REL)
    groups = {"camera": p["camera"]} | {n: m["params"] for n, m in mods["options"].items() if "params" in m}
    patches: dict[str, list] = {g: [] for g in groups}
    expect: dict[str, dict[str, bytes]] = {}
    left: list[str] = []
    for name, d in ours.items():
        v = game_e.get(name)
        if v is None:
            fail(f"param {name} is not in the game")
        if d == v:
            continue
        rows, size = row_table(d)
        vrows, vsize = row_table(v)
        if size != vsize or set(vrows) - set(rows):
            fail(f"param {name}: row size or removed rows differ from the game")
        at = raw.find(d)
        if at < 0 or raw.find(d, at + 1) >= 0:
            fail(f"param {name}: not found once in the decompressed file")
        for i, vo in vrows.items():
            a, b = d[rows[i]:rows[i] + size], v[vo:vo + size]
            if a == b:
                continue
            who = [g for g, t in groups.items() if name in t and i[0] in id_set(t[name], vrows)]
            if len(who) != 1:
                left.append(f"{name} row {i[0]}: {who or 'nobody'}")
                continue
            # one patch per run of different bytes (runs closer than 8 bytes are joined)
            j = 0
            while j < size:
                if a[j] == b[j]:
                    j += 1
                    continue
                end = j + 1
                k = j + 1
                while k < size and k - end < 8:
                    if a[k] != b[k]:
                        end = k + 1
                    k += 1
                patches[who[0]].append([at + rows[i] + j, a[j:end].hex(), b[j:end].hex()])
                j = end
            buf = bytearray(expect.setdefault(who[0], {}).get(name, d))
            buf[rows[i]:rows[i] + size] = b
            expect[who[0]][name] = bytes(buf)
    if left:
        fail("changed rows of the game without exactly one owner in modules.json:\n  " + "\n  ".join(left[:20]))
    # Each patch alone, read back through SoulsFormats.
    tmp = pkg / "files" / "params" / "_check.dcx"
    head = base.read_bytes()[:DCX_HEADER]
    for g in [g for g, items in patches.items() if not items]:
        print(f"  GameParam: this package changes no row of {g}")
        del patches[g]
    if "camera" not in patches:
        fail("the full GameParam has the game's camera")
    for g, items in patches.items():
        out = bytearray(raw)
        for off, on_hex, off_hex in items:
            on_b = bytes.fromhex(on_hex)
            if out[off:off + len(on_b)] != on_b:
                fail(f"option {g}: patch at {off} does not match")
            out[off:off + len(on_b)] = bytes.fromhex(off_hex)
        z = zlib.compress(bytes(out), 9)
        tmp.write_bytes(head[:0x1C] + struct.pack(">II", len(out), len(z)) + head[0x24:] + z)
        got = entries(sf, tmp)
        want = {**ours, **expect[g]}
        if got != want:
            fail(f"option {g}: the patched GameParam is not the full one with the game's rows")
        print(f"  GameParam without {g}: {len(items)} byte runs, {sum(len(i[1]) // 2 for i in items)} bytes, params: {', '.join(expect[g])}")
    tmp.unlink()
    # The ready file with the game's camera must have the same rows as the camera patch (its row names are written differently).
    orig = pkg / "files" / "params" / "bosses_cam_orig" / PARAM_REL
    if orig.is_file():
        ready, want = entries(sf, orig), {**ours, **expect["camera"]}
        if set(ready) != set(want) or any(row_bytes(ready[k]) != row_bytes(want[k]) for k in want if ready[k] != want[k]):
            fail("files/params/bosses_cam_orig is not the full GameParam with the game's camera")
    return {"_comment": "Byte patches for the decompressed GameParam of the base variant: [offset, bytes with the option on, "
                        "bytes with it off (the game's)]. Made by tools/launcher/split_package.py.",
            "base": f"files/params/{p['base']}", "size": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "off": patches}


def param_variants(mods: dict, groups: list[str]) -> list[dict]:
    content = [n for n, m in mods["options"].items() if m.get("rows", True)]
    with_rows = [g for g in groups if g != "camera"]
    out = []
    for r in mods["params"]["ready"]:
        v = {"path": f"files/params/{r['path']}"}
        if r["off"] == "bosses":
            v |= {"off": with_rows, "none": content}
        elif r["off"] == "all":
            v |= {"off": ["camera", *with_rows], "none": content}
        else:
            v |= {"off": r["off"]}
        out.append(v)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pkg", type=Path, required=True)
    ap.add_argument("--game", type=Path, default=GAME)
    ap.add_argument("--sf-dir", default=DEFAULT_SF_DIR)
    ap.add_argument("--modules", type=Path, default=HERE / "modules.json")
    a = ap.parse_args(argv)
    pkg = a.pkg.resolve()
    mods = json.loads(a.modules.read_text("utf-8"))
    if (pkg / "setup" / "layers.json").exists():
        fail(f"{pkg} is already split")
    sf = load_soulsformats(a.sf_dir)
    shared = open_maps(sf, pkg / "files" / "bosses", a.game, mods)
    layers = split_files(pkg, mods, shared)
    check_added_only(sf, pkg, a.game, mods)
    check_own_scripts(sf, pkg, a.game, mods)
    layers += split_maps(pkg, shared)
    sw = param_switches(sf, pkg, a.game, mods)
    (pkg / "files" / "params" / "switches.json").write_text(json.dumps(sw, separators=(",", ":")), "utf-8", newline="\n")
    for d in sorted((pkg / "files" / "bosses").rglob("*"), key=lambda p: -len(p.parts)):
        if d.is_dir() and not any(d.iterdir()):
            d.rmdir()
    # Two folders may hold the same file only when they are never loaded together.
    seen: dict[str, list[dict]] = {}
    for l in layers:
        for f in (pkg / l["path"]).rglob("*"):
            if f.is_file():
                seen.setdefault(f.relative_to(pkg / l["path"]).as_posix().lower(), []).append(l)
    for rel, ls in seen.items():
        for x, y in itertools.combinations(ls, 2):
            if not (set(x.get("all", [])) & set(y.get("none", [])) or set(y.get("all", [])) & set(x.get("none", []))):
                fail(f"{rel}: in {x['path']} and {y['path']}, which can be loaded together")
    text = {"_comment": "Mod Engine 2 folders of this package and when to load them (all / any / none of the options). "
                        "Made by tools/launcher/split_package.py from tools/launcher/modules.json.",
            "content": list(mods["options"]), "layers": layers,
            "params": {"switches": "files/params/switches.json", "groups": list(sw["off"]), "ready": param_variants(mods, list(sw["off"]))}}
    (pkg / "setup").mkdir(exist_ok=True)
    (pkg / "setup" / "layers.json").write_text(json.dumps(text, indent=1), "utf-8", newline="\n")
    print(f"split_package: {len(layers)} folders, {len(seen)} different files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
