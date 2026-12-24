"""Builds the complete `porty_er` stage: Kaiden (m18, unchanged) + Godfrey in Anor Londo (m15_01) + Devonia in Sen's Fortress (m15_00)
+ Ordovis as a field enemy in Darkroot Garden (m12_00) + Dragonslayer Armour on the Undead Parish bridge (m10_01)
+ Firesage in place of the Demon Firesage (m14_01).

  python -B tools\\porty\\build_porty_all.py [--out work\\porty\\stage\\porty_all\\files]

Reads only (gemini\\, dist\\bossy_nightreign\\files_bosses_param, files_c5370_p2, vanilla DSR); writes only under --out; nothing is
copied to dist\\ (the wcielenie is a separate, explicit step). Order of every shared file = scal_wszystko.py's chain, minus the
m18 spawn of Devonia / Godfrey (they stand on m15 maps now):

  GameParam : files_bosses_param -> Kaiden -> Devonia rows -> vfx phase 2 -> Godfrey -> stomp -> efekty -> Ordovis -> c3160 -> balans -> Stray
  sfx       : vanilla copy -> vfx phase 2 -> Godfrey -> efekty -> Ordovis -> c3160 (lightning FFX/TPF/FLVER)
  Ordovis   : tools\\porty\\ordovis\\build_ordovis.py on the chain's GameParam + CommonEffects (chr from codex\\ordovis\\v3);
              only chr\\c5810.*, sound\\frpg_c5810.*, GameParam and CommonEffects are taken (its Kiln test spawn is not)
  c3160     : tools\\porty\\c3160\\apply_c3160_{gameparam,sfxbnd}.py on the chain's GameParam + CommonEffects;
              chr\\c3160.* and sound\\frpg_c3160.* copied from gemini\\c3160_port\\poc_mod\\files
  c3910     : tools\\porty\\c3910\\apply_c3910.py: rows after balans (they carry their final values), effects last in CommonEffects;
              chr, remo\\scn140199 and the m14_01 msb / emevd / luabnd as whole files (no other port uses that map)
  m12_00    : msb (Ordovis, no trigger), luabnd (goal 581000), emevd (stays dead after the kill)
  m10_01    : msb (Dragonslayer Armour on Hellkite bridge), luabnd (goal 316000), emevd (suppresses Drake + stays dead)
  chr/sound : own files; c5800.anibnd = snd poc + vfx TAE events
  m18       : Kaiden stage, untouched (msb, luabnd)
  m15_01    : msb (Godfrey + start region), luabnd (goal 472000), emevd (boss event)
  m15_00    : msb (Devonia + start region), luabnd (goal 580000), emevd (boss event);
              + ladder o5402 (trimmed from the game's file at build time), its part and RegisterLadder (apply_drabina.py)
  luabnd    : apply_goal_constants.py on m18 / m15_01 / m15_00 (defines each boss's GOAL_* constant)
  msg       : NPC_name FMG entries for the boss bar in every language; Ring of the Crucible texts
  ring      : apply_ring.py: GameParam rows, event\\common.emevd, menu\\menu_0.tpf + menu.drb (icon)
  miracle   : apply_cud.py on top of the ring step: GameParam rows, two effects in CommonEffects, menu icon, texts
  m18_01    : Asylum Demon (tools\\porty\\asylum): luabnd (battle AI 223200), c2232.anibnd (archived attacks + dust
              events retargeted), FRPG_SfxBnd_m18_01 (four scaled dust clones, FFX 200009237-200009240)
              Stray Demon: mixed battle AI 223000 in the same binder, c2230.anibnd and matching GameParam rows
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scal_wszystko as sw  # noqa: E402
from porty_common import REPO  # noqa: E402
from apply_drabina import LADDER  # noqa: E402
from porty_m15 import PORTS  # noqa: E402

VAN = sw.VAN_DIR
ASYLUM_ARCHIVE = Path(r"G:\Projekty\archiwum\ds1-elden-port\dist\mods\boss_asylum_test")
ASYLUM_LUA = REPO / r"work\boss_ai\223200_battle.er_combos.lua"
SF_DIR = REPO / r"work\scratch\sf\pub"
WITCHY = REPO.parent / r"toolsy\WitchyBND-3.0.1.0-win-x64\WitchyBND.exe"
ORDOVIS_CHR = REPO / r"codex\ordovis\v3\poc_mod\files"  # converted c5810 model + clips (gemini\ordovis\HANDOFF.md, --reuse-character)
# v6 = the player-tested v5 + the five bridge hollows burned in cut0010 (build_bridge_v6.py next to it)
BRIDGE_REMO = REPO / r"codex\hellkite-bridge-camera\poc_bridge_cutscene_v6\remo\scn100198.remobnd.dcx"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=REPO / r"work\porty\stage\porty_all\files")
    ap.add_argument("--no-balans", action="store_true")
    ap.add_argument("--stray-clips", type=Path, default=REPO / "codex/stray-demon/phase2/clips")
    a = ap.parse_args()
    out = a.out.resolve()
    kaiden = (REPO / r"work\porty\stage\kaiden\files").resolve()
    if not kaiden.is_dir():
        print("Kaiden stage missing: run tools\\porty\\build_kaiden_stage.py first")
        return 2
    shutil.rmtree(out, ignore_errors=True)
    t = out.parent / "_steps"
    shutil.rmtree(t, ignore_errors=True)
    t.mkdir(parents=True)
    shutil.copytree(kaiden, out)  # m18 msb / luabnd and the chr of Kaiden stay exactly as merged

    sc, gv, gg, G, BOSS = sw.HERE, sw.G / "c5800_vfx_poc" / "scripts", sw.G / "goldfrey_port" / "scripts", sw.G, sw.BOSS
    P800 = G / r"c5800_port\poc_mod\files"
    py = sw.py

    print("== GameParam")
    py(sc / "apply_kaiden_gameparam.py", "--in", BOSS / r"files_bosses_param\param\GameParam\GameParam.parambnd.dcx", "--out", t / "gp1.dcx")
    py(sc / "apply_rows_gameparam.py", "--in", t / "gp1.dcx", "--out", t / "gp2.dcx", "--src", P800 / r"param\GameParam\GameParam.parambnd.dcx",
       "--table", "NpcParam=NpcParam:580000-580000", "--table", "NpcThinkParam=NpcThinkParam:580000-580000",
       "--table", "AtkParam_Npc=AtkParam:580000-580015", "--table", "BehaviorParam=BehaviorParam:258000100-258000500")
    py(gv / "apply_gameparam.py", "--in", t / "gp2.dcx", "--out", t / "gp3.dcx", "--phase", 2, "--wave-hops", 5)
    py(gg / "apply_goldfrey_gameparam.py", "--in", t / "gp3.dcx", "--out", t / "gp4.dcx")
    py(sc / "apply_stomp_gameparam.py", "--in", t / "gp4.dcx", "--out", t / "gp5.dcx")
    py(sc / "apply_efekty_gameparam.py", "--in", t / "gp5.dcx", "--out", t / "gp6.dcx")

    print("== sfx")
    py(gv / "apply_sfxbnd.py", "--in", sw.VAN_SFX, "--out", t / "s1.dcx", "--assets-dir", G / r"c5800_vfx_poc\work\m5", "--phase", 2)
    py(gg / "apply_goldfrey_sfxbnd.py", "--in", t / "s1.dcx", "--out", t / "s2.dcx")
    so = out / r"sfx\FRPG_SfxBnd_CommonEffects.ffxbnd.dcx"
    so.parent.mkdir(parents=True, exist_ok=True)
    py(sc / "apply_efekty_sfxbnd.py", "--in", t / "s2.dcx", "--out", so, "--assets-dir", G / r"efekty\assets\sfx")

    print("== chr / sound")
    anibnd_in = G / r"c5800_snd_poc\mod_full\chr\c5800.anibnd.dcx"
    if sw.CLIP_STEP is not None:
        py(sw.CLIP_STEP, "--in", anibnd_in, "--out", t / "a1.dcx")
        anibnd_in = t / "a1.dcx"
    py(gv / "apply_anibnd_tae.py", "--in", anibnd_in, "--out", t / "a2.dcx", "--phase", 2, "--rumble-id", 103)
    py(sc / "apply_stomp_tae.py", "--boss", "c5800", "--in", t / "a2.dcx", "--out", t / "a3.dcx")
    py(sc / "apply_efekty_tae.py", "--boss", "c5800", "--in", t / "a3.dcx", "--out", out / r"chr\c5800.anibnd.dcx")
    py(sc / "apply_stomp_tae.py", "--boss", "c4720", "--in", G / r"goldfrey_port\poc_mod\files\chr\c4720.anibnd.dcx",
       "--out", t / "g1.dcx")
    py(sc / "apply_efekty_tae.py", "--boss", "c4720", "--in", t / "g1.dcx", "--out", out / r"chr\c4720.anibnd.dcx")
    own = [(P800 / r"chr\c5800.chrbnd.dcx", "chr"),
           (G / r"goldfrey_port\poc_mod\files\chr\c4720.chrbnd.dcx", "chr")]
    efekty_snd = G / r"efekty\assets\sound"
    snd_dirs = (efekty_snd,) if efekty_snd.is_dir() else ((G / r"c5800_snd_poc\mod_full\sound"), (G / r"goldfrey_port\poc_mod\files\sound"))
    for sd in snd_dirs:
        own += [(f, "sound") for f in sd.glob("frpg_c*")]
    for src, sub in own:
        (out / sub).mkdir(exist_ok=True)
        shutil.copyfile(src, out / sub / src.name)

    print("== Ordovis (c5810): rows, effects, chr and sound on top of the chain (its Kiln test spawn is not taken)")
    oin, oout = t / "ordovis_in", t / "ordovis_out"
    for rel, src in ((r"param\GameParam\GameParam.parambnd.dcx", t / "gp6.dcx"), (r"sfx\FRPG_SfxBnd_CommonEffects.ffxbnd.dcx", so)):
        (oin / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, oin / rel)
    py(sc / "ordovis" / "build_ordovis.py", "--in", oin, "--out", oout, "--work", t / "ordovis_work", "--reuse-character", ORDOVIS_CHR)
    ofiles = oout / "files"
    shutil.copyfile(ofiles / r"param\GameParam\GameParam.parambnd.dcx", t / "gp7.dcx")
    shutil.copyfile(ofiles / r"sfx\FRPG_SfxBnd_CommonEffects.ffxbnd.dcx", so)
    for sub, pat in (("chr", "c5810.*"), ("sound", "frpg_c5810.*")):
        got = sorted((ofiles / sub).glob(pat))
        if not got:
            raise SystemExit(f"Ordovis: no {sub}\\{pat} in {ofiles}")
        for f in got:
            if (out / sub / f.name).exists():
                raise SystemExit(f"Ordovis: {sub}\\{f.name} already provided by another port")
            shutil.copyfile(f, out / sub / f.name)

    print("== Dragonslayer Armour (c3160 / m10_01): GameParam, CommonEffects, chr and sound")
    py(sc / "c3160" / "apply_c3160_gameparam.py", "--in", t / "gp7.dcx", "--out", t / "gp8.dcx")
    py(sc / "c3160" / "apply_c3160_sfxbnd.py", "--in", so, "--out", so, "--assets-dir", G / r"c3160_vfx\work")
    c3160_files = G / r"c3160_port\poc_mod\files"
    for sub, pat in (("chr", "c3160.*"), ("sound", "frpg_c3160.*")):
        got = sorted((c3160_files / sub).glob(pat))
        if not got:
            raise SystemExit(f"c3160: no {sub}\\{pat} in {c3160_files}")
        for f in got:
            if (out / sub / f.name).exists():
                raise SystemExit(f"c3160: {sub}\\{f.name} already provided by another port")
            (out / sub).mkdir(exist_ok=True)
            shutil.copyfile(f, out / sub / f.name)

    print("== balans (area scaling, souls, poise of every port)")
    gpo = out / r"param\GameParam\GameParam.parambnd.dcx"
    if a.no_balans:
        shutil.copyfile(t / "gp8.dcx", gpo)
    else:
        py(sc / "apply_balans.py", "--in", t / "gp8.dcx", "--out", gpo, "--src", t / "gp8.dcx",
           "--souls-c4720", 30000, "--souls-c5800", 15000, "--souls-c3160", 8000)

    print("== Ring of the Crucible (Ordovis's reward): rows, no-stacking event, icon")
    ring = sc / "apply_ring.py"
    py(ring, "gameparam", "--in", gpo, "--out", gpo)
    py(ring, "event", "--in", VAN / r"event\common.emevd.dcx", "--out", out / r"event\common.emevd.dcx")
    py(ring, "atlas", "--in", VAN / r"menu\menu_0.tpf.dcx", "--out", out / r"menu\menu_0.tpf.dcx")
    py(ring, "menu", "--in", VAN / r"menu\menu.drb.dcx", "--out", out / r"menu\menu.drb.dcx")

    print("== Crucible Tremor (Devonia's reward): rows, effects derived from her wave and charge, icon")
    cud = sc / "apply_cud.py"
    py(cud, "gameparam", "--in", gpo, "--out", gpo)
    py(cud, "sfx", "--in", so, "--out", so, "--work", t / "cud_ffx")
    py(cud, "atlas", "--in", out / r"menu\menu_0.tpf.dcx", "--drb", VAN / r"menu\menu.drb.dcx", "--out", out / r"menu\menu_0.tpf.dcx")
    py(cud, "menu", "--in", out / r"menu\menu.drb.dcx", "--out", out / r"menu\menu.drb.dcx")

    print("== Firesage (c3910 / m14_01): rows, effects, chr, cutscene scn140199 and the map files")
    fire = sc / "c3910" / "apply_c3910.py"
    py(fire, "gameparam", "--in", gpo, "--out", gpo)
    if not a.no_balans:
        py(fire, "balance", "--in", gpo, "--out", gpo)
    py(fire, "sfx", "--in", so, "--out", so)
    py(fire, "files", "--out", out)

    print("== port maps (m15_01, m15_00, m12_00, m10_01)")
    for port, s in PORTS.items():
        m = s["map"]
        ms = s.get("msb", m)  # Darkroot: the game loads m12_00_00_01.msb
        for sub, name, tool, vname in (("map\\MapStudio", f"{ms}.msb", "apply_portmsb.py", f"map\\MapStudio\\{ms}.msb"),
                                       ("script", f"{m}.luabnd.dcx", "apply_portai.py", f"script\\{m}.luabnd.dcx"),
                                       ("event", f"{m}.emevd.dcx", "apply_portevent.py", f"event\\{m}.emevd.dcx")):
            dst = out / sub / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            extra = ("--lua", REPO / s["lua_src"]) if tool == "apply_portai.py" else ()
            py(sc / tool, "--port", port, *extra, "--in", VAN / vname, "--out", dst)
    print("== ladder (m15_00): trimmed Sen's ladder o5402 + part + RegisterLadder (after the port's MSB / event steps)")
    lmsb = out / "map" / "MapStudio" / f"{LADDER['map']}.msb"
    levd = out / "event" / f"{LADDER['map']}.emevd.dcx"
    py(sc / "make_drabina_model.py", "--out", out)
    py(sc / "apply_drabina.py", "--kind", "msb", "--in", lmsb, "--out", lmsb)
    py(sc / "apply_drabina.py", "--kind", "event", "--in", levd, "--out", levd)

    print("== Dragonslayer Armour bridge cutscene (m10_01 / scn100198)")
    m10_msb = out / r"map\MapStudio\m10_01_00_00.msb"
    m10_ev = out / r"event\m10_01_00_00.emevd.dcx"
    py(sc / "c3160" / "apply_c3160_bridge_cutscene.py",
       "--msb-in", m10_msb, "--msb-out", m10_msb,
       "--emevd-in", m10_ev, "--emevd-out", m10_ev)
    if not BRIDGE_REMO.is_file():
        raise SystemExit(f"c3160 bridge cutscene missing: {BRIDGE_REMO}")
    remo_dst = out / r"remo\scn100198.remobnd.dcx"
    if remo_dst.exists():
        raise SystemExit(f"c3160: {remo_dst.name} already provided by another port")
    remo_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(BRIDGE_REMO, remo_dst)
    print("== goal constants (GOAL_* of every boss script, DZIENNIK W-67)")
    for m in ("m18_00_00_00", "m14_01_00_00", *(s["map"] for s in PORTS.values())):
        lb = out / "script" / f"{m}.luabnd.dcx"
        py(sc / "apply_goal_constants.py", "--in", lb, "--out", lb)
    print("== msg (boss bar names)")
    py(sc / "apply_portnames.py", "--out", out)
    for f in sorted((out / "msg").glob("*/item.msgbnd.dcx")):
        py(sc / "apply_ring.py", "msg", "--lang", f.parent.name, "--in", f, "--out", f)
        py(sc / "apply_cud.py", "msg", "--lang", f.parent.name, "--in", f, "--out", f)

    print("== Asylum Demon (c2232 / m18_01): stage 1 AI + archived attacks, then the accepted dust (25% / 40%)")
    # Inputs outside the repo / git-ignored: the archived boss_asylum_test mod and the local ER-combo battle lua.
    # No other package provides chr\c2232.anibnd, script\m18_01 or sfx\m18_01, so vanilla is the base (codex\asylum-demon\HANDOFF.md).
    asy, st1, dust = sc / "asylum", t / "asylum_stage", t / "asylum_dust"
    stage_args = ("--in", VAN, "--archive", ASYLUM_ARCHIVE, "--lua-source", ASYLUM_LUA, "--sf-dir", SF_DIR)
    py(asy / "apply_stage.py", *stage_args, "--out", st1)
    py(asy / "apply_stage.py", *stage_args, "--out", st1, "--verify")
    py(asy / "lower_sweep_dust.py", "--normal-combat", "--in", st1 / r"chr\c2232.anibnd.dcx", "--out", dust,
       "--sfx", VAN / r"sfx\FRPG_SfxBnd_m18_01.ffxbnd.dcx", "--sf-dir", SF_DIR, "--witchy", WITCHY)
    for src, sub in ((st1 / r"script\m18_01_00_00.luabnd.dcx", "script"), (dust / r"chr\c2232.anibnd.dcx", "chr"),
                     (dust / r"sfx\FRPG_SfxBnd_m18_01.ffxbnd.dcx", "sfx")):
        if (out / sub / src.name).exists():
            raise SystemExit(f"Asylum: {sub}\\{src.name} already provided by another port")
        shutil.copyfile(src, out / sub / src.name)

    print("== Stray Demon (c2230 / m18_01): mixed battle, Avatar attacks and GameParam")
    py(sc / "stray" / "apply_release.py", "--in", out, "--out", out,
       "--stray-anim", BOSS / "files_c2230_night/chr/c2230.anibnd.dcx",
       "--clips", a.stray_clips.resolve(), "--sf-dir", SF_DIR)

    shutil.rmtree(t)
    junk = [p for p in out.rglob("*") if p.is_file() and p.suffix.lower() in (".bak", ".log", ".tmp")]
    manifest = {str(p.relative_to(out)): {"bytes": p.stat().st_size, "sha256_12": sw.sha(p.read_bytes())} for p in sorted(out.rglob("*")) if p.is_file()}
    (out.parent / "MANIFEST.json").write_text(json.dumps({"files": manifest, "junk": [str(j) for j in junk]}, indent=1))
    print(f"\nDONE: {len(manifest)} files in {out}; junk={len(junk)}; nothing copied to dist\\.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
