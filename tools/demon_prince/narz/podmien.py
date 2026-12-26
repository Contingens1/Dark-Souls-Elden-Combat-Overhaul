"""podmien.py BULLET FFX : swaps the flying effect (sfxId_Bullet) of a bullet row in the running game's memory. Finds the loaded row by its bytes from the pack; no restart needed."""
import ctypes, struct, sys; from ctypes import wintypes as W; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import mem
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts")); 
class MBI(ctypes.Structure): _fields_ = [("base", ctypes.c_uint64), ("ab", ctypes.c_uint64), ("ap", W.DWORD), ("a1", W.DWORD), ("size", ctypes.c_uint64), ("state", W.DWORD), ("prot", W.DWORD), ("type", W.DWORD), ("a2", W.DWORD)]
def rows(g, pat):
    a, m, out = 0x10000, MBI(), []; k = mem.k; k.VirtualQueryEx.argtypes = [W.HANDLE, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_size_t]
    while a < 0x7FFFFFFF0000 and k.VirtualQueryEx(g.h, a, ctypes.byref(m), ctypes.sizeof(m)):
        if m.state == 0x1000 and m.prot in (4, 0x40) and m.size < 0x20000000:
            raw = g.rd(m.base, m.size)
            if raw:
                i = raw.find(pat)
                while i >= 0: out.append(m.base + i); i = raw.find(pat, i + 4)
        a = m.base + m.size
    return out
def rows_many(g, pats):
    """like rows() for many patterns in one pass over the memory (nine separate passes took 48 s): name -> addresses"""
    a, m, out = 0x10000, MBI(), {n: [] for n in pats}; k = mem.k; k.VirtualQueryEx.argtypes = [W.HANDLE, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_size_t]
    while a < 0x7FFFFFFF0000 and k.VirtualQueryEx(g.h, a, ctypes.byref(m), ctypes.sizeof(m)):
        if m.state == 0x1000 and m.prot in (4, 0x40) and m.size < 0x20000000 and (raw := g.rd(m.base, m.size)):
            for n, p in pats.items():
                i = raw.find(p)
                while i >= 0: out[n].append(m.base + i); i = raw.find(p, i + 4)
        a = m.base + m.size
    return out
def packed(bullet):
    """first 28 bytes of the row as the pack has it (attack, effects, life, dist, interval)"""
    import ntpath; import step5_apply_c5020_gameparam as p; from sfbridge import load_soulsformats, read_binder, read_file
    H = Path(__file__).resolve().parents[1]; sf = load_soulsformats(); b = read_binder(sf.BND3, str(H / "poc_mod/files/param/GameParam/GameParam.parambnd.dcx")); f = next(f for f in b.Files if ntpath.basename(str(f.Name)).lower() == "bullet.param"); q = read_file(sf.PARAM, f.Bytes)
    q.ApplyParamdef(sf.PARAMDEF.XmlDeserialize(str(p.DS1_PARAM_DEFS / "BulletParam.xml"), False)); r = {str(c.Def.InternalName): float(str(c.Value)) for r in q.Rows if int(r.ID) == bullet for c in r.Cells if "Byte[]" not in str(c.Value)}
    return struct.pack("<4i", *(int(r[k]) for k in ("atkId_Bullet", "sfxId_Bullet", "sfxId_Hit", "sfxId_Flick"))), struct.pack("<3f", *(r[k] for k in ("life", "dist", "shootInterval")))
def find(g, bullet):
    head, tail = packed(bullet); return [p - 16 for p in rows(g, tail) if (h := g.rd(p - 16, 16)) and h[:4] == head[:4] and h[8:] == head[8:]]
if __name__ == "__main__":
    g = mem.Game(); L = find(g, int(sys.argv[1])); print([hex(p) for p in L], [struct.unpack("<i", g.rd(p + 4, 4))[0] for p in L])
    for p in L: g.wr(p + 4, struct.pack("<i", int(sys.argv[2])))
