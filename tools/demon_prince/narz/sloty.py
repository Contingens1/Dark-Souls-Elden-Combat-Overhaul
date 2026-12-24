"""sloty.py - TAE event 96 (effect) in the stock enemies: how often each slot value (3rd int) occurs, with clip examples. Reads the game folder only."""
import collections, ntpath, struct, sys; from pathlib import Path
R = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(R / "tools")); from sfbridge import load_soulsformats, read_binder, read_file
sf = load_soulsformats(); G = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED\chr"); c = collections.Counter(); ex = {}; fl = collections.Counter(); par = collections.Counter()
for p in sorted(G.glob("c[2-5]*.anibnd.dcx")):
    try: b = read_binder(sf.BND3, str(p))
    except Exception: continue
    for f in b.Files:
        if not str(f.Name).lower().endswith(".tae"): continue
        t = read_file(sf.TAE, f.Bytes)
        for a in t.Animations:
            B = []
            for e in a.Events:
                r = bytes(e.GetParameterBytes(False))
                if int(e.Type) == 96: s = struct.unpack_from("<3i", r); d = float(e.EndTime) - float(e.StartTime); c[(s[2], "long" if d > .2 else "short")] += 1; ex.setdefault(s[2], []).append((p.name[:5], int(a.ID), s[:2], round(d, 2)))
                if int(e.Type) == 2: s = struct.unpack_from("<iiiBBh", r); fl[s[3:]] += 1; B.append((float(e.StartTime), float(e.EndTime), s))
            if len(B) > 1:
                for i, x in enumerate(B):
                    for y in B[i + 1:]:
                        if min(x[1], y[1]) - max(x[0], y[0]) > .1 and x[2][4] and y[2][4]: par[(p.name[:5], int(a.ID), x[2], y[2])] += 1
    b.Dispose()
print("slots", c.most_common(30)); print("bullet flags", fl.most_common(8)); print("two continuous bullets at once", len(par), list(par)[:6])
for s in sorted(ex): print(s, ex[s][:4])
