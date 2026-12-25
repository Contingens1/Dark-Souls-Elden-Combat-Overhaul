"""zdarzenia.py - one change in the event script of the map: the two dogs of the fight get the switch the boss already has. The stock event 11015372 turns the AI of the boss off and turns it on when the fight has started
(flag 11015373, set when the player has walked in) and the player stands in the arena; the dogs were left out, so they woke by their own eyes 0.2-1.0 s before the player got the controls back (measured 2026-12-25) and the
time to the first hit was a lottery. Works on whatever event file the base holds; every other event stays as it is."""
import struct
from pathlib import Path
from scena import MAP, find, read_file
EVENT, DOGS, AI = 11015372, (1010500, 1010501), (2004, 1); REL = f"event/{MAP}.emevd.dcx"
ints = lambda i: list(struct.unpack(f"<{len(bytes(i.ArgData)) // 4}i", bytes(i.ArgData)))


def build(out, base=None):
    from SoulsFormats import EMEVD
    from System import Array, Byte
    E = read_file(EMEVD, str(find(REL, base))); e = [x for x in E.Events if x.ID == EVENT]; assert len(e) == 1; e = e[0]; I = e.Instructions; arr = lambda b: Array[Byte](list(b)); boss = lambda s: [k for k, i in enumerate(I) if (i.Bank, i.ID) == AI and ints(i) == [1010750, s]]
    assert I.Count == 7 and boss(0) == [1] and boss(1) == [5] and e.Parameters.Count == 0, "event 11015372 is not the stock one (already changed?)"
    skip = bytearray(bytes(I[0].ArgData)); assert (I[0].Bank, I[0].ID, skip[0]) == (1003, 1, 5)   # on a restart of a finished event: jump over the off / wait / on part
    for at, s in ((6, 1), (2, 0)):
        for d in DOGS: I.Insert(at, EMEVD.Instruction(AI[0], AI[1], arr(struct.pack("<ii", d, s))))
    skip[0] += 2 * len(DOGS); I[0].ArgData = arr(skip); p = Path(out) / REL; p.parent.mkdir(parents=True, exist_ok=True); E.Write(str(p)); print("  event", EVENT, [(i.Bank, i.ID, ints(i)) for i in I])


def check(out, base=None):
    """Number of foreign changes."""
    from SoulsFormats import EMEVD
    A, B = (read_file(EMEVD, str(find(REL, r))) for r in (base, out)); T = lambda e: (e.ID, int(e.RestBehavior), [(i.Bank, i.ID, bytes(i.ArgData), i.Layer) for i in e.Instructions], [(p.InstructionIndex, p.TargetStartByte, p.SourceStartByte, p.ByteCount) for p in e.Parameters])
    a, b = [T(x) for x in A.Events], [T(x) for x in B.Events]; ch = [x[0] for x, y in zip(a, b) if x != y]; bad = len(a) != len(b) or ch != [EVENT] or bytes(A.StringData) != bytes(B.StringData); print(f"  events: {len(a)}, changed {ch}", "FOREIGN CHANGED" if bad else ""); return int(bad)
