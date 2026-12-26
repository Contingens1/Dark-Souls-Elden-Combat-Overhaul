"""mem.py - reads (and for tests writes) the running DARK SOULS REMASTERED: player, both demons, HP, positions, event flags.
  python mem.py                      state once
  python mem.py hp THINK VALUE       set the HP of the enemy with that NpcThink ID (502001 Demon in Pain, 502002 Demon from Below)
  python mem.py php VALUE            set the player's HP
  python mem.py goto X Y Z [YAW_DEG] move the player (the game's own warp request, as the debug panel does)
  python mem.py flag ID [0]          set (clear) an event flag
  python mem.py scan VALUE           offsets near the character objects that hold this int (used once to find the animation ID)
Offsets: native/er_engine/debug_panel.h, er_engine.cpp (character list). Self-tests only."""
import ctypes, math, struct, sys, time
from ctypes import wintypes as W
from pathlib import Path
R = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(R / "work/log_tools"))
import flagi
k = ctypes.WinDLL("kernel32", use_last_error=True); k.OpenProcess.restype = W.HANDLE
k.ReadProcessMemory.argtypes = [W.HANDLE, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p]
k.WriteProcessMemory.argtypes = k.ReadProcessMemory.argtypes
PAIN, BELOW = 502001, 502002   # NpcThink IDs of the two demons
NAMES = {PAIN: "Demon in Pain", BELOW: "Demon from Below"}
ANIM_OFF = 0                   # found with "scan", see below


class Game:
    def __init__(self):
        self.pid = flagi.pid(); self.h = W.HANDLE(k.OpenProcess(0x0438, False, self.pid)); self.base = flagi.base(self.pid)
    def rd(self, a, n):
        b = ctypes.create_string_buffer(n)
        return b.raw if a and a > 0x10000 and k.ReadProcessMemory(self.h, a, b, n, None) else None
    def wr(self, a, raw): return bool(k.WriteProcessMemory(self.h, a, raw, len(raw), None))
    def q(self, a): r = self.rd(a, 8); return struct.unpack("<Q", r)[0] if r else 0
    def i(self, a): r = self.rd(a, 4); return struct.unpack("<i", r)[0] if r else None
    def f(self, a, n=1): r = self.rd(a, 4 * n); return struct.unpack(f"<{n}f", r) if r else None
    def player(self): return self.q(self.q(self.base + 0x1C77E50) + 0x68)
    def think(self, c):
        ai = self.q(self.q(c + 0x570) + 0x230)
        return self.i(ai + 0xB8) if ai else None
    def enemies(self):
        w = self.q(self.base + 0x1C77E50); n = self.i(w + 0x28) or 0; arr = self.q(w + 0x30); vt = self.base + 0x1322E68; out = []
        for b in range(min(n, 64)):
            blk = arr + b * 0xE8; m = self.i(blk + 0x48) or 0; ent = self.q(blk + 0x50)
            if not ent or not 0 < m <= 2048: continue
            raw = self.rd(ent, m * 0x38)
            for j in range(m if raw else 0):
                c = struct.unpack_from("<Q", raw, j * 0x38)[0]
                if c > 0x10000 and self.q(c) == vt: out.append(c)
        return out
    def demons(self): return {t: c for c in self.enemies() if (t := self.think(c)) in NAMES}
    def hp(self, c): return self.i(c + 0x3E8), self.i(c + 0x3EC)
    def pos(self, c):
        p = self.q(self.q(c + 0x68) + 0x28); r = self.rd(p, 0x1C)
        if not r: return None
        return (*struct.unpack_from("<3f", r, 0x10), struct.unpack_from("<f", r, 4)[0])
    def anim(self, c): return self.i(self.q(self.q(c + 0x68) + 0x48) + 0x80)   # running clip, -1 = none (checked in the game 2026-12-24)
    def locked(self): return (self.rd(self.player() + 0x1A0, 1) or b"\0") != b"\0"   # ChrIns+0x1A0, one byte = lock-on active (er_engine.cpp IsLockedOnRollable)
    def set_hp(self, c, v): return self.wr(c + 0x3E8, struct.pack("<i", v))
    def warp(self, c, x, y, z, yaw):
        m = self.q(c + 0x68); self.wr(m + 0x110, struct.pack("<3f", x, y, z)); self.wr(m + 0x124, struct.pack("<f", yaw)); return self.wr(m + 0x108, b"\1")
    def flag(self, *ids): return flagi.flags(ids)
    def set_flag(self, i, on=True):
        s = f"{i:08d}"; n = int(s[5:]); a = self.q(self.q(self.base + 0x1C7C5F0)) + flagi.G[s[0]] + flagi.A[s[1:4]] * 0x500 + int(s[4]) * 128 + (n - n % 32) // 8
        v = self.i(a) & 0xFFFFFFFF; m = 0x80000000 >> (n % 32); return self.wr(a, struct.pack("<I", v | m if on else v & ~m))


def state(g):
    p = g.player(); print("player", g.hp(p), [round(v, 2) for v in g.pos(p) or ()])
    for t, c in g.demons().items(): print(NAMES[t], hex(c), g.hp(c), [round(v, 2) for v in g.pos(c) or ()])
    print({i: v for i, v in g.flag(11410801, 11410880, *range(11410889, 11410897)).items()})


if __name__ == "__main__":
    g = Game(); a = sys.argv[1:]
    if not a: state(g)
    elif a[0] == "hp": print(g.set_hp(g.demons()[int(a[1])], int(a[2])))
    elif a[0] == "php": print(g.set_hp(g.player(), int(a[1])))
    elif a[0] == "flag": print(g.set_flag(int(a[1]), a[2:] != ["0"]))
    elif a[0] == "goto": print(g.warp(g.player(), *map(float, a[1:4]), math.radians(float(a[4])) if len(a) > 4 else g.pos(g.player())[3]))
    elif a[0] == "scan":
        v = int(a[1])
        for name, c in [("player", g.player()), *((NAMES[t], c) for t, c in g.demons().items())]:
            m = g.q(c + 0x68)
            for label, root in [("chr", c), ("map", m), *((f"map+{o:X}", g.q(m + o)) for o in range(0, 0x100, 8))]:
                raw = g.rd(root, 0x800) if root else None
                if raw:
                    for o in range(0, 0x800, 4):
                        if struct.unpack_from("<i", raw, o)[0] == v: print(name, label, hex(o))
