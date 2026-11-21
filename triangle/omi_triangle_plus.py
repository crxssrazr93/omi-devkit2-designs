"""Omi Triangle v2 "plus": the original triangle with a snap fit lid.

Run inside FreeCAD:  exec(open("omi_triangle_plus.py").read())

It loads Omi's own STEP files unchanged (so the proven fit stays) and adds:
  * four snap bumps on the outside of the base tongue
  * a snap groove all the way round inside both lid rims
  * a pry notch on the lid edge
With the snap lid, the microSD card is reached by popping the lid off; the
card faces up at the top of the build, so no wall slot is needed.

Frames: the base file is used with z up (rotation about x by 90 deg). The lid
files are drawn upside down and turned 240 deg relative to the base; the fit
below was found by matching outlines and the USB-C gap in the lid rim to the
USB-C notch in the base.
"""
import os
import math
import sys
import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else \
    "/home/crxssrazr93/Desktop/Tools/omi-devkit2/triangle"
SRC = os.path.join(os.path.dirname(HERE), "omi-src", "omi", "hardware", "triangle v2 w memory", "3d_printing_files")
V = App.Vector
sys.path.insert(0, os.path.dirname(HERE))
import faceplate as fp

Z_UP = App.Placement(V(), App.Rotation(0, 0, 90)).toMatrix()
WALL_TOP, TONGUE_TOP = 10.9, 12.2          # measured from base.step
LID_TOP = 13.4                             # rim (1.5) rests on the wall top
SNAP_R, SNAP_PROUD = 0.6, 0.3
SNAP_Z = (WALL_TOP + TONGUE_TOP) / 2
GROOVE_DEPTH = 0.35
LID_C, BASE_C = V(8.07735, 23.33654, 0), V(-0.00332, 23.33462, 0)

# XIAO position, fitted from the base and Omi's lid holes (reference only).
# The wall with the USB-C notch is at 30 deg, so the XIAO sits turned 120 deg:
# its USB-C points along -150 deg. With that, Seeed's model puts the mic,
# RGB LED and reset button under Omi's mic ring and two lid holes (within
# about 1 mm), so the triangle lid already has its reset hole.
BOARD_Z = 7.6                              # board ledges
XIAO_ANGLE = 120                           # rotation from "USB-C towards +y"
XIAO_E = (-18.2, 23.85)                    # centre of the XIAO's USB-C end edge
PARTS = os.path.join(os.path.dirname(HERE), "circle", "parts")

# Faceplate (arc reactor triangle), in the assembled frame on the lid top.
# Omi's lid already has two nested upside down triangle grooves round the button
# panel (0.6 wide, 0.4 deep); they stay as they are. Added: a frame groove
# following the lid edge and a small core triangle.
TOP_OUTLINE = [(-21.68, 29.86), (-21.68, 26.16), (-8.4, 3.15), (-5.19, 1.3), (5.19, 1.3), (8.39, 3.15),
               (21.68, 26.16), (21.68, 29.86), (16.49, 38.85), (13.28, 40.7), (-13.29, 40.7), (-16.49, 38.85)]
TRI_C = (0.0, 23.33)
# Dark inlay: two bands recessed 0.4 mm and filled by a separate part, for a
# second (dark) filament on a multi colour printer, or fill them with paint.
#   band 1: between the frame groove and Omi's outer triangle groove
#   band 2: the button panel inside Omi's inner groove, round the core triangle
OMI_OUTER = [(-3.75, 7.5), (-15.59, 28.01), (-11.84, 34.5), (11.84, 34.5), (15.59, 28.01), (3.74, 7.5)]
OMI_PANEL = [(9.41, 30.3), (-9.42, 30.3), (-10.74, 28.01), (-1.33, 11.7), (1.32, 11.7), (10.74, 28.01)]
LID_HOLES = [(-4.05, 38.11), (-18.47, 29.79), (-13.37, 19.69)]       # mic, RGB LED, reset
INLAY_D = 0.4
HOLE_RIM = 1.2                 # lid colour kept round each hole
FRAME_IN = 1.6                 # frame groove inset from the lid's flat top edge
GROOVE_W, GROOVE_D = 0.6, 0.4  # same as Omi's grooves

# Faceplate style: "reactor" (default) or "tron" (Tron Ares identity disc look), set with
# OMI_TRI_FACE. The tron lid is built by ../triangle_tron/build.py into that folder.
FACE = os.environ.get("OMI_TRI_FACE", "reactor")
OUT = HERE if FACE == "reactor" else os.path.join(os.path.dirname(HERE), "triangle_" + FACE)
# Tron face: the lights are the lid colour left standing, the rest is the dark inlay.
# Omi's two hinge grooves are not touched; the land between them is the inner light band.
TRON_EDGE = 0.6                # dark inlay starts this far in from the flat top's edge
TRON_BAR_IN, TRON_BAR_W = 3.0, 1.4   # outer light bar: centre line inset and width
TRON_HOLE_GAP = 2.8            # bar ends this far from a hole centre (rim 1.2, then 0.9 dark)
TRON_SIDE_GAP = 1.6            # half length of the break in the middle of a side without a hole
TRON_CORE = 0.42               # core outline: Omi's panel shape scaled about the centre
TRON_CORE_W = 1.0


def on_xiao(lat, back):
    """XIAO coordinates (lateral, distance back from the USB end) -> case."""
    a = math.radians(XIAO_ANGLE)
    x, y = lat, -back
    return (XIAO_E[0] + x * math.cos(a) - y * math.sin(a), XIAO_E[1] + x * math.sin(a) + y * math.cos(a))


def xiao_model():
    s = Part.read(os.path.join(PARTS, "xiao_nrf52840_v15.step"))
    s = s.transformed(App.Matrix(0, 0, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1))
    s.translate(V(6.11, -21.0 + 8.67, 0))
    s.rotate(V(), V(0, 0, 1), XIAO_ANGLE)
    s.translate(V(XIAO_E[0], XIAO_E[1], BOARD_Z))
    return s


def load(name):
    return Part.read(os.path.join(SRC, name)).transformed(Z_UP)


def reactor_grooves():
    """Groove solid in the assembled frame (lid top at LID_TOP): edge frame and core triangle."""
    outline = Part.makePolygon([V(x, y, 0) for x, y in TOP_OUTLINE + TOP_OUTLINE[:1]])
    frame_w = outline.makeOffset2D(-FRAME_IN, 2)
    frame = [(v.Point.x, v.Point.y) for v in frame_w.OrderedVertexes]
    return fp.grooves([frame + frame[:1], fp.tri(TRI_C, 4.5)], GROOVE_W, GROOVE_D, LID_TOP)


def _outline_offset(d):
    outline = Part.makePolygon([V(x, y, 0) for x, y in TOP_OUTLINE + TOP_OUTLINE[:1]])
    return outline.makeOffset2D(-d, 2)            # sharp corners, like the outline


def tron_bars():
    """Outer light bar: the outline inset TRON_BAR_IN, broken round each hole and in the
    middle of any long side that has no hole break. Returns open polylines."""
    pts = [(v.Point.x, v.Point.y) for v in _outline_offset(TRON_BAR_IN).OrderedVertexes]
    edges = list(zip(pts, pts[1:] + pts[:1]))
    samples = []
    for (ax, ay), (bx, by) in edges:
        n = max(1, int(math.hypot(bx - ax, by - ay) / 0.2))
        samples += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n)]
    long_mids = [((ax + bx) / 2, (ay + by) / 2) for (ax, ay), (bx, by) in
                 sorted(edges, key=lambda e: -math.hypot(e[1][0] - e[0][0], e[1][1] - e[0][1]))[:3]]
    near = lambda p, q, d: math.hypot(p[0] - q[0], p[1] - q[1]) < d
    gaps = [(h, TRON_HOLE_GAP) for h in LID_HOLES]
    gaps += [(m, TRON_SIDE_GAP) for m in long_mids if not any(near(m, h, 8.0) for h in LID_HOLES)]
    keep = [not any(near(p, c, d) for c, d in gaps) for p in samples]
    k0 = keep.index(False)                        # start at a break so no run wraps round
    samples, keep = samples[k0:] + samples[:k0], keep[k0:] + keep[:k0]
    runs, cur = [], []
    for p, k in zip(samples, keep):
        if k:
            cur.append(p)
        elif cur:
            runs.append(cur); cur = []
    if cur:
        runs.append(cur)
    return [r for r in runs if len(r) > 10]


def tron_lights():
    """Everything that stays lid colour on the tron face (solids reaching down past the pocket)."""
    z = LID_TOP - INLAY_D - 0.5
    s = fp.grooves(tron_bars(), TRON_BAR_W, INLAY_D + 0.5, LID_TOP)
    core = [(TRI_C[0] + (x - TRI_C[0]) * TRON_CORE, TRI_C[1] + (y - TRI_C[1]) * TRON_CORE) for x, y in OMI_PANEL]
    s = s.fuse(fp.grooves([core + core[:1]], TRON_CORE_W, INLAY_D + 0.5, LID_TOP))
    for hx, hy in LID_HOLES:
        s = s.fuse(Part.makeCylinder(HOLE_RIM, 5, V(hx, hy, z)))
    return s


def inlay():
    """The dark inlay solid in the assembled frame (also the pocket cut from the lids)."""
    if FACE == "tron":
        poly = lambda pts: Part.Face(Part.makePolygon([V(x, y, 0) for x, y in pts + pts[:1]]))
        field = Part.Face(_outline_offset(TRON_EDGE)).cut(poly(OMI_OUTER)).fuse(poly(OMI_PANEL))
        s = field.extrude(V(0, 0, INLAY_D))
        s.translate(V(0, 0, LID_TOP - INLAY_D))
        return s.cut(tron_lights()).removeSplitter()
    poly = lambda pts: Part.Face(Part.makePolygon([V(x, y, 0) for x, y in pts + pts[:1]]))
    outline = Part.makePolygon([V(x, y, 0) for x, y in TOP_OUTLINE + TOP_OUTLINE[:1]])
    band1 = Part.Face(outline.makeOffset2D(-FRAME_IN - GROOVE_W / 2, 2)).cut(poly(OMI_OUTER))
    core = Part.makePolygon([V(x, y, 0) for x, y in fp.tri(TRI_C, 4.5)]).makeOffset2D(GROOVE_W / 2, 2)
    band2 = poly(OMI_PANEL).cut(Part.Face(core))
    s = band1.fuse(band2).extrude(V(0, 0, INLAY_D))
    s.translate(V(0, 0, LID_TOP - INLAY_D))
    for hx, hy in LID_HOLES:
        s = s.cut(Part.makeCylinder(HOLE_RIM, 5, V(hx, hy, LID_TOP - 2)))
    return s.removeSplitter()


def lid_to_assembled():
    """Native lid frame -> assembled frame (180 deg about y, then 240 deg about z)."""
    m = App.Matrix()
    m.move(V(-LID_C.x, -LID_C.y, 0))
    r = App.Matrix(); r.rotateY(math.pi); m = r.multiply(m)
    r = App.Matrix(); r.rotateZ(math.radians(240)); m = r.multiply(m)
    t = App.Matrix(); t.move(V(BASE_C.x, BASE_C.y, LID_TOP)); m = t.multiply(m)
    return m


# Speaker grille (phone style). Omi's outlet is a D shaped tunnel (4.8 mm wide, 1.8 mm tall) through
# the rounded bottom edge of the 30 deg side wall, from the pit under the speaker to the outside.
# It is filled back in; a pill recess with small round holes goes on the flat part of the same wall,
# with a hidden air pocket behind it and a channel into the pit. Local frame of that wall:
# x along the wall, y depth into the wall from its outer face, z up.
WALL_C = (20.21, 35.005)       # centre of the flat outer face of that wall (x, y in the case frame)
WALL_ANG = 120                 # local x axis direction (along the wall); local y points into the wall
GRILLE_L, GRILLE_H, GRILLE_ZC = 8.4, 4.0, 5.4
GRILLE_D, GRILLE_PITCH, GRILLE_RECESS = 0.85, 1.2, 0.3
POCKET_Y = (0.9, 2.3)          # outer skin 0.9; 1.6 of wall is left behind the pocket (speaker bay is 3.9 deep)
POCKET_Z = (3.3, 7.2)
CHANNEL_Y, CHANNEL_Z = (2.0, 5.7), (2.0, 4.4)   # into the pit (its wall is 5.4 deep); 0.8 left under the ledge
OUTLET_ORIGINAL_AREA = 6.4     # mm2, cross section of Omi's D tunnel at mid wall


def wall_matrix():
    return App.Placement(V(WALL_C[0], WALL_C[1], 0), App.Rotation(V(0, 0, 1), WALL_ANG)).toMatrix()


def grille_holes():
    return fp.grille_points(GRILLE_L, GRILLE_H, GRILLE_D, GRILLE_PITCH, 0.25)


def close_outlet(base):
    """Close Omi's D shaped outlet with no visible patch. The wall is a straight extrusion
    there, so the whole bottom band of this flat panel (corner line to corner line, up to
    where the rounding meets the flat wall) is rebuilt from the cross section beside the
    tunnel. Its edges are then the panel's own edges, and the D outline disappears."""
    m = wall_matrix()
    b = base.transformed(m.inverse())
    band_face = [f for f in b.Faces if f.Surface.TypeId == "Part::GeomBSplineSurface"
                 and abs(f.BoundBox.Center.x) < 0.5 and f.BoundBox.ZMax < 3.5 and f.BoundBox.YMin < 0.2][0]
    x_half, z_top = band_face.BoundBox.XMax, band_face.BoundBox.ZMax     # panel corner lines, top of the rounding
    y_in = 3.3                                                          # past the rounding, into the floor
    xs = x_half - 0.6                                                   # section clear of the tunnel (+-2.4)
    slab = b.common(Part.makeBox(0.2, y_in + 1, z_top + 0.5, V(xs - 0.2, -1, -0.5)))
    faces = [f for f in slab.Faces if abs(f.BoundBox.XMin - xs) < 1e-6 and f.BoundBox.XLength < 1e-6]
    fill = Part.makeCompound([f.translated(V(x_half - xs, 0, 0)).extrude(V(-2 * x_half, 0, 0)) for f in faces])
    band = Part.makeBox(2 * x_half, y_in + 1, z_top + 0.5, V(-x_half, -1, -0.5))
    return b.cut(band).fuse(fill).removeSplitter().transformed(m)


def fill_back_hole(base):
    """Fill Omi's 1.25 mm hole from the outside into the sealed speaker back chamber
    (wall frame: x 0, z 8.65 to 9.9, through the 3.9 mm wall). Omi glues the back chamber
    shut, so an open hole beside the front vent only leaks; drill 1.2 mm to restore it."""
    m = wall_matrix()
    plug = Part.makeCylinder(0.68, 3.9, V(0, 0, 9.275), V(0, 1, 0))
    return base.transformed(m.inverse()).fuse(plug).removeSplitter().transformed(m)


TAB_WALL = ((-22.805, 25.510), (-9.521, 2.500))   # Omi's loop sits on this outer edge (z 3.5 outline)
NORTH_DEG = 240                                   # the saved model is turned so the tab points +y


def swap_loop(base):
    """Replace Omi's loop (halfway up the wall, needs supports) with the shared tab on the bed."""
    outline = max(base.slice(V(0, 0, 1), 3.5), key=lambda w: Part.Face(w).Area)
    body = Part.Face(outline).extrude(V(0, 0, 30)).translated(V(0, 0, -10))
    base = base.common(body)                      # Omi's loop is the only thing outside this outline
    (ax, ay), (bx, by) = TAB_WALL
    d = V(bx - ax, by - ay, 0).normalize()
    n = V(d.y, -d.x, 0)                           # outward (-150 degrees)
    foot = V(-16.443, 14.489, 0)                  # where Omi's loop was, on that edge
    tab = fp.lanyard_tab(3.5)
    tab.rotate(V(), V(0, 0, 1), math.degrees(math.atan2(n.y, n.x)) - 90)
    tab.translate(foot)
    inner = [w for w in base.slice(V(0, 0, 1), 2.0)
             if Part.Face(w).isInside(foot - n * 3.5 + V(0, 0, 2.0), 1e-6, True)][0]
    cav = Part.Face(inner).extrude(V(0, 0, 20)).translated(V(0, 0, 0.7 - 2.0))   # air above the 0.7 floor
    return base.fuse(tab.cut(cav))


def speaker_grille():
    """Cut solid (assembled frame): pill recess, holes, hidden air pocket, channel into the pit."""
    pill = fp.pill_solid(GRILLE_L, GRILLE_H, GRILLE_RECESS + 1).translated(V(0, -1, GRILLE_ZC))   # one clean outline
    holes = [Part.makeCylinder(GRILLE_D / 2, POCKET_Y[0] + 0.4, V(u, GRILLE_RECESS - 0.1, GRILLE_ZC + v), V(0, 1, 0))
             for u, v in grille_holes()]
    w = GRILLE_L - 0.4
    pocket = Part.makeBox(w, POCKET_Y[1] - POCKET_Y[0], POCKET_Z[1] - POCKET_Z[0], V(-w / 2, POCKET_Y[0], POCKET_Z[0]))
    channel = Part.makeBox(w, CHANNEL_Y[1] - CHANNEL_Y[0], CHANNEL_Z[1] - CHANNEL_Z[0], V(-w / 2, CHANNEL_Y[0], CHANNEL_Z[0]))
    cut = pill.fuse(pocket).fuse(channel).multiFuse(holes)
    return cut.transformed(wall_matrix())


def snap_bumps(base):
    """Sphere bumps at the middle of the four longest straight outer tongue edges."""
    z = SNAP_Z
    c = base.common(Part.makeBox(100, 100, 0.2, V(-50, -10, z))).BoundBox.Center
    cands = []
    for w in base.slice(V(0, 0, 1), z):
        for e in w.Edges:
            if e.Curve.TypeId != "Part::GeomLine" or e.Length < 6:
                continue
            p, q = e.Vertexes[0].Point, e.Vertexes[-1].Point
            m = (p + q) * 0.5
            d = q - p
            n = V(d.y, -d.x, 0).normalize()
            if n.dot(m - V(c.x, c.y, z)) < 0:
                n = n * -1
            # outer face of the tongue: solid on the inward side, air outside
            if base.isInside(m - n * 0.3, 1e-6, True) and not base.isInside(m + n * 0.3, 1e-6, True):
                cands.append((e.Length, m, n))
    cands.sort(key=lambda t: -t[0])
    picked = []                                   # longest edges, spread round the case
    for c_ in cands:
        if all((c_[1] - o[1]).Length > 20 for o in picked):
            picked.append(c_)
        if len(picked) == 4:
            break
    cands = picked
    bumps = None
    for _, m, n in cands[:4]:
        s = Part.makeSphere(SNAP_R, m + n * (SNAP_PROUD - SNAP_R))
        bumps = s if bumps is None else bumps.fuse(s)
    return bumps, [(round(m.x, 1), round(m.y, 1)) for _, m, _ in cands[:4]]


def snap_groove(lid):
    """Groove band all round the inside of the rim, in the native lid frame."""
    z_native = LID_TOP - SNAP_Z                     # bump height seen from the lid
    full = Part.Face(max(lid.slice(V(0, 0, 1), 0.5), key=lambda w: Part.Face(w).Area))
    rim = lid.common(Part.makeBox(100, 100, 0.1, V(-50, -10, z_native)))
    cavity = Part.makeBox(100, 100, 0.1, V(-50, -10, z_native)).common(
        full.extrude(V(0, 0, 3)).translated(V(0, 0, -1))).cut(rim)
    cav = max(cavity.Solids, key=lambda s: s.Volume)
    face = [f for f in cav.Faces if abs(f.normalAt(0, 0).z) > 0.99][0]
    grown = face.makeOffset2D(GROOVE_DEPTH, join=0)
    band = grown.cut(face).extrude(V(0, 0, 2 * SNAP_R))
    band.translate(V(0, 0, z_native - face.BoundBox.ZMin - SNAP_R))
    return band


def pry_notch(lid):
    """Small cut in the outer rim edge, at the middle of the longest straight outer edge."""
    z = 2.45
    w = max(lid.slice(V(0, 0, 1), z), key=lambda w: Part.Face(w).Area)
    e = max([e for e in w.Edges if e.Curve.TypeId == "Part::GeomLine"], key=lambda e: e.Length)
    p, q = e.Vertexes[0].Point, e.Vertexes[-1].Point
    m = (p + q) * 0.5
    d = (q - p).normalize()
    b = Part.makeBox(5.0, 3.0, 0.7, V(-2.5, -1.5, 0))
    b.rotate(V(), V(0, 0, 1), math.degrees(math.atan2(d.y, d.x)))
    b.translate(V(m.x, m.y, 2.5 - 0.7))
    return b


def build(doc_name="OmiTrianglePlus", export=True):
    base = fill_back_hole(swap_loop(load("base.step")))
    bumps, where = snap_bumps(base)
    base_plus = close_outlet(base).cut(speaker_grille()).fuse(bumps)
    print("snap bumps at", where)
    lids = {}
    for tag, f in (("lid_high_tolerance", "top_cover-high-tolerances.step"),
                   ("lid_low_tolerance", "top_cover-low-tolerances.step")):
        lid = load(f)
        lid = lid.cut(snap_groove(lid)).cut(pry_notch(lid))
        M = lid_to_assembled()
        face = inlay() if FACE == "tron" else reactor_grooves().fuse(inlay())
        lid = lid.transformed(M).cut(face).transformed(M.inverse())   # faceplate
        lids[tag] = lid
    seal = load("speaker seal.step")
    if doc_name in App.listDocuments():
        App.closeDocument(doc_name)
    doc = App.newDocument(doc_name)
    M = lid_to_assembled()
    N = fp.north_matrix(base_plus, NORTH_DEG)     # saved with the tab pointing +y
    doc.addObject("App::Placement", "model_to_doc").Placement = App.Placement(N)
    doc.addObject("Part::Feature", "base").Shape = base_plus.transformed(N)
    for tag, lid in lids.items():
        doc.addObject("Part::Feature", tag).Shape = lid.transformed(N.multiply(M))
    inl = doc.addObject("Part::Feature", "lid_inlay")
    inl.Shape = inlay().transformed(N)
    if App.GuiUp:
        inl.ViewObject.ShapeColor = (0.12, 0.12, 0.14)
    xm = xiao_model()
    grp = doc.addObject("App::DocumentObjectGroup", "components_reference")
    o = doc.addObject("Part::Feature", "xiao")
    o.Shape = xm.transformed(N)
    grp.addObject(o)
    doc.recompute()
    for name, pt, omi in (("mic", (4.6, 19.45), (-4.06, 38.18)), ("RGB LED", (5.7, 2.84), (-18.5, 29.77)),
                          ("reset", (-5.72, 1.92), (-13.37, 19.65))):
        x, y = on_xiao(*pt)
        print(f"{name}: board model ({x:.2f}, {y:.2f}), Omi lid hole {omi}, off by {math.hypot(x - omi[0], y - omi[1]):.2f} mm")
    for pn in ("base", "lid_high_tolerance"):
        print(f"xiao vs {pn} overlap {xm.transformed(N).common(doc.getObject(pn).Shape).Volume:.2f} mm3")
    for tag in lids:
        v = doc.getObject(tag).Shape.common(base_plus.transformed(N)).Volume
        print(f"{tag} vs base overlap {v:.3f} mm3")
    hi = doc.getObject("lid_high_tolerance").Shape
    print("bump engagement (bump without groove would overlap):",
          round(load("top_cover-high-tolerances.step").transformed(N.multiply(M)).common(bumps.transformed(N)).Volume, 3), "mm3")
    if export:
        os.makedirs(os.path.join(OUT, "export"), exist_ok=True)
        import Mesh
        out = {"base": base_plus.transformed(N), "speaker_seal": seal}
        out.update(lids)                                  # lids stay in Omi's print orientation
        out["lid_inlay"] = inlay().transformed(M.inverse())   # same orientation as the lids
        for n, s in out.items():
            s.exportStep(os.path.join(OUT, "export", n + ".step"))
            Mesh.Mesh(s.tessellate(0.02)).write(os.path.join(OUT, "export", n + ".stl"))
        doc.saveAs(os.path.join(OUT, "omi_triangle_plus.FCStd" if FACE == "reactor" else f"omi_triangle_{FACE}.FCStd"))
    return doc


build()
