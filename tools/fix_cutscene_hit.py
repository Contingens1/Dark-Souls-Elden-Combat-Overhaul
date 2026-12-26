"""fix_cutscene_hit.py IN OUT : Ornstein and Smough, event script of Anor Londo (m15_01): no hitbox stays in the room after the cutscene of phase two.

Bug of the base game, never fixed in the remaster: when one of the two dies, the script starts the cutscene and switches the other one off, in the middle of whatever he does.  If his weapon hurts at
that moment, the hit stays where it was, unseen, and hurts in phase two (described at https://www.pcgamer.com/why-some-hitboxes-are-so-bad/, reproduced with work/analizy/aoe/dwaj.py).
Fix (event 11515396): right before the cutscene the survivor's AI stops and he goes back to his standing clip for 2 frames, which closes the hit; phase two uses another character, so nothing else changes."""
import struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sfbridge import load_soulsformats, net_bytes, read_file  # noqa: E402
EVENT = 11515396; SCENES = {150121: 1510810, 150120: 1510800}   # cutscene -> the boss who is still alive when it starts


def main():
    src, dst = (Path(a).resolve() for a in sys.argv[1:3])
    if "steamapps" in str(dst).lower(): sys.exit("ERROR: never into the game's folder")
    sf = load_soulsformats(); from SoulsFormats import EMEVD
    E = read_file(EMEVD, str(src)); ev = next(e for e in E.Events if int(e.ID) == EVENT); L = list(ev.Instructions); I = lambda b, i, d: sf.EMEVD.Instruction(b, i, net_bytes(d)); n = 0; out = []; key = lambda x: (int(x.Bank), int(x.ID))
    for k, i in enumerate(L):
        nxt = L[k + 1] if k + 1 < len(L) else None   # the jump "am I the host?" stands right before the cutscene; both ways must close the hit
        scene = struct.unpack_from("<i", bytes(nxt.ArgData))[0] if nxt and key(nxt) == (2002, 3) else None
        if key(i) == (1003, 5) and scene in SCENES:
            who = SCENES[scene]; out += [I(2004, 1, struct.pack("<ii", who, 0)), I(2003, 18, struct.pack("<iii", who, 0, 0)), I(1001, 1, struct.pack("<i", 2))]; n += 1
        out.append(i)
    assert n == 2, n
    j = [x for x in out if key(x) == (1000, 7)]; b = bytearray(bytes(j[0].ArgData)); assert len(j) == 1 and b[0] == 12, list(b)   # "Smough died: skip the 12 lines of the first branch", which is 3 lines longer now
    b[0] += 3; out[out.index(j[0])] = I(1000, 7, bytes(b))
    ev.Instructions.Clear(); [ev.Instructions.Add(x) for x in out]; assert int(ev.Parameters.Count) == 0
    dst.parent.mkdir(parents=True, exist_ok=True); E.Write(str(dst)); print(n, "cutscenes ->", dst)


if __name__ == "__main__": main()
