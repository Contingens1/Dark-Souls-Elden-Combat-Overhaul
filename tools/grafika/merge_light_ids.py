"""merge_light_ids.py : keep a graphics mod's light on the maps that our mod replaces.

Mod Engine 2 takes a whole file from the first folder that has it, so our .msb hides the one of the graphics mod. Visual Overhaul - UPGRADED changes only three
bytes of existing map parts (LightID, FogID, ScatterID; checked on the PC 2026-12-15, HANDOFF_mody_graficzne). This script copies exactly those bytes into a copy of our map.

  python tools/grafika/merge_light_ids.py GFX_FOLDER [--out DIR] [--skip m14_01_00_00] [--config TOML]
  python tools/grafika/merge_light_ids.py --selftest

GFX_FOLDER  the folder of the graphics mod that contains map/MapStudio
--out       default dist/mods/grafika_proba/files_light ; list this folder FIRST in the Mod Engine 2 config, and never ship it (it holds other people's values)
--skip      a map to leave alone, may repeat. m14_01_00_00 must be skipped when DSR Shader Overhaul is active too (set 1): it brings its own a14 values
--config    whose folders are "ours"; default dist/mods/bossy_nightreign/config_test_all.toml
Our maps are looked up in the order of the config, so the result always follows the current build. Nothing but --out is written. Stops when the graphics mod
changes anything outside the three bytes in a part we share, because then this merge would drop something silently (reported, other maps are still done)."""
from __future__ import annotations
import argparse, struct, sys, tempfile, tomllib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
GAME = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED")
SUB = "map/MapStudio"


def parts(b: bytes) -> dict[bytes, int]:
    """Part name -> offset of its three ID bytes (MSB1: chain of param sections; part record +0x00 name, +0x58 entity data; entity data +4 light, +5 fog, +6 scatter)."""
    u = lambda o: struct.unpack_from("<i", b, o)[0]
    text = lambda o: b[o:b.index(0, o)]
    pos = 0
    while True:
        count = u(pos + 8)
        if text(u(pos + 4)) == b"PARTS_PARAM_ST":
            offs = [u(pos + 12 + 4 * i) for i in range(count - 1)]
            return {text(s + u(s)): s + u(s + 0x58) + 4 for s in offs}
        pos = u(pos + 12 + 4 * (count - 1))
        if pos <= 0:
            raise ValueError("no PARTS_PARAM_ST")


def merge(ours: bytes, theirs: bytes, stock: bytes) -> tuple[bytes, int, list[str], list[str]]:
    """-> merged map, number of changed parts, parts the mod changed but we do not have, parts where we changed the same bytes (ours win)."""
    po, pt, pv = parts(ours), parts(theirs), parts(stock)
    out, n, missing, conflict = bytearray(ours), 0, [], []
    for name, o in pt.items():
        if name not in pv or theirs[o:o + 3] == stock[pv[name]:pv[name] + 3]:
            continue
        if name not in po:
            missing.append(name.decode("shift-jis", "replace")); continue
        if ours[po[name]:po[name] + 3] != stock[pv[name]:pv[name] + 3]:
            conflict.append(name.decode("shift-jis", "replace")); continue
        out[po[name]:po[name] + 3] = theirs[o:o + 3]; n += 1
    # self-check: same length, nothing but the ID bytes of shared parts differs, and re-reading gives the mod's values
    allowed = {po[k] + i for k in pt if k in po for i in range(3)}
    stray = [i for i, (x, y) in enumerate(zip(ours, out)) if x != y and i not in allowed]
    assert len(out) == len(ours) and not stray and parts(bytes(out)) == po, "self-check failed"
    return bytes(out), n, missing, conflict


def other_changes(theirs: bytes, stock: bytes) -> int:
    """Bytes the graphics mod changed outside the three IDs (0 = this merge is complete). -1 = different length, cannot be compared byte by byte."""
    if len(theirs) != len(stock):
        return -1
    ok = {o + i for o in parts(stock).values() for i in range(3)}
    return sum(x != y and i not in ok for i, (x, y) in enumerate(zip(theirs, stock)))


def our_folders(config: Path) -> list[Path]:
    mods = tomllib.loads(config.read_text(encoding="utf-8"))["extension"]["mod_loader"]["mods"]
    return [(config.parent / m["path"]).resolve() for m in mods if m["enabled"]]


def run(gfx: Path, out: Path, skip: set[str], folders: list[Path]) -> int:
    src = gfx / SUB
    if not src.is_dir():
        raise SystemExit(f"{src} does not exist: give the folder that contains map/MapStudio")
    done = 0
    for theirs in sorted(src.glob("*.msb")):
        ours = next((f / SUB / theirs.name for f in folders if (f / SUB / theirs.name).is_file()), None)
        if ours is None:
            continue  # we do not replace this map, the graphics mod's own file is used
        if theirs.stem in skip:
            print(f"{theirs.stem}: skipped on request"); continue
        stock, t = (GAME / SUB / theirs.name).read_bytes(), theirs.read_bytes()
        merged, n, missing, conflict = merge(ours.read_bytes(), t, stock)
        extra = other_changes(t, stock)
        note = "" if extra == 0 else "  WARNING: the mod also changes other data here, not merged" if extra > 0 else "  WARNING: the mod's map has a different size, other changes unknown"
        print(f"{theirs.stem}: {n} parts take the light of the graphics mod; not in our map {missing[:5]}; changed by us too {conflict[:5]}{note}")
        if n:
            p = out / SUB / theirs.name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(merged); done += 1
    print(f"{done} maps written to {out}" if done else "nothing to merge")
    return done


def selftest(folders: list[Path]) -> None:
    """Fake graphics mod: the stock maps with changed IDs in every 7th part; the merge must bring exactly these into our maps."""
    maps = sorted({p.name for f in folders if (f / SUB).is_dir() for p in (f / SUB).glob("*.msb")})
    with tempfile.TemporaryDirectory() as tmp:
        gfx, out, want = Path(tmp) / "gfx", Path(tmp) / "out", {}
        (gfx / SUB).mkdir(parents=True)
        for m in maps:
            b = bytearray((GAME / SUB / m).read_bytes()); want[m] = {}
            for name, o in list(parts(bytes(b)).items())[::7]:
                b[o:o + 3] = bytes((x + 1) % 100 for x in b[o:o + 3]); want[m][name] = bytes(b[o:o + 3])
            (gfx / SUB / m).write_bytes(b)
        run(gfx, out, set(), folders)
        for m in maps:
            ours = next(f / SUB / m for f in folders if (f / SUB / m).is_file()).read_bytes(); got = (out / SUB / m).read_bytes(); po = parts(ours); hit = 0
            stock = (GAME / SUB / m).read_bytes(); pv = parts(stock)
            for name, o in po.items():
                fake = name in want[m] and ours[o:o + 3] == stock[pv[name]:pv[name] + 3]
                assert got[o:o + 3] == (want[m][name] if fake else ours[o:o + 3]), (m, name); hit += fake
            print(f"  {m}: {hit} of {len(want[m])} fake changes arrived, all other {len(po) - hit} parts untouched")
    print("selftest passed:", len(maps), "maps")


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("gfx", nargs="?", type=Path); a.add_argument("--out", type=Path, default=ROOT / "dist/mods/grafika_proba/files_light")
    a.add_argument("--skip", action="append", default=[]); a.add_argument("--config", type=Path, default=ROOT / "dist/mods/bossy_nightreign/config_test_all.toml"); a.add_argument("--selftest", action="store_true"); a = a.parse_args()
    folders = our_folders(a.config)
    if a.selftest: selftest(folders)
    elif a.gfx: sys.exit(0 if run(a.gfx.resolve(), a.out.resolve(), set(a.skip), folders) else 1)
    else: sys.exit(__doc__)
