"""
make_original_variants.py - player files for the launcher switches "Oryginalny Estus" and "Oryginalny skok"
(release 0.5.8+, [Original] Estus / Jump in er_engine.ini, chosen by setup\\Setup.ps1).

Builds from the mod's player files (--mod-chr, the release files\\movement\\chr) and the game's (--vanilla-chr, read
only) three Mod Engine 2 folders loaded before files\\movement:
  <out>\\estus\\chr       c0000.esd.dcx, c0000.anibnd.dcx, c0000_a00_md.anibnd.dcx
  <out>\\jump\\chr        c0000.esd.dcx, c0000.anibnd.dcx, c0000_a00_lo.anibnd.dcx
  <out>\\estus_jump\\chr  all four
What goes back to the game:
  Estus: TAE of 7500 / 7501 / 7585-7589 (a00.tae), the drink clips a00_7585-7589.hkx (c0000_a00_md), and the
         item-use states of the player ESD (no tools/patch_vanilla_esd.py step).
  Jump:  TAE of 900 (a00.tae), the clips a00_0900 / 1550 / 1580 / 1750 / 1755 / 1760 / 1790.hkx (c0000_a00_lo: jump,
         fall loop, landings), and the light-landing threshold of the ESD (no tools/esd_land_threshold.py step).
Everything else stays the mod's (rolls, backsteps, pick-up, jump-attack clips that the DLL then never plays). The ESD
is rebuilt from the game's by the same chain that made the mod's (patch_vanilla_esd -> esd_land_threshold 3.5 ->
esd_fall_death 26, checked: byte-identical to the mod's file); the chain without the two steps gives the variants,
the fall-death limit stays at 26 m (the DLL handles [Original] FallDamage). Checks: restored entries equal the game's,
all other entries equal the mod's.

Usage: python tools\\make_original_variants.py --mod-chr <files\\movement\\chr> --out <files\\player>
           [--vanilla-chr <game chr>] [--land-height 3.5] [--fall-death 26]
"""
from __future__ import annotations

import argparse
import ntpath
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from sfbridge import load_soulsformats, read_binder, read_file, to_memory  # noqa: E402

VANILLA_CHR = Path("F:/SteamLibrary/steamapps/common/DARK SOULS REMASTERED/chr")
ESTUS_TAE = (7500, 7501, 7585, 7586, 7587, 7588, 7589)
ESTUS_HKX = ("c0000_a00_md.anibnd.dcx", ("a00_7585.hkx", "a00_7586.hkx", "a00_7587.hkx", "a00_7588.hkx", "a00_7589.hkx"))
JUMP_TAE = (900,)
JUMP_HKX = ("c0000_a00_lo.anibnd.dcx", ("a00_0900.hkx", "a00_1550.hkx", "a00_1580.hkx", "a00_1750.hkx", "a00_1755.hkx",
                                        "a00_1760.hkx", "a00_1790.hkx"))
VARIANTS = {"estus": (True, False), "jump": (False, True), "estus_jump": (True, True)}


def base(name) -> str:
    return ntpath.basename(str(name)).lower()


def run(args: list) -> None:
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True)
    if r.returncode != 0 or not Path(args[-1]).exists():
        raise SystemExit(f"{args[0]} failed ({r.returncode}):\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")


def build_esd(vanilla: Path, out: Path, estus_mod: bool, jump_mod: bool, land: float, death: int, tmp: Path) -> None:
    cur = vanilla
    if estus_mod:
        run([TOOLS / "patch_vanilla_esd.py", "--src", cur, "--out", tmp / "s1.esd.dcx"])
        cur = tmp / "s1.esd.dcx"
    if jump_mod:
        run([TOOLS / "esd_land_threshold.py", "--height", land, "--src", cur, "--out", tmp / "s2.esd.dcx"])
        cur = tmp / "s2.esd.dcx"
    run([TOOLS / "esd_fall_death.py", "--height", death, "--src", cur, "--out", out])


def tae_with(sf, mod_anibnd: Path, van_anibnd: Path, ids: tuple, out: Path) -> None:
    """mod c0000.anibnd with the a00.tae entries of `ids` taken from the game's."""
    bnd = read_binder(sf.BND3, str(mod_anibnd))
    vbnd = read_binder(sf.BND3, str(van_anibnd))
    f = next(f for f in bnd.Files if base(f.Name) == "a00.tae")
    vf = next(f for f in vbnd.Files if base(f.Name) == "a00.tae")
    tae, vtae = read_file(sf.TAE, f.Bytes), read_file(sf.TAE, vf.Bytes)
    vby = {int(a.ID): a for a in vtae.Animations}
    done = set()
    for i in range(tae.Animations.Count):
        aid = int(tae.Animations[i].ID)
        if aid in ids:
            tae.Animations[i] = vby[aid]
            done.add(aid)
    if done != set(ids):
        raise SystemExit(f"a00.tae: entries not found in the mod file: {sorted(set(ids) - done)}")
    f.Bytes = to_memory(tae.Write())
    bnd.Write(str(out))
    bnd.Dispose()
    vbnd.Dispose()


def hkx_with(sf, mod_anibnd: Path, van_anibnd: Path, names: tuple, out: Path) -> None:
    bnd = read_binder(sf.BND3, str(mod_anibnd))
    vbnd = read_binder(sf.BND3, str(van_anibnd))
    vby = {base(f.Name): f for f in vbnd.Files}
    n = 0
    for f in bnd.Files:
        if base(f.Name) in names:
            f.Bytes = vby[base(f.Name)].Bytes
            n += 1
    if n != len(names):
        raise SystemExit(f"{mod_anibnd.name}: {len(names) - n} clips not found in the mod file")
    bnd.Write(str(out))
    bnd.Dispose()
    vbnd.Dispose()


def tae_entries(sf, path: Path) -> dict:
    bnd = read_binder(sf.BND3, str(path))
    f = next(f for f in bnd.Files if base(f.Name) == "a00.tae")
    tae = read_file(sf.TAE, f.Bytes)
    out = {int(a.ID): tuple((int(e.Type), round(e.StartTime, 5), round(e.EndTime, 5), bytes(e.GetParameterBytes(False)))
                            for e in a.Events) for a in tae.Animations}
    bnd.Dispose()
    return out


def files_of(sf, path: Path) -> dict:
    bnd = read_binder(sf.BND3, str(path))
    out = {base(f.Name): bytes(f.Bytes.ToArray()) for f in bnd.Files}
    bnd.Dispose()
    return out


def check(sf, mod_chr: Path, van_chr: Path, chr_out: Path, estus: bool, jump: bool) -> None:
    ids = (ESTUS_TAE if estus else ()) + (JUMP_TAE if jump else ())
    m, v, o = (tae_entries(sf, d / "c0000.anibnd.dcx") for d in (mod_chr, van_chr, chr_out))
    for aid, ev in o.items():
        want = v[aid] if aid in ids else m[aid]
        if ev != want:
            raise SystemExit(f"check: a00.tae {aid} is not the {'game' if aid in ids else 'mod'} entry")
    if set(o) != set(m):
        raise SystemExit("check: a00.tae animation list differs from the mod's")
    for on, (fname, names) in ((estus, ESTUS_HKX), (jump, JUMP_HKX)):
        if not on:
            continue
        mf, vf, of = (files_of(sf, d / fname) for d in (mod_chr, van_chr, chr_out))
        for k, b in of.items():
            if b != (vf[k] if k in names else mf[k]):
                raise SystemExit(f"check: {fname} {k} is not the expected copy")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--mod-chr", type=Path, required=True)
    ap.add_argument("--vanilla-chr", type=Path, default=VANILLA_CHR)
    ap.add_argument("--out", type=Path, required=True, help="folder that gets estus\\, jump\\, estus_jump\\")
    ap.add_argument("--land-height", type=float, default=3.5, help="tools/esd_land_threshold.py --height of the mod")
    ap.add_argument("--fall-death", type=int, default=26, help="tools/esd_fall_death.py --height of the mod")
    args = ap.parse_args(argv)
    mod_chr, van_chr, out = args.mod_chr.resolve(), args.vanilla_chr.resolve(), args.out.resolve()
    sf = load_soulsformats()
    with tempfile.TemporaryDirectory(prefix="er_variants_") as t:
        tmp = Path(t)
        # The chain must give the mod's own ESD, or the variants would drop other ESD changes.
        build_esd(van_chr / "c0000.esd.dcx", tmp / "full.esd.dcx", True, True, args.land_height, args.fall_death, tmp)
        if (tmp / "full.esd.dcx").read_bytes() != (mod_chr / "c0000.esd.dcx").read_bytes():
            raise SystemExit("The ESD chain does not rebuild the mod's c0000.esd.dcx - update this tool first.")
        for name, (estus, jump) in VARIANTS.items():
            chr_out = out / name / "chr"
            if chr_out.parent.exists():
                shutil.rmtree(chr_out.parent)
            chr_out.mkdir(parents=True)
            build_esd(van_chr / "c0000.esd.dcx", chr_out / "c0000.esd.dcx", not estus, not jump, args.land_height,
                      args.fall_death, tmp)
            ids = (ESTUS_TAE if estus else ()) + (JUMP_TAE if jump else ())
            tae_with(sf, mod_chr / "c0000.anibnd.dcx", van_chr / "c0000.anibnd.dcx", ids, chr_out / "c0000.anibnd.dcx")
            for on, (fname, names) in ((estus, ESTUS_HKX), (jump, JUMP_HKX)):
                if on:
                    hkx_with(sf, mod_chr / fname, van_chr / fname, names, chr_out / fname)
            check(sf, mod_chr, van_chr, chr_out, estus, jump)
            print(f"{name}: " + ", ".join(sorted(p.name for p in chr_out.iterdir())))
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
