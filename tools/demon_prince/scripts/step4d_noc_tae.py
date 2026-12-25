"""Step 4d: the night build's effect and bullet cues on top of step 4b (table: c5020_noc.TAE)."""
import ntpath, struct, sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from c5020_noc import FX, TAE
from step4b_c5020_state_tae import FILE
from sfbridge import load_soulsformats, net_bytes, read_binder, read_file, to_memory
def main():
    sf = load_soulsformats(); b = read_binder(sf.BND3, str(FILE)); e = next(f for f in b.Files if ntpath.basename(str(f.Name)).lower() == "c5020.tae"); t = read_file(sf.TAE, e.Bytes); an = {int(a.ID): a for a in t.Animations}
    for aid, d in TAE.items():
        a = an[aid]; rows = []; own = {FX[r[2]] for r in d["add"] if r[1] == "fx"} | set(d.get("drop_fx", ())); buls = {r[3] for r in d["add"] if r[1] != "fx"} | set(d.get("drop_bul", ()))
        for ev in list(a.Events):
            k, raw = int(ev.Type), bytes(ev.GetParameterBytes(False))
            if (k == 96 and struct.unpack_from("<i", raw)[0] in own) or (k == 2 and struct.unpack_from("<iii", raw)[2] in buls): a.Events.Remove(ev)
        for r in d["add"]:
            if r[1] == "fx": rows.append((r[0], r[4] if len(r) > 4 else r[0] + .1, 96, struct.pack("<3i", FX[r[2]], r[3], r[5] if len(r) > 5 else -1)))
            else: rows.append((r[0], r[1], 2, struct.pack("<iiiBBh", r[4], 0, r[3], *r[5])))
        for s, z, k, raw in rows: a.Events.Add(sf.TAE.Event(float(s), float(z), k, 0, net_bytes(raw), False))
        L = sorted(a.Events, key=lambda ev: float(ev.StartTime)); a.Events.Clear(); [a.Events.Add(ev) for ev in L]; print(aid, len(rows), "cues")
    e.Bytes = to_memory(t.Write()); tmp = FILE.with_name(FILE.name + ".tmp"); b.Write(str(tmp)); b.Dispose(); tmp.replace(FILE)
if __name__ == "__main__": main()
