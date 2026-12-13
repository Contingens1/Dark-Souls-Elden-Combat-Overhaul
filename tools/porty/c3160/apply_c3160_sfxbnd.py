"""Idempotent VFX binder step (--in / --out) for Dragonslayer Armour (c3160).

Injects the 11 pre-built c3160 lightning VFX assets into FRPG_SfxBnd_CommonEffects.ffxbnd.dcx:
  - f200000141.ffx .. f200000146.ffx (BND3 IDs 1351..1356; 1356 is the scn100198 bridge cutscene lightning bolt)
  - s30042.tpf .. s30045.tpf         (BND3 IDs 100342..100345)
  - s30042.flver                     (BND3 ID  200095)

Aborts (rc 2) on ID or filename collision with any foreign entry, keeps BND3 entries
strictly sorted by ID, and is byte-idempotent on re-run.

  python -B tools\\porty\\c3160\\apply_c3160_sfxbnd.py --in <CommonEffects> --out <CommonEffects> --assets-dir <gemini\\c3160_vfx\\work>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import ntpath
import sys
from pathlib import Path

sys.dont_write_bytecode = True

PORTY_DIR = Path(__file__).resolve().parents[1]
if str(PORTY_DIR) not in sys.path:
    sys.path.insert(0, str(PORTY_DIR))

from porty_common import REPO, load_soulsformats, read_binder, to_memory  # noqa: E402
from sfbridge import net_bytes  # noqa: E402

DEFAULT_ASSETS_DIR = REPO / "gemini" / "c3160_vfx" / "work"

# (bnd3_id, bnd3_internal_path, relative_asset_path)
C3160_VFX_ENTRIES: tuple[tuple[int, str, str], ...] = (
    (1351,   r"N:\FRPG\data\Sfx\OutputData\Main\Effect_x64\f200000141.ffx", "ffx/f200000141.ffx"),
    (1352,   r"N:\FRPG\data\Sfx\OutputData\Main\Effect_x64\f200000142.ffx", "ffx/f200000142.ffx"),
    (1353,   r"N:\FRPG\data\Sfx\OutputData\Main\Effect_x64\f200000143.ffx", "ffx/f200000143.ffx"),
    (1354,   r"N:\FRPG\data\Sfx\OutputData\Main\Effect_x64\f200000144.ffx", "ffx/f200000144.ffx"),
    (1355,   r"N:\FRPG\data\Sfx\OutputData\Main\Effect_x64\f200000145.ffx", "ffx/f200000145.ffx"),
    (1356,   r"N:\FRPG\data\Sfx\OutputData\Main\Effect_x64\f200000146.ffx", "ffx/f200000146.ffx"),
    (100342, r"N:\FRPG\data\INTERROOT_x64\sfx\tex\s30042.tpf",              "tpf/s30042.tpf"),
    (100343, r"N:\FRPG\data\INTERROOT_x64\sfx\tex\s30043.tpf",              "tpf/s30043.tpf"),
    (100344, r"N:\FRPG\data\INTERROOT_x64\sfx\tex\s30044.tpf",              "tpf/s30044.tpf"),
    (100345, r"N:\FRPG\data\INTERROOT_x64\sfx\tex\s30045.tpf",              "tpf/s30045.tpf"),
    (200095, r"N:\FRPG\data\INTERROOT_x64\sfx\model\s30042.flver",          "flver/s30042.flver"),
)


class CollisionError(RuntimeError):
    pass


def apply_vfx_binder(in_path: Path, out_path: Path, assets_dir: Path, sf_dir: Path | None = None) -> dict:
    sf = load_soulsformats(str(sf_dir) if sf_dir else None)
    bnd = read_binder(sf.BND3, str(in_path))

    existing_by_id = {int(f.ID): f for f in bnd.Files}
    existing_by_name = {ntpath.basename(str(f.Name)).lower(): f for f in bnd.Files}

    added = []
    updated = []
    for bid, bpath, rel_path in C3160_VFX_ENTRIES:
        src_path = assets_dir / rel_path
        if not src_path.is_file():
            raise FileNotFoundError(f"Missing c3160 VFX asset: {src_path}")
        raw = src_path.read_bytes()
        base = ntpath.basename(bpath).lower()

        if bid in existing_by_id:
            ef = existing_by_id[bid]
            ename = ntpath.basename(str(ef.Name)).lower()
            if ename != base:
                raise CollisionError(
                    f"BND3 ID collision in CommonEffects: ID {bid} already owned by {ename!r} (expected {base!r})"
                )
            ef.Name = bpath
            ef.Flags = sf.Binder.FileFlags.Flag1
            ef.Bytes = to_memory(net_bytes(raw))
            updated.append(base)
        elif base in existing_by_name:
            ef = existing_by_name[base]
            raise CollisionError(
                f"Filename collision in CommonEffects: {base!r} exists at ID {int(ef.ID)} (expected {bid})"
            )
        else:
            nf = sf.BinderFile(sf.Binder.FileFlags.Flag1, bid, bpath, to_memory(net_bytes(raw)))
            bnd.Files.Add(nf)
            added.append(base)

    # Strictly sort BND3 entries by ID ascending
    sorted_files = sorted(list(bnd.Files), key=lambda f: int(f.ID))
    bnd.Files.Clear()
    for f in sorted_files:
        bnd.Files.Add(f)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_out = out_path.with_name(out_path.name + ".tmp")
    bnd.Write(str(tmp_out))
    bnd.Dispose()
    tmp_out.replace(out_path)

    # Readback verification
    chk = read_binder(sf.BND3, str(out_path))
    chk_ids = [int(f.ID) for f in chk.Files]
    assert chk_ids == sorted(chk_ids), "CommonEffects BND3 entries are not strictly sorted by ID!"
    chk_by_id = {int(f.ID): f for f in chk.Files}
    for bid, bpath, rel_path in C3160_VFX_ENTRIES:
        src_path = assets_dir / rel_path
        assert bid in chk_by_id, f"Readback missing BND3 ID {bid}"
        ef = chk_by_id[bid]
        assert ntpath.basename(str(ef.Name)).lower() == ntpath.basename(bpath).lower()
        assert int(ef.Bytes.Length) == src_path.stat().st_size
    total_files = len(chk_ids)
    chk.Dispose()

    return {
        "in": str(in_path),
        "out": str(out_path),
        "bytes": out_path.stat().st_size,
        "sha256": hashlib.sha256(out_path.read_bytes()).hexdigest(),
        "total_files": total_files,
        "added": added,
        "updated": updated,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--assets-dir", type=Path, default=DEFAULT_ASSETS_DIR)
    ap.add_argument("--sf-dir", type=Path, default=None)
    args = ap.parse_args()
    try:
        rep = apply_vfx_binder(
            args.in_path.resolve(),
            args.out_path.resolve(),
            args.assets_dir.resolve(),
            args.sf_dir.resolve() if args.sf_dir else None,
        )
    except CollisionError as exc:
        print(f"ERROR (collision): {exc}", file=sys.stderr)
        return 2
    print(json.dumps(rep, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
