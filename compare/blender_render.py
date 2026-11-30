"""Render the showcase shots that compare/blender_showcase.py exported (Blender 4.5, headless):

    blender -b -P blender_render.py -- <design folder with shots.json> [samples] [GPU|CPU] [only shot]

Writes png/std_<shot>.png (white case, black inlay) and, where the shot asks, png/inv_<shot>.png
(black case, white inlay). The camera is SolidCraft's (target, yaw, pitch, distance) as a long lens
with the same framing; the parts stand on a white sweep that turns to face the camera.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
FOLDER = argv[0]
SAMPLES = int(argv[1]) if len(argv) > 1 else 160
DEVICE = argv[2] if len(argv) > 2 else "GPU"
ONLY = argv[3] if len(argv) > 3 else None
spec = json.load(open(os.path.join(FOLDER, "shots.json")))
os.makedirs(os.path.join(FOLDER, "png"), exist_ok=True)


def material(name, rgb, rough, metal=0.0, coat=0.0, sss=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Coat Roughness"].default_value = 0.1
    if sss:
        p.inputs["Subsurface Weight"].default_value = sss
        p.inputs["Subsurface Radius"].default_value = (0.002, 0.002, 0.002)
        p.inputs["Subsurface Scale"].default_value = 0.002
    return m


def srgb(c):
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


def strap_mesh(name, path, x, half_w, half_t):
    """A flat band: the closed path (y, z) in a plane x = const, half_w wide (along x), 2 * half_t thick."""
    import bmesh
    n = len(path)
    verts, faces = [], []
    for i in range(n):
        (y0, z0), (y1, z1) = path[i - 1], path[(i + 1) % n]
        ty, tz = y1 - y0, z1 - z0
        ln = math.hypot(ty, tz) or 1.0
        ny, nz = -tz / ln, ty / ln
        y, z = path[i]
        for sx, st in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
            verts.append((x + sx * half_w, y + st * half_t * ny, z + st * half_t * nz))
    for i in range(n):
        a, b = 4 * i, 4 * ((i + 1) % n)
        for j in range(4):
            faces.append((a + j, a + (j + 1) % 4, b + (j + 1) % 4, b + j))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def lineup(spec_l, shown, base_name, k):
    """The lineup: each piece (pendant frame, pod, watch frame) set down on the floor (z = 0), a NATO
    strap through the watch frame's loops and round behind it like a wrist, a cord through the pendant's
    loop. The pieces stand as previews.lineup() put them: centres at x = LINEUP_X, z = 40 mm, faces to
    -y; the loops' through points 30.4 mm from the centre, 4.3 mm (watch) and 3.45 mm (pendant) behind it."""
    from mathutils import Matrix
    groups = {key: [o for o in shown if base_name(o) in set(names)] for key, names in spec_l["groups"].items()}
    nylon = material("Strap", (0.022, 0.022, 0.026), 0.85)
    p = nylon.node_tree.nodes["Principled BSDF"]
    p.inputs["Sheen Weight"].default_value = 0.4
    xw = spec_l["x"][spec_l["watch"]]
    # the strap: a 36 mm circle round the back through both loops, and straight behind the pod's back
    yl, zl, rho = 4.3, 30.4, 36.0
    yc = yl + math.sqrt(rho * rho - zl * zl)
    t0 = math.atan2(zl, yl - yc)
    path = [(yc + rho * math.cos(t0 - (2 * t0) * i / 80), 40 + rho * math.sin(t0 - (2 * t0) * i / 80)) for i in range(81)]
    path += [(7.9, 40 - 24.0 + 48.0 * i / 12) for i in range(13)]
    band = strap_mesh("NATO strap", [(y * k, z * k) for y, z in path], xw * k, 10.0 * k, 0.65 * k)
    band.data.materials.append(nylon)
    for poly in band.data.polygons:
        poly.use_smooth = True
    groups[spec_l["watch"]].append(band)
    bpy.context.view_layer.update()
    drop = {}
    for key, objs in groups.items():
        z0 = min((o.matrix_world @ Vector(c)).z for o in objs for c in o.bound_box)
        drop[key] = -z0
        for o in objs:
            o.matrix_world = Matrix.Translation((0, 0, -z0)) @ o.matrix_world
    bpy.context.view_layer.update()
    # the cord (added to the pendant's group): down in front of the loop's bar, through the loop, up behind it
    xp, dz = spec_l["x"][spec_l["pendant"]] * k, drop[spec_l["pendant"]]
    yh, zh = 3.45, 40 + 30.4
    pts = [(-2.9, 160), (-2.9, 40), (-2.7, 34), (-1.9, 31.2), (0, 30.2), (1.9, 31.2), (2.7, 34), (2.9, 40), (2.9, 160)]
    cu = bpy.data.curves.new("Cord", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 1.1 * k
    cu.bevel_resolution = 6
    cu.use_fill_caps = True
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for pt, (dy, dzz) in zip(sp.points, pts):
        pt.co = (xp, (yh + dy) * k, (zh - 30.4 + dzz) * k + dz, 1)
    sp.order_u = 3
    sp.use_endpoint_u = True
    cord = bpy.data.objects.new("Cord", cu)
    bpy.context.scene.collection.objects.link(cord)
    cord.data.materials.append(nylon)
    groups[spec_l["pendant"]].append(cord)
    # turn each piece 40 degrees about its own upright axis, so the strap's loop round the back shows
    for key, objs in groups.items():
        c = Vector((spec_l["x"][key] * k, 0, 0))
        m = Matrix.Translation(c) @ Matrix.Rotation(math.radians(-40), 4, "Z") @ Matrix.Translation(-c)
        for o in objs:
            o.matrix_world = m @ o.matrix_world
    bpy.context.view_layer.update()
    return shown + [band]


def render(shot, inverted):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=os.path.join(FOLDER, shot["glb"]))
    meshes = [o for o in sc.objects if o.type == "MESH"]
    names = {n[:63]: r for n, r in spec["roles"].items()}
    visible = {n[:63] for n in shot["visible"]}

    def base_name(o):
        n = o.name
        return n[:-4] if len(n) > 4 and n[-4] == "." and n[-3:].isdigit() and n not in names else n

    # glTF unit and axes: compare the Base's box with its size in mm
    base = [o for o in meshes if base_name(o) == "Base"][0]
    bb = [base.matrix_world @ Vector(c) for c in base.bound_box]
    k = (max(v.x for v in bb) - min(v.x for v in bb)) / (spec["base_bbox"][1][0] - spec["base_bbox"][0][0])
    white = material("Case white", srgb((0.93, 0.925, 0.9)), 0.38, sss=0.15)
    black = material("Case black", srgb((0.03, 0.031, 0.034)), 0.5)
    black.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.25
    case, inlay = (black, white) if inverted else (white, black)
    elec_cache = {}
    shown = []
    for o in meshes:
        n = base_name(o)
        role = names.get(n)
        if role is None or n not in visible:
            o.hide_render = True
            continue
        shown.append(o)
        if role == "case":
            mat = case
        elif role == "frame":                   # the smooth pod's frames: white in both looks
            mat = white
        elif role == "inlay":
            mat = inlay
        else:
            src = o.active_material
            p = src.node_tree.nodes.get("Principled BSDF") if src and src.use_nodes else None
            col = tuple(p.inputs["Base Color"].default_value)[:3] if p else (0.1, 0.1, 0.1)
            metal = p.inputs["Metallic"].default_value if p else 0
            key = (tuple(round(c, 3) for c in col), round(metal))
            if key not in elec_cache:
                elec_cache[key] = material("Elec", col, 0.28 if metal > 0.5 else 0.45, metal=1.0 if metal > 0.5 else 0.0,
                                           coat=0.0 if metal > 0.5 else 0.3)
            mat = elec_cache[key]
        o.data.materials.clear()
        o.data.materials.append(mat)
        for poly in o.data.polygons:
            poly.use_smooth = True
        mod = o.modifiers.new("smooth", "SMOOTH_BY_ANGLE") if hasattr(bpy.types, "SmoothByAngleModifier") else None
        if mod is None:
            try:
                o.data.set_sharp_from_angle(angle=math.radians(35))
            except AttributeError:
                pass
    if os.environ.get("SHOWCASE_DEBUG"):
        from collections import Counter
        print("roles shown", Counter(names.get(base_name(o)) for o in shown))
        print("unmatched", [o.name for o in meshes if names.get(base_name(o)) is None][:15])
        print("visible missing", sorted(visible - {base_name(o) for o in meshes})[:15])
    framed = shown
    if shot.get("lineup"):
        framed = lineup(shot["lineup"], shown, base_name, k)
    pts = [o.matrix_world @ Vector(c) for o in framed for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    size = (hi - lo).length

    cam = shot["camera"]
    yaw, pitch = cam["yaw"], cam["pitch"]
    target = Vector(cam["target"]) * k
    if shot.get("lineup"):                     # the pieces were set down: frame what is there
        target = (lo + hi) / 2
    view = Vector((-math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch)))

    # white sweep under the parts, its back wall away from the camera
    bpy.ops.mesh.primitive_plane_add(size=1)
    sweep = bpy.context.object
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.subdivide(number_cuts=48)
    bpy.ops.object.mode_set(mode="OBJECT")
    for v in sweep.data.vertices:
        y = v.co.y
        if y > 0.1:
            v.co.z = (y - 0.1) ** 2 / 0.25
    sweep.scale = (size * 14, size * 14, size * 14)
    sweep.location = (target.x, target.y, lo.z - size * 0.002)
    sweep.rotation_euler = (0, 0, math.atan2(-view.x, view.y) if abs(pitch) < 1.4 else 0)
    if shot.get("lineup"):                     # low camera: the curved wall must be behind the pieces
        sweep.rotation_euler.z += math.pi
    for poly in sweep.data.polygons:
        poly.use_smooth = True
    sweep.data.materials.append(material("Sweep", srgb((0.74, 0.75, 0.77)), 0.7))

    def area(loc_dir, dist, sz, power, color=(1, 1, 1)):
        d = Vector(loc_dir).normalized()
        bpy.ops.object.light_add(type="AREA", location=target + d * dist)
        lt = bpy.context.object
        lt.data.size = sz
        lt.data.energy = power
        lt.data.color = color
        lt.rotation_euler = (target - lt.location).to_track_quat("-Z", "Y").to_euler()

    s = size
    side = Vector((-view.y, view.x, 0)).normalized() if abs(pitch) < 1.4 else Vector((1, 0, 0))
    back = Vector((-view.x, -view.y, 0)).normalized() if abs(pitch) < 1.4 else Vector((0, 1, 0))
    e = (s * 6 / 0.5) ** 2                     # light power follows the lights' distance (squared)
    area(side * -0.8 + Vector((0, 0, 1.1)) + Vector(view) * 0.5, s * 6, s * 5, 4.0 * e)         # key, upper left
    area(side * 1.0 + Vector((0, 0, 0.4)) + Vector(view) * 0.6, s * 6, s * 6, 1.3 * e, (0.95, 0.97, 1.0))  # fill
    area(back + Vector((0, 0, 0.9)), s * 6, s * 3, 2.5 * e)                                       # rim
    area(Vector((0, 0, 1)), s * 6, s * 8, 1.0 * e)                                                # top
    sc.world = bpy.data.worlds.new("World")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.85, 0.86, 0.88, 1)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.25

    # camera: SolidCraft's orthographic framing (picture height 0.828 x distance) with a long lens
    w, h = (2400, 900) if shot["wide"] else (1600, 1200)
    height = 0.828 * cam["distance"] * k * (0.95 if shot["wide"] else 1.0)   # the row of parts fills the width
    if abs(pitch) > 1.4:                       # straight down: fit the parts themselves, with a margin
        height = max((hi.y - lo.y) * 1.12, (hi.x - lo.x) * 1.12 * h / w)
        target = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, target.z))
    if shot.get("lineup"):                     # nearly front on: the row's width and height, with a margin
        height = max((hi.z - lo.z) * 1.35, (hi.x - lo.x) * 1.15 * h / w)
    cd = bpy.data.cameras.new("Cam")
    cd.lens = 90
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 24
    dist = height * cd.lens / cd.sensor_height
    cd.clip_start = dist * 0.05
    cd.clip_end = dist * 20
    c = bpy.data.objects.new("Cam", cd)
    sc.collection.objects.link(c)
    sc.camera = c
    c.location = target + view * dist
    if abs(pitch) > 1.4:                       # straight down: north up the picture
        c.rotation_euler = (0, 0, 0)
    else:
        c.rotation_euler = (target - c.location).to_track_quat("-Z", "Y").to_euler()

    sc.render.engine = "CYCLES"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    if DEVICE == "GPU":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for dv in prefs.devices:
            dv.use = dv.type == "OPTIX"
        sc.cycles.device = "GPU"
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    out = os.path.join(FOLDER, "png", ("inv_" if inverted else "std_") + shot["name"] + ".png")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("wrote", out, "scale", k)


for shot in spec["shots"]:
    if ONLY and shot["name"] != ONLY:
        continue
    render(shot, False)
    if shot["inverted"]:
        render(shot, True)
