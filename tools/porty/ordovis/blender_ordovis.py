"""Build the Ordovis model and animations in Blender background mode."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ordovis_spec import load_framework, make_spec, stage_source
from ordovis_rig import align_flver, align_havok


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--er", type=Path, required=True)
    parser.add_argument("--dsr", type=Path, required=True)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--step", choices=("model", "binders", "render"), required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    common, reference = load_framework(args.root, args.dsr, args.er)
    spec = make_spec(reference, args.stage)
    spec.work_dir.mkdir(parents=True, exist_ok=True)
    common.NUXE_CHR = stage_source(args.er, spec.work_dir)

    if args.step == "model":
        _, dds, alpha, albedo = common.build_dsr_tpf(spec, rebuild=True)
        arm, mesh = common.import_er_chrbnd_in_blender(spec)
        # Shared FLVER import marks material-mask meshes hidden in the viewport. The staging
        # configuration below strips masks after selecting the geometry for Ordovis.
        strip = common.strip_unwanted_submeshes(mesh, spec.drop_material_substrings)
        cloth = common.stabilize_crucible_cloth_weights(mesh, spec)
        bones = common.clean_armature_and_mesh_to_skeleton(arm, mesh, spec)
        common.reset_vertex_colors(mesh)
        materials = common.convert_materials_to_dsr(mesh, dds, alpha, spec)
        _, flver = common.export_and_patch_dsr_flver(arm, mesh, spec)
        rig = align_flver(common, spec)
        report = {
            "strip": strip, "cloth": cloth, "bones": bones, "materials": materials,
            "flver": flver, "albedo": albedo, "runtime_rig": rig,
        }
    elif args.step == "binders":
        with align_havok(common, spec):
            _, anibnd = common.build_anibnd(spec)
        _, chrbnd = common.build_chrbnd(spec, (spec.work_dir / "Skeleton.hkx").read_bytes())
        report = {"anibnd": anibnd, "chrbnd": chrbnd}
    else:
        from render_ordovis import render
        report = render(common, spec)

    (spec.work_dir / (args.step + ".json")).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Ordovis {args.step} OK")


if __name__ == "__main__":
    main()
