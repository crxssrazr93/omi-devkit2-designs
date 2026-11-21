"""Render the comparison images (run inside the FreeCAD GUI, after building all designs).

  exec(open("/home/crxssrazr93/Desktop/Tools/omi-devkit2/compare/render_compare.py").read())

Writes compare/iso.png, side.png, top.png (closed cases) and
compare/components_sd_in_*.png / components_sd_out_*.png (see through cases with
the boards, battery, speaker, button and the microSD card in or out).
The triangle file only models the XIAO; its battery, speaker and Audio BFF are
placed from the cavities in Omi's base and are approximate.
"""
import os
import math
import FreeCAD as App
import FreeCADGui as Gui
import Part

ROOT = "/home/crxssrazr93/Desktop/Tools/omi-devkit2/"
OUT = ROOT + "compare/"
V = App.Vector
R = App.Rotation
RED, DARK = (0.93, 0.93, 0.91), (0.12, 0.12, 0.14)   # case: off white (RED kept as the name)
COLOURS = {"battery": (0.75, 0.75, 0.78), "xiao": (0.10, 0.45, 0.20), "audio_bff": (0.05, 0.30, 0.45),
           "speaker": (0.05, 0.05, 0.05), "button": (0.95, 0.95, 0.95), "sd_card": (0.15, 0.35, 0.95)}
DESIGNS = [("Triangle v2 plus", ROOT + "triangle/omi_triangle_plus.FCStd"),
           ("Circle", ROOT + "circle/omi_circle.FCStd"),
           ("Rectangle (502030)", ROOT + "rectangle/omi_rect.FCStd"),
           ("Rectangle (502040)", ROOT + "rectangle_502040/omi_rect_502040.FCStd")]
# Same cases with another faceplate (not in the comparison sheets; in the showcase and FreeCAD colours)
VARIANTS = [("Triangle v2 plus, Tron Ares face", ROOT + "triangle_tron/omi_triangle_tron.FCStd"),
            ("Circle, Tron Legacy face", ROOT + "circle_tron/omi_circle_tron.FCStd")]


def colour_of(name):
    for k, c in COLOURS.items():
        if name.startswith(k):
            return c
    return (0.6, 0.6, 0.6)


def open_doc(path):
    for dn in list(App.listDocuments()):
        if App.getDocument(dn).FileName == path:
            return App.getDocument(dn)
    return App.openDocument(path)


def _placed(w, l, t, ang, cx, cy, z):
    b = Part.makeBox(w, l, t, V(-w / 2, -l / 2, 0))
    b.rotate(V(), V(0, 0, 1), ang)
    b.translate(V(cx, cy, z))
    return b


def triangle_parts(doc, N):
    """Approximate components for Omi's triangle (only the XIAO is modelled there).
    Layout from Omi's build photos: XIAO and Audio BFF side by side, the battery taped
    centred under the pair, the speaker face down in the pocket at the narrow end.
    Positions were fitted to Omi's base (overlap with it under 2 mm3)."""
    x = doc.getObject("xiao").Shape.transformed(N.inverse())      # back to the model frame
    xb = x.BoundBox
    a = math.radians(120)                                  # XIAO turned 120 degrees (see the triangle script)
    bcx, bcy = xb.Center.x - 18.0 * math.cos(a), xb.Center.y - 18.0 * math.sin(a)
    pcx, pcy = (xb.Center.x + bcx) / 2, (xb.Center.y + bcy) / 2
    return {"xiao": x,
            "audio_bff": _placed(17.8, 21.0, 1.6, 120, bcx, bcy, xb.ZMin),
            "sd_card": _placed(11, 15, 0.7, 120, bcx - 3.0 * math.cos(a + math.pi / 2), bcy - 3.0 * math.sin(a + math.pi / 2), xb.ZMin + 1.6),
            "battery_502030": _placed(30.5, 20.2, 5.0, 120, pcx, pcy, 1.0),
            "speaker": _placed(16, 9, 3, 120, 12.85, 30.75, 5.4),
            # 4 x 4 tactile switch under the centre of Omi's flex panel (core triangle at 0, 23.33),
            # on the Audio BFF (top 10.35); 0.55 mm below the lid underside (12.4)
            "button": _placed(4, 4, 1.5, 120, 0.0, 23.33, 10.35)}


class _ProbePart:
    """Stands in for the Part module while a design's board placement code runs:
    read() returns four tiny probe boxes, everything else is the real module."""
    def __init__(self, real, pts):
        self._real, self._pts = real, pts

    def read(self, path):      # probe k is a cube of side 0.1 + 0.03 k, so it can be told apart afterwards
        return self._real.makeCompound([self._real.makeBox(0.1 + 0.03 * k, 0.1 + 0.03 * k, 0.1 + 0.03 * k,
                                                           V(p[0] - 0.05, p[1] - 0.05, p[2] - 0.05))
                                        for k, p in enumerate(self._pts)])

    def __getattr__(self, n):
        return getattr(self._real, n)


def _matrix_from_probe(fn, g, pts):
    """Run a design's model function with probe geometry and recover its transform."""
    g["Part"] = _ProbePart(Part, pts)
    try:
        shp = fn()
    finally:
        g["Part"] = Part
    sizes = [(0.1 + 0.03 * k) ** 3 for k in range(len(pts))]
    qs = [None] * len(pts)
    for so in shp.Solids:                       # match each solid to its probe by volume
        k = min(range(len(pts)), key=lambda i: abs(so.Volume - sizes[i]))
        qs[k] = so.BoundBox.Center              # cube centre (a rigid move keeps it the centre)
    ps = [V(p[0] - 0.05 + (0.1 + 0.03 * k) / 2, p[1] - 0.05 + (0.1 + 0.03 * k) / 2, p[2] - 0.05 + (0.1 + 0.03 * k) / 2)
          for k, p in enumerate(pts)]
    def cols(v1, v2, v3):
        return App.Matrix(v1.x, v2.x, v3.x, 0, v1.y, v2.y, v3.y, 0, v1.z, v2.z, v3.z, 0, 0, 0, 0, 1)
    dp = cols(ps[1] - ps[0], ps[2] - ps[0], ps[3] - ps[0])
    dq = cols(qs[1] - qs[0], qs[2] - qs[0], qs[3] - qs[0])
    m = dq.multiply(dp.inverse())               # rotation part: dq = m dp
    t = qs[0] - m.multVec(ps[0])
    m.A14, m.A24, m.A34 = t.x, t.y, t.z
    return m


XIAO_PROBE = [(0, 0.5, -5), (5, 0.5, -5), (0, 5.5, -5), (0, 0.5, -0.5)]   # raw STEP: x along, y up, z across
BFF_PROBE = [(5, 5, 0.8), (10, 5, 0.8), (5, 10, 0.8), (5, 5, 1.3)]       # raw STEP: PCB x 0..17.78, y 0..20.7, z up
SCRIPTS = {"Triangle v2 plus": ("triangle/omi_triangle_plus.py", "502030"),
           "Circle": ("circle/omi_circle.py", "502030"),
           "Rectangle (502030)": ("rectangle/omi_rect.py", "502030"),
           "Rectangle (502040)": ("rectangle/omi_rect.py", "502040"),
           "Triangle v2 plus, Tron Ares face": ("triangle/omi_triangle_plus.py", "502030"),
           "Circle, Tron Legacy face": ("circle/omi_circle.py", "502030")}


def board_matrices(label, comps):
    """Placement of the real (coloured) XIAO and Audio BFF STEP models in this design."""
    rel, bat = SCRIPTS[label]
    path = ROOT + rel
    os.environ["OMI_RECT_BATTERY"] = bat
    src = open(path).read()
    src = src[:src.rfind("\nbuild(")]
    g = {"__file__": path, "__name__": "probe"}
    exec(compile(src, path, "exec"), g)
    os.environ["OMI_RECT_BATTERY"] = "502030"
    out = {"xiao": _matrix_from_probe(g.get("_xiao_model") or g["xiao_model"], g, XIAO_PROBE)}
    if "_bff_model" in g:
        out["audio_bff"] = _matrix_from_probe(g["_bff_model"], g, BFF_PROBE)
    else:     # triangle: same pose as the stand-in box (face up, turned 120 degrees)
        bb = comps["audio_bff"].BoundBox
        m = App.Matrix()
        m.move(V(-17.78 / 2, -20.7 / 2, 0))
        r = App.Matrix(); r.rotateZ(math.radians(120))
        m = r.multiply(m)
        m.move(V(bb.Center.x, bb.Center.y, bb.ZMin))
        out["audio_bff"] = m
        # card in the BFF socket: in the board's own coordinates it is centred at (8.97, 4.375),
        # 1.87 above the PCB bottom, 3 mm out past the socket edge (as in the rectangle)
        card = Part.makeBox(11, 15, 0.7, V(8.97 - 5.5, 4.375 - 7.5, 1.87))
        comps["sd_card"] = card.transformed(m)
    return out


def insert_coloured(sc, step, m):
    """Import a board STEP into the scene, recolour it like the real board, move it by m.
    Returns the new top level objects."""
    import ImportGui
    import importlib.util
    spec = importlib.util.spec_from_file_location("part_colours", ROOT + "compare/part_colours.py")
    pc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pc)
    before = set(o.Name for o in sc.Objects)
    ImportGui.insert(ROOT + "rectangle/parts/" + step, sc.Name)
    new = [o for o in sc.Objects if o.Name not in before]
    for o in [o for o in new if o.Label.startswith("Pins")]:   # the build has no pin headers (wires are soldered)
        sc.removeObject(o.Name)
    new = [o for o in sc.Objects if o.Name not in before]
    pc.recolour(new, "xiao" if step.startswith("xiao") else "audio_bff")
    tops = [o for o in new if not o.InList and hasattr(o, "Placement")]
    for o in tops:
        o.Placement = App.Placement(m.multiply(o.Placement.toMatrix()))
    return tops


def dress(name, shape):
    """Stand-ins built up like the real parts (see part_colours.py)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("part_colours", ROOT + "compare/part_colours.py")
    pc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pc)
    return pc.dress(name, shape)


def design_parts(label, doc):
    """Shell parts as saved (tab north) and components in the design's model frame, plus
    the model-to-saved transform N."""
    N = doc.getObject("model_to_doc").Placement.toMatrix()
    shell = [doc.getObject(n).Shape for n in ("base", "lid_high_tolerance", "sd_door", "lid_inlay") if doc.getObject(n)]
    shell_names = [n for n in ("base", "lid_high_tolerance", "sd_door", "lid_inlay") if doc.getObject(n)]
    if label.startswith("Triangle"):
        comps = triangle_parts(doc, N)
    else:
        grp = doc.getObject("components_reference")
        comps = {o.Name: o.Shape.transformed(N.inverse()) for o in grp.Group}
    return dict(zip(shell_names, shell)), comps, N


def build_scene(see_through, sd_in):
    name = "CompareScene"
    if name in App.listDocuments():
        App.closeDocument(name)
    sc = App.newDocument(name)
    x = 0.0
    labels = []
    for label, path in DESIGNS:
        if not os.path.exists(path):
            continue
        doc = open_doc(path)
        shell, comps, N = design_parts(label, doc)
        bb = None
        for s in shell.values():
            bb = s.BoundBox if bb is None else bb.united(s.BoundBox)
        dx, dy = x - bb.XMin, -bb.Center.y
        if see_through:                                 # real boards with the makers' colours
            mats = board_matrices(label, comps)
            shift = App.Matrix(); shift.move(V(x - bb.XMin, -bb.Center.y, 0))
            shift = shift.multiply(N)                   # model frame to the saved (tab north) frame
            insert_coloured(sc, "xiao_nrf52840_v15.step", shift.multiply(mats["xiao"]))
            insert_coloured(sc, "audio_bff_5769.step", shift.multiply(mats["audio_bff"]))
            comps = {k: v for k, v in comps.items() if not k.startswith(("xiao", "audio_bff"))}
        comps = {k: v.transformed(N) for k, v in comps.items()}
        for n, s in list(shell.items()) + [(k, v) for k, v in comps.items() if see_through]:
            if n.startswith("sd_card") and not sd_in:
                continue
            if see_through and n in ("lid_high_tolerance", "lid_inlay"):
                continue                                    # lid off so the parts show
            pieces = [(s, None, n)] if n in shell else dress(n, s)
            for k, (piece, col, _) in enumerate(pieces):
                o = sc.addObject("Part::Feature", (label + "_" + n + f"_{k}").replace(" ", "_").replace("(", "").replace(")", ""))
                o.Shape = piece.translated(V(dx, dy, 0))
                vo = o.ViewObject
                if n in shell:
                    vo.ShapeColor = DARK if n == "lid_inlay" else RED
                    vo.Transparency = 55 if see_through else 0
                    vo.LineColor = (0.35, 0.35, 0.37)
                else:
                    vo.ShapeColor = col
        labels.append((label, x + bb.XLength / 2))
        x += bb.XLength + 14
    sc.recompute()
    return sc, labels


def shoot(sc, fname, rot):
    v = Gui.getDocument(sc.Name).ActiveView
    v.setAnimationEnabled(False)
    v.setCameraType("Orthographic")
    v.setCameraOrientation(rot)
    Gui.updateGui()
    v.fitAll()
    v.getCameraNode().scaleHeight(0.42)              # fitAll leaves wide margins for a long row
    Gui.updateGui()
    v.saveImage(OUT + fname, 4400, 1500, "White")


ISO = R(V(0, 0, 1), -20).multiply(R(V(1, 0, 0), 55))
sc, _ = build_scene(False, True)
shoot(sc, "iso.png", ISO)
shoot(sc, "side.png", R(V(1, 0, 0), 90))
shoot(sc, "top.png", R())
for sd_in in (True, False):
    sc, _ = build_scene(True, sd_in)
    tag = "in" if sd_in else "out"
    shoot(sc, f"components_sd_{tag}_iso.png", ISO)
    shoot(sc, f"components_sd_{tag}_top.png", R())
print("rendered")
