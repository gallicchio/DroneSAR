"""The board as a photograph: a scene for Blender (Cycles), run by tools/render.py.

    blender -b -t 8 --python tools/render_scene.py -- board.glb print.glb SAMPLES view=out.png@WIDTHxHEIGHT ...

The geometry is KiCad's own export of the board (every track, pour, opening of the mask and line of print) and of the parts' 3D models. KiCad writes one
flat colour for each material and calls most of them metal, so MATERIALS says what each colour is. It also cuts every via's hole out of the print,
where the board has ink on a covered via: letters with gaps. So the print comes from print.glb, the same board without its vias. Lengths here are millimetres.
"""
import math
import sys

import bpy
from mathutils import Vector

# the colour KiCad exports (linear) -> name, base colour, metal, roughness
MATERIALS = [
    ((0.08, 0.20, 0.14), "mask", (0.004, 0.085, 0.030), 0, 0.22),
    ((1.0, 1.0, 1.0), "print", (0.80, 0.80, 0.78), 0, 0.55),
    ((0.42, 0.45, 0.29), "laminate", (0.30, 0.27, 0.12), 0, 0.6),
    ((0.70, 0.61, 0.0), "gold on copper", (0.90, 0.66, 0.30), 1, 0.27),
    ((0.50, 0.50, 0.50), "copper", (0.90, 0.66, 0.30), 1, 0.27),
    ((0.692, 0.42, 0.051), "gold", (0.95, 0.70, 0.30), 1, 0.20),
    ((0.709, 0.504, 0.21), "gold", (0.95, 0.70, 0.30), 1, 0.20),
    ((0.523, 0.523, 0.554), "steel", (0.66, 0.67, 0.69), 1, 0.30),
    ((0.645, 0.638, 0.572), "tin", (0.75, 0.75, 0.74), 1, 0.33),
    ((0.119, 0.059, 0.038), "capacitor", (0.29, 0.17, 0.09), 0, 0.45),
    ((0.778, 0.770, 0.626), "alumina", (0.75, 0.75, 0.72), 0, 0.5),
    ((0.692, 0.638, 0.448), "ceramic", (0.66, 0.62, 0.50), 0, 0.5),
    ((0.787, 0.787, 0.713), "PTFE", (0.82, 0.82, 0.78), 0, 0.5),
    ((0.848, 0.848, 0.848), "mark", (0.70, 0.70, 0.70), 0, 0.5),
    ((0.435, 0.398, 0.316), "mark", (0.55, 0.52, 0.45), 0, 0.5),
    ((0.015, 0.015, 0.015), "plastic", (0.020, 0.020, 0.022), 0, 0.42),
    ((0.061, 0.061, 0.061), "plastic", (0.022, 0.022, 0.024), 0, 0.42),
    ((0.095, 0.42, 0.167), "lens", (0.10, 0.45, 0.17), 0, 0.3),
    ((0.007, 0.008, 0.009), "resistor", (0.012, 0.012, 0.014), 0, 0.30),
]
# view -> azimuth of the camera (0: from the header's edge, 90: from the receive jacks), its height, lens in mm (0: orthographic)
VIEWS = {"angle": (-24, 46, 100), "top": (0, 90, 0), "bottom": (0, -90, 0)}
WITHOUT = {"top": ("SH1", "SH2", "SH3")}                                # the shield frames would hide the circuit under their rims


def materials():
    for m in bpy.data.materials:
        b = m.node_tree.nodes.get("Principled BSDF")
        c = tuple(b.inputs["Base Color"].default_value)[:3]
        far, (_, name, base, metal, rough) = min((sum((x - y) ** 2 for x, y in zip(c, r[0])), r) for r in MATERIALS)
        if far > 0.01:
            print("NOTE no material for the colour", [round(x, 3) for x in c], "nearest", name)
        b.inputs["Base Color"].default_value = base + (1.0,)
        b.inputs["Metallic"].default_value = metal
        b.inputs["Roughness"].default_value = rough
        m["what"] = name
        if name == "mask":                                              # the copper shows through it, as on the board
            b.inputs["Alpha"].default_value = 0.70
            b.inputs["Coat Weight"].default_value = 0.6
            b.inputs["Coat Roughness"].default_value = 0.12
        if name in ("plastic", "steel", "ceramic", "capacitor", "tin"):  # no part has a sharp edge
            v = m.node_tree.nodes.new("ShaderNodeBevel")
            v.samples, v.inputs["Radius"].default_value = 4, 0.05
            m.node_tree.links.new(v.outputs["Normal"], b.inputs["Normal"])


def smooth(mesh):
    """The turned parts come as loose triangles: join them and round what is nearly flat."""
    import bmesh
    for old in ("custom_normal", "sharp_edge", "sharp_face"):           # the export's own normals, one to a triangle's corner
        if old in mesh.attributes:
            mesh.attributes.remove(mesh.attributes[old])
    g = bmesh.new()
    g.from_mesh(mesh)
    bmesh.ops.remove_doubles(g, verts=g.verts, dist=1e-6)
    g.to_mesh(mesh)
    g.free()
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(32))


def light(name, at, size, watts, colour=(1, 1, 1)):
    d = bpy.data.lights.new(name, "AREA")
    d.shape, d.size, d.size_y, d.energy, d.color = "RECTANGLE", size[0], size[1], watts, colour
    o = bpy.data.objects.new(name, d)
    o.location = at
    o.rotation_euler = (-Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)
    return o


def world(up):
    """Bright on the side the camera is on, dark behind the board: what the metal reflects."""
    w = bpy.data.worlds.new("studio")
    bpy.context.scene.world = w
    w.use_nodes = True
    n, k = w.node_tree.nodes, w.node_tree.links
    c, sep, ramp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
    k.new(c.outputs["Generated"], sep.inputs[0])
    k.new(sep.outputs["Z"], ramp.inputs[0])
    e = ramp.color_ramp.elements
    dark, bright = (0.10, 0.11, 0.13, 1), (0.85, 0.90, 1.0, 1)
    e[0].position, e[0].color = 0.0, dark if up > 0 else bright
    e[1].position, e[1].color = 1.0, bright if up > 0 else dark
    k.new(ramp.outputs[0], n["Background"].inputs[0])
    n["Background"].inputs[1].default_value = 0.55


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    glb, ink, samples, jobs = a[0], a[1], int(a[2]), a[3:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    s = bpy.context.scene
    root = next(o for o in bpy.data.objects if o.parent is None)
    holed = [o for o in root.children if o.type == "MESH" and all(min(m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:3]) > 0.99 for m in o.data.materials)]
    if len(holed) != 2:
        raise SystemExit("expected the print of two sides, found %d" % len(holed))
    for o in holed:
        bpy.data.objects.remove(o)
    known = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=ink)
    new = next(o for o in set(bpy.data.objects) - known if o.parent is None)
    for o in list(new.children):
        o.parent = root
    bpy.data.objects.remove(new)
    parts = [o for o in bpy.data.objects if o.type == "MESH"]
    board = max(parts, key=lambda o: max(o.dimensions))
    materials()
    for mesh in {o.data for o in parts if o.parent != root}:            # the parts; the board's own copper, mask and print are flat
        smooth(mesh)
    bpy.context.view_layer.update()
    corners = [board.matrix_world @ Vector(c) for c in board.bound_box]
    mid = sum(corners, Vector()) / 8
    root.scale = [x * 1000 for x in root.scale]
    root.location = -mid * 1000
    bpy.context.view_layer.update()
    box = [o.matrix_world @ Vector(c) for o in parts for c in o.bound_box]
    low, high = min(p.z for p in box), max(p.z for p in box)
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising = samples, False            # Ubuntu's Blender has no denoiser: samples instead
    s.cycles.use_adaptive_sampling = False
    s.cycles.max_bounces, s.cycles.transparent_max_bounces, s.cycles.caustics_reflective = 6, 8, False
    s.cycles.sample_clamp_indirect, s.cycles.blur_glossy = 1.5, 1.0     # no glitter between steel walls
    s.render.film_transparent = True
    s.view_settings.view_transform = "Khronos PBR Neutral"
    s.view_settings.look = "None"
    s.render.image_settings.file_format, s.render.image_settings.color_mode = "PNG", "RGBA"
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    bpy.context.collection.objects.link(cam)
    s.camera = cam
    cam.data.clip_end = 5000
    for job in jobs:
        view, rest = job.split("=", 1)
        out, size = rest.rsplit("@", 1)
        s.render.resolution_x, s.render.resolution_y = map(int, size.split("x"))
        az, el, lens = VIEWS[view]
        up = 1 if el > 0 else -1
        for o in [o for o in bpy.data.objects if o.type == "LIGHT" or o.name.startswith("floor")]:
            bpy.data.objects.remove(o)
        world(up)
        side = 1 if up > 0 else -1                                      # the back is seen mirrored: the key light stays at the upper left
        light("key", (-150 * side, 110, 260 * up), (100, 100), 900000, (1.0, 0.97, 0.93))
        light("fill", (230 * side, -120, 170 * up), (220, 120), 330000 if up > 0 else 520000, (0.90, 0.95, 1.0))
        light("strip", (0, 260, 120 * up), (320, 40), 180000)
        if lens:                                                        # a floor that shows only the shadow falling on it
            bpy.ops.mesh.primitive_plane_add(size=1200, location=(0, 0, low - 0.1))
            floor = bpy.context.object
            floor.name, floor.is_shadow_catcher = "floor", True
        z, e = math.radians(az), math.radians(el)
        look = Vector((math.sin(z) * math.cos(e), -math.cos(z) * math.cos(e), math.sin(e)))
        q = (-look).to_track_quat("-Z", "Y")
        if abs(el) == 90:                                               # the header's edge down, seen from either side
            q = Vector((0, 0, -up)).to_track_quat("-Z", "Y")
        cam.rotation_euler = q.to_euler()
        cam.data.type = "PERSP" if lens else "ORTHO"
        cam.data.lens = lens or 50
        hidden = WITHOUT.get(view, ())
        for o in parts:
            o.hide_render = any(o.parent and o.parent.name.startswith(n) for n in hidden)
        if lens:
            cam.location = look * 400
            bpy.context.view_layer.update()
            at, _ = cam.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), [x for p in box for x in p])
            cam.location = Vector(at) + look * (Vector(at).length * 0.03)
        else:                                                           # looking straight down: the picture's middle over the board's and its jacks'
            (x0, x1), (y0, y1) = ((min(p[i] for p in box), max(p[i] for p in box)) for i in (0, 1))
            cam.location = ((x0 + x1) / 2, (y0 + y1) / 2, 300 * up)
            cam.data.ortho_scale = 1.03 * max(x1 - x0, (y1 - y0) * s.render.resolution_x / s.render.resolution_y)
        s.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print("rendered", view)


if __name__ == "__main__":
    main()
