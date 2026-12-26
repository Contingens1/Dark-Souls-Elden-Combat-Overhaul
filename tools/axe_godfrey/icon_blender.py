"""blender --background --factory-startup --python icon_blender.py -- WORKDIR : renders the head of the axe for the inventory icon.
Reads WORKDIR/mesh.npz (P, N, UV, F) and a.png / s.png / n.png written by icon.py, writes WORKDIR/render.png (640 x 720, transparent)."""
import sys, math
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
W = Path(sys.argv[sys.argv.index("--") + 1]); D = np.load(W / "mesh.npz")
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
P, UV, F = D["P"], D["UV"], D["F"]
me = bpy.data.meshes.new("axe"); me.from_pydata([tuple(map(float, p)) for p in P], [], [tuple(map(int, f)) for f in F]); lay = me.uv_layers.new(name="uv")
for l in me.loops: u, v = UV[l.vertex_index]; lay.data[l.index].uv = (float(u), 1 - float(v))
for p in me.polygons: p.use_smooth = True
ob = bpy.data.objects.new("axe", me); bpy.context.collection.objects.link(ob)
m = bpy.data.materials.new("m"); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
def img(name, data):
    n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(str(W / name)); n.image.colorspace_settings.name = "Non-Color" if data else "sRGB"; return n
a = img("a.png", False); g = nt.nodes.new("ShaderNodeBrightContrast"); g.inputs["Bright"].default_value = .06; nt.links.new(a.outputs["Color"], g.inputs["Color"]); nt.links.new(g.outputs["Color"], b.inputs["Base Color"]); nt.links.new(a.outputs["Alpha"], b.inputs["Alpha"])
s = img("s.png", True); sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(s.outputs["Color"], sp.inputs[0]); nt.links.new(sp.outputs[0], b.inputs["Roughness"]); nt.links.new(sp.outputs[1], b.inputs["Metallic"])
n = img("n.png", True); nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.6; nt.links.new(n.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"]); me.materials.append(m)
# head up, blade to the left, leaning like the stock greataxe icon
ob.rotation_euler = (math.radians(-90), math.radians(-14), 0); bpy.context.view_layer.update()
H = np.array([ob.matrix_world @ Vector(p) for p in P[P[:, 1] < -.60]]); c = (H.min(0) + H.max(0)) / 2; w = H[:, 0].max() - H[:, 0].min(); h = H[:, 2].max() - H[:, 2].min(); print("head", w, h, "axes", H.min(0), H.max(0))
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; co = bpy.data.objects.new("c", cam); bpy.context.collection.objects.link(co); bpy.context.scene.camera = co
cam.ortho_scale = max(h * 1.32, w * 1.2 * 720 / 640); co.location = (c[0], c[1] - 5, c[2] - h * .13); co.rotation_euler = (math.radians(90), 0, 0)
def sun(rot, e, col=(1, 1, 1), ang=.3):
    l = bpy.data.lights.new("s", "SUN"); l.energy, l.color, l.angle = e, col, ang; o = bpy.data.objects.new("s", l); o.rotation_euler = [math.radians(x) for x in rot]; bpy.context.collection.objects.link(o)
sun((50, -45, 0), 7, (1, .96, .88)); sun((70, 60, 0), 3, (.75, .85, 1)); sun((20, 0, 0), 2.5)
wd = bpy.data.worlds.new("w"); bpy.context.scene.world = wd; wd.use_nodes = True; bg = next(x for x in wd.node_tree.nodes if x.type == "BACKGROUND"); bg.inputs[0].default_value = (.62, .58, .54, 1); bg.inputs[1].default_value = .9
r = bpy.context.scene; r.render.engine = "CYCLES"; r.cycles.samples = 48; r.cycles.use_denoising = False; r.render.film_transparent = True; r.view_settings.view_transform = "Standard"; r.render.resolution_x, r.render.resolution_y = 640, 720; r.render.image_settings.color_mode = "RGBA"; r.render.filepath = str(W / "render.png"); bpy.ops.render.render(write_still=True)
