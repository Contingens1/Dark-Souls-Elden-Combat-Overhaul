"""Read-only verification of the stage built by build_porty_all.py (nothing is written).

  python -B tools\\porty\\verify_porty_all.py [--stage work\\porty\\stage\\porty_all\\files]
Prints PASS/FAIL lines; rc 1 if any FAIL.
"""
from __future__ import annotations

import argparse
import hashlib
import struct
PLAYER = 10000
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import REPO, ensure_soulstruct, load_soulsformats, open_param, read_binder, read_file, row_cells  # noqa: E402
from apply_balans import ATK_FIELDS  # noqa: E402
from apply_drabina import LADDER  # noqa: E402
from porty_m15 import MIRACLE, PORTS, RING  # noqa: E402

VAN = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED")
fails = 0


def chk(ok: bool, msg: str) -> None:
    global fails
    print(("PASS " if ok else "FAIL ") + msg)
    fails += 0 if ok else 1


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


def check_ladder(sf, st: Path) -> None:
    lm = LADDER["map"]
    msb = read_file(sf.MSB1, str(st / rf"map\MapStudio\{lm}.msb"))
    parts = [x for x in msb.Parts.Objects if str(x.Name) == LADDER["part"]]
    chk(len(parts) == 1 and str(parts[0].ModelName) == LADDER["model"] and int(parts[0].EntityID) == LADDER["entity"]
        and all(abs(float(getattr(parts[0].Position, k)) - LADDER["pos"][i]) < 0.01 for i, k in enumerate("XYZ")),
        f"{lm}: one ladder part {LADDER['part']}, entity {LADDER['entity']}, in place")
    chk(any(str(x.Name) == LADDER["model"] for x in msb.Models.Objects), f"{lm}: ladder model entry in the MSB")
    ev0 = next(x for x in read_file(sf.EMEVD, str(st / rf"event\{lm}.emevd.dcx")).Events if int(x.ID) == 0)
    regs = [struct.unpack("<iii", bytes(i.ArgData)) for i in ev0.Instructions if (int(i.Bank), int(i.ID)) == (2009, 0)]
    chk(regs.count((LADDER["flag_start"], LADDER["flag_stop"], LADDER["entity"])) == 1, f"{lm}: RegisterLadder once")
    ob = st / LADDER["objbnd"]
    chk(ob.is_file(), f"{lm}: trimmed ladder model present")
    if ob.is_file():
        b = read_binder(sf.BND3, str(ob))
        flver = read_file(sf.FLVER2, next(f for f in b.Files if str(f.Name).lower().endswith(".flver")).Bytes)
        dm = {int(x.ReferenceID): float(x.Position.Y) for x in flver.Dummies}
        chk(abs(dm.get(191, -1) - 0.032) < 0.002 and abs(dm.get(192, -1) - 3.452) < 0.01,
            f"{lm}: climb ends on the two floors (191 = {dm.get(191)}, 192 = {dm.get(192)})")


def check_firesage(sf, st: Path, gp) -> None:
    import ntpath
    from apply_goal_constants import SCRIPTS
    from c3910.apply_c3910 import GAMEPARAM, LUABND, SCENE_FILES, TABLES, balanced, base_file, manifest, sfx_entries

    m, files = "m14_01_00_00", manifest()["files"]
    chk(all(hashlib.sha256((st / rel).read_bytes()).hexdigest() == files["scene/" + rel]["sha256"] for rel in SCENE_FILES),
        "c3910: chr, cutscene, msb and emevd identical to the reviewed export")
    src = read_binder(sf.BND3, str(base_file(GAMEPARAM)))
    van = read_binder(sf.BND3, str(VAN / GAMEPARAM))
    ok, n = True, 0
    for pname, dname, lo, hi in TABLES:
        got, want, old = ({int(r.ID): row_cells(r) for r in open_param(sf, g, pname, dname)[1].Rows if lo <= int(r.ID) <= hi} for g in (gp, src, van))
        if pname == "AtkParam_Npc":  # the package's values with the accepted balance factor
            want = {i: {f: str(balanced(i, f, int(v))) if f in ATK_FIELDS else v for f, v in c.items()} for i, c in want.items()}
        ok &= bool(want) and got == want and not old
        n += len(want)
    chk(ok, f"c3910: {n} GameParam rows as in the tested package with the balance factor, none of their IDs used by the game")
    b = read_binder(sf.BND3, str(st / r"sfx\FRPG_SfxBnd_CommonEffects.ffxbnd.dcx"))
    have = {int(f.ID): (ntpath.basename(str(f.Name)).lower(), bytes(f.Bytes.ToArray())) for f in b.Files}
    b.Dispose()
    chk(all(have.get(i) == (ntpath.basename(name).lower(), data) for i, name, _, data in sfx_entries()), "c3910: 20 effect entries present")

    v, x = (read_file(sf.MSB1, str(r / rf"map\MapStudio\{m}.msb")) for r in (VAN, st))
    vn, xn = ({str(p.Name) for p in q.Parts.GetEntries()} for q in (v, x))
    chk(vn - xn == {"c2231_0000"} and xn - vn == {"c3910_0000"}, f"{m}: only the Demon Firesage replaced")
    boss = next(p for p in x.Parts.Enemies if str(p.Name) == "c3910_0000")
    chk((int(boss.EntityID), int(boss.NPCParamID), int(boss.ThinkParamID)) == (1410400, 391010, 391010), f"{m}: boss entity / npc / think")
    key = lambda e: (int(e.RestBehavior), [(int(i.Bank), int(i.ID), bytes(i.ArgData)) for i in e.Instructions])  # noqa: E731
    ve, xe = ({int(e.ID): key(e) for e in read_file(sf.EMEVD, str(r / rf"event\{m}.emevd.dcx")).Events} for r in (VAN, st))
    chk(ve.keys() == xe.keys() and [i for i in ve if ve[i] != xe[i]] == [11415342], f"{m}: only the intro event 11415342 changed")
    vl, xl = ({ntpath.basename(str(f.Name)).lower(): bytes(f.Bytes.ToArray()) for f in read_binder(sf.BND3, str(r / LUABND)).Files} for r in (VAN, st))
    chk(xl.keys() - vl.keys() == {"391000_battle.lua"} and not vl.keys() - xl.keys()
        and {k for k in vl if vl[k] != xl[k]} <= {f"{m}.luagnl", f"{m}.luainfo"} and "c3910" in SCRIPTS,
        f"{m}: 391000_battle.lua added, the other scripts untouched")


def check_ring(sf, st: Path, gp) -> None:
    r = RING

    def table(g, pname, dname):
        return {int(x.ID): row_cells(x) for x in open_param(sf, g, pname, dname)[1].Rows}

    van = read_binder(sf.BND3, str(VAN / r"param\GameParam\GameParam.parambnd.dcx"))
    acc, spe, lot = table(gp, "EquipParamAccessory", "EquipParamAccessory"), table(gp, "SpEffectParam", "SpEffect"), table(gp, "ItemLotParam", "ItemLotParam")
    chk(acc[r["accessory"]]["refId"] == str(r["speffect"]) and acc[r["accessory"]]["iconId"] == str(r["icon"]), "ring: accessory row")
    chk(spe[r["speffect"]]["changeSuperArmorPoint"] == "60" and spe[r["speffect"]]["staminaRecoverChangeSpeed"] == "-5", "ring: +60 poise, -5 stamina regen")
    chk(spe[r["speffect_cancel"]]["changeSuperArmorPoint"] == "-20" and spe[r["speffect_cancel"]]["staminaRecoverChangeSpeed"] == "0", "ring: both rings = +80 (cancel effect -20 poise only)")
    chk(acc[146] == table(van, "EquipParamAccessory", "EquipParamAccessory")[146]
        and spe[r["wolf_speffect"]] == table(van, "SpEffectParam", "SpEffect")[r["wolf_speffect"]], "ring: Wolf Ring rows identical to vanilla")
    chk(lot[r["lot"]]["lotItemId01"] == str(r["accessory"]) and lot[r["lot"]]["getItemFlagId"] == str(r["flag"])
        and r["lot"] - 1 not in lot and r["lot"] + 1 not in lot, "ring: item lot, no neighbouring lot ids")
    ce = read_file(sf.EMEVD, str(st / r"event\common.emevd.dcx"))
    ve = read_file(sf.EMEVD, str(VAN / r"event\common.emevd.dcx"))
    chk(ce.Events.Count == ve.Events.Count + 1 and any(int(e.ID) == r["common_event"] for e in ce.Events), "ring: one new common event")
    for lang, k in (("ENGLISH", 0), ("POLISH", 1)):
        b = read_binder(sf.BND3, str(st / rf"msg\{lang}\item.msgbnd.dcx"))
        txt = {int(f.ID): {int(e.ID): str(e.Text) for e in read_file(sf.FMG, f.Bytes).Entries} for f in b.Files if int(f.ID) in (13, 23, 27, 109, 112, 113)}
        chk(all(txt[i].get(r["accessory"]) == r[key][k] for ids, key in (((13, 113), "name"), ((23, 112), "summary"), ((27, 109), "description")) for i in ids)
            and all(146 in t for t in txt.values()), f"ring: {lang} texts")
    drb = sf.DRB.Read(str(st / r"menu\menu.drb.dcx"), sf.DRB.DRBVersion.DarkSoulsRemastered)
    chk(any(o.Name == f"EquIcon_{r['icon']}" for d in drb.Dlgs if d.Name == "Icon" for o in d.Dlgos), "ring: icon sprite in menu.drb")
    chk((st / r"menu\menu_0.tpf.dcx").exists(), "ring: icon atlas present")
    chk(spe[r["speffect"]]["iconId"] == str(r["hud_icon"])
        and any(o.Name == f"EquIcon_{r['hud_icon']}" for d in drb.Dlgs if d.Name == "Icon" for o in d.Dlgos), "ring: HUD icon of the stamina penalty")


def check_miracle(sf, st: Path, gp) -> None:
    import ntpath
    m = MIRACLE

    def table(g, pname, dname):
        return {int(x.ID): row_cells(x) for x in open_param(sf, g, pname, dname)[1].Rows}

    van = read_binder(sf.BND3, str(VAN / r"param\GameParam\GameParam.parambnd.dcx"))
    mag, goods = table(gp, "Magic", "MagicParam"), table(gp, "EquipParamGoods", "EquipParamGoods")
    bul, atk, lot = table(gp, "Bullet", "BulletParam"), table(gp, "AtkParam_Pc", "AtkParam"), table(gp, "ItemLotParam", "ItemLotParam")
    row = mag[m["magic"]]
    chk(row["refId"] == str(m["bullet"]) and row["refType"] == mag[m["magic_template"]]["refType"] == "16"
        and row["requirementFaith"] == str(m["faith"]) and row["maxQuantity"] == str(m["uses"]), "miracle: Magic row (Gravelord casting motion, faith, uses)")
    chk(goods[m["magic"]]["magicId"] == str(m["magic"]) and goods[m["magic"]]["compTrophySedId"] == "-1", "miracle: scroll item, not part of the miracle achievement")
    chk(bul[m["bullet"]]["atkId_Bullet"] == str(m["atk"]) and bul[m["bullet"]]["FollowType"] == "2"
        and atk[m["atk"]]["atkMag"] == str(m["damage_magic"]), "miracle: wave bullet at the caster's feet + damage row")
    chk(lot[m["lot"]]["lotItemId01"] == str(m["magic"]) and lot[m["lot"]]["getItemFlagId"] == str(m["flag"])
        and m["lot"] + 1 not in lot, "miracle: item lot")
    shop, mtrl = table(gp, "ShopLineupParam", "ShopLineupParam"), table(gp, "EquipMtrlSetParam", "EquipMtrlSetParam")
    attune = {mtrl[int(r["mtrlId"])]["materialId01"] for r in shop.values() if r["shopType"] == "2" and r["equipType"] == "4"}
    spells = {str(i) for i, r in goods.items() if r["goodsType"] == "5"}
    chk(str(m["magic"]) in spells and spells <= attune and shop[m["shop"]]["equipId"] == str(m["magic"]),
        "miracle: every spell scroll (the new one too) is on the bonfire attunement list")
    vm, vb, va = table(van, "Magic", "MagicParam"), table(van, "Bullet", "BulletParam"), table(van, "AtkParam_Pc", "AtkParam")
    chk(all(mag[i] == vm[i] for i in (5100, 5110, 5310)) and all(bul[i] == vb[i] for i in (6400, 6410, 6500, 6510, m["bullet_template"]))
        and all(atk[i] == va[i] for i in (12000, m["atk_template"])), "miracle: Gravelord Dances and Wrath of the Gods rows identical to vanilla")
    b = read_binder(sf.BND3, str(st / r"sfx\FRPG_SfxBnd_CommonEffects.ffxbnd.dcx"))
    names = {ntpath.basename(str(f.Name)).lower(): int(f.ID) for f in b.Files}
    chk(names.get(f"f{m['wave_ffx']}.ffx") == m["wave_binder_id"] and names.get(f"f00{m['cast_ffx']}.ffx") == m["cast_binder_id"]
        and "f200000004.ffx" in names and "f200000002.ffx" in names, "miracle: new effects present, Devonia's kept")
    # the second half of the hand glow lives in the main mod's player anibnd (apply_cud.py tae), not in the stage
    ab = read_binder(sf.BND3, str(REPO / r"dist\mods\c0000_er_engine\files\chr\c0000.anibnd.dcx"))
    tae = read_file(sf.TAE, next(f.Bytes for f in ab.Files if ntpath.basename(str(f.Name)).lower() == "a00.tae"))
    kinds = {int(x.ID): [struct.unpack_from("<i", bytes(e.GetParameterBytes(False)))[0] for e in x.Events if int(e.Type) == 114]
             for x in tae.Animations if int(x.ID) in m["release_clips"]}
    chk(all(m["release_type"] in kinds.get(c, []) for c in m["release_clips"])
        and names.get(f"f00{m['release_ffx']}.ffx") == m["release_binder_id"] and not {"f0020145.ffx", "f0020146.ffx"} & set(names),
        "miracle: hand glow through the release clips, nothing added to the Gravelord Dances (run apply_cud.py tae if FAIL)")
    for lang, k in (("ENGLISH", 0), ("POLISH", 1)):
        tb =read_binder(sf.BND3, str(st / rf"msg\{lang}\item.msgbnd.dcx"))
        txt = {int(f.ID): {int(e.ID): str(e.Text) for e in read_file(sf.FMG, f.Bytes).Entries} for f in tb.Files if int(f.ID) in (10, 14, 29)}
        chk(all(txt[i].get(m["magic"]) == m["text"][key][k] for i, key in ((10, "item_name"), (14, "name"), (29, "description"))), f"miracle: {lang} texts")
    drb = sf.DRB.Read(str(st / r"menu\menu.drb.dcx"), sf.DRB.DRBVersion.DarkSoulsRemastered)
    icons = {str(o.Name) for d in drb.Dlgs if d.Name == "Icon" for o in d.Dlgos}
    chk({f"EquIcon_{m['icon']}", f"EquIcon_{RING['icon']}"} <= icons, "miracle: icon sprite in menu.drb (next to the ring's)")
    s = PORTS["c5800"]
    ev = read_file(sf.EMEVD, str(st / rf"event\{s['map']}.emevd.dcx"))
    mine = next(e for e in ev.Events if int(e.ID) == s["event_base"])
    lots = [struct.unpack("<i", bytes(i.ArgData))[0] for i in mine.Instructions if (int(i.Bank), int(i.ID)) == (2003, 4)]
    chk(lots == [m["lot"]] * 2 and s["reward_flag"] == m["flag"], "miracle: Devonia's event awards it after the kill and on a later load")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=Path, default=REPO / r"work\porty\stage\porty_all\files")
    st = ap.parse_args().stage.resolve()
    kai = (REPO / r"work\porty\stage\kaiden\files").resolve()
    sf = load_soulsformats()
    ensure_soulstruct()
    from soulstruct.base.ai.luainfo import LuaInfo  # type: ignore
    from soulstruct.containers import Binder  # type: ignore

    for rel in (r"map\MapStudio\m18_00_00_00.msb", r"chr\c4050.chrbnd.dcx", r"chr\c4050.anibnd.dcx"):
        chk(sha(st / rel) == sha(kai / rel), f"Kaiden file unchanged: {rel}")
    # The chain adds GOAL_Kaiden405000_Battle to his script (apply_goal_constants.py): the code must be the fixed source, the
    # debug info may differ (it holds the build path); every other entry stays as in the Kaiden stage.
    from apply_goal_constants import SCRIPTS as GOAL_SCRIPTS, compile_lua, decompile_lua, fixed_source
    rel = r"script\m18_00_00_00.luabnd.dcx"
    got, base = ({str(e.name).lower(): bytes(e.data) for e in Binder.from_path(p / rel).entries} for p in (st, kai))
    lua, src_path = GOAL_SCRIPTS["c4050"]
    want = compile_lua(fixed_source(lua, src_path.read_text(encoding="utf-8"))[1], lua, x64=True)
    chk(set(got) == set(base) and all(got[k] == base[k] for k in base if k != lua)
        and decompile_lua(got[lua], lua) == decompile_lua(want, lua), f"Kaiden script = the stage + its goal constant: {rel}")

    gp = read_binder(sf.BND3, str(st / r"param\GameParam\GameParam.parambnd.dcx"))
    _, npc = open_param(sf, gp, "NpcParam", "NpcParam")
    rows = {int(r.ID): row_cells(r) for r in npc.Rows}
    for rid, sp4 in ((405000, "7015"), (472000, "7010"), (580000, "7009"), (581000, "7011"), (316000, "7005")):
        chk(rid in rows and rows[rid]["spEffectID4"] == sp4, f"NpcParam {rid} present, spEffectID4 = {sp4} (got {rows.get(rid, {}).get('spEffectID4')})")
    chk([rows[405000][f] for f in ("hp", "def_phys", "def_mag", "def_fire", "def_thunder")] == ["650", "85", "64", "60", "64"],
        "Kaiden 405000: hp 650 and the hollow soldier's defences (balance accepted 2026-12-24)")
    chk(rows[472000]["hp"] == "1100" and rows[580000]["hp"] == "520", "hp of the ports as in the source (1100 / 520)")
    chk(rows[472000]["superArmorDurability"] == "300" and rows[580000]["superArmorDurability"] == "280"
        and rows[580000]["spEffectID0"] == "5333" and rows[580000]["spEffectID1"] == "5360"
        and float(rows[580000]["turnVellocity"]) == 160.0,
        "poise & turn updated (Godfrey 300, Devonia 280 + boss SA 5333/5360 + turnVellocity 160)")
    chk(rows[472000]["itemLotId_1"] == "-1" and rows[580000]["itemLotId_1"] == "-1", "no loot (itemLotId_1 = -1)")
    chk(rows.get(581000, {}).get("hp") == "520" and rows.get(581000, {}).get("getSoul") == "2000"
        and rows.get(581000, {}).get("itemLotId_1") == "-1", "Ordovis 581000: hp 520 before the area effect, 2000 souls, no loot")
    chk(rows.get(316000, {}).get("hp") == "600" and rows.get(316000, {}).get("getSoul") == "8000"
        and rows.get(316000, {}).get("itemLotId_1") == "-1"
        and rows.get(316000, {}).get("superArmorDurability") == "300"
        and rows.get(316000, {}).get("spEffectID0") == "5335"
        and rows.get(316000, {}).get("spEffectID1") == "5360"
        and rows.get(316000, {}).get("spEffectID2") == "-1"
        and float(rows.get(316000, {}).get("turnVellocity", 0)) == 140.0,
        "Dragonslayer Armour 316000: hp 600, 8000 souls, no loot, poise 300 (5335/5360), turnVellocity 140")
    _, thr = open_param(sf, gp, "ThrowParam", "ThrowParam")
    thr_rows = {int(r.ID): row_cells(r) for r in thr.Rows}
    chk(all(thr_rows.get(rid, {}).get("DefChrId") == "5810" and thr_rows.get(rid, {}).get("defAnimId") == "2510"
            for rid in (25810, 125810)) and not any(r.get("DefChrId") == "5810" and r.get("defAnimId") == "2500"
                                                     for r in thr_rows.values()),
        "Ordovis riposte rows 25810 / 125810 (DefChrId 5810, victim 2510) survive the chain; no backstab row, as in ER")
    chk(all(thr_rows.get(rid, {}).get("DefChrId") == "4050" and thr_rows.get(rid, {}).get("defAnimId") == anim
            for rid, anim in ((14050, "2500"), (114050, "2500"), (24050, "2510"), (124050, "2510"))),
        "Kaiden backstab 14050 / 114050 and riposte 24050 / 124050 rows (DefChrId 4050) survive the chain")
    _, atk = open_param(sf, gp, "AtkParam_Npc", "AtkParam")
    atk_rows = {int(r.ID): row_cells(r) for r in atk.Rows}
    chk(atk_rows[405000]["atkPhys"] == "278" and atk_rows[405014]["atkPhys"] == "382", "Kaiden's attacks x1.5 (405000: 185 -> 278, 405014: 255 -> 382)")
    chk(all(rid in atk_rows for rid in range(316000, 316012)), "c3160: all 12 v1 AtkParam_Npc rows (316000..316011) present")
    _, thk = open_param(sf, gp, "NpcThinkParam", "NpcThinkParam")
    thk_rows = {int(r.ID): row_cells(r) for r in thk.Rows}
    chk(thk_rows.get(316000, {}).get("eye_dist") == "40"
        and thk_rows.get(316000, {}).get("nose_dist") == "35"
        and thk_rows.get(316000, {}).get("BattleStartDist") == "35"
        and float(thk_rows.get(316000, {}).get("outDist", 0)) == 32.0,
        "c3160 NpcThinkParam 316000: clean bridge aggro (eye_dist=40, nose_dist=35, BattleStartDist=35, outDist=32)")
    _, bul = open_param(sf, gp, "Bullet", "BulletParam")
    bul_ids = {int(r.ID) for r in bul.Rows}
    chk(all(bid in bul_ids for bid in (316001, 316002, 316003, 316004)), "c3160: all 4 VFX impact Bullets (316001..316004) present")
    sfx_bnd = read_binder(sf.BND3, str(st / r"sfx\FRPG_SfxBnd_CommonEffects.ffxbnd.dcx"))
    sfx_ids = [int(f.ID) for f in sfx_bnd.Files]
    c3160_sfx_req = (1351, 1352, 1353, 1354, 1355, 1356, 100342, 100343, 100344, 100345, 200095)
    chk(sfx_ids == sorted(sfx_ids) and all(i in set(sfx_ids) for i in c3160_sfx_req),
        "c3160: CommonEffects sorted and all 11 lightning VFX entries present (incl. 1356 cutscene bolt)")
    sfx_bnd.Dispose()
    for rel in (r"chr\c3160.chrbnd.dcx", r"chr\c3160.anibnd.dcx",
                r"sound\frpg_c3160.fev", r"sound\frpg_c3160.fsb", r"sound\frpg_c3160.itl",
                r"remo\scn100198.remobnd.dcx"):
        chk((st / rel).is_file(), f"c3160 asset present: {rel}")
    cb = read_binder(sf.BND3, str(st / r"chr\c3160.chrbnd.dcx"))
    got = {str(f.Name).split("\\")[-1].lower() for f in cb.Files}
    cb.Dispose()
    chk({"c3160.flver", "c3160.tpf", "c3160.hkx", "c3160.hkxpwv"} <= got, "c3160 chrbnd holds model, textures, ragdoll and hkxpwv")
    axe_rows = [rid for rid in range(472000, 472035) if rid in atk_rows
                and atk_rows[rid]["hit0_DmyPoly1"] == "300" and atk_rows[rid]["hit0_DmyPoly2"] == "301"]
    chk(len(axe_rows) == 29 and all(
        atk_rows[rid]["hit2_DmyPoly1"] == "300" and atk_rows[rid]["hit2_DmyPoly2"] == "15"
        and atk_rows[rid]["hit3_DmyPoly1"] == "-1" and atk_rows[rid]["hit3_DmyPoly2"] == "-1"
        for rid in axe_rows),
        f"c4720 axe hitboxes strictly on L_Axe (checked {len(axe_rows)} rows, no L_Hand/R_Hand dmy 1/2)")

    for port, s in PORTS.items():
        m = s["map"]
        ms = s.get("msb", m)  # Darkroot: the game loads m12_00_00_01.msb
        v = read_file(sf.MSB1, str(VAN / rf"map\MapStudio\{ms}.msb"))
        n = read_file(sf.MSB1, str(st / rf"map\MapStudio\{ms}.msb"))
        e = [x for x in n.Parts.Enemies if str(x.Name) == f"{port}_0000"]
        chk(len(e) == 1 and n.Parts.Enemies.Count == v.Parts.Enemies.Count + 1, f"{m}: exactly one new enemy {port}_0000")
        if e:
            e = e[0]
            chk(int(e.EntityID) == s["entity"] and int(e.NPCParamID) == s["npc"] and str(e.CollisionName) == s.get("msb_park_collision", s["collision"]), f"{m}: entity / npc / collision")
            exp_pos = s.get("msb_park_pos", s["pos"])
            chk(abs(float(e.Position.X) - exp_pos[0]) < 0.01 and abs(float(e.Position.Y) - exp_pos[1]) < 0.01 and abs(float(e.Position.Z) - exp_pos[2]) < 0.01, f"{m}: position {exp_pos}")
        chk(any(str(x.Name) == port for x in n.Models.Enemies), f"{m}: model {port} registered")
        exp_regs = (1 if "region" in s else 0) + (1 if s.get("spawn_region") else 0) + len(s.get("walls", []))
        chk(len(list(n.Regions.GetEntries())) == len(list(v.Regions.GetEntries())) + exp_regs, f"{m}: new regions = trigger + spawn + one per wall light")
        if s.get("spawn_region"):
            sr = [x for x in n.Regions.GetEntries() if str(x.Name) == f"{port}_spawn"]
            chk(len(sr) == 1 and int(sr[0].EntityID) == int(s["spawn_region"]) and abs(float(sr[0].Position.X) - s["pos"][0]) < 0.01, f"{m}: spawn region {s['spawn_region']} at {s['pos']}")
        chk(n.Parts.Collisions.Count == v.Parts.Collisions.Count and len(list(n.Events.GetEntries())) == len(list(v.Events.GetEntries())) + len(s.get("walls", [])), f"{m}: collisions unchanged, events + one SFX per wall")
        if port == "c3160":
            by_eid = {int(x.EntityID): str(x.Name) for x in n.Parts.Enemies if int(x.EntityID) > 0}
            exp_hollows = {1010882 + idx: f"c2550_{i:04d}" for idx, i in enumerate(range(11, 16))}
            chk(all(by_eid.get(eid) == name for eid, name in exp_hollows.items()),
                f"{m}: five bridge hollows tagged with EntityIDs 1010882..1010886")

        ve = read_file(sf.EMEVD, str(VAN / rf"event\{m}.emevd.dcx"))
        ne = read_file(sf.EMEVD, str(st / rf"event\{m}.emevd.dcx"))
        ev = [x for x in ne.Events if int(x.ID) == s["event_base"]]
        chk(len(ev) == 1 and ne.Events.Count == ve.Events.Count + 1, f"{m}: one new event {s['event_base']}")
        if ev:
            chk(int(ev[0].RestBehavior) == 1, f"{m}: event {s['event_base']} RestBehavior = Restart (stays dead after a bonfire rest)")
        c0v = next(x for x in ve.Events if int(x.ID) == 0)
        c0n = next(x for x in ne.Events if int(x.ID) == 0)
        # the port's init line + RegisterLadder / + the two bridge reload-suppression lines (c3160)
        extra = 1 + (1 if m == LADDER["map"] else 0) + (2 if port == "c3160" else 0)
        chk(c0n.Instructions.Count == c0v.Instructions.Count + extra, f"{m}: event 0 gained exactly {extra} line(s)")
        if ev and port == "c3160":
            ins_ = [(int(i.Bank), int(i.ID), bytes(i.ArgData)) for i in ev[0].Instructions]
            chk(ev[0].RestBehavior == sf.EMEVD.Event.RestBehaviorType.Restart and len(ins_) == 41,
                f"{m}: c3160 cutscene encounter 11010880 (RestartOnRest, 41 instructions)")
            chk(any(b == 2003 and i == 11 and struct.unpack_from("<ihh", d, 4) == (1010880, 0, 3160) for b, i, d in ins_)
                and any(b == 2003 and i == 12 and struct.unpack_from("<i", d)[0] == 1010880 for b, i, d in ins_),
                f"{m}: 11010880 shows boss health bar (3160) and calls HandleBossDefeat (1010880)")
            rew = [struct.unpack_from("<i", d)[0] for b, i, d in ins_ if (b, i) == (2003, 4)]
            chk(rew == [34310000] * 2, f"{m}: Drake Sword lot 34310000 after the kill and on a later load (got {rew})")
            _, lots = open_param(sf, gp, "ItemLotParam", "ItemLotParam")
            lot = next(row_cells(r) for r in lots.Rows if int(r.ID) == 34310000)
            chk(lot["lotItemId01"] == "211000" and lot["getItemFlagId"] == "51010980", f"{m}: lot 34310000 is the one-time Drake Sword")
            ev_flight = next(x for x in ne.Events if int(x.ID) == 11010791)
            ev_after = next(x for x in ne.Events if int(x.ID) == 11010780)
            f_ins = [(int(i.Bank), int(i.ID), bytes(i.ArgData)) for i in ev_flight.Instructions]
            a_ins = [(int(i.Bank), int(i.ID), bytes(i.ArgData)) for i in ev_after.Instructions]
            chk(any(b == 2002 and i == 3 and struct.unpack_from("<i", d)[0] == 100198 for b, i, d in f_ins)
                and any(b == 2003 and i == 2 and struct.unpack_from("<iB", d) == (11010896, 1) for b, i, d in f_ins)
                and any(b == 2003 and i == 2 and struct.unpack_from("<iB", d) == (11010900, 1) for b, i, d in f_ins),
                f"{m}: 11010791 plays REMO 100198 and sets 11010900 + 11010896")
            chk(any(b == 3 and i == 0 and struct.unpack_from("<i", d, 4)[0] == 11010896 for b, i, d in a_ins),
                f"{m}: 11010780 accepts cutscene completion flag 11010896")
        elif ev and s.get("field_enemy"):
            ins_ = [(int(i.Bank), int(i.ID), bytes(i.ArgData)) for i in ev[0].Instructions]
            rew = [(1003, 1), (1001, 0), (2003, 4), (2003, 2)] if s.get("reward_lot") else []
            want = [(1003, 1), (2004, 5), (2004, 4), *rew, (1000, 4), (4, 0), (2003, 2), *rew]
            chk([(b, i) for b, i, _ in ins_] == want, f"{m}: field enemy event = stays dead + one-time reward (no trigger, no bar)")
            dead = [(i, a) for b, i, a in ins_ if b == 4]
            chk(struct.unpack_from("<i", ins_[0][2], 4)[0] == s["flag_defeated"] and len(dead) == 1
                and struct.unpack_from("<i", dead[0][1], 4)[0] == s["entity"], f"{m}: defeated flag {s['flag_defeated']} and entity {s['entity']}")
            if rew:
                lots = [struct.unpack("<i", a)[0] for b, i, a in ins_ if (b, i) == (2003, 4)]
                chk(lots == [s["reward_lot"]] * 2, f"{m}: reward lot {s['reward_lot']} after the kill and on a later load")
        elif ev:
            def find(bank, iid):
                return [bytes(i.ArgData) for i in ev[0].Instructions if int(i.Bank) == bank and int(i.ID) == iid]
            skip = find(1003, 1)[0]
            area = find(3, 2)[0]
            bar = find(2003, 11)[0]
            chk(struct.unpack_from("<i", skip, 4)[0] == s["flag_defeated"], f"{m}: defeated flag in the skip line")
            chk(struct.unpack_from("<i", area, 4)[0] == 10000 and struct.unpack_from("<i", area, 8)[0] == s["region"], f"{m}: player / trigger region")
            chk(struct.unpack_from("<ihh", bar, 4) == (s["entity"], 0, s["name_id"]), f"{m}: boss bar entity + name id")
            flags = [struct.unpack_from("<i", x, 4)[0] for x in find(3, 0)]
            chk((flags == [s["bonfire_flag"]]) if s.get("bonfire_flag") else (flags == []), f"{m}: bonfire condition {'present' if s.get('bonfire_flag') else 'absent'}")
            en = [(struct.unpack_from("<i", x)[0], x[4]) for x in find(2004, 5)]
            for e2 in s.get("suppress_entities", []):
                chk((e2, 0) in en and (e2, 1) in en, f"{m}: suppressed entity {e2} disabled at start and enabled after the victory")
            walls = s.get("walls", [])
            on = [struct.unpack_from("<i", x)[0] for x in find(2006, 2)]
            chk(on == [w["sfx_entity"] for w in walls], f"{m}: light wall SFX spawned by the event ({len(walls)})")
            chk(len(find(2005, 3)) == 3 * len(walls), f"{m}: wall objects switched off, on, off ({3 * len(walls)} toggles)")
            exp_waits = [float(s[k]) for k in ("appear_delay", "ai_delay") if s.get(k)]
            if not exp_waits and s.get("spawn_delay"):
                exp_waits = [float(s["spawn_delay"])]
            if exp_waits:
                got_waits = [round(struct.unpack("<f", x)[0], 3) for x in find(1001, 0)]
                chk(got_waits == [round(w, 3) for w in exp_waits], f"{m}: waits {exp_waits} s (got {got_waits})")
            if s.get("spawn_region"):
                warps = [struct.unpack_from("<iBxxxiii", x) for x in find(2004, 40)]
                chk(warps == [(s["entity"], 1, int(s["spawn_region"]), -1, PLAYER)], f"{m}: WarpCharacterAndCopyFloor to spawn region {s['spawn_region']}")
        for i, w in enumerate(s.get("walls", [])):
            chk(any(str(x.Name) == f"{port}_wall{i}" and int(x.EntityID) == w["obj_entity"] for x in n.Parts.Objects), f"{m}: wall object in MSB")
            chk(any(str(x.Name) == f"{port}_wallsfx{i}" and int(x.EntityID) == w["sfx_entity"] for x in n.Events.SFX), f"{m}: wall SFX event in MSB")

        lb = Binder.from_path(st / rf"script\{m}.luabnd.dcx")
        lv = Binder.from_path(VAN / rf"script\{m}.luabnd.dcx")
        chk(any(x.name.lower() == s["lua"] for x in lb.entries) and len(lb.entries) == len(lv.entries) + 1, f"{m}: {s['lua']} added, nothing else")
        info = lb.find_entry_by_id(1000001).to_binary_file(LuaInfo)
        chk(any(int(g.goal_id) == s["goal_id"] and g.goal_name == s["goal_name"] for g in info.goals), f"{m}: LuaInfo goal {s['goal_id']}")

    for lang in ("ENGLISH", "POLISH"):
        b = read_binder(sf.BND3, str(st / rf"msg\{lang}\item.msgbnd.dcx"))
        ok = True
        vb = read_binder(sf.BND3, str(VAN / rf"msg\{lang}\item.msgbnd.dcx"))
        van = {int(f.ID): {int(x.ID): str(x.Text) for x in read_file(sf.FMG, f.Bytes).Entries} for f in vb.Files}
        for f in b.Files:
            if int(f.ID) in (18, 119):
                ids = {int(x.ID): str(x.Text) for x in read_file(sf.FMG, f.Bytes).Entries}
                key = "name_text_pl" if lang == "POLISH" else "name_text"
                ok &= (ids.get(4720) == PORTS["c4720"][key]
                       and ids.get(5800) == PORTS["c5800"][key]
                       and ids.get(3160) == PORTS["c3160"][key]
                       and all(ids.get(k) == v for k, v in van[int(f.ID)].items()))
        chk(ok, f"msg {lang}: names added, Gwyn's untouched")
    check_ladder(sf, st)
    check_firesage(sf, st, gp)
    check_ring(sf, st, gp)
    check_miracle(sf, st, gp)
    print(f"\nRESULT: {'ALL_CHECKS_PASSED' if not fails else str(fails) + ' FAIL'}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
