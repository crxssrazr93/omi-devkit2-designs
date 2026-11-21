"""Faceplate patterns: turn 2D line drawings into shallow grooves in a lid top.

Each pattern is a list of polylines [(x, y), ...] in case coordinates. The
grooves are cut `depth` deep into the flat top at z_top, clipped to a region
and kept clear of holes (keepouts). Shared by the circle, triangle and
rectangle scripts.
"""
import math
import FreeCAD as App
import Part

V = App.Vector


def _strip(p, q, w, z, h):
    """Box of width w along segment p->q, with round ends (so joints close)."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return Part.makeCylinder(w / 2, h, V(p[0], p[1], z))
    b = Part.makeBox(L, w, h, V(0, -w / 2, 0))
    b.rotate(V(), V(0, 0, 1), math.degrees(math.atan2(dy, dx)))
    b.translate(V(p[0], p[1], z))
    return b


def grooves(polylines, width, depth, z_top, region=None, keepouts=()):
    """Solid to cut from a lid: all polylines as grooves `depth` deep under z_top."""
    z, h = z_top - depth, depth + 1.0
    parts = []
    for pl in polylines:
        w = Part.makePolygon([V(x, y, z) for x, y in pl])
        try:      # one outline round the whole line (round ends and joints)
            closed = math.hypot(pl[0][0] - pl[-1][0], pl[0][1] - pl[-1][1]) < 1e-6
            if closed:        # a band between the loop grown and shrunk by half the width
                face = Part.Face(w.makeOffset2D(width / 2, 0)).cut(Part.Face(w.makeOffset2D(-width / 2, 0)))
            else:
                face = Part.Face(w.makeOffset2D(width / 2, 0, False, False))
            parts.append(face.extrude(V(0, 0, h)))
        except Exception:
            for p, q in zip(pl[:-1], pl[1:]):
                parts.append(_strip(p, q, width, z, h))
                parts.append(Part.makeCylinder(width / 2, h, V(q[0], q[1], z)))
    g = parts[0].multiFuse(parts[1:]) if len(parts) > 1 else parts[0]
    if region is not None:
        g = g.common(region)
    for k in keepouts:
        g = g.cut(k)
    return g.removeSplitter()


def arc(c, r, a0, a1, n=12):
    """Polyline of a circular arc (degrees)."""
    return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def sag(p, q, depth, toward, n=10):
    """Curve from p to q that bows `depth` towards point `toward` (web threads)."""
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    dx, dy = toward[0] - mx, toward[1] - my
    L = math.hypot(dx, dy) or 1
    cx, cy = mx + dx / L * depth * 2, my + dy / L * depth * 2      # quadratic control point
    out = []
    for i in range(n + 1):
        t = i / n
        out.append(((1 - t) ** 2 * p[0] + 2 * t * (1 - t) * cx + t * t * q[0],
                    (1 - t) ** 2 * p[1] + 2 * t * (1 - t) * cy + t * t * q[1]))
    return out


def tri(c, r, rot=-90):
    """Equilateral triangle (closed polyline), circumradius r, first vertex at angle rot."""
    pts = [(c[0] + r * math.cos(math.radians(rot + 120 * i)), c[1] + r * math.sin(math.radians(rot + 120 * i)))
           for i in range(3)]
    return pts + [pts[0]]


def capsule(pts, r, n=24):
    """Closed polyline round one point (circle) or two points (capsule), radius r."""
    if len(pts) == 1:
        c = arc(pts[0], r, 0, 360, 2 * n)
        c[-1] = c[0]
        return c
    (px, py), (qx, qy) = pts
    a = math.degrees(math.atan2(qy - py, qx - px))
    out = arc((qx, qy), r, a - 90, a + 90, n) + arc((px, py), r, a + 90, a + 270, n)
    return out + out[:1]


def solid_of(poly, z0, h):
    """Prism from a closed polyline (for keepouts)."""
    f = Part.Face(Part.makePolygon([V(x, y, z0) for x, y in poly]))
    return f.extrude(V(0, 0, h))


def fill_slivers(g, slab, z_top, depth, min_area=1.2, min_width=0.6):
    """Merge into the grooves any land between them too small or thin to print cleanly
    (where a line meets a frame or ring at a shallow angle). slab: thin solid under
    z_top covering the patterned area."""
    land = slab.cut(g)
    fills = []
    for s in land.Solids:
        top = [f for f in s.Faces if abs(f.BoundBox.ZMin - z_top) < 1e-6 and f.BoundBox.ZLength < 1e-6]
        if not top:
            continue
        f = top[0]
        area, per = f.Area, f.OuterWire.Length
        if area < min_area or 2 * area / per < min_width:
            fills.append(f.translated(V(0, 0, -depth)).extrude(V(0, 0, depth + 1)))
    return g.multiFuse(fills).removeSplitter() if fills else g


def grille_points(length, height, d, pitch, margin=0.3):
    """Hex pattern of hole centres (u along the length, v across) that fit inside a
    pill of length x height, keeping `margin` between each hole and the pill edge.
    Tries rows centred on the axis and rows straddling it, and keeps the fuller one."""
    r_end = height / 2
    half = length / 2 - r_end
    row = pitch * math.sqrt(3) / 2
    best = []
    for v0 in (0.0, row / 2):
        pts = []
        nv = int(height / row) + 2
        for j in range(-nv, nv + 1):
            v = v0 + j * row
            off = pitch / 2 if j % 2 else 0.0
            nu = int(length / pitch) + 2
            for i in range(-nu, nu + 1):
                u = i * pitch + off
                if math.hypot(max(abs(u) - half, 0), v) + d / 2 + margin <= r_end + 1e-9:
                    pts.append((u, v))
        if len(pts) > len(best):
            best = pts
    return best


def pill_solid(length, height, depth):
    """Pill (stadium) prism as ONE face outline: long axis x, centred on the origin in the
    x-z plane, extruded from y = 0 to y = depth. Built from a single wire so the faces
    are not split where a box and two cylinders would meet."""
    r = height / 2
    h = length / 2 - r
    w = Part.Wire([Part.makeLine(V(-h, 0, -r), V(h, 0, -r)),
                   Part.Arc(V(h, 0, -r), V(h + r, 0, 0), V(h, 0, r)).toShape(),
                   Part.makeLine(V(h, 0, r), V(-h, 0, r)),
                   Part.Arc(V(-h, 0, r), V(-h - r, 0, 0), V(-h, 0, -r)).toShape()])
    return Part.Face(w).extrude(V(0, depth, 0))


def rrect_wire(x0, x1, y0, y1, r, z):
    """Closed rounded rectangle path at height z, starting in the middle of the y0 side
    (a straight edge, so a profile can be swept from there)."""
    xm = (x0 + x1) / 2
    k = r * (1 - math.sqrt(0.5))
    e = [Part.makeLine(V(xm, y0, z), V(x1 - r, y0, z)),
         Part.Arc(V(x1 - r, y0, z), V(x1 - k, y0 + k, z), V(x1, y0 + r, z)).toShape(),
         Part.makeLine(V(x1, y0 + r, z), V(x1, y1 - r, z)),
         Part.Arc(V(x1, y1 - r, z), V(x1 - k, y1 - k, z), V(x1 - r, y1, z)).toShape(),
         Part.makeLine(V(x1 - r, y1, z), V(x0 + r, y1, z)),
         Part.Arc(V(x0 + r, y1, z), V(x0 + k, y1 - k, z), V(x0, y1 - r, z)).toShape(),
         Part.makeLine(V(x0, y1 - r, z), V(x0, y0 + r, z)),
         Part.Arc(V(x0, y0 + r, z), V(x0 + k, y0 + k, z), V(x0 + r, y0, z)).toShape(),
         Part.makeLine(V(x0 + r, y0, z), V(xm, y0, z))]
    return Part.Wire(e)


def teardrop_ring(path, r, up=True):
    """Solid to cut from a block so its edge along `path` (a closed planar wire on the
    block's face, starting on a straight edge of the y0 side, block on the +y side) becomes
    a round of radius r that turns into a 45 degree line where it meets the print bed.
    up=True: the bed face is the path's plane and the block is above it."""
    p0 = path.Edges[0].Vertexes[0].Point
    zs = 1 if up else -1
    q = 0.293 * r                     # 1 - sin 45
    def pt(n, h):                     # n: outward (towards -y at the start), h: away from the bed
        return V(p0.x, p0.y - n, p0.z + zs * h)
    prof = Part.Wire([Part.makeLine(pt(0.5, -0.5), pt(0.5, r)),
                      Part.makeLine(pt(0.5, r), pt(0, r)),
                      Part.Arc(pt(0, r), pt(-r + r * math.sin(math.radians(67.5)), r - r * math.cos(math.radians(67.5))),
                               pt(-q, q)).toShape(),
                      Part.makeLine(pt(-q, q), pt(-2 * q, 0)),
                      Part.makeLine(pt(-2 * q, 0), pt(-2 * q, -0.5)),
                      Part.makeLine(pt(-2 * q, -0.5), pt(0.5, -0.5))])
    ps = Part.BRepOffsetAPI.MakePipeShell(path)
    ps.setBiNormalMode(V(0, 0, 1))
    ps.add(prof, False, False)
    ps.build()
    ps.makeSolid()
    return ps.shape()


# One lanyard tab for every design: same size, shape and print behaviour.
TAB_W, TAB_REACH, TAB_T = 10.0, 6.5, 3.0      # width, reach past the case wall, thickness
TAB_SLOT, TAB_SLOT_OFF = (5.5, 2.6), 1.7       # cord slot (pill) and its offset outboard of the round end centre
TAB_EDGE_R = 0.8                               # rounded top edges (the bottom sits flat on the bed)


def lanyard_tab(embed):
    """Tab lying on the bed (z 0 to TAB_T), wall face at y = 0, pointing +y, with `embed`
    mm reaching back into the wall. Rim of about 2 mm all round the slot."""
    r = TAB_W / 2
    yc = TAB_REACH - r
    body = Part.makeBox(TAB_W, yc + embed, TAB_T, V(-r, -embed, 0)).fuse(
        Part.makeCylinder(r, TAB_T, V(0, yc, 0))).removeSplitter()
    slot = pill_solid(TAB_SLOT[0], TAB_SLOT[1], TAB_T + 2)
    slot.rotate(V(), V(1, 0, 0), 90)               # pill in the x-y plane, through z
    slot.translate(V(0, yc + TAB_SLOT_OFF, -1))     # now spans z -1 to TAB_T + 1
    tab = body.cut(slot)
    top = [e for e in tab.Edges if e.BoundBox.ZLength < 1e-6 and abs(e.BoundBox.ZMin - TAB_T) < 1e-6
           and e.BoundBox.YMax > -embed + 1e-3]
    for rr in (TAB_EDGE_R, 0.5):
        try:
            return tab.makeFillet(rr, top)
        except Exception:
            pass
    return tab


def north_matrix(base, deg):
    """Turn a design about z so its tab points +y (north), body centred on the origin."""
    m = App.Matrix()
    m.rotateZ(math.radians(deg))
    bb = base.transformed(m).BoundBox
    m2 = App.Matrix()
    m2.move(V(-(bb.XMin + bb.XMax) / 2, -(bb.YMin + bb.YMax - TAB_REACH) / 2, 0))
    return m2.multiply(m)
