"""Triangle v2 plus as a SolidCraft design (generator).

    python3 tools/solidcraft/triangle_build.py [reactor|tron] [STEP folder]

Writes one SolidCraft command script per build stage into triangle/solidcraft/build (arc
reactor face, the default) or triangle_tron/solidcraft/build (Tron Ares face). The case is
Omi's own, so its parts come in as solids without history and triangle/omi_triangle_plus.py's
additions are built on them as features: the lanyard tab, the filled back hole, the phone style
speaker grille, the snap bumps and the whole faceplate (grooves, inlay recess, inlay).

Three changes cut into Omi's own surfaces, whose edges sit up to 0.024 mm off them, and
SolidCraft 0.50's kernel refuses those booleans whatever the order or margins: closing the D
shaped outlet, and the lids' snap groove and pry notch. tools/solidcraft/triangle_measure.py makes
them in FreeCAD with the FreeCAD script's own functions (and cuts Omi's loop away first) and
writes the STEP files this design starts from, in triangle/solidcraft/, plus the snap bump spots
in triangle_measured.json. The speaker seal is Omi's file (omi-src/ by default).

Bodies end up where the published STEP files have them: the base turned so its tab points +y,
the lids, the inlay and the speaker seal in Omi's print orientation. Not tested on hardware.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FACE = sys.argv[1] if len(sys.argv) > 1 else "reactor"
assert FACE in ("reactor", "tron")
STEP_DIR = sys.argv[2] if len(sys.argv) > 2 else "omi-src/omi/hardware/triangle v2 w memory/3d_printing_files"
PREP_DIR = STEP_DIR if len(sys.argv) > 2 else "triangle/solidcraft"     # the files triangle_measure.py writes
OUT = os.path.join(ROOT, "triangle" if FACE == "reactor" else "triangle_tron", "solidcraft", "build")
MEAS = json.load(open(os.path.join(HERE, "triangle_measured.json")))


def mm(v):
    return f"{v:.6f} mm"


def plus(name, d):
    if abs(d) < 1e-9:
        return name
    return f"{name} + {d:.6f} mm" if d > 0 else f"{name} - {-d:.6f} mm"


def cmd(c, **p):
    return {"command": c, "params": p}


def fx(v):
    """A measured x coordinate, fixed (it names a parameter)."""
    return plus("omi_x", v)


def fy(v):
    return plus("omi_y", v)


def P(p):
    return [fx(p[0]), fy(p[1])]


class Sk:
    def __init__(self, cmds, name, plane="XY", offset=None):
        self.c, self.n = cmds, {"l": 0, "a": 0, "c": 0, "s": 0}
        p = {"plane": plane, "name": name}
        if offset is not None:
            p["offset"] = offset
        cmds.append(cmd("sketch.create", **p))

    def _id(self, k):
        self.n[k] += 1
        return f"{k}{self.n[k]}"

    def line(self, p, q):
        self.c.append(cmd("sketch.line", points=[p, q]))
        return self._id("l")

    def arc(self, center, start, end, cw=False):
        p = {"center": center, "start": start, "end": end}
        if cw:
            p["clockwise"] = True
        self.c.append(cmd("sketch.arc.center_point", **p))
        return self._id("a")

    def circle(self, center, r):
        self.c.append(cmd("sketch.circle.center", center=center, radius=r))
        return self._id("c")

    def spline(self, pts):
        self.c.append(cmd("sketch.spline.fit_point", points=pts))
        return self._id("s")

    def poly(self, pts, closed=True):
        """Polyline through fixed points; returns the line ids."""
        ids, prev = [], None
        n = len(pts) if closed else len(pts) - 1
        for i in range(n):
            a = prev if prev else pts[i]
            b = f"{ids[0]}.start" if closed and i == n - 1 else pts[(i + 1) % len(pts)]
            ids.append(self.line(a, b))
            prev = f"{ids[-1]}.end"
        return ids

    def finish(self):
        self.c.append(cmd("sketch.solve"))
        self.c.append(cmd("sketch.finish"))


def box(name, size, center, op, targets=None):
    p = {"length": size[0], "width": size[1], "height": size[2], "center": center, "operation": op, "name": name}
    if targets:
        p["targets"] = targets
    return cmd("solid.box", **p)


def ext(name, dist, op, targets=None, body_name=None, **kw):
    p = {"distance": dist, "operation": op, "name": name}
    if targets:
        p["targets"] = targets
    if body_name:
        p["body_name"] = body_name
    p.update(kw)
    return cmd("solid.extrude", **p)


def combine(name, target, tools, op="cut", keep=False):
    p = {"target": target, "tools": tools, "operation": op, "name": name}
    if keep:
        p["keep_tools"] = True
    return cmd("solid.combine", **p)


def move(name, bodies, matrix):
    rows = [[float(f"{v:.12g}") for v in r] for r in matrix[:3]]
    return cmd("solid.move", bodies=bodies, matrix=rows, name=name)


def grille_points(length, height, d, pitch, margin=0.3):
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


# ------------------------------------------------------------ Omi's numbers (from omi_triangle_plus.py)
LID_TOP = 13.4
LID_C, BASE_C = (8.07735, 23.33654), (-0.00332, 23.33462)
TOP_OUTLINE = [(-21.68, 29.86), (-21.68, 26.16), (-8.4, 3.15), (-5.19, 1.3), (5.19, 1.3), (8.39, 3.15),
               (21.68, 26.16), (21.68, 29.86), (16.49, 38.85), (13.28, 40.7), (-13.29, 40.7), (-16.49, 38.85)]
TRI_C = (0.0, 23.33)
OMI_OUTER = [(-3.75, 7.5), (-15.59, 28.01), (-11.84, 34.5), (11.84, 34.5), (15.59, 28.01), (3.74, 7.5)]
OMI_PANEL = [(9.41, 30.3), (-9.42, 30.3), (-10.74, 28.01), (-1.33, 11.7), (1.32, 11.7), (10.74, 28.01)]
LID_HOLES = [(-4.05, 38.11), (-18.47, 29.79), (-13.37, 19.69)]       # mic, RGB LED, reset
TAB_WALL = ((-22.805, 25.510), (-9.521, 2.500))
TAB_FOOT = (-16.443, 14.489)
TAB_EMBED = 3.5
WALL_C, WALL_ANG = (20.21, 35.005), 120.0
NORTH_DEG = 240


def mat_rot_z(deg, t=(0, 0, 0)):
    a = math.radians(deg)
    return [[math.cos(a), -math.sin(a), 0, t[0]], [math.sin(a), math.cos(a), 0, t[1]], [0, 0, 1, t[2]], [0, 0, 0, 1]]


def mat_mul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def mat_inv(A):
    R = [[A[j][i] for j in range(3)] for i in range(3)]
    t = [-sum(R[i][k] * A[k][3] for k in range(3)) for i in range(3)]
    return [R[0] + [t[0]], R[1] + [t[1]], R[2] + [t[2]], [0, 0, 0, 1]]


def lid_to_assembled():
    m = [[1, 0, 0, -LID_C[0]], [0, 1, 0, -LID_C[1]], [0, 0, 1, 0], [0, 0, 0, 1]]
    m = mat_mul([[-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, -1, 0], [0, 0, 0, 1]], m)      # 180 deg about y
    m = mat_mul(mat_rot_z(240), m)
    return mat_mul([[1, 0, 0, BASE_C[0]], [0, 1, 0, BASE_C[1]], [0, 0, 1, LID_TOP], [0, 0, 0, 1]], m)


M = lid_to_assembled()
MI = mat_inv(M)
# turned so the tab points +y (faceplate.north_matrix of the finished base, measured by the FreeCAD script)
N = [[-0.5000000000000004, 0.8660254037844384, 0.0, -20.21003617136981],
     [-0.8660254037844384, -0.5000000000000004, 0.0, 13.79867834856082], [0, 0, 1, 0], [0, 0, 0, 1]]
WALL = mat_rot_z(WALL_ANG, (WALL_C[0], WALL_C[1], 0))
WALLI = mat_inv(WALL)
Z_UP = [[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]]      # Omi's files have y up


def offset_poly(pts, d):
    """Convex polygon moved in by d (out for d < 0), sharp corners (makeOffset2D join 2)."""
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    s = 1 if area > 0 else -1                       # inward normal is to the left for a ccw polygon
    lines = []
    for i in range(n):
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
        L = math.hypot(bx - ax, by - ay)
        nx, ny = -(by - ay) / L * s, (bx - ax) / L * s
        lines.append(((ax + nx * d, ay + ny * d), (bx - ax, by - ay)))
    out = []
    for i in range(n):
        (p, u), (q, v) = lines[i - 1], lines[i]
        den = u[0] * v[1] - u[1] * v[0]
        t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / den
        out.append((p[0] + u[0] * t, p[1] + u[1] * t))
    return out


def tri(c, r, rot=-90):
    return [(c[0] + r * math.cos(math.radians(rot + 120 * i)), c[1] + r * math.sin(math.radians(rot + 120 * i)))
            for i in range(3)]


# The inlay bands end at Omi's own groove walls (OMI_OUTER, OMI_PANEL), as in the FreeCAD script, and
# both lids get that same recess. On the high tolerance lid those walls are Omi's groove walls, and cut
# exactly there the recess's side faces lie on Omi's: SolidCraft's kernel refuses that cut (coincident
# edges). So that lid is cut with a copy of the field whose edges sit 0.02 mm into Omi's grooves (air
# at the same 0.4 mm depth, so the lid comes out the same). The low tolerance lid's grooves sit
# elsewhere, so it takes the inlay itself.
INLAY_OUTER = offset_poly(OMI_OUTER, 0.02)
INLAY_PANEL = offset_poly(OMI_PANEL, -0.02)
LID_HI, LID_LO = "Lid (high tolerance)", "Lid (low tolerance)"


# ------------------------------------------------------------ parameters
PARAMS = [
    ("omi_x", "0 mm"), ("omi_y", "0 mm"),        # origin of the outlines measured from Omi's solids
    ("lid_top", mm(LID_TOP)),
    ("tab_w", "10 mm"), ("tab_reach", "6.5 mm"), ("tab_t", "3 mm"), ("tab_slot_l", "5.5 mm"),
    ("tab_slot_h", "2.6 mm"), ("tab_slot_off", "1.7 mm"), ("tab_edge_r", "0.5 mm"), ("tab_embed", mm(TAB_EMBED)),
    ("tab_trim", "0.3176 mm"), ("tab_x", mm(TAB_FOOT[0])), ("tab_y", mm(TAB_FOOT[1])),
    ("tab_a", f"{math.degrees(math.atan2(-(TAB_WALL[1][0] - TAB_WALL[0][0]), TAB_WALL[1][1] - TAB_WALL[0][1]) ):.9f} deg"),
    ("floor_t", "0.7 mm"),
    ("back_hole_r", "0.68 mm"), ("back_hole_z", "9.275 mm"), ("wall_t", "3.9 mm"),
    ("grille_l", "8.4 mm"), ("grille_h", "4 mm"), ("grille_zc", "5.4 mm"), ("grille_d", "0.85 mm"),
    ("grille_recess", "0.3 mm"), ("pocket_y0", "0.9 mm"), ("pocket_y1", "2.3 mm"),
    ("pocket_z0", "3.3 mm"), ("pocket_z1", "7.2 mm"),
    ("channel_y0", "2 mm"), ("channel_y1", "5.7 mm"), ("channel_z0", "2 mm"), ("channel_z1", "4.4 mm"),
    ("snap_r", "0.6 mm"),
    ("groove_w", "0.6 mm"), ("groove_d", "0.4 mm"), ("inlay_d", "0.4 mm"), ("hole_rim", "1.2 mm"),
]
if FACE == "tron":
    PARAMS += [("tron_bar_w", "1.4 mm"), ("tron_core_w", "1 mm")]


def stage_params():
    return [cmd("parameters.add", name=n, expression=e) for n, e in PARAMS]


def insert(c, path, name):
    c.append(cmd("file.insert_step", path=path, flatten=True, name=name, link=False))


def stage_import():
    """Omi's parts. The base and lids come from triangle_measure.py with the changes SolidCraft 0.50's
    kernel refuses to make on Omi's surfaces (their edges sit up to 0.024 mm off them) already made
    there with FreeCAD: the base without Omi's loop and with the D outlet closed, the lids with the
    snap groove and pry notch. The speaker seal is Omi's file, unchanged (y up, so it is turned)."""
    c = []
    insert(c, os.path.join(PREP_DIR, "omi_base_outlet_closed.step"), "Omi base, loop off, outlet closed")
    insert(c, os.path.join(PREP_DIR, "omi_lid_high_tolerance_rim.step"), "Omi lid (high tolerance), groove and notch")
    insert(c, os.path.join(PREP_DIR, "omi_lid_low_tolerance_rim.step"), "Omi lid (low tolerance), groove and notch")
    insert(c, os.path.join(STEP_DIR, "speaker seal.step"), "Omi speaker seal")
    c.append(cmd("body.rename", body="Part 1", name="Speaker seal"))
    c.append(move("Omi speaker seal: z up", ["Speaker seal"], Z_UP))
    return c


# ------------------------------------------------------------ base
def tab_pt(u, v):
    """Tab frame (v across the tab, u outward from the wall) to the case: expressions."""
    return [f"tab_x + ({u})*cos(tab_a) + ({v})*sin(tab_a)", f"tab_y + ({u})*sin(tab_a) - ({v})*cos(tab_a)"]


def tab_num(u, v):
    a = math.radians(math.degrees(math.atan2(-(TAB_WALL[1][0] - TAB_WALL[0][0]), TAB_WALL[1][1] - TAB_WALL[0][1])))
    return [TAB_FOOT[0] + u * math.cos(a) + v * math.sin(a), TAB_FOOT[1] + u * math.sin(a) - v * math.cos(a)]


def stage_tab():
    c = []
    B = ["Base"]
    # the shared lanyard tab (Omi's loop, halfway up the wall and needing supports, is already gone
    # from the imported base), on the bed, reaching tab_embed back into the wall
    yc = "(tab_reach - tab_w/2)"
    s = Sk(c, "Tab outline")
    l1 = s.line(tab_pt("-tab_embed", "-tab_w/2"), tab_pt(yc, "-tab_w/2"))
    l2 = s.line(tab_pt(yc, "tab_w/2"), tab_pt("-tab_embed", "tab_w/2"))
    s.line(f"{l2}.end", f"{l1}.start")
    s.arc(tab_pt(yc, "0 mm"), f"{l1}.end", f"{l2}.start", cw=True)
    ys = f"({yc} + tab_slot_off)"
    r, h = "(tab_slot_h/2)", "(tab_slot_l/2 - tab_slot_h/2)"
    m1 = s.line(tab_pt(f"{ys} - {r}", f"-{h}"), tab_pt(f"{ys} - {r}", h))
    m2 = s.line(tab_pt(f"{ys} + {r}", h), tab_pt(f"{ys} + {r}", f"-{h}"))
    s.arc(tab_pt(ys, h), f"{m1}.end", f"{m2}.start")          # the tab frame is mirrored: these turn ccw
    s.arc(tab_pt(ys, f"-{h}"), f"{m2}.end", f"{m1}.start")
    s.finish()
    c.append(ext("Tab", "tab_t", "new", body_name="Tab"))
    c.append(cmd("solid.fillet", edges=[tab_num(6.5, 0) + [3.0], tab_num(1.5 + 1.7 + 1.3, 0) + [3.0]],
                 radius="tab_edge_r", body="Tab", name="Tab edges"))
    # above Omi's 0.7 mm floor the tab stops where the case's outline is at 2 mm (as the FreeCAD script
    # does), which is tab_trim inside the wall's plane there: Omi's rounded bottom edge. A section of
    # Omi's imported solid (sketch.intersect) trims it differently, so a plain box does it.
    s = Sk(c, "Tab inside the wall", offset="floor_t")
    s.poly([tab_pt("-tab_embed - 1 mm", "-tab_w"), tab_pt("-tab_trim", "-tab_w"), tab_pt("-tab_trim", "tab_w"),
            tab_pt("-tab_embed - 1 mm", "tab_w")])
    s.finish()
    c.append(ext("Tab inside the wall removed", "tab_t", "cut", ["Tab"]))
    c.append(combine("Tab joined", "Base", ["Tab"], "join"))
    # Omi's 1.25 mm hole into the sealed back chamber, filled (drill 1.2 mm to restore it)
    a = math.radians(WALL_ANG)
    c.append(cmd("solid.cylinder", radius="back_hole_r", height="wall_t",
                 base=[mm(WALL_C[0]), mm(WALL_C[1]), "back_hole_z"], axis=[-math.sin(a), math.cos(a), 0],
                 operation="join", targets=B, name="Back hole filled"))
    return c


def stage_wall():
    """Speaker wall: Omi's D shaped outlet closed, the phone style grille cut. Done with the base
    turned into the wall's frame (x along the wall, y into it from its outer face, z up)."""
    c = []
    B = ["Base"]
    c.append(move("Base into the speaker wall's frame", B, WALLI))
    # grille: pill recess, holes, hidden air pocket, channel into Omi's speaker pit
    s = Sk(c, "Grille recess", plane="XZ", offset="-1 mm")
    r, h = "(grille_h/2)", "(grille_l/2 - grille_h/2)"
    l1 = s.line([f"-{h}", f"-grille_zc + {r}"], [h, f"-grille_zc + {r}"])
    l2 = s.line([h, f"-grille_zc - {r}"], [f"-{h}", f"-grille_zc - {r}"])
    s.arc([h, "-grille_zc"], f"{l1}.end", f"{l2}.start", cw=True)
    s.arc([f"-{h}", "-grille_zc"], f"{l2}.end", f"{l1}.start", cw=True)
    s.finish()
    c.append(ext("Grille recess", "grille_recess + 1 mm", "cut", B))
    s = Sk(c, "Grille holes", plane="XZ", offset="grille_recess - 0.1 mm")
    for u, v in grille_points(8.4, 4.0, 0.85, 1.2, 0.25):
        s.circle([plus("grille_l*0", u), f"-({plus('grille_zc', v)})"], "grille_d/2")
    s.finish()
    c.append(ext("Grille holes", "pocket_y0 + 0.4 mm", "cut", B))
    c.append(box("Grille air pocket", ["grille_l - 0.4 mm", "pocket_y1 - pocket_y0", "pocket_z1 - pocket_z0"],
                 ["0 mm", "(pocket_y0 + pocket_y1)/2", "(pocket_z0 + pocket_z1)/2"], "cut", B))
    c.append(box("Grille channel", ["grille_l - 0.4 mm", "channel_y1 - channel_y0", "channel_z1 - channel_z0"],
                 ["0 mm", "(channel_y0 + channel_y1)/2", "(channel_z0 + channel_z1)/2"], "cut", B))
    c.append(move("Base back from the speaker wall's frame", B, WALL))
    for i, (x, y, z) in enumerate(MEAS["bumps"]):
        c.append(cmd("solid.sphere", radius="snap_r", center=[fx(x), fy(y), mm(z)], operation="join", targets=B,
                     name=f"Snap bump {i + 1}"))
    c.append(move("Place the base (lanyard tab +y, as the published STEP files)", B, N))
    return c


# ------------------------------------------------------------ lids (faceplate)
LIDS = ["Lid (high tolerance)", "Lid (low tolerance)"]


def stage_reactor():
    c = []
    c.append(move("Lids onto the base (faceplate frame)", LIDS, M))
    frame = offset_poly(TOP_OUTLINE, 1.6)
    s = Sk(c, "Faceplate grooves", offset="lid_top - groove_d")
    ids = s.poly([P(p) for p in frame]) + s.poly([P(p) for p in tri(TRI_C, 4.5)])
    s.finish()
    thin = {"thin": True, "thickness": "groove_w", "side": "center", "curves": ids}
    for lid in LIDS:
        c.append(ext(f"Faceplate grooves ({lid})", "groove_d + 1 mm", "cut", [lid], sketch="Faceplate grooves", **thin))
    # dark inlay: the band inside the frame groove, and the button panel round the core triangle
    for sk, body, outer, panel in (("Inlay field", "Lid inlay", OMI_OUTER, OMI_PANEL),
                                   ("Recess field (high tolerance lid)", "Recess tool", INLAY_OUTER, INLAY_PANEL)):
        s = Sk(c, sk, offset="lid_top - inlay_d")
        s.poly([P(p) for p in offset_poly(TOP_OUTLINE, 1.6 + 0.3)])
        s.poly([P(p) for p in outer])
        s.poly([P(p) for p in panel])
        s.poly([P(p) for p in offset_poly(tri(TRI_C, 4.5), -0.3)])
        s.finish()
        c.append(ext(sk, "inlay_d", "new", body_name=body))
    F = ["Lid inlay", "Lid inlay (2)"]
    T = ["Recess tool", "Recess tool (2)"]
    s = Sk(c, "Hole rims", offset="lid_top - 2 mm")
    for h in LID_HOLES:
        s.circle(P(h), "hole_rim")
    s.finish()
    c.append(ext("Hole rims", "5 mm", "cut", F + T))
    c.append(combine(f"Inlay recess ({LID_HI})", LID_HI, T))
    c.append(combine(f"Inlay recess ({LID_LO})", LID_LO, F, keep=True))
    c.append(move("Lids back to Omi's print orientation", LIDS, MI))
    c.append(move("Inlay to the lids' print orientation", F, MI))
    return c


def tron_bars():
    """Outer light bar runs, as omi_triangle_plus.tron_bars (the same 0.2 mm samples), each
    reduced to its corners: [start, corners..., end]."""
    pts = offset_poly(TOP_OUTLINE, 3.0)
    edges = list(zip(pts, pts[1:] + pts[:1]))
    samples, corner = [], []
    for (ax, ay), (bx, by) in edges:
        n = max(1, int(math.hypot(bx - ax, by - ay) / 0.2))
        samples += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n)]
        corner += [True] + [False] * (n - 1)
    long_mids = [((ax + bx) / 2, (ay + by) / 2) for (ax, ay), (bx, by) in
                 sorted(edges, key=lambda e: -math.hypot(e[1][0] - e[0][0], e[1][1] - e[0][1]))[:3]]
    near = lambda p, q, d: math.hypot(p[0] - q[0], p[1] - q[1]) < d
    gaps = [(h, 2.8) for h in LID_HOLES]
    gaps += [(m, 1.6) for m in long_mids if not any(near(m, h, 8.0) for h in LID_HOLES)]
    keep = [not any(near(p, cc, d) for cc, d in gaps) for p in samples]
    k0 = keep.index(False)
    samples, keep, corner = samples[k0:] + samples[:k0], keep[k0:] + keep[:k0], corner[k0:] + corner[:k0]
    runs, cur = [], []
    for p, k, cn in zip(samples, keep, corner):
        if k:
            cur.append((p, cn))
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    out = []
    for r in runs:
        if len(r) > 10:
            out.append([r[0][0]] + [p for p, cn in r[1:-1] if cn] + [r[-1][0]])
    return out


def stage_tron():
    c = []
    c.append(move("Lids onto the base (faceplate frame)", LIDS, M))
    # dark inlay field: inside the edge, less Omi's outer hinge groove ring, plus the button panel
    for sk, body, outer, panel in (("Inlay field", "Lid inlay", OMI_OUTER, OMI_PANEL),
                                   ("Recess field (high tolerance lid)", "Recess tool", INLAY_OUTER, INLAY_PANEL)):
        s = Sk(c, sk, offset="lid_top - inlay_d")
        s.poly([P(p) for p in offset_poly(TOP_OUTLINE, 0.6)])
        s.poly([P(p) for p in outer])
        s.poly([P(p) for p in panel])
        s.finish()
        c.append(ext(sk, "inlay_d", "new", body_name=body))
    # the lights stay lid colour: outer bars (broken at the holes), the core outline, rims round the holes.
    # One tool body: its pieces are joined to a carrier disc above the lid top.
    c.append(cmd("solid.cylinder", radius="30 mm", height="0.1 mm", base=[0, mm(TRI_C[1]), "lid_top + 0.6 mm"],
                 operation="new", body_name="Tron lights", name="Tron lights carrier"))
    L = ["Tron lights"]
    one = {"touching": "one_body"}
    # each bar is its straight pieces with a disc at every end and corner: round joints, as the FreeCAD
    # script's offset. A thin extrude chains pieces that meet into one mitred bar, so the pieces go in two
    # sketches, alternate pieces in each, and none of them meet within a sketch.
    bars = tron_bars()
    for k in (0, 1):
        name = f"Light bars ({'odd' if k else 'even'} pieces)"
        s = Sk(c, name, offset="lid_top - inlay_d - 0.5 mm")
        ids = [s.line(P(run[i]), P(run[i + 1])) for run in bars for i in range(k, len(run) - 1, 2)]
        s.finish()
        c.append(ext(name, "inlay_d + 1.5 mm", "join", L, curves=ids, thin=True, thickness="tron_bar_w",
                     side="center", **one))
    s = Sk(c, "Light bar joints", offset="lid_top - inlay_d - 0.5 mm")
    for run in bars:
        for p in run:
            s.circle(P(p), "tron_bar_w/2")
    s.finish()
    c.append(ext("Light bar joints", "inlay_d + 1.5 mm", "join", L, **one))
    core = [(TRI_C[0] + (x - TRI_C[0]) * 0.42, TRI_C[1] + (y - TRI_C[1]) * 0.42) for x, y in OMI_PANEL]
    s = Sk(c, "Core outline", offset="lid_top - inlay_d - 0.5 mm")
    ids = s.poly([P(p) for p in core])
    s.finish()
    c.append(ext("Core outline", "inlay_d + 1.5 mm", "join", L, curves=ids, thin=True, thickness="tron_core_w",
                 side="center", **one))
    s = Sk(c, "Hole rims", offset="lid_top - inlay_d - 0.5 mm")
    for h in LID_HOLES:
        s.circle(P(h), "hole_rim")
    s.finish()
    c.append(ext("Hole rims", "5 mm", "join", L, **one))
    for b in ("Recess tool", "Recess tool (2)", "Lid inlay"):
        c.append(combine(f"Lights through {b}", b, L, keep=True))
    c.append(combine("Lights through Lid inlay (2)", "Lid inlay (2)", L))
    return c


def stage_tron_finish(pieces):
    c = []
    c.append(combine(f"Inlay recess ({LID_HI})", LID_HI, [p.replace("Lid inlay", "Recess tool") for p in pieces]))
    c.append(combine(f"Inlay recess ({LID_LO})", LID_LO, pieces, keep=True))
    c.append(move("Lids back to Omi's print orientation", LIDS, MI))
    c.append(move("Inlay to the lids' print orientation", pieces, MI))
    return c


TRON_PIECES = ["Lid inlay", "Lid inlay (2)", "Lid inlay (2) (1)"]      # the panel splits round the core


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith(".json"):
            os.remove(os.path.join(OUT, f))
    face = stage_reactor() if FACE == "reactor" else stage_tron() + stage_tron_finish(TRON_PIECES)
    stages = [("01_params", stage_params()), ("02_import", stage_import()), ("03_tab", stage_tab()),
              ("04_wall", stage_wall()), ("05_face", face)]
    for name, cmds in stages:
        with open(os.path.join(OUT, name + ".json"), "w") as f:
            json.dump(cmds, f, indent=1)
        print(f"{name}: {len(cmds)} commands")
    if FACE == "tron":
        print("light bar runs:", [len(r) for r in tron_bars()])


if __name__ == "__main__":
    main()
