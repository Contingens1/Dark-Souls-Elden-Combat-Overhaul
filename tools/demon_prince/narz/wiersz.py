"""wiersz.py - any param row of the pack in the memory of the running game: find(g, "AtkParam_Npc", 502056, "dmgLevel") -> (addresses of the field, size). The row is found by its whole raw content, the field by changing it in a copy of the param and comparing bytes."""
import ntpath, struct, sys; from pathlib import Path; H = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(Path(__file__).parent), str(H / "scripts"), str(H.parents[2] / "tools")]
def raw_rows(d):
    """row ID -> raw bytes, from the .param file itself (DS1: 64-bit rows in DSR: id, name offset, data offset)"""
    n = struct.unpack_from("<H", d, 0x0A)[0]; R = [struct.unpack_from("<3I", d, 0x30 + i * 12) for i in range(n)]; off = [r[1] for r in R]; size = off[1] - off[0]; return {r[0]: d[r[1]:r[1] + size] for r in R}
def packed(name, row, field, value=None):
    import step5_apply_c5020_gameparam as p; from sfbridge import load_soulsformats, read_binder, read_file
    sf = load_soulsformats(); b = read_binder(sf.BND3, str(H / "poc_mod/files/param/GameParam/GameParam.parambnd.dcx")); f = next(f for f in b.Files if ntpath.basename(str(f.Name)).lower() == name.lower() + ".param"); d = bytes(f.Bytes.ToArray()); q = read_file(sf.PARAM, f.Bytes)
    q.ApplyParamdef(sf.PARAMDEF.XmlDeserialize(str(p.DS1_PARAM_DEFS / ({"AtkParam_Npc": "AtkParam", "Bullet": "BulletParam"}.get(name, name) + ".xml")), False)); c = next(c for r in q.Rows if int(r.ID) == row for c in r.Cells if str(c.Def.InternalName) == field); old = int(str(c.Value))
    import System; c.Value = getattr(System, {'u8': 'Byte', 's8': 'SByte', 's16': 'Int16', 'u16': 'UInt16', 's32': 'Int32', 'u32': 'UInt32'}[str(c.Def.DisplayType)])(old ^ 1); w = q.Write(); w = bytes(w.ToArray() if hasattr(w, "ToArray") else w); a, z = raw_rows(d)[row], raw_rows(w)[row]; return a, [i for i in range(len(a)) if a[i] != z[i]], old
def find(g, name, row, field):
    import podmien; a, off, old = packed(name, row, field); assert len(off) == 1, off; hit = podmien.rows(g, a); return [h + off[0] for h in hit], old
if __name__ == "__main__":
    a, off, old = packed(sys.argv[1], int(sys.argv[2]), sys.argv[3]); print(len(a), "bytes, offset", [hex(o) for o in off], "value", old, a[:16].hex())
