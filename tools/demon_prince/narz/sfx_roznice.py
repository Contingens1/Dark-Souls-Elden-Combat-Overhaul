"""sfx_roznice.py OLD NEW - two CommonEffects binders: entries added, changed, gone (names)"""
import ntpath, sys; from pathlib import Path; P = [Path(a).resolve() for a in sys.argv[1:3]]; sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools")); from sfbridge import load_soulsformats, read_binder; sf = load_soulsformats()
def ent(p): b = read_binder(sf.BND3, str(p)); return {int(f.ID): (ntpath.basename(str(f.Name)), bytes(f.Bytes.ToArray())) for f in b.Files}
A, B = map(ent, P); print(len(A), "->", len(B)); print("added", [B[i][0] for i in B if i not in A]); print("changed", [B[i][0] for i in B if i in A and A[i] != B[i]]); print("gone", [A[i][0] for i in A if i not in B] or "none")
