"""Round-trip inspect and render the packed DSR mesh and poses with Blender."""
from __future__ import annotations



import bpy
from mathutils import Vector

from ordovis_spec import TARGET_CHR


class ImportLog:
    def debug(self, message):
        pass

    def info(self, message):
        print(message)

    warning = info
    error = info


def render(common, spec):
    from bl_ext.user_default.io_soulstruct.soulstruct.blender.animation.types import SoulstructAnimation
    from bl_ext.user_default.io_soulstruct.soulstruct.blender.flver.models.types import FLVERBoneDataType
    from soulstruct.containers import Binder
    from soulstruct.havok.fromsoft.darksouls1r import AnimationHKX, SkeletonHKX

    common.reset_blender_scene()
    scene = bpy.context.scene
    scene.render.fps = 30
    s = scene.soulstruct_settings
    s.game_enum = "DARK_SOULS_DSR"
    s.also_export_to_game = False
    s.darksouls1r.game_root_str = str(common.DSR_ROOT)
    project = spec.root_dir / "dsr_project"
    project.mkdir(parents=True, exist_ok=True)
    s.darksouls1r.project_root_str = str(project)

    chr_dir = spec.files_dir / "chr"
    result = bpy.ops.import_scene.flver(directory=str(chr_dir), files=[{"name": f"{TARGET_CHR}.chrbnd.dcx"}])
    if result != {"FINISHED"}:
        raise RuntimeError(f"DSR model did not import: {result}")
    arm = next(obj for obj in bpy.data.objects if obj.type == "ARMATURE")
    mesh = next(obj for obj in bpy.data.objects if obj.type == "MESH")
    binder = Binder.from_path(chr_dir / f"{TARGET_CHR}.anibnd.dcx")
    skeleton = SkeletonHKX.from_binder_entry(next(e for e in binder.entries if e.name.lower() == "skeleton.hkx"))
    entries = {entry.name.lower(): entry for entry in binder.entries}

    def pose(suffix, frame):
        name = f"a00_{suffix}"
        animation = AnimationHKX.from_binder_entry(entries[f"{name}.hkx"])
        SoulstructAnimation.new_from_hkx_animation(
            ImportLog(), bpy.context, animation, skeleton, name, arm, TARGET_CHR, FLVERBoneDataType.EDIT,
        )
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        return list(arm.matrix_world @ arm.pose.bones["Pelvis"].head)

    rest = {v.index: v.co.copy() for v in mesh.data.vertices}
    skirt = set()
    for poly in mesh.data.polygons:
        material = mesh.data.materials[poly.material_index]
        if material and material.name.startswith(("BD_N ", "BD_N_Chain ")):
            skirt.update(poly.edge_keys)
    if not skirt:
        raise ValueError("No edges found for the Ordovis skirt")
    group_names = [group.name.lower() for group in mesh.vertex_groups]
    hand_verts = set()
    for v in mesh.data.vertices:
        if any("finger" in group_names[g.group] and g.weight > 0.45 for g in v.groups):
            hand_verts.add(v.index)
    hand = {tuple(edge.vertices) for edge in mesh.data.edges if set(edge.vertices) <= hand_verts}

    def stretch(edges):
        evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        posed = evaluated.to_mesh()
        try:
            ratios = []
            for a, b in edges:
                mesh_length = (rest[a] - rest[b]).length
                if mesh_length > 0.005:
                    ratios.append((posed.vertices[a].co - posed.vertices[b].co).length / mesh_length)
            return round(max(ratios, default=1.0), 3)
        finally:
            evaluated.to_mesh_clear()

    death_initial = pose("2200", 0)
    death_final = pose("2200", 250)
    death_skirt = stretch(skirt)
    corpse = pose("2250", 0)

    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = "ORTHO"
    world = bpy.data.worlds.new("Inspection")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.18, 0.19, 0.21, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.42

    for name, location, energy, size in (
        ("Key", (-3.0, -4.5, 6.0), 680, 4.5),
        ("Fill", (4.0, -2.0, 3.2), 470, 4.0),
        ("Rim", (2.5, 3.5, 5.2), 900, 3.5),
    ):
        data = bpy.data.lights.new(name, "AREA")
        light = bpy.data.objects.new(name, data)
        scene.collection.objects.link(light)
        light.location = location
        light.rotation_euler = (Vector((0, 0, 1.4)) - light.location).to_track_quat("-Z", "Y").to_euler()
        data.energy = energy
        data.shape = "DISK"
        data.size = size

    for obj in bpy.data.objects:
        if obj.type in ("ARMATURE", "EMPTY"):
            obj.hide_render = True

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 960
    scene.render.resolution_y = 1060
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    spec.blender_dir.mkdir(parents=True, exist_ok=True)

    def photograph(label, suffix, frame, location, scale):
        pose(suffix, frame)
        bbox = [mesh.matrix_world @ Vector(corner) for corner in mesh.bound_box]
        center = sum(bbox, Vector()) / len(bbox)
        center.z -= 0.025
        camera.location = center + Vector(location)
        camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.data.ortho_scale = scale
        scene.render.filepath = str(spec.blender_dir / f"{TARGET_CHR}_{label}.png")
        bpy.ops.render.render(write_still=True)

    photograph("swing", "3000", 25, (-3.3, -6.5, 0.9), 4.35)
    swing = {"skirt": stretch(skirt), "fingers": stretch(hand)}
    photograph("verify", "0000", 0, (3.4, -7.0, 0.65), 4.2)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(spec.blender_dir / f"{TARGET_CHR}_dsr_verify.blend"))

    return {
        "bones": len(arm.data.bones),
        "vertices": len(mesh.data.vertices),
        "materials": [m.name for m in mesh.data.materials if m],
        "images": sorted(im.name for im in bpy.data.images if im.size[0] > 4),
        "swing_edge_max_stretch_over_5mm": swing,
        "death_skirt_edge_max_stretch_over_5mm": death_skirt,
        "death_initial_pelvis": death_initial,
        "death_final_pelvis": death_final,
        "corpse_pelvis": corpse,
    }
