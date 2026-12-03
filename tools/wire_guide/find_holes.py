"""Find the pad holes along the boards' long edges in a scene (Blender): vertical rays along a line.

    blender -b -P find_holes.py -- <scene.glb> <shots.json> axis line_coord from to z_top
axis x: rays along x at y = line_coord (from..to in x); axis y: along y at x = line_coord.
Prints the open stretches (where a ray passes through every board), i.e. the holes and the gaps.
"""
import json
import sys

import bpy
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
bb0 = json.load(open(a[1]))["base_bbox"]
axis, line, lo, hi, ztop = a[2], float(a[3]), float(a[4]), float(a[5]), float(a[6])
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
base = [o for o in objs if o.name.startswith("Base")][0]
pts = [base.matrix_world @ Vector(c) for c in base.bound_box]
k = (max(p.x for p in pts) - min(p.x for p in pts)) / (bb0[1][0] - bb0[0][0])
boards = [o for o in objs if o.name.startswith(("xiao_model", "audio_bff_model"))]
print("BOARDS", len(boards))
dg = bpy.context.evaluated_depsgraph_get()
step = 0.05
t = lo
hits = []
while t <= hi:
    x, y = (t, line) if axis == "x" else (line, t)
    origin = Vector((x, y, ztop)) * k
    hit = False
    for o in boards:
        inv = o.matrix_world.inverted()
        oo = inv @ origin
        dd = (inv.to_3x3() @ Vector((0, 0, -1))).normalized()
        ok, loc, nrm, idx = o.ray_cast(oo, dd)
        if ok:
            hit = True
            break
    hits.append((round(t, 3), hit))
    t += step
runs = []
cur = None
for t, h in hits:
    if not h and cur is None:
        cur = t
    if h and cur is not None:
        runs.append((cur, t))
        cur = None
if cur is not None:
    runs.append((cur, hits[-1][0]))
print("OPEN", [(r0, r1, round((r0 + r1) / 2, 3)) for r0, r1 in runs])
