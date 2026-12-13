"""Idempotent steps for the Ring of the Crucible (spec: RING in porty_m15.py). Every step is --in file -> --out file.

  gameparam : EquipParamAccessory row (Wolf Ring as template), two SpEffects (the ring, the no-stacking cancel),
              ItemLotParam row for the one-time reward. Aborts if one of the ids holds something else.
  msg       : name / summary / description in an item.msgbnd (--lang POLISH takes the Polish text)
  atlas     : paints into the empty area of the Icon40 atlas in menu\\menu_0.tpf.dcx: the item icon (ring_icon.py)
              and the HUD status icon "slower stamina recovery" (the game's three green up arrows, EquIcon_5001 in
              menu_3.tpf next to --in, flipped and turned red)
  menu      : adds the two sprites to menu.drb
  event     : common.emevd watcher: while BOTH this ring and the Wolf Ring are worn, a -20 poise effect makes the
              total +80 instead of +100; the stamina penalty stays. The Wolf Ring's rows are not touched. The game
              checks a worn ring the same way for the Covenant of Artorias (m16_00 11605397, "IF Character Has SpEffect").

The reward itself is part of Ordovis's event (apply_portevent.py).

  python -B tools\\porty\\apply_ring.py gameparam --in <GameParam> --out <GameParam>
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import load_soulsformats, open_param, read_binder, read_file, row_cells, to_memory  # noqa: E402
from porty_m15 import RING  # noqa: E402
from sfbridge import net_bytes  # noqa: E402

PLAYER = 10000
CAT_ACCESSORY = 0x20000000
NAME_FMGS, SUMMARY_FMGS, DESC_FMGS = (13, 113), (23, 112), (27, 109)
ICON_TEXTURE = "Icon40"
ICON_TEXTURE_INDEX = 1          # index of Icon40 in the menu.drb texture list
ICON_SPRITE_TEMPLATE = 4035     # Wolf Ring
REGEN_UP_RECT = (86, 1, 80, 80)  # vanilla EquIcon_5001 in the Icon50 atlas (menu_3.tpf)


def param_rows() -> list[tuple[str, str, int, int, dict]]:
    """(param, paramdef, new id, template id, {field: value})."""
    r = RING
    return [
        ("EquipParamAccessory", "EquipParamAccessory", r["accessory"], r["wolf_accessory"],
         {"refId": r["speffect"], "iconId": r["icon"], "sortId": r["sort_id"], "sellValue": 1000}),
        ("SpEffectParam", "SpEffect", r["speffect"], r["wolf_speffect"],
         {"changeSuperArmorPoint": r["poise"], "staminaRecoverChangeSpeed": r["stamina_regen"], "iconId": r["hud_icon"]}),
        ("SpEffectParam", "SpEffect", r["speffect_cancel"], r["wolf_speffect"],
         {"changeSuperArmorPoint": r["combined_poise"] - r["poise"] - r["wolf_poise"], "iconId": -1}),
        ("ItemLotParam", "ItemLotParam", r["lot"], r["lot_template"],
         {"lotItemId01": r["accessory"], "lotItemCategory01": CAT_ACCESSORY, "lotItemBasePoint01": 100,
          "lotItemNum01": 1, "enableLuck01": 0, "getItemFlagId": r["flag"]}),
    ]


def _set(row, field: str, value) -> None:
    import System  # type: ignore
    cell = next(c for c in row.Cells if str(c.Def.InternalName) == field)
    conv = {"s8": System.SByte, "u8": System.Byte, "s16": System.Int16, "u16": System.UInt16,
            "s32": System.Int32, "u32": System.UInt32, "f32": System.Single, "dummy8": System.Byte}
    t = str(cell.Def.DisplayType).lower()
    if t not in conv:
        raise TypeError(f"{field}: unsupported type {t}")
    cell.Value = conv[t](value)


def _write(obj, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    obj.Write(str(tmp))
    tmp.replace(out)


def step_gameparam(sf, a) -> dict:
    bnd = read_binder(sf.BND3, str(a.in_path))
    rep, tables = {}, {}
    for pname, dname, rid, template, fields in param_rows():
        if pname not in tables:
            tables[pname] = open_param(sf, bnd, pname, dname)
        _, p = tables[pname]
        by_id = {int(x.ID): x for x in p.Rows}
        wanted = sf.PARAM.Row(by_id[template])
        wanted.ID = rid
        wanted.Name = ""
        for f, v in fields.items():
            _set(wanted, f, v)
        if rid in by_id:
            if row_cells(by_id[rid]) != row_cells(wanted):
                raise SystemExit(f"ERROR (collision): {pname} {rid} exists with different content")
            rep[f"{pname}:{rid}"] = "already present"
            continue
        pos = next((i for i, x in enumerate(p.Rows) if int(x.ID) > rid), p.Rows.Count)
        p.Rows.Insert(pos, wanted)
        rep[f"{pname}:{rid}"] = fields
    for f, p in tables.values():
        f.Bytes = to_memory(p.Write())
    _write(bnd, a.out_path)
    return rep


def step_msg(sf, a) -> dict:
    k = 1 if a.lang == "POLISH" else 0
    texts = {i: RING[key][k] for ids, key in ((NAME_FMGS, "name"), (SUMMARY_FMGS, "summary"), (DESC_FMGS, "description")) for i in ids}
    bnd = read_binder(sf.BND3, str(a.in_path))
    rid, done = RING["accessory"], set()
    for f in bnd.Files:
        if int(f.ID) not in texts:
            continue
        fmg = read_file(sf.FMG, f.Bytes)
        have = {int(e.ID): e for e in fmg.Entries}
        if rid in have:
            have[rid].Text = texts[int(f.ID)]
        else:
            fmg.Entries.Add(sf.FMG.Entry(rid, texts[int(f.ID)]))
        f.Bytes = to_memory(fmg.Write())
        done.add(int(f.ID))
    if done != set(texts):
        raise SystemExit(f"item.msgbnd: accessory FMGs missing: {sorted(set(texts) - done)}")
    _write(bnd, a.out_path)
    return {"lang": a.lang, "id": rid, "fmgs": sorted(done)}


def _texture(sf, tpf_path: Path, name: str):
    tpf = read_file(sf.TPF, str(tpf_path))
    return tpf, next(t for t in tpf.Textures if str(t.Name) == name)


def regen_down_icon(sf, menu_dir: Path):
    """The game's "faster stamina recovery" icon upside down, green turned into red."""
    from bc3 import Dds
    x, y, w, h = REGEN_UP_RECT
    _, tex = _texture(sf, menu_dir / "menu_3.tpf.dcx", "Icon50")
    img = Dds(bytes(tex.Bytes.ToArray())).read(x, y, x + w, y + h)[::-1].copy()
    r, g, b = img[..., 0].copy(), img[..., 1].copy(), img[..., 2].copy()
    img[..., 0], img[..., 1], img[..., 2] = g * 1.45, r * 0.45, b * 0.40
    img[..., :3] = img[..., :3].clip(0, 255)
    return img


def _paint(dds, rect, img) -> None:
    import numpy as np
    x, y, w, h = rect
    if img.shape[:2] != (h, w):
        raise SystemExit(f"icon size does not match rect {rect}")
    pre = img.copy()
    pre[..., :3] *= pre[..., 3:] / 255          # average mips with premultiplied alpha
    for mip in range(min(dds.mips, 5)):
        f = 1 << mip
        mw, mh = w // f, h // f
        small = pre[:mh * f, :mw * f].reshape(mh, f, mw, f, 4).mean((1, 3))
        alpha = small[..., 3:]
        small[..., :3] = np.clip(small[..., :3] * 255 / np.maximum(alpha, 1), 0, 255)
        old = dds.read(x // f, y // f, x // f + mw, y // f + mh, mip)
        # the area must be empty (or already hold this icon): never paint over somebody's art
        if mip == 0 and old[..., 3].max() > 8 and np.abs(old[..., 3] - small[..., 3]).mean() > 8:
            raise SystemExit(f"atlas area {rect} is not empty")
        dds.write(x // f, y // f, small, mip)


def step_atlas(sf, a) -> dict:
    from bc3 import Dds
    from ring_icon import render
    tpf, tex = _texture(sf, a.in_path, ICON_TEXTURE)
    dds = Dds(bytes(tex.Bytes.ToArray()))
    _paint(dds, RING["icon_rect"], render())
    _paint(dds, RING["hud_rect"], regen_down_icon(sf, a.in_path.parent))
    tex.Bytes = to_memory(net_bytes(bytes(dds.data)))
    _write(tpf, a.out_path)
    return {"texture": ICON_TEXTURE, "item": RING["icon_rect"], "hud": RING["hud_rect"]}


def step_menu(sf, a) -> dict:
    game = sf.DRB.DRBVersion.DarkSoulsRemastered
    drb = sf.DRB.Read(str(a.in_path), game)
    if str(drb.Textures[ICON_TEXTURE_INDEX].Name) != ICON_TEXTURE:
        raise SystemExit(f"menu.drb: texture {ICON_TEXTURE_INDEX} is not {ICON_TEXTURE}")
    icons = next(d for d in drb.Dlgs if d.Name == "Icon").Dlgos
    wanted = ((RING["icon"], ICON_SPRITE_TEMPLATE, RING["icon_rect"]), (RING["hud_icon"], 5001, RING["hud_rect"]))
    for icon_id, template, (x, y, w, h) in wanted:
        name = f"EquIcon_{icon_id}"
        for o in [o for o in icons if o.Name == name]:
            icons.Remove(o)
        src = next(o for o in icons if o.Name == f"EquIcon_{template}")
        shape = sf.DRB.Shape.Sprite()
        for prop in src.Shape.GetType().GetProperties():
            if prop.CanWrite:
                setattr(shape, prop.Name, getattr(src.Shape, prop.Name))
        shape.TextureIndex = ICON_TEXTURE_INDEX
        shape.TexLeftEdge, shape.TexTopEdge, shape.TexRightEdge, shape.TexBottomEdge = x, y, x + w, y + h
        new = sf.DRB.Dlgo(name, shape)
        new.Control = src.Control
        icons.Insert(icons.IndexOf(src) + 1, new)
    a.out_path.parent.mkdir(parents=True, exist_ok=True)
    a.out_path.write_bytes(bytes(drb.Write()))
    chk = sf.DRB.Read(str(a.out_path), game)
    have = {o.Name: o.Shape for d in chk.Dlgs if d.Name == "Icon" for o in d.Dlgos}
    for icon_id, _, (x, y, _w, _h) in wanted:
        s = have[f"EquIcon_{icon_id}"]
        assert (int(s.TexLeftEdge), int(s.TexTopEdge), int(s.TextureIndex)) == (x, y, ICON_TEXTURE_INDEX)
    return {"sprites": [f"EquIcon_{i}" for i, _, _ in wanted]}


def build_event(sf):
    r = RING
    ev = sf.EMEVD.Event(r["common_event"], sf.EMEVD.Event.RestBehaviorType.Default)

    def add(bank, iid, fmt, *args):
        ev.Instructions.Add(sf.EMEVD.Instruction(bank, iid, net_bytes(struct.pack(fmt, *args))))

    def wears(group, speffect, should):
        add(4, 5, "<bxxxiiBxxx", group, PLAYER, speffect, should)                 # IF Character Has SpEffect

    add(2000, 2, "<Bxxx", 0)                                                      # no network sync (as m16 11605397)
    add(2004, 21, "<ii", PLAYER, r["speffect_cancel"])                            # clean start
    wears(1, r["speffect"], 1)                                                    # AND: both rings
    wears(1, r["wolf_speffect"], 1)
    add(0, 0, "<bBbx", 0, 1, 1)
    add(2004, 8, "<ii", PLAYER, r["speffect_cancel"])
    wears(-1, r["speffect"], 0)                                                   # OR: one of them taken off
    wears(-1, r["wolf_speffect"], 0)
    add(0, 0, "<bBbx", 0, 1, -1)
    add(1000, 4, "<Bxxx", 1)                                                      # restart (clears the cancel first)
    return ev


def step_event(sf, a) -> dict:
    eid = RING["common_event"]
    em = read_file(sf.EMEVD, str(a.in_path))
    for e in list(em.Events):
        if int(e.ID) == eid:
            em.Events.Remove(e)
    ctor = next(e for e in em.Events if int(e.ID) == 0)
    for x in list(ctor.Instructions):
        if int(x.Bank) == 2000 and int(x.ID) == 0 and struct.unpack_from("<iI", bytes(x.ArgData))[1] == eid:
            ctor.Instructions.Remove(x)
    em.Events.Add(build_event(sf))
    first = next(i for i, x in enumerate(ctor.Instructions) if int(x.Bank) == 2000 and int(x.ID) == 0)
    ctor.Instructions.Insert(first, sf.EMEVD.Instruction(2000, 0, net_bytes(struct.pack("<iIi", 0, eid, 0))))
    _write(em, a.out_path)
    chk = read_file(sf.EMEVD, str(a.out_path))
    assert sum(int(e.ID) == eid for e in chk.Events) == 1
    return {"event": eid, "events_total": chk.Events.Count}


STEPS = {"gameparam": step_gameparam, "msg": step_msg, "atlas": step_atlas, "menu": step_menu, "event": step_event}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=sorted(STEPS))
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--lang", default="ENGLISH", help="msg step: language folder name")
    ap.add_argument("--sf-dir", type=Path, default=None)
    a = ap.parse_args()
    a.in_path, a.out_path = a.in_path.resolve(), a.out_path.resolve()
    sf = load_soulsformats(str(a.sf_dir.resolve()) if a.sf_dir else None)
    print(json.dumps({a.step: STEPS[a.step](sf, a)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
