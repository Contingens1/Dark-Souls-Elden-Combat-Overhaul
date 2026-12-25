"""podglad.py (runs in Blender): renders the visible map pieces around the arena with their colour textures, to look at them from anywhere; --light GAIN multiplies them with the light of the vertices (light map x colour).
blender -b --factory-startup -P tools/arena_capra/podglad.py -- NAME PREFIX "cam;cam;..." [--hide a,b] [--w 1280]
cam = top:X,Z,WIDTH,YTOP (orthographic from above, everything above YTOP cut off) or eye:X,Y,Z,TX,TY,TZ,FOV. Game axes (left-handed, Y up); Blender gets (x, z, y)."""
import json, math, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:]; name, prefix, cams = A[0], str(Path(A[1]).absolute()), A[2]; opt = dict(zip(A[3::2], A[4::2])); hide = [h for h in opt.get("--hide", "").split(",") if h]
C = Path(__file__).resolve().parents[2] / "work/analizy/arena_capra/cache"; D = np.load(C / f"{name}_podglad.npz"); info = json.loads(str(D["info"]))
bpy.ops.wm.read_factory_settings(use_empty=True); mats = {}; GAIN = float(opt.get("--light", 0))


def material(t, alpha):
    if (t, alpha) in mats: return mats[t, alpha]
    m = bpy.data.materials.new(t or "none"); m.use_nodes = True; N = m.node_tree.nodes; f = C / "tex" / f"{t.lower()}.dds"
    m.use_backface_culling = True; N.clear(); o = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission")
    if f.exists() and GAIN:   # colour = texture x light of the vertex x gain; alpha = texture x vertex (only the _Alp materials use the one of the vertex)
        i = N.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(str(f)); a = N.new("ShaderNodeVertexColor"); a.layer_name = "light"; x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = 1; ln = m.node_tree.links.new; ln(i.outputs[0], x.inputs[6]); ln(a.outputs[0], x.inputs[7]); ln(x.outputs[2], e.inputs[0]); e.inputs[1].default_value = GAIN
        if alpha:
            mix = N.new("ShaderNodeMixShader"); tr = N.new("ShaderNodeBsdfTransparent"); y = N.new("ShaderNodeMath"); y.operation = "MULTIPLY"; ln(i.outputs[1], y.inputs[0]); y.inputs[1].default_value = 1
            if alpha == 2: ln(a.outputs[1], y.inputs[1])
            ln(y.outputs[0], mix.inputs[0]); ln(tr.outputs[0], mix.inputs[1]); ln(e.outputs[0], mix.inputs[2]); ln(mix.outputs[0], o.inputs[0])
            if alpha == 2: m.surface_render_method = "BLENDED"
        else: ln(e.outputs[0], o.inputs[0])
    elif f.exists():
        i = N.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(str(f)); m.node_tree.links.new(i.outputs[0], e.inputs[0])
        if alpha:
            mix = N.new("ShaderNodeMixShader"); tr = N.new("ShaderNodeBsdfTransparent"); m.node_tree.links.new(i.outputs[1], mix.inputs[0]); m.node_tree.links.new(tr.outputs[0], mix.inputs[1]); m.node_tree.links.new(e.outputs[0], mix.inputs[2]); m.node_tree.links.new(mix.outputs[0], o.inputs[0])
        else: m.node_tree.links.new(e.outputs[0], o.inputs[0])
    else: e.inputs[0].default_value = (1, 0, 1, 1); m.node_tree.links.new(e.outputs[0], o.inputs[0])
    mats[t, alpha] = m; return m


for k, (n, t, mtd) in enumerate(info):
    if any(n.startswith(h) for h in hide): continue
    v, u, i = D[f"v{k}"][:, [0, 2, 1]], D[f"u{k}"], D[f"i{k}"]; me = bpy.data.meshes.new(n); me.from_pydata(v.tolist(), [], i[:, [0, 1, 2]].tolist())
    uv = me.uv_layers.new(); f = np.zeros(len(me.loops) * 2, "f4"); L = np.zeros(len(me.loops), "i4"); me.loops.foreach_get("vertex_index", L); f[0::2] = u[L, 0]; f[1::2] = 1 - u[L, 1]; uv.data.foreach_set("uv", f)
    at = me.color_attributes.new("light", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", D[f"c{k}"].astype("f4").ravel()) if f"c{k}" in D else None
    me.materials.append(material(t, 2 if "_Alp" in mtd else int("Edge" in mtd or "Foliage" in mtd))); o = bpy.data.objects.new(n, me); bpy.context.collection.objects.link(o)
S = bpy.context.scene; S.render.engine = next(e for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if e in [x.identifier for x in type(S.render).bl_rna.properties["engine"].enum_items] or e == "BLENDER_EEVEE_NEXT")
S.render.resolution_x = int(opt.get("--w", 1280)); S.render.resolution_y = int(opt.get("--h", 0)) or S.render.resolution_x * 9 // 16; S.view_settings.view_transform = "Standard"; W = bpy.data.worlds.new("w"); S.world = W; W.use_nodes = True; W.node_tree.nodes["Background"].inputs[0].default_value = (1, 0, 1, 1)
try: S.eevee.taa_render_samples = 8
except AttributeError: pass
for k, c in enumerate(x for x in cams.split(";") if x):
    kind, v = c.split(":"); v = [float(x) for x in v.split(",")]; cam = bpy.data.cameras.new(kind); o = bpy.data.objects.new(kind, cam); bpy.context.collection.objects.link(o); S.camera = o; cam.clip_end = 2000
    if kind == "top": cam.type = "ORTHO"; cam.ortho_scale = v[2]; o.location = (v[0], v[1], v[3] + 100); o.rotation_euler = (0, 0, 0); cam.clip_start = 100
    else: cam.lens_unit = "FOV"; cam.angle = math.radians(v[6]); cam.clip_start = .05; p, q = Vector((v[0], v[2], v[1])), Vector((v[3], v[5], v[4])); o.location = p; o.rotation_euler = (q - p).to_track_quat("-Z", "Y").to_euler()
    S.render.filepath = f"{prefix}_{k}.png"; bpy.ops.render.render(write_still=True); print("RENDER", S.render.filepath, c)
