"""Use a common FLVER/Havok bone order, with weighted joints first."""
from __future__ import annotations

from contextlib import contextmanager


def runtime_order(common, spec):
    from soulstruct.containers import Binder
    from soulstruct.flver import FLVER
    from soulstruct.havok.fromsoft.eldenring import SkeletonHKX

    src = Binder.from_path(common.NUXE_CHR / f"{spec.chr_id}.anibnd.dcx")
    skeleton = SkeletonHKX.from_binder_entry(
        next(e for e in src.entries if e.name.lower() == "skeleton.hkx")
    ).skeleton
    flver = FLVER.from_path(spec.work_dir / f"{spec.chr_id}_dsr.flver")
    names = [b.name for b in skeleton.bones]
    if set(names) != {b.name for b in flver.bones} - {"Model_Dmy"}:
        raise ValueError("The Ordovis FLVER and HKX no longer share the same named skeleton")
    if any(mesh.bone_indices is None for mesh in flver.meshes):
        raise ValueError("Expected local bone indices in every Ordovis mesh palette")
    active = {flver.bones[int(i)].name for mesh in flver.meshes for i in mesh.bone_indices if i >= 0}
    indices = {n: i for i, n in enumerate(names)}
    required = {0}
    for name in active:
        index = indices[name]
        while index >= 0:
            required.add(index)
            parent = skeleton.bones[index].parent
            index = parent.index if parent else -1
    order = sorted(required) + [i for i in range(len(names)) if i not in required]
    return flver, order, [names[i] for i in order], required


def align_flver(common, spec):
    import numpy as np
    from soulstruct.flver import FLVER

    model, _, names, required = runtime_order(common, spec)
    path = spec.work_dir / f"{spec.chr_id}_dsr.flver"
    old_bones = model.bones
    old_ids = {b.name: i for i, b in enumerate(old_bones)}
    names.append("Model_Dmy")
    new_ids = {old_ids[name]: i for i, name in enumerate(names)}

    def index(old):
        return new_ids[old] if old >= 0 else old

    model.bones = [old_bones[old_ids[name]] for name in names]
    for b in model.bones:
        b.parent_bone_index = index(b.parent_bone_index)
        b.child_bone_index = index(b.child_bone_index)
        b.next_sibling_bone_index = index(b.next_sibling_bone_index)
        b.previous_sibling_bone_index = index(b.previous_sibling_bone_index)
    for mesh in model.meshes:
        mesh.default_bone_index = index(mesh.default_bone_index)
        mesh.bone_indices = np.array([index(i) for i in mesh.bone_indices], dtype=mesh.bone_indices.dtype)
    for d in model.dummies:
        d.parent_bone_index = index(d.parent_bone_index)
        d.attach_bone_index = index(d.attach_bone_index)

    model.refresh_bone_bounding_boxes(in_local_space=True)
    model.refresh_bounding_boxes()
    model.write(path)
    check = FLVER.from_path(path)
    if [b.name for b in check.bones] != names:
        raise ValueError("FLVER bone order did not survive write/readback")
    visible_max = max(int(i) for mesh in check.meshes for i in mesh.bone_indices)
    return {
        "visible_and_ancestor_bones": len(required), "visible_max_index": visible_max,
        "head_index": names.index("Head"), "flver_bones": len(names), "first": names[:10],
    }


@contextmanager
def align_havok(common, spec):
    """Reuse the conversion while writing identical skeleton and animation track orders."""
    _, order, names, _ = runtime_order(common, spec)
    reverse = {old: new for new, old in enumerate(order)}
    copy_src = common._copy_er_skel_into_dsr_template
    convert_src = common._convert_er_anim_1to1

    def copy_skeleton(source, destination):
        result = copy_src(source, destination)
        raw = result.skeleton.skeleton
        raw.bones = [raw.bones[i] for i in order]
        raw.referencePose = [raw.referencePose[i] for i in order]
        raw.parentIndices = [reverse.get(raw.parentIndices[i], -1) for i in order]
        for local in getattr(raw, "localFrames", ()):
            local.boneIndex = reverse[local.boneIndex]
        result.skeleton.refresh_bones()
        if [b.name for b in result.skeleton.bones] != names:
            raise ValueError("HKX bone order failed its readback")
        return result

    def convert(source, _names, reference, last_frame_only=False):
        indices = source.animation_container.hkx_binding.transformTrackToBoneIndices
        if not len(indices):
            raise ValueError("Source animation is missing its track-to-bone map")
        source.animation_container.hkx_binding.transformTrackToBoneIndices = [reverse[i] for i in indices]
        return convert_src(source, names, (reference[0][order], reference[1][order]), last_frame_only)

    common._copy_er_skel_into_dsr_template = copy_skeleton
    common._convert_er_anim_1to1 = convert
    try:
        yield
    finally:
        common._copy_er_skel_into_dsr_template = copy_src
        common._convert_er_anim_1to1 = convert_src
