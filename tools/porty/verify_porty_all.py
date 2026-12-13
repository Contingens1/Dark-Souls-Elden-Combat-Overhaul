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
from porty_m15 import PORTS  # noqa: E402

VAN = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED")
fails = 0


def chk(ok: bool, msg: str) -> None:
    global fails
    print(("PASS " if ok else "FAIL ") + msg)
    fails += 0 if ok else 1


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=Path, default=REPO / r"work\porty\stage\porty_all\files")
    st = ap.parse_args().stage.resolve()
    kai = (REPO / r"work\porty\stage\kaiden\files").resolve()
    sf = load_soulsformats()
    ensure_soulstruct()
    from soulstruct.base.ai.luainfo import LuaInfo  # type: ignore
    from soulstruct.containers import Binder  # type: ignore

    for rel in (r"map\MapStudio\m18_00_00_00.msb", r"script\m18_00_00_00.luabnd.dcx", r"chr\c4050.chrbnd.dcx", r"chr\c4050.anibnd.dcx"):
        chk(sha(st / rel) == sha(kai / rel), f"Kaiden file unchanged: {rel}")

    gp = read_binder(sf.BND3, str(st / r"param\GameParam\GameParam.parambnd.dcx"))
    _, npc = open_param(sf, gp, "NpcParam", "NpcParam")
    rows = {int(r.ID): row_cells(r) for r in npc.Rows}
    for rid, sp4 in ((405000, "7015"), (472000, "7010"), (580000, "7009"), (581000, "7011"), (316000, "7005")):
        chk(rid in rows and rows[rid]["spEffectID4"] == sp4, f"NpcParam {rid} present, spEffectID4 = {sp4} (got {rows.get(rid, {}).get('spEffectID4')})")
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
    _, atk = open_param(sf, gp, "AtkParam_Npc", "AtkParam")
    atk_rows = {int(r.ID): row_cells(r) for r in atk.Rows}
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
    for rel in (r"chr\c3160.chrbnd.dcx", r"chr\c3160.anibnd.dcx", r"chr\c3160.hkxpwv",
                r"sound\frpg_c3160.fev", r"sound\frpg_c3160.fsb", r"sound\frpg_c3160.itl",
                r"remo\scn100198.remobnd.dcx"):
        chk((st / rel).is_file(), f"c3160 asset present: {rel}")
    axe_rows = [rid for rid in range(472000, 472035) if rid in atk_rows
                and atk_rows[rid]["hit0_DmyPoly1"] == "300" and atk_rows[rid]["hit0_DmyPoly2"] == "301"]
    chk(len(axe_rows) == 29 and all(
        atk_rows[rid]["hit2_DmyPoly1"] == "300" and atk_rows[rid]["hit2_DmyPoly2"] == "15"
        and atk_rows[rid]["hit3_DmyPoly1"] == "-1" and atk_rows[rid]["hit3_DmyPoly2"] == "-1"
        for rid in axe_rows),
        f"c4720 axe hitboxes strictly on L_Axe (checked {len(axe_rows)} rows, no L_Hand/R_Hand dmy 1/2)")

    for port, s in PORTS.items():
        m = s["map"]
        v = read_file(sf.MSB1, str(VAN / rf"map\MapStudio\{m}.msb"))
        n = read_file(sf.MSB1, str(st / rf"map\MapStudio\{m}.msb"))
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
        c0v = next(x for x in ve.Events if int(x.ID) == 0)
        c0n = next(x for x in ne.Events if int(x.ID) == 0)
        exp_c0_delta = 3 if port == "c3160" else 1
        chk(c0n.Instructions.Count == c0v.Instructions.Count + exp_c0_delta,
            f"{m}: event 0 gained exactly {exp_c0_delta} instruction(s)")
        if ev and port == "c3160":
            ins_ = [(int(i.Bank), int(i.ID), bytes(i.ArgData)) for i in ev[0].Instructions]
            chk(ev[0].RestBehavior == sf.EMEVD.Event.RestBehaviorType.Restart and len(ins_) == 33,
                f"{m}: c3160 cutscene encounter 11010880 (RestartOnRest, 33 instructions)")
            chk(any(b == 2003 and i == 11 and struct.unpack_from("<ihh", d, 4) == (1010880, 0, 3160) for b, i, d in ins_)
                and any(b == 2003 and i == 12 and struct.unpack_from("<i", d)[0] == 1010880 for b, i, d in ins_),
                f"{m}: 11010880 shows boss health bar (3160) and calls HandleBossDefeat (1010880)")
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
            en_flags = [int(x) for x in s.get("enable_flags", [])]
            dis_ents = [int(x) for x in s.get("disable_entities", [])]
            trig_regs = ([int(s["region"])] if s.get("region") else []) + [int(r) for r in s.get("extra_trigger_regions", [])]
            has_trig = bool(s.get("hidden_until_trigger") and trig_regs)
            pref = [(2003, 2)] * len(en_flags) + [(2004, 5)] * len(dis_ents)
            trig_seq = ([(2004, 5)] + [(3, 2)] * len(trig_regs) + [(0, 0), (2004, 5)]) if has_trig else []
            exp_seq = pref + [(1003, 1), (2004, 5), (2004, 4), (1000, 4)] + trig_seq + [(4, 0), (2003, 2)]
            off = len(pref)
            chk([(b, i) for b, i, _ in ins_] == exp_seq,
                f"{m}: field enemy event = prefix({len(pref)}) + skip/disable/death/end + trigger({len(trig_seq)}) + wait dead/set flag")
            if len(ins_) == len(exp_seq):
                got_flags = [struct.unpack_from("<i", ins_[k][2])[0] for k in range(len(en_flags))]
                got_dis = [struct.unpack_from("<i", ins_[len(en_flags) + k][2])[0] for k in range(len(dis_ents))]
                chk(got_flags == en_flags and got_dis == dis_ents,
                    f"{m}: field enemy enable_flags {en_flags} and disable_entities {dis_ents}")
                if has_trig:
                    t_off = off + 4
                    got_regs = [struct.unpack_from("<i", ins_[t_off + 1 + k][2], 8)[0] for k in range(len(trig_regs))]
                    chk(got_regs == trig_regs, f"{m}: field enemy trigger regions {trig_regs}")
                dead_off = off + 4 + len(trig_seq)
                chk(struct.unpack_from("<i", ins_[off][2], 4)[0] == s["flag_defeated"]
                    and struct.unpack_from("<i", ins_[dead_off + 1][2])[0] == s["flag_defeated"]
                    and struct.unpack_from("<i", ins_[dead_off][2], 4)[0] == s["entity"],
                    f"{m}: defeated flag {s['flag_defeated']} and entity {s['entity']}")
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
    print(f"\nRESULT: {'ALL_CHECKS_PASSED' if not fails else str(fails) + ' FAIL'}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
