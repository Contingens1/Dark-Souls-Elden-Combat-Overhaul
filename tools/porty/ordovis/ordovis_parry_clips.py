"""Blender step: convert the ER c2500 parry clips for the DS1 parry slots of c5810 (called by ordovis_parry.py).

  blender --background --python-exit-code 1 --python ordovis_parry_clips.py -- \
      --er-chr <nuxe>\\chr --chrbnd <c5810.chrbnd.dcx> --anibnd <c5810.anibnd.dcx> --out <dir>

Track order = the one the Ordovis clips were made with (ordovis_rig.runtime_order on the FLVER inside --chrbnd).
Self-check first: a000_003000 must convert byte for byte into the a00_3000 already in --anibnd, else nothing is written.
Writes <out>\\a00_<slot>.hkx for every slot of ordovis_parry.PARRY_CLIPS and <out>\\manifest.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
from ordovis_parry import PARRY_CLIPS  # noqa: E402
from ordovis_spec import DEFAULT_ROOT, SOURCE_CHR, TARGET_CHR, load_framework  # noqa: E402

SOURCES = (f"{SOURCE_CHR}.anibnd.dcx", f"{SOURCE_CHR}_div00.anibnd.dcx", f"{SOURCE_CHR}_div01.anibnd.dcx",
           f"{SOURCE_CHR}_div02.anibnd.dcx")


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--er-chr", type=Path, required=True)
    ap.add_argument("--chrbnd", type=Path, required=True)
    ap.add_argument("--anibnd", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    a = ap.parse_args(argv)

    common, _ = load_framework(a.root, Path("."), a.er_chr.parent)
    sys.path.insert(0, str(a.root / "gemini/c5800_port/scripts"))
    from boss_anim_port import ref_arrays
    from ordovis_rig import runtime_order
    from soulstruct.containers import Binder
    from soulstruct.havok.core import HKX
    from soulstruct.havok.fromsoft.darksouls1r import AnimationHKX as DSRAnim
    from soulstruct.havok.fromsoft.eldenring import AnimationHKX as ERAnim, SkeletonHKX as ERSkel

    common.ensure_oodle()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        flver = next(e for e in Binder.from_path(a.chrbnd).entries if e.name.lower().endswith(".flver"))
        (work / f"{TARGET_CHR}_dsr.flver").write_bytes(flver.data)
        _, order, names, _ = _order(runtime_order, a.er_chr, work)
    reverse = {old: new for new, old in enumerate(order)}

    base = Binder.from_path(a.er_chr / SOURCES[0])
    comp_e = next((e for e in base.entries if "compendium" in e.name.lower()), None)
    skel = ERSkel.from_bytes(next(e for e in base.entries if "skeleton.hkx" in e.name.lower()).data,
                             compendium=HKX.from_bytes(comp_e.data) if comp_e else None)
    ref = ref_arrays(skel.skeleton)
    src = {}
    for name in SOURCES:
        binder = Binder.from_path(a.er_chr / name)
        ce = next((e for e in binder.entries if "compendium" in e.name.lower()), None)
        comp = HKX.from_bytes(ce.data) if ce else None
        for e in binder.entries:
            if e.name.lower().endswith(".hkx") and "skeleton" not in e.name.lower():
                src[Path(e.name).stem.lower()] = (e, comp)

    def conv(stem: str) -> bytes:
        e, comp = src[stem]
        anim = ERAnim.from_bytes(e.data, compendium=comp)
        binding = anim.animation_container.hkx_binding
        binding.transformTrackToBoneIndices = [reverse[i] for i in binding.transformTrackToBoneIndices]
        return common._convert_er_anim_1to1(anim, names, (ref[0][order], ref[1][order]))

    have = {Path(e.name).stem.lower(): e.data for e in Binder.from_path(a.anibnd).entries}
    probe = conv("a000_003000")
    if probe != have["a00_3000"]:
        raise SystemExit("self-check failed: a000_003000 no longer converts into the port's a00_3000")

    a.out.mkdir(parents=True, exist_ok=True)
    manifest = {"bones": len(names), "slots": {}}
    for slot, clip in PARRY_CLIPS.items():
        data = conv(clip)
        hk = DSRAnim.from_bytes(data).animation_container.hkx_animation
        if hk.numberOfTransformTracks != len(names):
            raise SystemExit(f"{slot}: {hk.numberOfTransformTracks} tracks, expected {len(names)}")
        (a.out / f"a00_{slot}.hkx").write_bytes(data)
        manifest["slots"][str(slot)] = {"clip": clip, "bytes": len(data), "duration": round(float(hk.duration), 3),
                                        "sha256": hashlib.sha256(data).hexdigest()}
    (a.out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("PARRY_CLIPS_OK", json.dumps(manifest["slots"]))
    return 0


def _order(runtime_order, er_chr: Path, work: Path):
    # runtime_order reads <NUXE_CHR>/<chr_id>.anibnd.dcx and <work_dir>/<chr_id>_dsr.flver; give both the c5810 name.
    import shutil
    shutil.copyfile(er_chr / f"{SOURCE_CHR}.anibnd.dcx", work / f"{TARGET_CHR}.anibnd.dcx")
    return runtime_order(SimpleNamespace(NUXE_CHR=work), SimpleNamespace(chr_id=TARGET_CHR, work_dir=work))


if __name__ == "__main__":
    sys.exit(main())
