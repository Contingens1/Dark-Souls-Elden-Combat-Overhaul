"""Idempotent VFX asset injector for Devonia (c5800) & Godfrey (c4720) into FRPG_SfxBnd_CommonEffects.ffxbnd.dcx.

Upserts the 11 verified Stage 1-3 assets from --assets-dir (default: gemini/efekty/assets/sfx):
  - f200000001.ffx (ID 1331): Devonia irregular stomp spikes + dark ER dust + upward debris (muted DS1 SoundIDNode68)
  - f200000002.ffx (ID 1332): Devonia heavy hammer charge (warm amber-orange)
  - f200000003.ffx (ID 1333): Devonia light hammer charge (warm amber-orange)
  - f200000004.ffx (ID 1334): Devonia heavy golden wave v5 (3026)
  - f200000005.ffx (ID 1335): Devonia compact rocky/earthy light overhead slam (3002/3004/3005)
  - f200000006.ffx (ID 1336): Reusable strong earth-impact VFX (dust + 3D/2D rock debris + subtle sparks, muted)
  - f200000007.ffx (ID 1337): Godfrey larger stomp spikes + denser dust + matte dark stone (muted DS1 SoundIDNode68)
  - f200000008.ffx (ID 1338): Reusable light earth-impact VFX (dust + 3D/2D rock debris, muted)
  - s30001_s.tpf   (ID 100298): Matte DXT1 rock specular (RGB=4, fixes Anor Londo copper sun glare)
  - s30040.tpf     (ID 100340): ER wave shockwave texture
  - s30041.tpf     (ID 100341): ER wave radial glow texture

Leaves all vanilla entries and other ports' entries untouched. Bit-for-bit idempotent (pass1 == pass2).
"""
from __future__ import annotations

import argparse
import json
import ntpath
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

from porty_common import REPO, load_soulsformats, read_binder, to_memory  # noqa: E402
from sfbridge import net_bytes  # noqa: E402

DEFAULT_ASSETS_DIR = REPO / "gemini" / "efekty" / "assets" / "sfx"

# (filename, bnd3_id, binder_internal_path, template_id_for_flags)
EFEKTY_SFX_ENTRIES: list[tuple[str, int, str, int]] = [
    ("f200000001.ffx", 1331, r"N:\FRPG\data\Sfx\OutputData\Main\Effect_x64\f200000001.ffx", 1331),
    ("f200000002.ffx", 1332, r"N:\FRPG\data\Sfx\OutputData\Main\Effect_x64\f200000002.ffx", 1331),
    ("f200000003.ffx", 1333, r"N:\FRPG\data\Sfx\OutputData\Main\Effect_x64\f200000003.ffx", 1331),
    ("f200000004.ffx", 1334, r"N:\FRPG\data\Sfx\OutputData\Main\Effect_x64\f200000004.ffx", 1331),
    ("f200000005.ffx", 1335, r"N:\FRPG\data\Sfx\OutputData\Main\Effect_x64\f200000005.ffx", 1331),
    ("f200000006.ffx", 1336, r"N:\FRPG\data\Sfx\OutputData\Main\Effect_x64\f200000006.ffx", 1331),
    ("f200000007.ffx", 1337, r"N:\FRPG\data\Sfx\OutputData\Main\Effect_x64\f200000007.ffx", 1331),
    ("f200000008.ffx", 1338, r"N:\FRPG\data\Sfx\OutputData\Main\Effect_x64\f200000008.ffx", 1331),
    ("s30001_s.tpf", 100298, r"N:\FRPG\data\Sfx\OutputData\Main\Tex_x64\s30001_s.tpf", 100298),
    ("s30040.tpf", 100340, r"N:\FRPG\data\Sfx\OutputData\Main\Tex_x64\s30040.tpf", 100298),
    ("s30041.tpf", 100341, r"N:\FRPG\data\Sfx\OutputData\Main\Tex_x64\s30041.tpf", 100298),
]


def _resolve_sf_dir(sf_dir: Path | None) -> str:
    if sf_dir is not None:
        return str(sf_dir)
    for base in (REPO, Path(r"G:\Projekty\workspace\ds1-elden-port")):
        cand = base / "work" / "scratch" / "sf" / "pub"
        if cand.is_dir():
            return str(cand)
    return str(REPO / "work" / "scratch" / "sf" / "pub")


def apply_efekty_sfxbnd(
    in_path: Path,
    out_path: Path,
    assets_dir: Path = DEFAULT_ASSETS_DIR,
    sf_dir: Path | None = None,
) -> dict:
    assert in_path.is_file(), f"Missing input CommonEffects binder: {in_path}"
    assert assets_dir.is_dir(), f"Missing efekty assets dir: {assets_dir}"

    payloads: list[tuple[str, int, str, int, bytes]] = []
    for fname, bid, bpath, tmpl_id in EFEKTY_SFX_ENTRIES:
        p = assets_dir / fname
        assert p.is_file(), f"Missing required VFX asset: {p}"
        data = p.read_bytes()
        assert len(data) > 0, f"Empty VFX asset: {p}"
        payloads.append((fname, bid, bpath, tmpl_id, data))

    sf = load_soulsformats(_resolve_sf_dir(sf_dir))
    bnd = read_binder(sf.BND3, str(in_path))

    # Pick valid BinderFile flags from existing entries
    by_id = {int(f.ID): f for f in bnd.Files}
    default_flags = bnd.Files[0].Flags

    actions: dict[str, dict] = {}
    for fname, bid, bpath, tmpl_id, data in payloads:
        existing = by_id.get(bid)
        if existing is not None:
            ex_base = ntpath.basename(str(existing.Name)).lower()
            if ex_base != fname.lower():
                raise RuntimeError(f"Foreign BND3 ID collision at {bid}: existing={ex_base!r}, expected={fname!r}")
            existing.Bytes = to_memory(net_bytes(data))
            act = "updated"
        else:
            flags = by_id[tmpl_id].Flags if tmpl_id in by_id else default_flags
            nf = sf.BinderFile(flags, bid, bpath, to_memory(net_bytes(data)))
            pos = next((i for i, f in enumerate(bnd.Files) if int(f.ID) > bid), bnd.Files.Count)
            bnd.Files.Insert(pos, nf)
            by_id[bid] = nf
            act = "inserted"
        actions[fname] = {"id": bid, "bytes": len(data), "action": act}

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(out_path.name + ".tmp")
    bnd.Write(str(tmp))
    bnd.Dispose()
    tmp.replace(out_path)

    # Readback verify
    chk = read_binder(sf.BND3, str(out_path))
    chk_by_id = {int(f.ID): bytes(f.Bytes.ToArray()) for f in chk.Files}
    for fname, bid, _, _, data in payloads:
        assert bid in chk_by_id and chk_by_id[bid] == data, f"Readback mismatch for {fname} (ID {bid})"
    total = chk.Files.Count
    chk.Dispose()

    return {
        "in": str(in_path),
        "out": str(out_path),
        "assets_dir": str(assets_dir),
        "total_entries": total,
        "entries": actions,
        "verified": True,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--assets-dir", type=Path, default=DEFAULT_ASSETS_DIR)
    ap.add_argument("--sf-dir", type=Path, default=None)
    args = ap.parse_args()
    res = apply_efekty_sfxbnd(args.in_path, args.out_path, assets_dir=args.assets_dir, sf_dir=args.sf_dir)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
