"""Chain merge of the Elden Ring enemy ports: c4050 (Kaiden) -> c5800 (Devonia: snd -> vfx) -> c4720 (Godfrey).

  python -B scal_wszystko.py check                      read-only: ID / entity / position / sfx collisions
  python -B scal_wszystko.py run --pos-c4050 X Y Z --pos-c5800 X Y Z --pos-c4720 X Y Z [--out DIR]

`run` refuses to start while `check` finds a blocking collision or the three positions are missing / closer than
MIN_DIST. The positions are the player's decision. Every step reads the previous step's output and writes only under
--out (default work\\porty\\chain\\files). Nothing is copied to dist\\. Inputs under gemini\\ and dist\\ are read-only.
Use --asylum-base, --asylum-archive and --asylum-lua-source together to include the Asylum stage.
The apply scripts of the ports are called from gemini\\ at run time, so re-running picks up their latest fixes.
Port scripts that are still being edited can fail: the chain stops at the first non-zero exit and says which step.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import ntpath
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from porty_common import REPO, load_soulsformats, read_binder, read_file  # noqa: E402

sys.dont_write_bytecode = True
G = REPO / "gemini"
CLIP_STEP = None  # set to the Gemini script that patches Devonia clips; empty until delivered
BOSS = REPO / "dist" / "mods" / "bossy_nightreign"
VAN_DIR = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED")  # read only
VAN_MSB = VAN_DIR / r"map\MapStudio\m18_00_00_00.msb"
VAN_LUA = VAN_DIR / r"script\m18_00_00_00.luabnd.dcx"
VAN_SFX = G / r"pi\tmp_dsr\FRPG_SfxBnd_CommonEffects.ffxbnd.dcx"  # vanilla copy used by c5800_vfx as base
C0000_GP = REPO / r"dist\mods\c0000_er_engine\files\param\GameParam\GameParam.parambnd.dcx"
MIN_DIST = 8.0  # metres between two spawn points

PKG = {
    "c4050": {"gp": G / r"c4050_port\poc_mod\files\param\GameParam\GameParam.parambnd.dcx", "gp_parent": C0000_GP,
              "lua": G / r"c4050_port\poc_mod\files\script\m18_00_00_00.luabnd.dcx",
              "msb": G / r"c4050_port\poc_mod\files\map\MapStudio\m18_00_00_00.msb", "sfx": None},
    "c5800": {"gp": G / r"c5800_vfx_poc\poc_mod\files\param\GameParam\GameParam.parambnd.dcx", "gp_parent": C0000_GP,
              "lua": G / r"c5800_vfx_poc\poc_mod\files\script\m18_00_00_00.luabnd.dcx",
              "msb": G / r"c5800_vfx_poc\poc_mod\files\map\MapStudio\m18_00_00_00.msb",
              "sfx": G / r"c5800_vfx_poc\poc_mod\files\sfx\FRPG_SfxBnd_CommonEffects.ffxbnd.dcx"},
    "c4720": {"gp": G / r"goldfrey_port\poc_mod\files\param\GameParam\GameParam.parambnd.dcx",
              "gp_parent": G / r"c5800_vfx_poc\poc_mod\files\param\GameParam\GameParam.parambnd.dcx",
              "lua": G / r"goldfrey_port\poc_mod\files\script\m18_00_00_00.luabnd.dcx",
              "msb": G / r"goldfrey_port\poc_mod\files\map\MapStudio\m18_00_00_00.msb",
              "sfx": G / r"goldfrey_port\poc_mod\files\sfx\FRPG_SfxBnd_CommonEffects.ffxbnd.dcx"},
}
blocking: list[str] = []
warnings: list[str] = []


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:12]


def gp_ids(sf, path: Path) -> dict:
    out = {}
    for f in read_binder(sf.BND3, str(path)).Files:
        out[ntpath.basename(str(f.Name))] = {int(r.ID) for r in read_file(sf.PARAM, f.Bytes).Rows}
    return out


def overlaps(claims: dict, label: str) -> None:
    names = sorted(claims)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            both = claims[a] & claims[b]
            if both:
                blocking.append(f"{label}: {a} and {b} both claim {sorted(both)[:8]}{'...' if len(both) > 8 else ''}")


def check() -> int:
    sf = load_soulsformats()
    print("== GameParam: row IDs added by each package relative to its parent")
    claims: dict = {}
    parents: dict = {}
    for k, p in PKG.items():
        par = parents.setdefault(p["gp_parent"], gp_ids(sf, p["gp_parent"]))
        mine = gp_ids(sf, p["gp"])
        for t, s in mine.items():
            add = s - par.get(t, set())
            if add:
                claims.setdefault(t, {})[k] = add
                print(f"   {k:6} {t:22} +{len(add)}  {min(add)}..{max(add)}")
    for t, d in claims.items():
        overlaps(d, f"GameParam {t}")

    print("== m18 luabnd: entries not in vanilla")
    sys.path.insert(0, str(HERE))
    from porty_common import ensure_soulstruct
    ensure_soulstruct()
    from soulstruct.containers import Binder
    van = {int(e.entry_id): e.name for e in Binder.from_path(VAN_LUA).entries}
    lclaims: dict = {}
    for k, p in PKG.items():
        ents = {int(e.entry_id): e.name for e in Binder.from_path(p["lua"]).entries if int(e.entry_id) not in van or van[int(e.entry_id)] != e.name}
        ents = {i: n for i, n in ents.items() if i < 1000000}
        print(f"   {k:6} {ents}")
        lclaims[k] = set(ents.values())
    lclaims["c4720"] -= lclaims["c5800"]  # the c4720 port is built on top of c5800 (it carries its entry)
    overlaps(lclaims, "luabnd entry name")
    print("   note: entry IDs are only labels; the apply scripts move to max+1 on a clash, names/goals must be unique")

    print("== m18 msb: enemies not in vanilla")
    van_msb = read_file(sf.MSB1, str(VAN_MSB))
    van_names = {str(e.Name) for e in van_msb.Parts.Enemies}
    spots: dict = {}
    eids: dict = {}
    for k, p in PKG.items():
        m = read_file(sf.MSB1, str(p["msb"]))
        for e in m.Parts.Enemies:
            if str(e.Name) in van_names or not str(e.Name).startswith(("c4050", "c5800", "c4720")):
                continue
            pos = (float(e.Position.X), float(e.Position.Y), float(e.Position.Z))
            print(f"   {k:6} {str(e.Name)} EntityID {int(e.EntityID)} col {str(e.CollisionName)} pos {tuple(round(v, 1) for v in pos)}")
            spots[str(e.Name)] = pos
            eids.setdefault(int(e.EntityID), []).append(str(e.Name))
    for eid, n in eids.items():
        if len(n) > 1:
            blocking.append(f"msb EntityID {eid} used by {n}")
    names = sorted(spots)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            d = math.dist(spots[a], spots[b])
            if d < MIN_DIST:
                warnings.append(f"msb position: {a} and {b} are {d:.1f} m apart (< {MIN_DIST} m): the player decides new spots (run --pos-*)")

    print("== sfx: FRPG_SfxBnd_CommonEffects vs vanilla copy")
    vb = {int(f.ID): bytes(f.Bytes.ToArray()) for f in read_binder(sf.BND3, str(VAN_SFX)).Files}
    sclaims: dict = {}
    changed: dict = {}
    hashes: dict = {}
    for k, p in PKG.items():
        if not p["sfx"]:
            continue
        files = {int(f.ID): bytes(f.Bytes.ToArray()) for f in read_binder(sf.BND3, str(p["sfx"])).Files}
        sclaims[k] = {i for i in files if i not in vb}
        changed[k] = {i for i in files if i in vb and files[i] != vb[i]}
        hashes[k] = {i: sha(b) for i, b in files.items()}
        print(f"   {k:6} +{len(sclaims[k])} {sorted(sclaims[k])[:6]}  changed-vanilla {sorted(changed[k])}")
    if "c5800" in sclaims and "c4720" in sclaims:  # c4720 is built on the c5800 file: only IDs beyond it are its own
        own = sclaims["c4720"] - sclaims["c5800"]
        diff = sorted(i for i in sclaims["c5800"] if hashes["c4720"].get(i) != hashes["c5800"].get(i))
        print(f"   c4720 own IDs {sorted(own)}; entries of c5800 whose content differs in the c4720 file: {diff}")
        for i in diff:
            warnings.append(f"sfx entry {i}: differs between c5800_vfx and c4720 files (c4720 mutes sounds that "
                            f"Devonia's stomp also uses; in the chain the later c4720 step wins)")
    print()
    for w in warnings:
        print("WARN ", w)
    for b in blocking:
        print("BLOCK", b)
    print("RESULT:", "BLOCKING collisions" if blocking else "no blocking collisions", f"({len(warnings)} warnings)")
    return 1 if blocking else 0


def py(script: Path, *args) -> None:
    cmd = [sys.executable, "-B", str(script), *map(str, args)]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(REPO))
    tail = (r.stdout.strip().splitlines() or [""])[-1][:120]
    print(f"   rc={r.returncode} {script.name} {tail}")
    if r.returncode:
        print((r.stderr or r.stdout)[-1500:])
        raise SystemExit(f"STEP FAILED: {script.name} (rc={r.returncode}); chain stopped")


def run(a) -> int:
    pos = {"c4050": a.pos_c4050, "c5800": a.pos_c5800, "c4720": a.pos_c4720}
    if any(v is None for v in pos.values()):
        print("run needs --pos-c4050, --pos-c5800 and --pos-c4720 (the player decides the spawn points)")
        return 2
    for x, y in ((i, j) for i in pos for j in pos if i < j):
        if math.dist(pos[x], pos[y]) < MIN_DIST:
            print(f"positions of {x} and {y} are closer than {MIN_DIST} m")
            return 2
    # blocking collisions are re-checked with the live files; position warnings are resolved by --pos-*
    blocking.clear()
    warnings.clear()
    if check():
        print("blocking collisions: chain not started")
        return 1
    out = a.out.resolve()
    t = out / "_steps"
    shutil.rmtree(out, ignore_errors=True)
    t.mkdir(parents=True)
    sc, gv, gg = HERE, G / "c5800_vfx_poc" / "scripts", G / "goldfrey_port" / "scripts"
    P800 = G / r"c5800_port\poc_mod\files"
    print("\n== GameParam")
    py(sc / "apply_kaiden_gameparam.py", "--in", BOSS / r"files_bosses_param\param\GameParam\GameParam.parambnd.dcx", "--out", t / "gp1.dcx")
    py(sc / "apply_rows_gameparam.py", "--in", t / "gp1.dcx", "--out", t / "gp2.dcx", "--src", P800 / r"param\GameParam\GameParam.parambnd.dcx",
       "--table", "NpcParam=NpcParam:580000-580000", "--table", "NpcThinkParam=NpcThinkParam:580000-580000",
       "--table", "AtkParam_Npc=AtkParam:580000-580015", "--table", "BehaviorParam=BehaviorParam:258000100-258000500")
    py(gv / "apply_gameparam.py", "--in", t / "gp2.dcx", "--out", t / "gp3.dcx", "--phase", 2, "--wave-hops", 5)
    gpo = out / r"param\GameParam\GameParam.parambnd.dcx"
    gpo.parent.mkdir(parents=True)
    py(gg / "apply_goldfrey_gameparam.py", "--in", t / "gp3.dcx", "--out", gpo)
    print("== luabnd m18")
    py(sc / "apply_kaiden_luabnd.py", "--in", BOSS / r"files_c5370_p2\script\m18_00_00_00.luabnd.dcx", "--out", t / "l1.dcx")
    py(sc / "apply_c5800_base_luabnd_msb.py", "--kind", "luabnd", "--in", t / "l1.dcx", "--out", t / "l2.dcx", "--src", P800 / r"script\m18_00_00_00.luabnd.dcx", "--vanilla", VAN_LUA)
    py(gv / "apply_luabnd_ai.py", "--in", t / "l2.dcx", "--out", t / "l3.dcx", "--mode", "production")
    lo = out / r"script\m18_00_00_00.luabnd.dcx"
    lo.parent.mkdir(parents=True)
    py(gg / "apply_goldfrey_luabnd.py", "--in", t / "l3.dcx", "--out", lo)
    print("== msb m18")
    py(sc / "apply_kaiden_msb.py", "--in", VAN_MSB, "--out", t / "m1.msb", "--pos", *pos["c4050"])
    py(sc / "apply_c5800_base_luabnd_msb.py", "--kind", "msb", "--in", t / "m1.msb", "--out", t / "m2.msb", "--src", P800 / r"map\MapStudio\m18_00_00_00.msb", "--pos", *pos["c5800"])
    py(gg / "apply_goldfrey_msb.py", "--in", t / "m2.msb", "--out", t / "m3.msb")
    sf = load_soulsformats()
    from System.Numerics import Vector3  # type: ignore
    m = read_file(sf.MSB1, str(t / "m3.msb"))
    e = next(x for x in m.Parts.Enemies if str(x.Name) == "c4720_0000")
    e.Position = Vector3(*[float(v) for v in pos["c4720"]])
    mo = out / r"map\MapStudio\m18_00_00_00.msb"
    mo.parent.mkdir(parents=True)
    mo.write_bytes(bytes(m.Write()))
    print("   c4720_0000 moved to", pos["c4720"], "(apply_goldfrey_msb has no --pos)")
    print("== sfx")
    py(gv / "apply_sfxbnd.py", "--in", VAN_SFX, "--out", t / "s1.dcx", "--assets-dir", G / r"c5800_vfx_poc\work\m5", "--phase", 2)
    so = out / r"sfx\FRPG_SfxBnd_CommonEffects.ffxbnd.dcx"
    so.parent.mkdir(parents=True)
    py(gg / "apply_goldfrey_sfxbnd.py", "--in", t / "s1.dcx", "--out", so)
    print("== chr / sound (own files; c5800 anibnd = c5800_snd_poc + vfx TAE events)")
    (out / "chr").mkdir()
    anibnd_in = G / r"c5800_snd_poc\mod_full\chr\c5800.anibnd.dcx"
    if CLIP_STEP is not None:  # Devonia clip changes (e.g. a00_3026.hkx) go BEFORE the VFX step
        py(CLIP_STEP, "--in", anibnd_in, "--out", t / "a1.dcx")
        anibnd_in = t / "a1.dcx"
    py(gv / "apply_anibnd_tae.py", "--in", anibnd_in, "--out", out / r"chr\c5800.anibnd.dcx", "--phase", 2, "--rumble-id", 103)
    own = [(G / r"c4050_port\poc_mod\files\chr\c4050.chrbnd.dcx", r"chr"), (G / r"c4050_port\poc_mod\files\chr\c4050.anibnd.dcx", r"chr"),
           (P800 / r"chr\c5800.chrbnd.dcx", r"chr"),
           (G / r"goldfrey_port\poc_mod\files\chr\c4720.chrbnd.dcx", r"chr"), (G / r"goldfrey_port\poc_mod\files\chr\c4720.anibnd.dcx", r"chr")]
    for sd in ((G / r"c5800_snd_poc\mod_full\sound"), (G / r"goldfrey_port\poc_mod\files\sound")):
        own += [(f, "sound") for f in sd.glob("frpg_c*")]
    for src, sub in own:
        (out / sub).mkdir(exist_ok=True)
        shutil.copyfile(src, out / sub / src.name)
    if a.asylum_base is not None:
        print("== Asylum Demon (c2232 / m18_01)")
        args = ("--in", a.asylum_base, "--out", out, "--archive", a.asylum_archive,
                "--lua-source", a.asylum_lua_source)
        script = sc / "asylum" / "apply_stage.py"
        py(script, *args)
        py(script, *args, "--verify")
    shutil.rmtree(t)
    junk = [p for p in out.rglob("*") if p.is_file() and p.suffix.lower() in (".bak", ".log", ".tmp")]
    manifest = {str(p.relative_to(out)): {"bytes": p.stat().st_size, "sha256_12": sha(p.read_bytes())} for p in sorted(out.rglob("*")) if p.is_file()}
    (out.parent / "MANIFEST.json").write_text(json.dumps({"positions": pos, "files": manifest, "junk": [str(j) for j in junk]}, indent=1))
    print(f"\nDONE: {len(manifest)} files in {out}; junk={len(junk)}; MANIFEST.json written. Nothing copied to dist\\.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd")
    sp.add_parser("check")
    r = sp.add_parser("run")
    for k in ("c4050", "c5800", "c4720"):
        r.add_argument(f"--pos-{k}", type=float, nargs=3, metavar=("X", "Y", "Z"))
    r.add_argument("--out", type=Path, default=REPO / r"work\porty\chain\files")
    r.add_argument("--asylum-base", type=Path, help="DSR file root containing the active Asylum base files")
    r.add_argument("--asylum-archive", type=Path, help="Archived boss_asylum_test directory")
    r.add_argument("--asylum-lua-source", type=Path, help="Local 223200_battle.er_combos.lua")
    a = ap.parse_args()
    if a.cmd == "run":
        a.out = a.out.resolve()  # before SoulsFormats changes the process cwd
        asylum_paths = (a.asylum_base, a.asylum_archive, a.asylum_lua_source)
        if any(asylum_paths) and not all(asylum_paths):
            r.error("--asylum-base, --asylum-archive and --asylum-lua-source must be provided together")
        if all(asylum_paths):
            a.asylum_base, a.asylum_archive, a.asylum_lua_source = (p.resolve() for p in asylum_paths)
            if any(p.resolve().is_relative_to(a.out) for p in asylum_paths):
                r.error("--out must not contain Asylum inputs")
        return run(a)
    return check()


if __name__ == "__main__":
    raise SystemExit(main())
