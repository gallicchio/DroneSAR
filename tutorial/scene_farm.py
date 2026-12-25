"""The farm of tutorial/radar.py as a photograph, for Blender: run by tutorial/stills.py.

    blender -b -t 6 --python tutorial/scene_farm.py -- NUMBERS.json FLYING_FOLDER SAMPLES view=out.png@WxH ...

NUMBERS.json holds the farm's own numbers (radar.py writes it), so the picture and the simulated echoes show the same things in the same places. The aircraft is the
solids of mech/pod.py. Beside each picture goes out.npz: the depth of every pixel and the camera, so that waves can be drawn into it afterwards."""
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

A = sys.argv[sys.argv.index("--") + 1:]
G = json.load(open(A[0]))
Y0 = G["y0"]


def mat(name, base, rough=0.8, metal=0.0, noise=None, scale=1.0, emit=None):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = tuple(base) + (1,)
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    if noise:                                           # a second colour mixed in by noise at two sizes
        co = t.nodes.new("ShaderNodeTexCoord")
        n1, n2 = t.nodes.new("ShaderNodeTexNoise"), t.nodes.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value, n2.inputs["Scale"].default_value = scale, scale * 14
        n1.inputs["Detail"].default_value = n2.inputs["Detail"].default_value = 6
        add = t.nodes.new("ShaderNodeMath")
        add.operation = "MULTIPLY_ADD"
        add.inputs[1].default_value = 0.6
        r = t.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.55, 0.95
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = tuple(base) + (1,), tuple(noise) + (1,)
        for n in (n1, n2):
            t.links.new(co.outputs["Object"], n.inputs["Vector"])
        t.links.new(n1.outputs["Fac"], add.inputs[0])
        t.links.new(n2.outputs["Fac"], add.inputs[2])
        t.links.new(add.outputs[0], r.inputs["Fac"])
        t.links.new(r.outputs["Color"], b.inputs["Base Color"])
    if emit:
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = tuple(base) + (1,), emit
    return m


def mesh(name, v, f, m, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(q) for q in v], [], f)
    me.materials.append(m)
    if smooth:
        me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def box(name, lo, hi, m):
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    return mesh(name, v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m)


def rod(name, a, b, r, m, n=8):
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    u = d.orthogonal().normalized()
    w = d.cross(u)
    v = [p + (u * math.cos(2 * math.pi * k / n) + w * math.sin(2 * math.pi * k / n)) * r for p in (a, b) for k in range(n)]
    f = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    return mesh(name, v, f, m)


def hill(x, y):
    mx, my, h, s = G["mound"]
    return h * math.exp(-((x - mx) ** 2 + (y - my) ** 2) / (2 * s * s))


def farm():
    rnd = random.Random(4)
    grass = mat("grass", (0.075, 0.125, 0.028), 0.95, noise=(0.19, 0.20, 0.065), scale=0.05)
    hx, hy = G["half"]
    # the near ground with its mound, and the country round it
    d = 1.0
    xs, ys = np.arange(-hx, hx + d, d), np.arange(-hy, hy + d, d)
    v = [(x, Y0 + y, hill(x, y)) for y in ys for x in xs]
    nx = len(xs)
    mesh("ground", v, [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(len(ys) - 1) for i in range(nx - 1)], grass, True)
    mesh("country", [(-3000, -1500, -0.06), (3000, -1500, -0.06), (3000, 5000, -0.06), (-3000, 5000, -0.06)], [(0, 1, 2, 3)],
         mat("country", (0.085, 0.12, 0.035), 0.95, noise=(0.17, 0.17, 0.065), scale=0.012))
    (ax, ay), (bx, by), w = G["lane"]
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    n = 90
    v = []
    for k in range(n + 1):
        t = -1.0 + 3.0 * k / n                          # it runs on past the part the radar images
        for s in (-w, w):
            x, y = ax + (bx - ax) * t + uy * s, ay + (by - ay) * t - ux * s
            v.append((x, Y0 + y, hill(x, y) + 0.05))
    mesh("lane", v, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(n)], mat("asphalt", (0.085, 0.085, 0.09), 0.85, noise=(0.13, 0.13, 0.135), scale=0.6))
    px, py, a, b = G["pond"]
    ring = [(px + a * math.cos(2 * math.pi * k / 72), Y0 + py + b * math.sin(2 * math.pi * k / 72), 0.06) for k in range(72)]
    mesh("pond", ring, [tuple(range(72))], mat("water", (0.012, 0.045, 0.065), 0.04))
    # the barn
    (x0, x1), (y0, y1) = G["barn"]["x"], G["barn"]["y"]
    e, r = G["barn"]["eave"], G["barn"]["ridge"]
    y0, y1 = Y0 + y0, Y0 + y1
    ym = (y0 + y1) / 2
    wall = mat("barn wall", (0.33, 0.035, 0.025), 0.75, noise=(0.24, 0.03, 0.022), scale=0.8)
    mesh("barn", [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0), (x0, y0, e), (x1, y0, e), (x1, y1, e), (x0, y1, e), (x0, ym, r), (x1, ym, r)],
         [(0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 9, 5), (3, 0, 4, 8, 7)], wall)
    o = 0.45
    zz = (r - e) / (ym - y0)
    roof = mat("roof", (0.42, 0.44, 0.46), 0.5, 0.25)
    n = 88
    for s, yy in ((1, y0 - o), (-1, y1 + o)):           # corrugated iron
        v = []
        for k in range(n + 1):
            x = x0 - o + (x1 - x0 + 2 * o) * k / n
            for y, z in ((yy, e - o * zz), (ym, r)):
                v.append((x, y, z + 0.12 + 0.05 * (k % 2)))
        mesh("roof", v, [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1)[::s] for k in range(n)], roof)
    white = mat("white paint", (0.72, 0.71, 0.67), 0.6)
    for cx in (x0 + 5.5, x1 - 5.5):
        box("door", (cx - 1.9, y0 - 0.06, 0), (cx + 1.9, y0, 3.4), mat("door", (0.19, 0.022, 0.018), 0.8))
        for q in ((cx - 1.9, cx - 1.7), (cx + 1.7, cx + 1.9), (cx - 0.08, cx + 0.08)):
            box("frame", (q[0], y0 - 0.1, 0), (q[1], y0 - 0.05, 3.4), white)
        for z in (0, 3.2):
            box("frame", (cx - 1.9, y0 - 0.1, z), (cx + 1.9, y0 - 0.05, z + 0.2), white)
    # trees: a trunk and some hundreds of leaf clumps in the crown the radar has
    bark = mat("bark", (0.09, 0.06, 0.04), 0.9)
    greens = [mat("leaf%d" % k, c, 0.75) for k, c in enumerate(((0.030, 0.085, 0.016), (0.045, 0.110, 0.022), (0.022, 0.066, 0.014), (0.060, 0.120, 0.028)))]
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
    seed = bpy.context.object
    base = [np.array(q.co) for q in seed.data.vertices]
    faces = [tuple(p.vertices) for p in seed.data.polygons]
    bpy.data.objects.remove(seed)
    for tx, ty, top, cr in G["trees"]:
        rod("trunk", (tx, Y0 + ty, 0), (tx, Y0 + ty, top - 1.3 * cr), 0.22, bark)
        for g, m in enumerate(greens):
            v, f = [], []
            for _ in range(55):
                while True:
                    u = np.array([rnd.uniform(-1, 1) for _ in range(3)])
                    q = np.linalg.norm(u)
                    if 0.45 < q < 1:
                        break
                c = np.array([tx, Y0 + ty, top - 1.25 * cr]) + u * np.array([cr, cr, 1.25 * cr]) * 0.92
                s = rnd.uniform(0.16, 0.30) * cr
                k = len(v)
                v += [c + p * s * rnd.uniform(0.72, 1.2) * np.array([1, 1, 0.8]) for p in base]
                f += [tuple(i + k for i in p) for p in faces]
            mesh("crown", v, f, m)
    # the fence
    steel = mat("steel", (0.55, 0.56, 0.58), 0.4, 0.8)
    fy = Y0 + G["fence"]
    for x in np.arange(-hx + 1, hx, 3.0):
        rod("post", (x, fy, 0), (x, fy, 1.45), 0.05, bark, 6)
    for z in (0.5, 0.9, 1.3):
        rod("wire", (-hx, fy, z), (hx, fy, z), 0.022, steel, 5)
    # the tractor
    tx, ty, lx, ly, hz = G["tractor"]
    red, dark, rim = mat("tractor", (0.02, 0.10, 0.36), 0.35), mat("tyre", (0.012, 0.012, 0.013), 0.85), mat("rim", (0.75, 0.55, 0.05), 0.5)
    c = (tx, Y0 + ty)
    box("bonnet", (c[0] - 0.1, c[1] - 0.45, 0.75), (c[0] + 2.1, c[1] + 0.45, 1.5), red)
    box("cab", (c[0] - 1.5, c[1] - 0.75, 0.9), (c[0] - 0.1, c[1] + 0.75, 1.35), red)
    box("glass", (c[0] - 1.4, c[1] - 0.68, 1.35), (c[0] - 0.2, c[1] + 0.68, 2.25), mat("glass", (0.05, 0.08, 0.10), 0.08))
    box("top", (c[0] - 1.55, c[1] - 0.8, 2.25), (c[0] - 0.05, c[1] + 0.8, 2.38), red)
    for wx, wr, off in ((-0.95, 0.85, 0.95), (1.55, 0.5, 0.75)):
        for s in (-1, 1):
            y = c[1] + s * off
            rod("tyre", (c[0] + wx, y - 0.2, wr), (c[0] + wx, y + 0.2, wr), wr, dark, 28)
            rod("rim", (c[0] + wx, y - 0.21, wr), (c[0] + wx, y + 0.21, wr), wr * 0.5, rim, 20)
    # the country beyond, for the eye only: fields and hedges the simulated echoes know nothing of
    for k, (x0, x1, y0, y1, c, c2) in enumerate(((-420, -160, 330, 560, (0.24, 0.20, 0.07), (0.30, 0.25, 0.10)), (-150, 60, 345, 640, (0.10, 0.16, 0.04), (0.15, 0.19, 0.06)), (75, 330, 350, 600, (0.27, 0.22, 0.08), (0.33, 0.27, 0.12)),
                                                (-460, -170, 110, 318, (0.12, 0.17, 0.045), (0.17, 0.20, 0.07)), (170, 480, 120, 335, (0.20, 0.13, 0.07), (0.26, 0.17, 0.10)), (-380, 420, 660, 1100, (0.13, 0.17, 0.05), (0.2, 0.2, 0.08)))):
        mesh("field", [(x0, y0, -0.03), (x1, y0, -0.03), (x1, y1, -0.03), (x0, y1, -0.03)], [(0, 1, 2, 3)], mat("field%d" % k, c, 0.95, noise=c2, scale=0.03))
    for a, b in (((-440, 322), (-155, 330)), ((-152, 338), (-152, 640)), ((66, 342), (66, 640)), ((165, 118), (165, 338)), ((-165, 105), (-165, 318)), ((-440, 645), (430, 655)), ((170, 342), (440, 346)), ((-500, 1110), (600, 1120))):
        n = int(math.hypot(b[0] - a[0], b[1] - a[1]) / 5)
        v, f = [], []
        for k in range(n):
            c = np.array([a[0] + (b[0] - a[0]) * k / n + rnd.uniform(-2, 2), a[1] + (b[1] - a[1]) * k / n + rnd.uniform(-2, 2), 1.5])
            q, s = len(v), rnd.uniform(2.6, 5.2)
            v += [c + u * s * rnd.uniform(0.8, 1.15) * np.array([1.1, 1.1, 1.0]) for u in base]
            f += [tuple(i + q for i in u) for u in faces]
        mesh("hedge", v, f, greens[len(v) % 4])
    # corner reflectors, drawn four times too large, or they would be a dot
    for cx, cy in G["corners"]:
        reflector(cx, Y0 + cy, 0.5, 0.30 * G["corner_scale"])


def reflector(x, y, z, a):
    """Three square-cornered plates, their hollow towards the radar (-y) and up."""
    m = mat("plate", (0.85, 0.86, 0.88), 0.28, 1.0)
    e = [Vector((1, -1, 0)).normalized(), Vector((-1, -1, 0)).normalized(), Vector((0, 0, 1))]
    R = Matrix.Rotation(-math.radians(12), 3, "X")
    e = [R @ q for q in e]
    o = Vector((x, y, z))
    for i, j in ((0, 1), (1, 2), (2, 0)):
        n = e[i].cross(e[j]).normalized() * 0.01 * a
        mesh("plate", [o + n, o + e[i] * a + n, o + e[j] * a + n, o - n, o + e[i] * a - n, o + e[j] * a - n], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], m)
    rod("leg", (x, y, 0), (x, y, z), 0.05 * a / 0.3, mat("legs", (0.2, 0.2, 0.2), 0.6))


COLOURS = {"airframe": ((0.13, 0.14, 0.16), 0.42, 0), "carbon": ((0.02, 0.02, 0.022), 0.35, 0), "propeller": ((0.05, 0.05, 0.06), 0.5, 0), "aluminium": ((0.55, 0.56, 0.58), 0.42, 1), "steel": ((0.5, 0.51, 0.53), 0.34, 1),
           "white": ((0.72, 0.72, 0.70), 0.45, 0), "patch": ((0.93, 0.62, 0.35), 0.3, 1), "thin board": ((0.012, 0.16, 0.06), 0.3, 0), "laminate": ((0.62, 0.58, 0.42), 0.5, 0), "pi green": ((0.01, 0.135, 0.05), 0.3, 0),
           "gold": ((0.95, 0.70, 0.30), 0.22, 1), "gold plate": ((0.95, 0.70, 0.30), 0.22, 1), "blue": ((0.01, 0.09, 0.55), 0.4, 0), "yellow": ((0.8, 0.5, 0.015), 0.42, 0), "coax": ((0.015, 0.045, 0.20), 0.4, 0), "tube": ((0.6, 0.58, 0.44), 0.35, 0)}


def aircraft(folder, at, scale):
    """The hexacopter with the pod, the panels looking along +y; at: where the panels' middle is; scale: how many times too large."""
    s = json.load(open(os.path.join(folder, "scene.json")))
    root = bpy.data.objects.new("aircraft", None)
    bpy.context.collection.objects.link(root)
    for f, name, colour in s["parts"]:
        if colour == "beam":
            continue
        raw = np.fromfile(os.path.join(folder, f), dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]), offset=84)
        v = raw["v"].reshape(-1, 3)
        q = COLOURS.get(colour, ((0.1, 0.1, 0.11), 0.45, 0))
        m = mat("a " + colour, q[0], q[1], q[2])
        if colour == "propeller":
            m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.25
        me = bpy.data.meshes.new(name)
        me.from_pydata(v.tolist(), [], np.arange(len(v)).reshape(-1, 3).tolist())
        me.materials.append(m)
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        o.parent = root
    root.matrix_world = Matrix.Translation(Vector(at)) @ Matrix.Diagonal((scale / 1000, scale / 1000, scale / 1000, 1)) @ Matrix.Rotation(math.radians(G["pod_turn"]), 4, "Z") @ Matrix.Translation(-Vector(G["pod_middle"]))
    return root


def sky(sun_az=215, sun_el=42):
    w = bpy.data.worlds.new("sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    t = w.node_tree
    bg = t.nodes["Background"]
    grad, co, ramp, sep = (t.nodes.new("ShaderNode" + n) for n in ("Math", "TexCoord", "ValToRGB", "SeparateXYZ"))
    grad.operation, grad.inputs[1].default_value = "MULTIPLY", 1.6
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (0.80, 0.87, 0.94, 1), (0.22, 0.42, 0.74, 1)
    t.links.new(co.outputs["Generated"], sep.inputs[0])
    t.links.new(sep.outputs["Z"], grad.inputs[0])
    t.links.new(grad.outputs[0], ramp.inputs["Fac"])
    t.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.85
    d = bpy.data.lights.new("sun", "SUN")
    d.energy, d.angle, d.color = 3.6, math.radians(1.2), (1.0, 0.95, 0.86)
    o = bpy.data.objects.new("sun", d)
    bpy.context.collection.objects.link(o)
    a, e = math.radians(sun_az), math.radians(sun_el)
    o.rotation_euler = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))).to_track_quat("Z", "Y").to_euler()


def depth(cam, w, h):
    """How far along its ray each pixel's first solid is, and the rays: enough to draw anything into the picture afterwards."""
    s = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    m = cam.matrix_world
    fr = cam.data.view_frame(scene=s)                   # the four corners of the picture, one unit in front of the camera
    tr, br, bl, tl = [m @ q for q in fr]
    ortho = cam.data.type == "ORTHO"
    eye = m.translation
    out = np.full((h, w), np.inf, np.float32)
    fwd = (m.to_3x3() @ Vector((0, 0, -1))).normalized()
    for j in range(h):
        for i in range(w):
            p = tl + (tr - tl) * ((i + 0.5) / w) + (bl - tl) * ((j + 0.5) / h)
            o, d = (p - fwd, fwd) if ortho else (eye, (p - eye).normalized())
            hit, q, *_ = s.ray_cast(dg, o, d)
            if hit:
                out[j, i] = (q - o).length
    return dict(depth=out, tl=np.array(tl), tr=np.array(tr), bl=np.array(bl), eye=np.array(eye), fwd=np.array(fwd), ortho=ortho)


def main():
    folder, samples, jobs = A[1], int(A[2]), A[3:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    farm()
    sky()
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_adaptive_sampling, s.cycles.max_bounces, s.cycles.sample_clamp_indirect = samples, True, 5, 2.0
    s.cycles.adaptive_threshold = 0.02
    s.cycles.use_denoising = False
    s.view_settings.view_transform = "Khronos PBR Neutral"
    s.render.image_settings.file_format = "PNG"
    for job in jobs:
        view, rest = job.split("=", 1)
        out, dims = rest.rsplit("@", 1)
        W, Hh = map(int, dims.split("x"))
        V = G["views"][view]
        cam = bpy.data.objects.new(view, bpy.data.cameras.new(view))
        bpy.context.collection.objects.link(cam)
        s.camera = cam
        cam.data.clip_end, cam.data.clip_start = 9000, 0.5
        s.render.resolution_x, s.render.resolution_y = W, Hh
        cam.location = Vector(V["eye"])
        if "ortho" in V:
            cam.data.type, cam.data.ortho_scale = "ORTHO", V["ortho"]
        else:
            cam.data.lens = V["lens"]
        cam.rotation_euler = (Vector(V["at"]) - Vector(V["eye"])).to_track_quat("-Z", "Y").to_euler()
        craft = [aircraft(folder, p, V.get("scale", 1)) for p in V.get("aircraft", ())]
        bpy.context.view_layer.update()
        s.render.film_transparent = bool(V.get("clear"))
        s.render.image_settings.color_mode = "RGBA" if V.get("clear") else "RGB"
        if V.get("only") == "aircraft":
            for o in bpy.data.objects:
                if o.type == "MESH" and (o.parent is None or not o.parent.name.startswith("aircraft")):
                    o.hide_render = True
        s.render.filepath = out
        bpy.ops.render.render(write_still=True)
        if not V.get("clear"):
            np.savez(out[:-4] + ".npz", **depth(cam, W, Hh))
        for c in craft:
            for o in list(c.children) + [c]:
                bpy.data.objects.remove(o)
        for o in bpy.data.objects:
            o.hide_render = False
        print("rendered", view, flush=True)


main()
