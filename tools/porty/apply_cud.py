"""Idempotent steps for Crucible Tremor, the miracle awarded for Devonia (spec: MIRACLE in porty_m15.py).

  gameparam : Magic + EquipParamGoods (Gravelord Sword Dance as template: same casting motion type 16), one Bullet and
              one AtkParam_Pc row (Wrath of the Gods as template), ItemLotParam row for the one-time reward, and the
              EquipMtrlSetParam + ShopLineupParam pair that puts the spell on the bonfire's attunement list.
  sfx       : two NEW effects in the same binder: Devonia's 3026 ground wave (scaled down, with a sound node) and,
              as the casting effect of sfxVariationId, Heal's hand glow tinted to the orange of her charge.
  msg       : name / summary / description in an item.msgbnd (--lang POLISH takes the Polish text)
  atlas     : paints the icon (cud_icon.py) into a free cell of the Icon30 atlas in menu\\menu_0.tpf.dcx
  menu      : adds the sprite EquIcon_<icon> to menu.drb
  tae       : the PLAYER's anibnd (chr\\c0000.anibnd.dcx of the main mod): one casting-effect event in each release clip

Nothing of Gravelord Sword Dance, of Devonia's attack or of Wrath of the Gods is written; their rows and effects are
only read as templates. The cast fires on the TAE event of the Gravelord release clip (a00 6415 / 6515 at 0.73 s), so
no player animation or state machine file is touched by it; the only player file change is the tae step. The reward itself is part of Devonia's event (apply_portevent.py).

  python -B tools\\porty\\apply_cud.py gameparam --in <GameParam> --out <GameParam>
"""
from __future__ import annotations

import argparse
import json
import ntpath
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import REPO, load_soulsformats, open_param, read_binder, read_file, row_cells, to_memory  # noqa: E402
from porty_m15 import MIRACLE as M  # noqa: E402
from sfbridge import net_bytes  # noqa: E402

CAT_GOODS = 0x40000000
WITCHY = REPO.parent / r"toolsy\WitchyBND-3.0.1.0-win-x64\WitchyBND.exe"
ICON_TEXTURE, ICON_TEXTURE_INDEX = "Icon30", 4
ICON_SPRITE_TEMPLATE = 3018                     # Gravelord Sword Dance
PARCHMENT_ICONS = (3037, 3038, 3051)            # miracle scrolls with additive glows: darkest pixel = bare parchment
XSI = "http://www.w3.org/2001/XMLSchema-instance"
XT = f"{{{XSI}}}type"

# FMG id -> MIRACLE text key (both copies the game keeps of each table)
TEXT_FMGS = {10: "item_name", 111: "item_name", 20: "item_summary", 110: "item_summary", 24: "description", 100: "description",
             14: "name", 118: "name", 28: "summary", 29: "description", 105: "description"}


def _set(row, field: str, value) -> None:
    import System  # type: ignore
    cell = next(c for c in row.Cells if str(c.Def.InternalName) == field)
    conv = {"s8": System.SByte, "u8": System.Byte, "s16": System.Int16, "u16": System.UInt16,
            "s32": System.Int32, "u32": System.UInt32, "f32": System.Single, "b32": System.Int32, "dummy8": System.Byte}
    try:
        cell.Value = conv[str(cell.Def.DisplayType).lower()](value)
    except OverflowError as exc:
        raise OverflowError(f"{field} ({cell.Def.DisplayType}) = {value}") from exc


def _write(obj, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    obj.Write(str(tmp))
    if hasattr(obj, "Dispose"):
        obj.Dispose()                 # a mounted binder keeps the input mapped; --in and --out may be one file
    tmp.replace(out)


def param_rows() -> list[tuple[str, str, int, int, dict]]:
    """(param, paramdef, new id, template id, {field: value})."""
    return [
        ("Magic", "MagicParam", M["magic"], M["magic_template"],
         {"refId": M["bullet"], "requirementFaith": M["faith"], "requirementIntellect": 0, "maxQuantity": M["uses"],
          "slotLength": M["slots"], "iconId": M["icon"], "sortId": M["magic_sort_id"], "sfxVariationId": M["cast_sfx_variation"]}),
        # compTrophySedId -1: the new scroll must not become a requirement of the "all miracles" achievement
        ("EquipParamGoods", "EquipParamGoods", M["magic"], M["magic_template"],
         {"magicId": M["magic"], "iconId": M["icon"], "sortId": M["goods_sort_id"], "compTrophySedId": -1}),
        # attunement list entry: without these two rows the scroll is owned but can never be attuned
        ("EquipMtrlSetParam", "EquipMtrlSetParam", M["magic"], M["magic_template"], {"materialId01": M["magic"]}),
        ("ShopLineupParam", "ShopLineupParam", M["shop"], M["shop_template"], {"equipId": M["magic"], "mtrlId": M["magic"]}),
        ("AtkParam_Pc", "AtkParam", M["atk"], M["atk_template"],
         {"atkMag": M["damage_magic"], "atkStam": M["damage_stamina"], "atkSuperArmor": M["poise_damage"]}),
        # FollowType 2 = "follow owner's feet": the wave starts on the ground under the caster, whatever the hand height
        ("Bullet", "BulletParam", M["bullet"], M["bullet_template"],
         {"atkId_Bullet": M["atk"], "sfxId_Bullet": M["wave_ffx"], "sfxId_Hit": -1, "sfxId_Flick": -1,
          "hitRadius": M["radius_start"], "hitRadiusMax": M["radius_end"], "spreadTime": M["spread_time"],
          "life": M["life"], "FollowType": 2, "EmittePosType": 0, "isPenetrate": 1, "isPenetrateMap": 1}),
        ("ItemLotParam", "ItemLotParam", M["lot"], M["lot_template"],
         {"lotItemId01": M["magic"], "lotItemCategory01": CAT_GOODS, "lotItemBasePoint01": 100,
          "lotItemNum01": 1, "enableLuck01": 0, "getItemFlagId": M["flag"]}),
    ]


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
        if pname == "ItemLotParam" and rid + 1 in by_id:
            raise SystemExit(f"ERROR: ItemLotParam {rid + 1} exists, the lot would give it too")
        pos = next((i for i, x in enumerate(p.Rows) if int(x.ID) > rid), p.Rows.Count)
        p.Rows.Insert(pos, wanted)
        rep[f"{pname}:{rid}"] = fields
    for f, p in tables.values():
        f.Bytes = to_memory(p.Write())
    _write(bnd, a.out_path)
    return rep


# ---------------------------------------------------------------- effects

def _scale(el: ET.Element, k: float) -> None:
    xt = el.get(XT, "")
    if xt == "ConstFloat":
        el.set("Value", f"{float(el.get('Value')) * k:g}")
    elif xt == "FieldType25":
        el.set("Base", f"{float(el.get('Base')) * k:g}")
    else:
        for tick in el.findall("./Ticks/FloatTick"):
            tick.set("Value", f"{float(tick.get('Value')) * k:g}")


def scale_effect(root: ET.Element, k: float) -> int:
    """Uniform spatial scale: particle sizes, emitter sizes and speeds. Scale2* (lifetime multipliers) stay."""
    tags = {"Scale1X", "Scale1Y", "Scale1Z", "ScaleX", "ScaleY", "ScaleZ", "EmitterRadius", "EmitterSpeed",
            "EmitterSizeX", "EmitterSizeY", "EmitterSizeZ"}
    n = 0
    for el in root.iter():
        if el.tag in tags and el.get(XT, "") not in ("", "Empty"):
            _scale(el, k)
            n += 1
    return n


def add_sound(root: ET.Element, sound_id: int) -> None:
    """Fill the empty on-start action slot of the first 2101 call with 'play sound' (ActionType 75), as FFX 20176 does."""
    for call in root.iter("FXNode"):
        if call.get(XT) != "EffectCallNode" or call.findtext("EffectID") != "2101":
            continue
        nodes = call.find("./Container/FXNodes")
        if nodes is None or len(nodes) < 3 or nodes[1].get("Value") != "1" or nodes[2].get("ActionType") != "0":
            continue
        nodes[2].set("ActionType", "75")
        inner = nodes[2].find("./Container/FXNodes")
        ET.SubElement(inner, "FXNode", {XT: "SoundIDNode68", "SoundID": str(sound_id)})
        ET.SubElement(inner, "FXNode", {XT: "FloatNode", "Value": "1"})
        ET.SubElement(inner, "FXNode", {XT: "IntNode", "Value": "0"})
        return
    raise SystemExit("wave effect: no free sound slot found")


def _witchy(target: Path) -> None:
    p = subprocess.run([str(WITCHY), "-p", str(target)], capture_output=True, text=True, errors="replace", timeout=120)
    if p.returncode != 0:
        raise SystemExit(f"WitchyBND failed on {target}: {p.stdout}\n{p.stderr}")


def tint_effect(root: ET.Element, green: float, blue: float) -> int:
    """Warm the colour: scale the over-life particle colours and the light colour. Color1* (static) stays."""
    n = 0
    for el in root.iter():
        k = {"ColorG": green, "Color2G": green, "ColorB": blue, "Color2B": blue}.get(el.tag)
        if k is not None:
            _scale(el, k)
            n += 1
        elif el.tag == "ColorTick":
            el.set("G", f"{float(el.get('G')) * green:g}")
            el.set("B", f"{float(el.get('B')) * blue:g}")
            n += 1
    return n


def derive_effect(data: bytes, src_name: str, src_id: int, new_id: int, new_name: str, work: Path, scale: float,
                  sound: int | None, tint: tuple[float, float] | None) -> bytes:
    d = work / new_name[:-4]
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    (d / src_name).write_bytes(data)
    _witchy(d / src_name)
    ET.register_namespace("xsi", XSI)
    ET.register_namespace("xsd", "http://www.w3.org/2001/XMLSchema")
    tree = ET.parse(d / f"{src_name}.xml")
    root = tree.getroot()
    eid = root.find("./RootFXNode/EffectID")
    if int(eid.text) != src_id:
        raise SystemExit(f"{src_name}: EffectID {eid.text}, expected {src_id}")
    eid.text = str(new_id)
    root.find("filename").text = new_name
    scale_effect(root, scale)
    if sound is not None:
        add_sound(root, sound)
    if tint is not None and not tint_effect(root, *tint):
        raise SystemExit(f"{src_name}: no colour field to tint")
    xml = d / f"{new_name}.xml"
    tree.write(xml, encoding="utf-8", xml_declaration=True)
    _witchy(xml)
    out = (d / new_name).read_bytes()
    if out[:4] != b"FXR\x00":
        raise SystemExit(f"{new_name}: not an FXR file")
    return out


def effect_specs() -> list[tuple]:
    """(source file, source EffectID, new file, new EffectID, new binder id, scale, sound, tint)."""
    return [
        ("f200000004.ffx", 200000004, f"f{M['wave_ffx']}.ffx", M["wave_ffx"], M["wave_binder_id"], M["wave_scale"],
         M["wave_sound"], None),
        (f"f00{M['cast_source']}.ffx", M["cast_source"], f"f00{M['cast_ffx']}.ffx", M["cast_ffx"], M["cast_binder_id"],
         M["cast_scale"], None, M["cast_tint"]),
        (f"f00{M['cast_source']}.ffx", M["cast_source"], f"f00{M['release_ffx']}.ffx", M["release_ffx"], M["release_binder_id"],
         M["cast_scale"], None, M["cast_tint"]),
    ]


def step_sfx(sf, a) -> dict:
    work = (a.work or a.out_path.parent / "_cud_ffx").resolve()
    in_path, out_path = a.in_path, a.out_path
    bnd = read_binder(sf.BND3, str(in_path))
    by_name = {ntpath.basename(str(f.Name)).lower(): f for f in bnd.Files}
    by_id = {int(f.ID): f for f in bnd.Files}
    rep = {}
    for src, src_id, name, new_id, bid, scale, sound, tint in effect_specs():
        data = derive_effect(bytes(by_name[src].Bytes.ToArray()), src, src_id, new_id, name, work, scale, sound, tint)
        old = by_id.get(bid)
        if old is not None and ntpath.basename(str(old.Name)).lower() != name:
            raise SystemExit(f"ERROR (collision): binder id {bid} holds {old.Name}")
        if old is None and name in by_name:
            raise SystemExit(f"ERROR (collision): {name} already in the binder under another id")
        if old is not None:
            old.Bytes = to_memory(net_bytes(data))
        else:
            tmpl = by_name[src]
            nf = sf.BinderFile(tmpl.Flags, bid, ntpath.dirname(str(tmpl.Name)) + "\\" + name, to_memory(net_bytes(data)))
            pos = next((i for i, f in enumerate(bnd.Files) if int(f.ID) > bid), bnd.Files.Count)
            bnd.Files.Insert(pos, nf)
        rep[name] = {"binder_id": bid, "bytes": len(data), "from": src, "scale": scale}
    _write(bnd, out_path)
    shutil.rmtree(work, ignore_errors=True)
    return rep


# ---------------------------------------------------------------- texts and icon

def step_msg(sf, a) -> dict:
    k = 1 if a.lang == "POLISH" else 0
    bnd = read_binder(sf.BND3, str(a.in_path))
    rid, done = M["magic"], set()
    for f in bnd.Files:
        key = TEXT_FMGS.get(int(f.ID))
        if key is None:
            continue
        fmg = read_file(sf.FMG, f.Bytes)
        have = {int(e.ID): e for e in fmg.Entries}
        if rid in have:
            have[rid].Text = M["text"][key][k]
        else:
            fmg.Entries.Add(sf.FMG.Entry(rid, M["text"][key][k]))
        f.Bytes = to_memory(fmg.Write())
        done.add(int(f.ID))
    if done != set(TEXT_FMGS):
        raise SystemExit(f"item.msgbnd: FMGs missing: {sorted(set(TEXT_FMGS) - done)}")
    _write(bnd, a.out_path)
    return {"lang": a.lang, "id": rid, "fmgs": sorted(done)}


def _icon_dialog(drb):
    return next(d for d in drb.Dlgs if d.Name == "Icon").Dlgos


def _rect(shape) -> tuple[int, int, int, int]:
    return int(shape.TexLeftEdge), int(shape.TexTopEdge), int(shape.TexRightEdge), int(shape.TexBottomEdge)


def step_atlas(sf, a) -> dict:
    from bc3 import Dds
    from cud_icon import paint, parchment
    x, y, w, h = M["icon_rect"]
    tpf = read_file(sf.TPF, str(a.in_path))
    tex = next(t for t in tpf.Textures if str(t.Name) == ICON_TEXTURE)
    dds = Dds(bytes(tex.Bytes.ToArray()))
    drb = sf.DRB.Read(str(a.drb), sf.DRB.DRBVersion.DarkSoulsRemastered)
    sprites = {str(o.Name): o.Shape for o in _icon_dialog(drb)}
    img = paint(parchment([dds.read(*_rect(sprites[f"EquIcon_{i}"])) for i in PARCHMENT_ICONS]))
    if img.shape[:2] != (h, w):
        raise SystemExit("icon size does not match MIRACLE['icon_rect']")
    # never paint over somebody's art: the cell must be empty (or already hold this icon)
    old = dds.read(x, y, x + w, y + h)
    if old[..., 3].max() > 8 and abs(old[..., 3] - img[..., 3]).mean() > 8:
        raise SystemExit("atlas area is not empty")
    small = img.copy()
    small[..., :3] *= small[..., 3:] / 255       # average mips with premultiplied alpha
    for mip in range(min(dds.mips, 5)):
        f = 1 << mip
        mw, mh = w // f, h // f
        level = small[:mh * f, :mw * f].reshape(mh, f, mw, f, 4).mean((1, 3))
        level[..., :3] = (level[..., :3] * 255 / level[..., 3:].clip(1)).clip(0, 255)
        dds.write(x // f, y // f, level, mip)
    tex.Bytes = to_memory(net_bytes(bytes(dds.data)))
    _write(tpf, a.out_path)
    return {"texture": ICON_TEXTURE, "rect": M["icon_rect"]}


def step_menu(sf, a) -> dict:
    game = sf.DRB.DRBVersion.DarkSoulsRemastered
    drb = sf.DRB.Read(str(a.in_path), game)
    if str(drb.Textures[ICON_TEXTURE_INDEX].Name) != ICON_TEXTURE:
        raise SystemExit(f"menu.drb: texture {ICON_TEXTURE_INDEX} is not {ICON_TEXTURE}")
    icons = _icon_dialog(drb)
    name = f"EquIcon_{M['icon']}"
    for o in [o for o in icons if o.Name == name]:
        icons.Remove(o)
    src = next(o for o in icons if o.Name == f"EquIcon_{ICON_SPRITE_TEMPLATE}")
    shape = sf.DRB.Shape.Sprite()
    for prop in src.Shape.GetType().GetProperties():
        if prop.CanWrite:
            setattr(shape, prop.Name, getattr(src.Shape, prop.Name))
    x, y, w, h = M["icon_rect"]
    shape.TexLeftEdge, shape.TexTopEdge, shape.TexRightEdge, shape.TexBottomEdge = x, y, x + w, y + h
    new = sf.DRB.Dlgo(name, shape)
    new.Control = src.Control
    icons.Insert(icons.IndexOf(src) + 1, new)
    a.out_path.parent.mkdir(parents=True, exist_ok=True)
    a.out_path.write_bytes(bytes(drb.Write()))
    chk = sf.DRB.Read(str(a.out_path), game)
    got = [o for o in _icon_dialog(chk) if o.Name == name]
    assert len(got) == 1 and _rect(got[0].Shape) == (x, y, x + w, y + h)
    return {"sprite": name}


def step_tae(sf, a) -> dict:
    import struct

    from System import Array, Byte  # type: ignore

    bnd = read_binder(sf.BND3, str(a.in_path))
    f = next(f for f in bnd.Files if ntpath.basename(str(f.Name)).lower() == "a00.tae")
    tae = read_file(sf.TAE, f.Bytes)
    anims = {int(x.ID): x for x in tae.Animations}
    rep, changed = {}, False
    for clip, start_clip in M["release_clips"].items():
        src = next(e for e in anims[start_clip].Events
                   if int(e.Type) == 114 and struct.unpack_from("<i", bytes(e.GetParameterBytes(False)))[0] == 200)
        kind, dummy, slot = struct.unpack_from("<iii", bytes(src.GetParameterBytes(False)))
        raw = bytearray(bytes(src.GetParameterBytes(False)))
        struct.pack_into("<i", raw, 0, M["release_type"])
        have = [bytes(e.GetParameterBytes(False)) for e in anims[clip].Events
                if int(e.Type) == 114 and struct.unpack_from("<i", bytes(e.GetParameterBytes(False)))[0] == M["release_type"]]
        if have:
            if have != [bytes(raw)]:
                raise SystemExit(f"ERROR (collision): a00 {clip} already has another type {M['release_type']} event")
            rep[clip] = "already present"
            continue
        anims[clip].Events.Add(sf.TAE.Event(0.0, M["release_end"], src.Type, src.Unk04, Array[Byte](list(raw)), False))
        rep[clip] = {"end": M["release_end"], "dummy": dummy}
        changed = True
    if changed:
        f.Bytes = to_memory(tae.Write())
        _write(bnd, a.out_path)
    elif a.out_path != a.in_path:
        bnd.Dispose()
        shutil.copy2(a.in_path, a.out_path)
    return rep


STEPS = {"tae": step_tae, "gameparam": step_gameparam, "sfx": step_sfx, "msg": step_msg, "atlas": step_atlas, "menu": step_menu}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=sorted(STEPS))
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--lang", default="ENGLISH", help="msg step: language folder name")
    ap.add_argument("--drb", type=Path, help="atlas step: menu.drb.dcx that names the icon cells")
    ap.add_argument("--work", type=Path, help="sfx step: scratch folder for WitchyBND")
    ap.add_argument("--sf-dir", type=Path, default=None)
    a = ap.parse_args()
    a.in_path, a.out_path = a.in_path.resolve(), a.out_path.resolve()
    a.drb = a.drb.resolve() if a.drb else None
    a.work = a.work.resolve() if a.work else None
    sf = load_soulsformats(str(a.sf_dir.resolve()) if a.sf_dir else None)
    print(json.dumps({a.step: STEPS[a.step](sf, a)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
