"""sprawdz_paczke.py - is the pack on the disk whole and equal to its sources (no game needed; run it after a crash or a power cut): 1. every archive of the pack opens and has no empty or zero-filled entry,
2. the chosen effects built again from the sources (wybor.py, work/wybor.json) into a scratch copy give the same entries as the pack, the same for the laser D layer, 3. against the snapshot from before the choice only CommonEffects and GameParam differ."""
import hashlib, json, ntpath, shutil, sys; from pathlib import Path; H = Path(__file__).resolve().parents[1]; R = H.parents[2]; sys.path[:0] = [str(H / "narz"), str(R / "tools")]
from sfbridge import load_soulsformats, net_bytes, read_binder
sf = load_soulsformats(); NAME = "FRPG_SfxBnd_CommonEffects.ffxbnd.dcx"; T = H / "work/sprawdz"; T.mkdir(exist_ok=True); bad = []
def entries(p):
    b = read_binder(sf.BND3, str(p)); E = {}
    for f in b.Files:
        raw = bytes(f.Bytes.ToArray()); E[(int(f.ID), ntpath.basename(str(f.Name)).lower())] = hashlib.sha1(raw).hexdigest()
        if not raw or not any(raw): bad.append((p.name, int(f.ID)))
    b.Dispose(); return E
def diff(a, b): return sorted(k[1] for k in a.keys() | b.keys() if a.get(k) != b.get(k))
n = 0
for p in sorted(x for r in ("poc_mod", "laser_D") for x in (H / r).rglob("*") if x.is_file()):
    raw = p.read_bytes(); n += 1
    if not raw or not any(raw): bad.append(str(p)); continue
    if "bnd" in p.name.lower() and p.suffix != ".bak":
        try: entries(p)
        except Exception as e: bad.append((str(p), str(e)[:80]))
    elif p.suffix == ".dcx":
        try: sf.DCX.Decompress(str(p))
        except Exception as e: bad.append((str(p), str(e)[:80]))
print("files read", n, "| broken:", bad or "none")
import wybor; now = json.loads(wybor.STATE.read_text()); ship = H / "poc_mod/files/sfx" / NAME; layer = H / "laser_D/files/sfx" / NAME; base = H / "work/sfx_przed_wyborem.dcx"; S = entries(ship)
for tag, choice, real in (("pack", now, ship), ("laser D layer", now | {"laser": "D"}, layer)):
    t = T / f"{tag.split()[0]}_{NAME}"; shutil.copy2(base, t); wybor.put(choice, t); a, b = entries(t), entries(real); print(tag, choice, "| entries", len(b), "| differ from the sources:", diff(a, b) or "none")
print("layer D against the pack:", diff(S, entries(layer)))
snap = R / "work/snapshots/demon_prince_wybor_2026-12-25/poc_mod"; h = lambda r: {str(p.relative_to(r)): hashlib.sha1(p.read_bytes()).hexdigest() for p in r.rglob("*") if p.is_file()}
a, b = h(snap), h(H / "poc_mod"); print("changed since the snapshot:", sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k)))
