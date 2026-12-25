"""wspolna_na_sucho.py [PART ...] - "buduj" + "sprawdz" of wspolna.py into the scratch folder work/wspolna_na_sucho, the combined pack itself is not touched (default parts: param sfx). Then: are the entries of the pack (effects, own textures, the row 502003) really inside?"""
import sys; from pathlib import Path; H = Path(__file__).resolve().parents[1]; T = H / "work/wspolna_na_sucho"; T.mkdir(parents=True, exist_ok=True); P = sys.argv[1:] or ["param", "sfx"]
S = (H / "narz/wspolna.py").read_text(encoding="utf-8")
for a, b in (('OUT = W / "files"', f'OUT = Path(r"{T}")'), ('STAMP = H / "work/wspolna_bazy.json"', f'STAMP = Path(r"{T}") / "bazy.json"')): assert S.count(a) == 1, a; S = S.replace(a, b)
for sub in {"param/GameParam", "sfx", "msg", "map/MapStudio", "event", "script"}: (T / sub).mkdir(parents=True, exist_ok=True)
for mode in ("buduj", "sprawdz"):
    print("##", mode); sys.argv = ["wspolna.py", mode, *P]; NS = {"__file__": str(H / "narz/wspolna.py"), "__name__": "__main__"}
    try: exec(compile(S, "wspolna.py", "exec"), NS)
    except SystemExit as e: print("exit", e.code)
b = NS["binder"]; mine, out = b(NS["MY"] / NS["FX"]), b(T / NS["FX"]); van = b(NS["GAME"] / NS["FX"]); own = {i: v for i, v in mine.items() if van.get(i) != v}
print("## my entries", len(own), "| missing or different in the result:", [v[0] for i, v in own.items() if out.get(i) != v] or "none", "| textures", [v[0] for i, v in own.items() if v[0].endswith("tpf") and v[0] >= "s3005"])
r = NS["params"](T / NS["GP"])["bullet"]; m = NS["params"](NS["MY"] / NS["GP"])["bullet"]; mb = [i for i in m if 501999 < i < 502100]; print("## Bullet rows of the demon", len(mb), "different:", [i for i in mb if r.get(i) != m[i]] or "none")
