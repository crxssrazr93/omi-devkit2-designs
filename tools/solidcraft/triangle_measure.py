"""Prepare Omi's triangle STEP files for the SolidCraft design (triangle_build.py).

Run in FreeCAD (freecadcmd or the GUI console):
    exec(open("tools/solidcraft/triangle_measure.py").read())      # from the repo root

Some of triangle/omi_triangle_plus.py's changes cut into Omi's own surfaces, whose edges sit up to
0.024 mm off them, and SolidCraft 0.50's kernel refuses those booleans (see triangle/solidcraft/README.md).
Those changes are made here, with the FreeCAD script's own functions, and written as the starting
solids of the SolidCraft design, z up as the parts sit in the published files' frames:
  * triangle/solidcraft/omi_base_outlet_closed.step: the base, Omi's loop cut away, the D outlet closed
  * triangle/solidcraft/omi_lid_high_tolerance_rim.step, omi_lid_low_tolerance_rim.step: each lid with
    the snap groove and pry notch cut (the high tolerance file also holds Omi's mic insert)
It also writes tools/solidcraft/triangle_measured.json: the four snap bump centres on the base tongue.
"""
import json
import os

import FreeCAD as App
import Import
import Part

ROOT = globals().get("OMI_ROOT") or os.getcwd()     # the repo root: run from there, or set OMI_ROOT first
SRC = os.path.join(ROOT, "triangle", "omi_triangle_plus.py")
OUT = os.path.join(ROOT, "triangle", "solidcraft")
code = open(SRC).read()
code = code[:code.rindex("build()")]
g = {"__file__": SRC, "__name__": "triangle_measure"}
exec(compile(code, SRC, "exec"), g)
V = g["V"]


def write(path, solids):
    """Each (name, shape) as its own body. Written and read back first: that bakes a shape's
    placement into its geometry (a placement left on the shape lands wrongly in the file)."""
    doc = App.newDocument("prep")
    objs = []
    for name, shape in solids:
        tmp = path + ".tmp.step"
        shape.exportStep(tmp)
        o = doc.addObject("Part::Feature", "Body")
        o.Label = name                               # the body's name in SolidCraft
        o.Shape = Part.read(tmp)
        os.remove(tmp)
        objs.append(o)
    Import.export(objs, path)
    App.closeDocument(doc.Name)
    back = Part.read(path)
    vol = sum(s.Volume for _, s in solids)
    assert abs(back.Volume - vol) < 1e-3 * vol, (path, back.Volume, vol)
    print("wrote", path, [round(s.Volume, 3) for _, s in solids])


raw = g["load"]("base.step")
b2 = g["fill_back_hole"](g["swap_loop"](raw))
bumps, _ = g["snap_bumps"](b2)
data = {"bumps": [[s.BoundBox.Center.x, s.BoundBox.Center.y, s.BoundBox.Center.z] for s in bumps.Solids]}
out = os.path.join(ROOT, "tools", "solidcraft", "triangle_measured.json")
json.dump(data, open(out, "w"), indent=1)
print("wrote", out)

# the base: Omi's loop cut away as swap_loop does (on the raw base close_outlet's band face search
# finds the loop), then the outlet closed
outline = max(raw.slice(V(0, 0, 1), 3.5), key=lambda w: Part.Face(w).Area)
no_loop = raw.common(Part.Face(outline).extrude(V(0, 0, 30)).translated(V(0, 0, -10)))
closed = g["close_outlet"](no_loop)
write(os.path.join(OUT, "omi_base_outlet_closed.step"), [("Base", closed)])
bb = Part.read(os.path.join(OUT, "omi_base_outlet_closed.step")).BoundBox
assert abs(bb.YMax - 42) < 0.01 and abs(bb.ZMax - 12.2) < 0.01, bb

for tag, f in (("high", "top_cover-high-tolerances.step"), ("low", "top_cover-low-tolerances.step")):
    lid = g["load"](f)
    lid = lid.cut(g["snap_groove"](lid)).cut(g["pry_notch"](lid))
    big = max(lid.Solids, key=lambda s: s.Volume)
    solids = [(f"Lid ({tag} tolerance)", big)]
    if tag == "high":                                # Omi's mic insert; the low tolerance file repeats it
        solids.append(("Mic insert", min(lid.Solids, key=lambda s: s.Volume)))
    write(os.path.join(OUT, f"omi_lid_{tag}_tolerance_rim.step"), solids)
