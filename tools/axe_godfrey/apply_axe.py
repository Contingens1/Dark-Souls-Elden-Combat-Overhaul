"""apply_axe.py STEP --in FILE --out FILE : idempotent steps that add the Axe of Godfrey (axe_spec.py). A step stops if one of its ids holds something else.
  gameparam : EquipParamWeapon, BehaviorParam_PC + AtkParam_Pc (own copies of the Greataxe's blows), ItemLotParam
  msg       : names +0..+5, type line, description in item.msgbnd (--lang POLISH takes the Polish text)
  atlas     : paints the icon (--icon PNG from icon.py) into the empty cell of Icon40 in menu\\menu_0.tpf.dcx
  menu      : adds the sprite to menu.drb
  event     : m15_01 emevd: Godfrey's event (apply_portevent.py) with the one-time reward; saves with Godfrey already dead get it on load
  labevent  : common.emevd, test pack only: axe + twinkling titanite at once
"""
import argparse, json, struct, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / "porty")]
import apply_portevent as PE
import apply_ring as AR
from apply_ring import _set, _write
from porty_common import load_soulsformats, open_param, read_binder, read_file, row_cells, to_memory
from sfbridge import net_bytes
import axe_spec as X


def put(sf, p, rid, template, fields, rep, name):
    """Insert a copy of `template` with `fields` as row rid; the same row already there = fine, anything else = stop."""
    by = {int(x.ID): x for x in p.Rows}; w = sf.PARAM.Row(by[template]); w.ID = rid; w.Name = ""
    for f, v in fields.items(): _set(w, f, v)
    if rid in by:
        if row_cells(by[rid]) != row_cells(w): raise SystemExit(f"ERROR (collision): {name} {rid} exists with different content")
        rep[name] = rep.get(name, 0); return
    p.Rows.Insert(next((i for i, x in enumerate(p.Rows) if int(x.ID) > rid), p.Rows.Count), w); rep[name] = rep.get(name, 0) + 1


def step_gameparam(sf, a):
    bnd = read_binder(sf.BND3, str(a.in_path)); rep = {}
    T = {n: open_param(sf, bnd, n, dn) for n, dn in (("EquipParamWeapon", "EquipParamWeapon"), ("BehaviorParam_PC", "BehaviorParam"), ("AtkParam_Pc", "AtkParam"), ("ItemLotParam", "ItemLotParam"))}
    W, B, A, L = (T[n][1] for n in T)
    used = {int(r["equipModelId"].Value) for r in W.Rows if int(r.ID) != X.WEAPON and int(r["equipModelCategory"].Value) == 7}
    if X.MODEL in used: raise SystemExit(f"ERROR (collision): model {X.MODEL} is used by another weapon")
    put(sf, W, X.WEAPON, X.WEAPON_TEMPLATE, X.FIELDS, rep, "EquipParamWeapon")
    lo, step = 100000000 + X.VARIATION_TEMPLATE * 1000, (X.VARIATION - X.VARIATION_TEMPLATE) * 1000
    for i, ref in [(int(r.ID), int(r["refId"].Value)) for r in B.Rows if lo <= int(r.ID) < lo + 1000]:
        put(sf, B, i + step, i, {"variationId": X.VARIATION, "refId": ref + step}, rep, "BehaviorParam_PC")
    for i, d1, d2 in [(int(r.ID), int(r["hit0_DmyPoly1"].Value), int(r["hit0_DmyPoly2"].Value)) for r in A.Rows if X.VARIATION_TEMPLATE * 1000 <= int(r.ID) < X.VARIATION_TEMPLATE * 1000 + 1000]:
        put(sf, A, i + step, i, {"hit0_Radius": X.HEAD_RADIUS} if (d1, d2) == (100, 130) else {}, rep, "AtkParam_Pc")
    if X.LOT + 1 in {int(r.ID) for r in L.Rows}: raise SystemExit(f"ERROR: ItemLotParam {X.LOT + 1} would be awarded together with {X.LOT}")
    lot = lambda item, cat, n, flag: {"lotItemId01": item, "lotItemCategory01": cat, "lotItemBasePoint01": 100, "lotItemNum01": n, "enableLuck01": 0, "getItemFlagId": flag}
    put(sf, L, X.LOT, X.LOT_TEMPLATE, lot(X.WEAPON, 0, 1, X.FLAG), rep, "ItemLotParam")
    if a.lab:
        put(sf, L, X.LAB_LOTS[0], X.LOT_TEMPLATE, lot(X.WEAPON, 0, 1, -1), rep, "ItemLotParam"); put(sf, L, X.LAB_LOTS[1], X.LOT_TEMPLATE, lot(X.TWINKLING, 0x40000000, X.TWINKLING_COUNT, -1), rep, "ItemLotParam")
    ids = {int(r.ID) for r in A.Rows}; miss = [int(r.ID) for r in B.Rows if int(r["variationId"].Value) == X.VARIATION and int(r["refId"].Value) not in ids]
    if miss: raise SystemExit(f"blows without a damage row: {miss}")
    for f, p in T.values(): f.Bytes = to_memory(p.Write())
    _write(bnd, a.out_path); return {"rows added": rep}


def step_msg(sf, a):
    k = 1 if a.lang == "POLISH" else 0; bnd = read_binder(sf.BND3, str(a.in_path)); done = set()
    for f in bnd.Files:
        i = int(f.ID)
        if i not in X.NAME_FMGS + X.SUMMARY_FMGS + X.DESC_FMGS: continue
        fmg = read_file(sf.FMG, f.Bytes); have = {int(e.ID): e for e in fmg.Entries}; src = str(have[X.WEAPON_TEMPLATE].Text) if X.WEAPON_TEMPLATE in have else ""
        if i in X.NAME_FMGS: new = {X.WEAPON + n: X.NAME[k] + (f"+{n}" if n else "") for n in range(6)}
        elif i in X.SUMMARY_FMGS: new = {X.WEAPON: src}
        else: new = {X.WEAPON: "\n".join(src.replace("\r", "").split("\n")[:2]) + "\n\n" + X.LORE[k]}
        for rid, t in new.items():
            if rid in have: have[rid].Text = t
            else: fmg.Entries.Add(sf.FMG.Entry(rid, t))
        f.Bytes = to_memory(fmg.Write()); done.add(i)
    if len(done) != 6: raise SystemExit(f"weapon FMGs missing, found only {sorted(done)}")
    _write(bnd, a.out_path); return {"lang": a.lang, "fmgs": sorted(done), "description": new[X.WEAPON][:60]}


def step_atlas(sf, a):
    import numpy as np
    from bc3 import Dds
    from PIL import Image
    tpf, tex = AR._texture(sf, a.in_path, X.ICON_TEXTURE); dds = Dds(bytes(tex.Bytes.ToArray())); img = np.asarray(Image.open(a.icon).convert("RGBA")).astype(float); x, y, w, h = X.ICON_RECT
    old = dds.read(x, y, x + w, y + h)
    if old[..., 3].max() <= 32: dds.write(x, y, np.zeros((h, w, 4)), 0)   # faint noise of the empty area
    AR._paint(dds, X.ICON_RECT, img); tex.Bytes = to_memory(net_bytes(bytes(dds.data))); _write(tpf, a.out_path); return {"texture": X.ICON_TEXTURE, "rect": X.ICON_RECT}


def step_menu(sf, a):
    game = sf.DRB.DRBVersion.DarkSoulsRemastered; drb = sf.DRB.Read(str(a.in_path), game); assert str(drb.Textures[X.ICON_TEXTURE_INDEX].Name) == X.ICON_TEXTURE
    icons = next(d for d in drb.Dlgs if d.Name == "Icon").Dlgos; name = f"EquIcon_{X.ICON:04d}"; x, y, w, h = X.ICON_RECT; box = lambda s: (int(s.TextureIndex), int(s.TexLeftEdge), int(s.TexTopEdge), int(s.TexRightEdge), int(s.TexBottomEdge)); want = (X.ICON_TEXTURE_INDEX, x, y, x + w, y + h)
    for o in [o for o in icons if o.Name == name]:
        if box(o.Shape) != want: raise SystemExit(f"ERROR (collision): {name} exists with another picture")
        icons.Remove(o)
    src = next(o for o in icons if o.Name == X.ICON_SPRITE_TEMPLATE); shape = sf.DRB.Shape.Sprite()
    for p in src.Shape.GetType().GetProperties():
        if p.CanWrite: setattr(shape, p.Name, getattr(src.Shape, p.Name))
    shape.TextureIndex, shape.TexLeftEdge, shape.TexTopEdge, shape.TexRightEdge, shape.TexBottomEdge = want
    new = sf.DRB.Dlgo(name, shape); new.Control = src.Control; icons.Insert(icons.IndexOf(src) + 1, new); a.out_path.parent.mkdir(parents=True, exist_ok=True); a.out_path.write_bytes(bytes(drb.Write()))
    chk = [o for d in sf.DRB.Read(str(a.out_path), game).Dlgs if d.Name == "Icon" for o in d.Dlgos if o.Name == name]; assert len(chk) == 1 and box(chk[0].Shape) == want; return {"sprite": name}


def step_event(sf, a):
    s = PE.PORTS[X.PORT]; assert s["map"] == X.MAP; em = read_file(sf.EMEVD, str(a.in_path)); ev = next((e for e in em.Events if int(e.ID) == int(s["event_base"])), None)
    # the flag must not be used by any other event of the map
    raw = struct.pack("<i", X.FLAG); other = [int(e.ID) for e in em.Events if int(e.ID) != int(s["event_base"]) and any(raw in bytes(i.ArgData) for i in e.Instructions)]
    if ev is None or other: raise SystemExit(f"ERROR: Godfrey's event missing or flag {X.FLAG} already used by {other}")
    s.update(reward_lot=X.LOT, reward_flag=X.FLAG); return PE.apply_event(X.PORT, a.in_path, a.out_path)


def step_labevent(sf, a):
    em = read_file(sf.EMEVD, str(a.in_path)); ctor = next(e for e in em.Events if int(e.ID) == 0); isinit = lambda x: int(x.Bank) == 2000 and int(x.ID) == 0 and struct.unpack_from("<iI", bytes(x.ArgData))[1] == X.LAB_EVENT
    for e in [e for e in em.Events if int(e.ID) == X.LAB_EVENT]: em.Events.Remove(e)
    for x in [x for x in ctor.Instructions if isinit(x)]: ctor.Instructions.Remove(x)
    ev = sf.EMEVD.Event(X.LAB_EVENT, sf.EMEVD.Event.RestBehaviorType.Default); add = lambda b, i, d: ev.Instructions.Add(PE.ins(sf, b, i, d))
    add(1003, 1, struct.pack("<BBBxi", 3, 1, 0, X.LAB_FLAG)); add(1001, 0, struct.pack("<f", 4.))
    add(2003, 4, struct.pack("<i", X.LAB_LOTS[0]))
    add(2003, 2, struct.pack("<iBxxx", X.LAB_FLAG, 1)); em.Events.Add(ev); first = next(i for i, x in enumerate(ctor.Instructions) if int(x.Bank) == 2000 and int(x.ID) == 0)
    ctor.Instructions.Insert(first, PE.ins(sf, 2000, 0, struct.pack("<iIi", 0, X.LAB_EVENT, 0))); _write(em, a.out_path); return {"lab event": X.LAB_EVENT}


STEPS = {k[5:]: v for k, v in list(globals().items()) if k.startswith("step_")}
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("step", choices=sorted(STEPS)); ap.add_argument("--in", dest="in_path", type=Path, required=True); ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--lang", default="ENGLISH"); ap.add_argument("--icon", type=Path); ap.add_argument("--lab", action="store_true", help="gameparam: also the item lots of the quick test pack")
    a = ap.parse_args(); a.in_path, a.out_path = a.in_path.resolve(), a.out_path.resolve(); a.icon = a.icon and a.icon.resolve(); print(json.dumps({a.step: STEPS[a.step](load_soulsformats(), a)}, ensure_ascii=False, default=str))
if __name__ == "__main__": main()
