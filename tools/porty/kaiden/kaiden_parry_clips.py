"""Blender step: convert the ER c4050 parry / backstab clips for the DS1 victim slots of Kaiden (called by kaiden_parry.py).

  blender --background --python-exit-code 1 --python kaiden_parry_clips.py -- --anibnd <c4050.anibnd.dcx> --out <dir>

Uses the converter Kaiden's other clips were made with (gemini\\c4050_port\\scripts\\build_c4050_binders.py, 152 bones 1:1).
Self-check first: a000_003000 must convert byte for byte into the a00_3000 already in --anibnd, else nothing is written.
Writes <out>\\a00_<slot>.hkx for every slot of kaiden_parry.PARRY_CLIPS and <out>\\manifest.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(HERE.parent / "ordovis"), str(REPO / "gemini/c4050_port/scripts")]


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--anibnd", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)

    import build_c4050_binders as b
    from kaiden_parry import PARRY_CLIPS

    b.ensure_oodle()
    base = b.Binder.from_path(b.NUXE_CHR / "c4050.anibnd.dcx")
    skel = b.ERSkel.from_binder_entry(next(e for e in base.entries if "skeleton.hkx" in e.name.lower()))
    names = [x.name for x in skel.skeleton.bones]
    ref = b.ref_arrays(skel.skeleton)
    src = {}
    for part in ("c4050.anibnd.dcx", "c4050_div00.anibnd.dcx", "c4050_div01.anibnd.dcx"):
        binder = b.Binder.from_path(b.NUXE_CHR / part)
        ce = next((e for e in binder.entries if "compendium" in e.name.lower()), None)
        comp = b.HKX.from_bytes(ce.data) if ce else None
        for e in binder.entries:
            if e.name.lower().endswith(".hkx") and "skeleton" not in e.name.lower():
                src[Path(e.name).stem.lower()] = (e, comp)

    def conv(stem: str) -> bytes:
        e, comp = src[stem]
        return b.convert_er_anim_1to1(b.ERAnim.from_bytes(e.data, compendium=comp), names, ref, orig_skel_name="Master")

    have = {Path(e.name).stem.lower(): e.data for e in b.Binder.from_path(a.anibnd).entries}
    if conv("a000_003000") != have["a00_3000"]:
        raise SystemExit("self-check failed: a000_003000 no longer converts into the port's a00_3000")

    a.out.mkdir(parents=True, exist_ok=True)
    manifest = {"bones": len(names), "slots": {}}
    for slot, clip in PARRY_CLIPS.items():
        data = conv(clip)
        hk = b.DSRAnim.from_bytes(data).animation_container.hkx_animation
        if hk.numberOfTransformTracks != len(names):
            raise SystemExit(f"{slot}: {hk.numberOfTransformTracks} tracks, expected {len(names)}")
        (a.out / f"a00_{slot}.hkx").write_bytes(data)
        manifest["slots"][str(slot)] = {"clip": clip, "bytes": len(data), "duration": round(float(hk.duration), 3),
                                        "sha256": hashlib.sha256(data).hexdigest()}
    (a.out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("PARRY_CLIPS_OK", json.dumps(manifest["slots"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
