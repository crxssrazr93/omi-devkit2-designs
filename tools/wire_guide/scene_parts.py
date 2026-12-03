"""Print the bounding boxes (mm, scene frame) of the parts the wiring guides refer to.

    blender -b -P scene_parts.py -- <scene.glb> <shots.json>
"""
import json
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=argv[0])
bb0 = json.load(open(argv[1]))["base_bbox"]
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
base = [o for o in objs if o.name.startswith("Base")][0]
pts = [base.matrix_world @ Vector(c) for c in base.bound_box]
k = (max(p.x for p in pts) - min(p.x for p in pts)) / (bb0[1][0] - bb0[0][0])
for o in objs:
    n = o.name
    if n.startswith(("speaker", "battery", "button", "audio_bff_model (7)", "mic")) or "PicoBlade" in n or "MOLEX" in n:
        p = [o.matrix_world @ Vector(c) / k for c in o.bound_box]
        lo = [round(min(q[i] for q in p), 2) for i in range(3)]
        hi = [round(max(q[i] for q in p), 2) for i in range(3)]
        print("PART", n, lo, hi)
