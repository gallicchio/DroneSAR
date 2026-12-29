"""The antenna panel for the picture of the wave leaving it, by Blender; run by tutorial/fig_field.py.

    blender -b -t 4 --python tutorial/scene_panel.py -- PANEL_FOLDER SAMPLES out.png WxH

The solids are mech/build/panel (mm), turned so that the patches look along +z. Beside the picture goes out.npz: the depth of every pixel and its ray."""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

folder, samples, out, dims = sys.argv[sys.argv.index("--") + 1:]
W, H = map(int, dims.split("x"))
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
LOOK = {"patch": ((0.93, 0.60, 0.33), 0.32, 1.0), "thin board": ((0.03, 0.22, 0.10), 0.4, 0), "bare board": ((0.60, 0.55, 0.36), 0.5, 0), "board on copper": ((0.62, 0.33, 0.13), 0.4, 0), "laminate": ((0.62, 0.58, 0.42), 0.5, 0), "gold plate": ((0.95, 0.7, 0.3), 0.25, 1), "white": ((0.75, 0.75, 0.73), 0.45, 0)}
for f, name, colour in json.load(open(os.path.join(folder, "scene.json")))["parts"]:
    raw = np.fromfile(os.path.join(folder, f), dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]), offset=84)
    v = raw["v"].reshape(-1, 3) @ np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])     # its front looks along -y there: here x to the right, y to the top edge, z ahead
    if name == "patch":
        v = v + np.array([0, 0, 0.75])                  # printed on the inside of the thin board: drawn on its outside, to be seen
    m = bpy.data.materials.get(colour)
    if not m:
        base, rough, metal = LOOK.get(colour, ((0.4, 0.4, 0.42), 0.4, 0.5))
        m = bpy.data.materials.new(colour)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = base + (1,), rough, metal
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], np.arange(len(v)).reshape(-1, 3).tolist())
    me.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new(name, me))
w = bpy.data.worlds.new("w")
s.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
d = bpy.data.lights.new("sun", "SUN")
d.energy, d.angle = 2.2, 0.15
o = bpy.data.objects.new("sun", d)
o.rotation_euler = Vector((0.5, 0.9, 1.1)).to_track_quat("Z", "Y").to_euler()
bpy.context.collection.objects.link(o)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
bpy.context.collection.objects.link(cam)
s.camera = cam
cam.data.lens, cam.data.clip_end = 62, 5000
eye, at = Vector((560, 330, 520)), Vector((0, -8, 128))
cam.location = eye
fwd = (at - eye).normalized()                           # the picture's up is the panel's top edge
right = fwd.cross(Vector((0, 1, 0))).normalized()
from mathutils import Matrix                            # noqa: E402
cam.matrix_world = Matrix.Translation(eye) @ Matrix((right, right.cross(fwd), -fwd)).transposed().to_4x4()
r = s.render
r.engine, r.resolution_x, r.resolution_y, r.filepath, r.film_transparent = "CYCLES", W, H, out, False
s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces = int(samples), False, 5
s.view_settings.view_transform = "Khronos PBR Neutral"
bpy.ops.render.render(write_still=True)
bpy.context.view_layer.update()
dg, m = bpy.context.evaluated_depsgraph_get(), cam.matrix_world
tr, br, bl, tl = [m @ q for q in cam.data.view_frame(scene=s)]
depth = np.full((H, W), np.inf, np.float32)
for j in range(H):
    for i in range(W):
        p = tl + (tr - tl) * ((i + 0.5) / W) + (bl - tl) * ((j + 0.5) / H)
        dr = (p - eye).normalized()
        hit, q, *_ = s.ray_cast(dg, eye, dr)
        if hit:
            depth[j, i] = (q - eye).length
np.savez(out[:-4] + ".npz", depth=depth, tl=np.array(tl), tr=np.array(tr), bl=np.array(bl), eye=np.array(eye), fwd=np.array(fwd), ortho=False)
