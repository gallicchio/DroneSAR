"""The three boards on each other, as a photograph: a scene for Blender, run by tools/render_stack.py. The boards are KiCad's own exports, as in
tools/render_scene.py; what is not a board (the Raspberry Pi, the spacers, plugs, leads, the pod's frame) is the solids of mech/pod.py, the same ones that are
checked for clashes.

    blender -b --python tools/stack_scene.py -- board BOARD.glb PRINT.glb OUT.blend                       one board, made ready once: reading KiCad's export takes minutes
    blender -b -t 5 --python tools/stack_scene.py -- SCENE_FOLDER head.blend digitizer.blend SAMPLES view=out.png@WxH ...
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector                                    # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_scene as R                                                # noqa: E402

# a colour's name in mech/parts.py -> base colour (linear), metal, roughness, how much light passes
LOOK = {
    "pi green": ((0.010, 0.135, 0.050), 0, 0.30, 0), "red": ((0.42, 0.012, 0.012), 0, 0.30, 0), "black": ((0.018, 0.018, 0.020), 0, 0.42, 0),
    "white": ((0.72, 0.72, 0.70), 0, 0.45, 0), "grey": ((0.10, 0.10, 0.11), 0, 0.45, 0), "blue": ((0.010, 0.09, 0.55), 0, 0.40, 0),
    "steel": ((0.50, 0.51, 0.53), 1, 0.34, 0), "tin": ((0.75, 0.75, 0.74), 1, 0.33, 0), "aluminium": ((0.55, 0.56, 0.58), 1, 0.42, 0),
    "brass": ((0.86, 0.62, 0.28), 1, 0.30, 0), "gold": ((0.95, 0.70, 0.30), 1, 0.22, 0), "gold plate": ((0.95, 0.70, 0.30), 1, 0.22, 0),
    "yellow": ((0.80, 0.50, 0.015), 0, 0.42, 0), "green": ((0.02, 0.45, 0.06), 0, 0.35, 0), "clear": ((0.80, 0.83, 0.85), 0, 0.15, 0.7),
    "cable": ((0.022, 0.050, 0.16), 0, 0.45, 0), "coax": ((0.015, 0.045, 0.20), 0, 0.40, 0), "print": ((0.045, 0.047, 0.052), 0, 0.62, 0), "pad": ((0.28, 0.42, 0.55), 0, 0.7, 0),
    "tube": ((0.60, 0.58, 0.44), 0, 0.35, 0), "laminate": ((0.62, 0.58, 0.42), 0, 0.5, 0), "thin board": ((0.012, 0.16, 0.06), 0, 0.30, 0), "bare board": ((0.60, 0.55, 0.36), 0, 0.40, 0), "board on copper": ((0.62, 0.33, 0.13), 0, 0.35, 0), "patch": ((0.93, 0.62, 0.35), 1, 0.30, 0), "airframe": ((0.13, 0.14, 0.16), 0, 0.42, 0), "beam": ((0.10, 0.45, 0.95), 0, 0.6, 0), "propeller": ((0.05, 0.05, 0.06), 0, 0.5, 0), "wood": ((0.62, 0.44, 0.25), 0, 0.55, 0), "carbon": ((0.02, 0.02, 0.022), 0, 0.35, 0), "red wire": ((0.55, 0.01, 0.01), 0, 0.5, 0),
}
# view -> azimuth of the camera (0: from the header's edge, the south; 90: from the receive jacks, the east), its height, lens in mm
VIEWS = {"above": (-38, 27, 90), "below": (-38, -28, 90), "side": (-90, 4, 120), "pod": (150, 22, 90), "podback": (-30, 24, 90), "podside": (90, 2, 120), "flying": (142, 11, 70), "x6": (148, 16, 90), "x6back": (-32, 24, 90), "apart": (-38, -30, 90), "panel": (36, 18, 100), "panelback": (152, 16, 100)}
# the picture "apart": how far each thing is moved up or down, by the beginning of its name; a board by its own name
APART = {"head": 62, "header": 62, "heat": 34, "washer": 34, "standoff head": 16, "digitizer": 0, "socket": 0, "J": 0, "standoff digitizer": -26, "carrier": -40, "standoff pi": -52,
         "screw pi low": -92, "screw pi": -30, "nut": -54, "converter": -52, "pi ": -72}
FORWARD = {"panel": (("panel patch", 46), ("patch", 46), ("panel spacer", 14), ("panel post", 14), ("panel screw", 58))}      # one panel, drawn apart along its axis
AWAY = ("rj45", "ethernet")                                             # and what is left out of it


def look(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    base, metal, rough, through = LOOK[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = base + (1.0,)
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metal, rough
    b.inputs["Transmission Weight"].default_value = through
    if name in ("beam", "propeller"):
        b.inputs["Alpha"].default_value = 0.07 if name == "beam" else 0.10
    if name == "thin board":                                            # 0.6 mm of FR-4 and green mask: the copper on its far side shows through
        b.inputs["Alpha"].default_value = 0.72
    if name == "bare board":                                            # the same without the mask, round each patch
        b.inputs["Alpha"].default_value = 0.85
    if not metal or name in ("steel", "aluminium"):
        v = m.node_tree.nodes.new("ShaderNodeBevel")
        v.samples, v.inputs["Radius"].default_value = 4, 0.15
        m.node_tree.links.new(v.outputs["Normal"], b.inputs["Normal"])
    return m


def ready(glb, ink, out):
    """One of KiCad's exports in millimetres, its middle over the origin and the middle of its laminate at z = 0, with the materials of render_scene.py: saved."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb)
    root = next(o for o in set(bpy.data.objects) - before if o.parent is None)
    holed = [o for o in root.children if o.type == "MESH" and all(min(m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:3]) > 0.99 for m in o.data.materials)]
    if ink != "-":
        for o in holed:
            bpy.data.objects.remove(o)
        known = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=ink)
        new = next(o for o in set(bpy.data.objects) - known if o.parent is None)
        for o in list(new.children):
            o.parent = root
        bpy.data.objects.remove(new)
    mine = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
    bpy.context.view_layer.update()
    lam = max((o for o in mine if o.parent == root and min(o.dimensions) > 1e-3), key=lambda o: o.dimensions.x * o.dimensions.y)  # the laminate: the widest thick piece
    c = [lam.matrix_world @ Vector(v) for v in lam.bound_box]
    mid = sum(c, Vector()) / 8
    root.scale = [v * 1000 for v in root.scale]
    root.location = -mid * 1000
    print("board %s: laminate %s mm" % (os.path.basename(glb), [round(v * 1000, 2) for v in lam.dimensions]))
    for mesh in {o.data for o in mine if o.parent != root}:
        R.smooth(mesh)
    R.materials()
    bpy.ops.wm.save_as_mainfile(filepath=out)


def board(blend, top, t, below=False, south=0.0):
    """A board of render_stack.ready, its upper face at z = top; below: its file is drawn as seen from below, so it is turned over about x;
    south: how much further south than the head it reaches (their north edges are one above the other)."""
    with bpy.data.libraries.load(blend) as (there, here):
        here.objects = list(there.objects)
    mine = [o for o in here.objects if o is not None]
    for o in mine:
        bpy.context.collection.objects.link(o)
    root = next(o for o in mine if o.parent is None)
    if below:
        bpy.context.view_layer.update()                                 # or its matrix is still the identity, and the board a speck of a thousandth
        root.matrix_world = Matrix.Rotation(math.pi, 4, "X") @ root.matrix_world
    root.location.z += top - t / 2
    root.location.y -= south / 2
    return [o for o in mine if o.type == "MESH"], root


def solid(path, name, colour):
    """One of mech/pod.py's meshes. Read here and not by Blender's importer, which looks at the whole scene again for each: two minutes for a hundred bolts."""
    raw = np.fromfile(path, dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]), offset=84)
    v, back = np.unique(raw["v"].reshape(-1, 3).round(5), axis=0, return_inverse=True)
    t = back.reshape(-1, 3)
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])]
    m = bpy.data.meshes.new(name)
    m.from_pydata(v.tolist(), [], t.tolist())
    m.materials.append(look(colour))
    m.shade_smooth()
    m.set_sharp_from_angle(angle=math.radians(32))
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    return o


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    if a[0] == "board":
        return ready(*a[1:4])
    folder, blends, samples, jobs = a[0], a[1:3], int(a[3]), a[4:]
    scene = json.load(open(os.path.join(folder, "scene.json"), encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    parts, loose = [], []
    for name, blend in list(zip(("head", "digitizer"), blends))[:len(scene["boards"])]:
        mine, root = board(blend, scene["boards"][name], scene["thickness"], name in scene.get("below", ()), scene.get("south", {}).get(name, 0.0))
        parts += mine
        loose.append((name, root, mine))
    for f, name, colour in scene["parts"]:
        parts.append(solid(os.path.join(folder, f), name, colour))
        loose.append((name, parts[-1], parts[-1:]))
    bpy.context.view_layer.update()
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising, s.cycles.use_adaptive_sampling = samples, False, False
    s.cycles.max_bounces, s.cycles.transparent_max_bounces, s.cycles.caustics_reflective = 6, 8, False
    s.cycles.sample_clamp_indirect, s.cycles.blur_glossy = 1.5, 1.0
    s.render.film_transparent = True
    s.view_settings.view_transform, s.view_settings.look = "Khronos PBR Neutral", "None"
    s.render.image_settings.file_format, s.render.image_settings.color_mode = "PNG", "RGBA"
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    bpy.context.collection.objects.link(cam)
    s.camera, cam.data.clip_end = cam, 9000
    for job in jobs:
        view, rest = job.split("=", 1)
        out, dims = rest.rsplit("@", 1)
        s.render.resolution_x, s.render.resolution_y = map(int, dims.split("x"))
        az, el, lens = VIEWS[view]
        up = 1 if el > 0 else -1
        for name, o, mine in loose:                                     # where each thing is in this picture
            if "z" not in o:
                o["z"] = o.location.z
            o.location.z = o["z"] + (APART[max((k for k in APART if name.startswith(k)), key=len)] if view == "apart" and not name.startswith(AWAY) else 0)
            if "y" not in o:
                o["y"] = o.location.y
            o.location.y = o["y"] - next((d for start, d in FORWARD["panel"] if name.startswith(start)), 0) * view.startswith("panel")
            for m in mine:
                m.hide_render = view == "apart" and name.startswith(AWAY)
        bpy.context.view_layer.update()
        box = [o.matrix_world @ Vector(c) for o in parts if not o.hide_render for c in o.bound_box]
        low = min(p.z for p in box)
        mid = Vector([(min(p[i] for p in box) + max(p[i] for p in box)) / 2 for i in range(3)])
        k = max(max(p[i] for p in box) - min(p[i] for p in box) for i in range(3)) / 120
        for o in [o for o in bpy.data.objects if o.type == "LIGHT" or o.name.startswith("floor")]:
            bpy.data.objects.remove(o)
        if "thin board" in bpy.data.materials:                          # in the picture of one panel its front board is glass, or it would hide the slots
            bpy.data.materials["thin board"].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.22 if view == "panel" else 0.72
        for bare in ("bare board", "board on copper"):
            if bare in bpy.data.materials:
                bpy.data.materials[bare].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.20 if view == "panel" else 0.85
        R.world(up)
        z, e = math.radians(az), math.radians(el)
        eye = Vector((math.sin(z) * math.cos(e), -math.cos(z) * math.cos(e), math.sin(e)))
        right = Vector((math.cos(z), math.sin(z), 0))
        front = Vector((eye.x, eye.y, 0)).normalized()

        def lamp(name, r, f, h, area, watts, colour=(1, 1, 1)):         # placed by the camera's own right, front and up
            v = (right * r + front * f + Vector((0, 0, h * up))) * k
            o = R.light(name, tuple(v), (area[0] * k, area[1] * k), watts * k * k, colour)
            o.location = Vector(o.location) + mid
        lamp("key", -190, 90, 230, (130, 130), 560000, (1.0, 0.97, 0.93))
        lamp("fill", 240, 160, 90, (220, 140), 300000, (0.90, 0.95, 1.0))
        lamp("strip", 0, -240, 150, (320, 50), 180000)
        if up > 0 and view != "flying":
            bpy.ops.mesh.primitive_plane_add(size=2400, location=(mid.x, mid.y, low - 0.1))
            floor = bpy.context.object
            floor.name, floor.is_shadow_catcher = "floor", True
        cam.rotation_euler = (-eye).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        cam.location = mid + eye * 400
        bpy.context.view_layer.update()
        at, _ = cam.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), [x for p in box for x in p])
        cam.location = Vector(at) + eye * ((Vector(at) - mid).length * 0.03)
        s.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print("rendered", view)


main()
