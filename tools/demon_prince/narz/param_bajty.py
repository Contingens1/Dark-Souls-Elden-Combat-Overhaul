"""param_bajty.py OLD NEW - two GameParam binders byte by byte: tables that differ, how many bytes, first changed number before and after"""
import ntpath, struct, sys; from pathlib import Path; P = [Path(a).resolve() for a in sys.argv[1:3]]; sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools")); from sfbridge import load_soulsformats, read_binder; sf = load_soulsformats()
def tables(p): b = read_binder(sf.BND3, str(p)); return {ntpath.basename(str(f.Name)): bytes(f.Bytes.ToArray()) for f in b.Files}
A, B = map(tables, P); print("tables", len(A), len(B), "same names", set(A) == set(B))
for n in A:
    if A[n] != B.get(n): d = [i for i in range(min(len(A[n]), len(B[n]))) if A[n][i] != B[n][i]]; print(n, "size", len(A[n]), len(B[n]), "bytes changed", len(d), "value", [struct.unpack_from("<i", X[n], d[0] - d[0] % 4)[0] for X in (A, B)])
