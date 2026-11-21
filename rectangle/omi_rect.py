"""Omi DK2 "rectangle" enclosure: the thin version.

Parametric FreeCAD script. Run inside FreeCAD:
    exec(open("omi_rect.py").read())

Layout (top view, +y = USB-C end):
    +--------------------------------+
    | Audio BFF (flat) |    XIAO     |  <- boards flat, joined edge to edge
    |  SD card lane    |             |     exactly as in the triangle v2
    |------------------|  battery    |
    | speaker chamber  |  (on edge   |
    |  (as triangle)   |   beside)   |
    +--------------------------------+
Nothing is stacked on the battery, so the case is only as thick as the
tallest part (the XIAO with its USB-C) plus floor and lid.

Vertical numbers follow the triangle v2 (lid underside = board bottom + 4.6,
same tongue, rim and skin). z = 0 is the outside bottom.
"""
import os
import math
import sys
import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else \
    "/home/crxssrazr93/Desktop/Tools/omi-devkit2/rectangle"
PARTS = os.path.join(HERE, "parts")
# Battery: 502030 (default) or 502040 (alternative, 10 mm longer case). The
# alternative is built by ../rectangle_502040/build.py into its own folder.
BATTERY = os.environ.get("OMI_RECT_BATTERY", "502030")
BAT_L = {"502030": 30.5, "502040": 40.5}[BATTERY]   # length with the protection board
EXTRA_L = BAT_L - 30.5
OUT = HERE if BATTERY == "502030" else os.path.join(os.path.dirname(HERE), "rectangle_" + BATTERY)
V = App.Vector
sys.path.insert(0, os.path.dirname(HERE))
import faceplate as fp

# Faceplate: spider web grooves round the button (its flex ring is the hub)
WEB_SPOKES = 16
WEB_RINGS = (7.6, 10.2, 13.4, 17.4, 22.3, 28.3, 35.6, 44.5, 55.0)   # thread radii from the button
WEB_SAG = 0.14                  # threads bow towards the hub by this share of their length
GROOVE_W, GROOVE_D = 0.6, 0.4
WEB_HOLE_R = 1.9                # ring groove round each lid hole (web lines end in it)

# ------------------------------------------------------------ vertical stack
FLOOR = 0.8
WIRE_GAP = 1.0             # under the boards: battery wires to the XIAO back pads
Z_BOARD = FLOOR + WIRE_GAP                 # PCB bottom of both boards
CEIL = Z_BOARD + 4.6                       # lid underside (triangle: board + 4.6)
LID_SKIN = 1.0
Z_TOP = CEIL + LID_SKIN
BAT_T, BAT_SWELL = 5.0, 0.2
TONGUE_T, RIM_T, RIM_H = 0.9, 0.95, 1.5    # triangle v2
FIT_HI, FIT_LO = 0.10, 0.25
WALL = TONGUE_T + FIT_HI + RIM_T
WALL_TOP = CEIL - RIM_H
TONGUE_TOP = CEIL - 0.2
USB_NOTCH_Z = Z_BOARD + 0.9      # USB-C shell sits on the PCB top (Seeed model)

# ------------------------------------------------------------ plan layout
BOARD_TOP_Y = 0.0          # XIAO PCB edge at the USB-C end
BOARD_BOT_Y = -21.0
XIAO_X = (-8.89, 8.89)
BFF_X = (-26.77, -8.99)
IN_X = (-27.2, 9.4)        # inner cavity
IN_Y = (-56.0 - EXTRA_L, 0.4)
IN_R = 1.5                 # inner corner radius
BAT_C = (-1.1, -37.0 - EXTRA_L / 2)   # battery 20.2 wide (x) x BAT_L long (y), protection board towards the boards
SD_X = -17.8               # card centre (middle of the BFF)

SPK_L, SPK_W, SPK_T = 16.0, 9.0, 3.0       # speaker long side along y
SPK_C = (-19.3, -46.7 - EXTRA_L)
SPK_WALL = 1.0
SPK_PIT = 1.0              # front chamber depth under the speaker (triangle: ledge over a pit)
SPK_LEDGE_Z = FLOOR + SPK_PIT
SPK_BACK = 0.8             # back chamber over the speaker
SPK_BOX_TOP = SPK_LEDGE_Z + SPK_T + SPK_BACK
SPK_COVER_T = CEIL - SPK_BOX_TOP           # seal plate fills the rest up to the lid
# Speaker grille (phone style): a pill recess on the flat band of the end wall with a
# hex pattern of holes; a hidden air pocket inside the wall joins it to the pit.
GRILLE_L, GRILLE_H, GRILLE_ZC = 7.4, 2.4, 3.4
GRILLE_D, GRILLE_PITCH = 0.8, 1.2
GRILLE_RECESS = 0.3
PLENUM_T = 1.0                              # air pocket depth inside the end wall (outer skin 0.9)

USB_W = 9.6
USB_H = 3.9               # rounded USB-C opening (shell 8.94 x 3.26)

# XIAO features, from Seeed's model (same offsets as the circle)
MIC = (4.6, BOARD_BOT_Y + 1.55)
LEDS = [(5.7, -2.84), (5.7, -0.68)]
RESET = (-5.72, -1.92)
BTN = (-5.4, -12.0)
HOLE_D, RESET_HOLE_D = 1.5, 1.2
FLEX_GROOVE_R = 4.2

EDGE_R_BOT, EDGE_R_TOP = 2.0, 1.8
NORTH_DEG = 180                 # the saved model is turned so the lanyard tab points +y
SNAP_R, SNAP_PROUD = 0.6, 0.3

# microSD door in the back: a drawer that slides out of the side wall (-x).
# Under the card is the empty lane, so with the door out the card end is
# reachable from below. Inside, two rails with grooves hold the door's flanges.
DOOR_Y = (-36.3, -22.1)    # between the speaker chamber (-37.5) and the board rail / BFF (-20.9)
DOOR_X1 = -12.6            # inner end (battery rib from -12.3)
DOOR_C = 0.15              # clearance all round
FLANGE = 0.5               # door flange width each side
RAIL_W, RAIL_TOP = 1.0, 2.2
GROOVE_TOP = 1.4           # groove for the flanges: floor top (0.8) to 1.4
SLOT_H = 1.45              # opening in the side wall
DETENT_R, DETENT_PROUD = 0.45, 0.2
GRIP_N, GRIP_W, GRIP_D, GRIP_PITCH = 5, 0.5, 0.3, 1.2


def box(lx, ly, lz, cx=0, cy=0, z=0):
    return Part.makeBox(lx, ly, lz, V(cx - lx / 2, cy - ly / 2, z))


def cyl(r, h, x=0, y=0, z=0):
    return Part.makeCylinder(r, h, V(x, y, z))


def ring(r_out, r_in, h, z=0, x=0, y=0):
    return cyl(r_out, h, x, y, z).cut(cyl(r_in, h, x, y, z))


def rrect(off, h, z=0):
    """Inner cavity outline grown by `off`, rounded corners, extruded h from z."""
    lx = IN_X[1] - IN_X[0] + 2 * off
    ly = IN_Y[1] - IN_Y[0] + 2 * off
    b = box(lx, ly, h, (IN_X[0] + IN_X[1]) / 2, (IN_Y[0] + IN_Y[1]) / 2, z)
    r = IN_R + off
    if r > 0.05:
        b = b.makeFillet(r, [e for e in b.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[-1].Point.z) > 1e-6])
    return b


def stadium_y(w, h, depth, cx, cz, y0):
    """Rounded slot (long axis X) extruded along +y from y0, as one clean outline."""
    return fp.pill_solid(w, h, depth).translated(V(cx, y0, cz))


def usb_cut():
    """Rounded USB-C opening through the end wall. Its top is above the base wall,
    so the base side is still open from above (the XIAO drops in) and the lid
    rim closes the top of the round."""
    return stadium_y(USB_W, USB_H, 8, 0, USB_NOTCH_Z + 1.65, IN_Y[1] - 2)


def spk_outline(h, z):
    cx, cy = SPK_C
    return box(SPK_W + 0.4 + 2 * SPK_WALL, SPK_L + 0.4 + 2 * SPK_WALL, h, cx,
               max(cy, IN_Y[0] + (SPK_L + 0.4) / 2 + SPK_WALL), z)


def snap_points():
    """Mid points of the two long sides and the short side opposite the USB."""
    yc = (IN_Y[0] + IN_Y[1]) / 2
    r = TONGUE_T - SNAP_R + SNAP_PROUD
    return [(IN_X[0] - r, yc - 10), (IN_X[0] - r, yc + 10), (IN_X[1] + r, yc - 10), (IN_X[1] + r, yc + 10)]


def edge_path(z):
    """Outer outline of the case at height z (for the swept edge profiles)."""
    return fp.rrect_wire(IN_X[0] - WALL, IN_X[1] + WALL, IN_Y[0] - WALL, IN_Y[1] + WALL, IN_R + WALL, z)


def base_outer():
    outer = rrect(WALL, WALL_TOP)
    # round bottom edge that turns into a 45 degree line at the bed, swept as one profile (clean corners)
    cut = outer.cut(fp.teardrop_ring(edge_path(0), EDGE_R_BOT, up=True))
    return max(cut.Solids, key=lambda x: x.Volume)       # the cut leaves the removed strip as a loose solid


def door_cuts():
    """Floor opening, side wall slot and flange grooves (cut after the rails are added)."""
    x0, xi = IN_X[0] - WALL, IN_X[0]
    (y0, y1), F, c = DOOR_Y, FLANGE, DOOR_C
    cut = Part.makeBox(DOOR_X1 - (x0 - 1), y1 - y0, FLOOR + 1, V(x0 - 1, y0, -1))
    cut = cut.fuse(Part.makeBox(xi + 0.01 - (x0 - 1), y1 - y0 + 2 * (F + c), SLOT_H + 1, V(x0 - 1, y0 - F - c, -1)))
    for ya in (y0 - F - c, y1):
        cut = cut.fuse(Part.makeBox(DOOR_X1 - xi + 0.01, F + c, GROOVE_TOP - FLOOR, V(xi - 0.01, ya, FLOOR)))
    for yd in (y0 - (F + c) / 2, y1 + (F + c) / 2):   # detent dimples in the groove ceiling
        cut = cut.fuse(Part.makeSphere(DETENT_R + 0.05, V(DOOR_X1 - 2.0, yd, GROOVE_TOP)))
    return cut


def door_rails():
    (y0, y1), F, c = DOOR_Y, FLANGE, DOOR_C
    r = None
    for ya in (y0 - F - c - RAIL_W + (F + c), y1):
        b = Part.makeBox(DOOR_X1 + 0.6 - IN_X[0], RAIL_W, RAIL_TOP - FLOOR, V(IN_X[0], ya, FLOOR))
        r = b if r is None else r.fuse(b)
    return r


def build_door():
    """The drawer: flush plate, flanges riding in the rails, end block that fills the wall slot."""
    x0, xi = IN_X[0] - WALL, IN_X[0]
    (y0, y1), F, c = DOOR_Y, FLANGE, DOOR_C
    xe = DOOR_X1 - c
    top = GROOVE_TOP - 0.1
    plate = Part.makeBox(xe - xi, y1 - y0 - 2 * c, FLOOR + 0.05, V(xi, y0 + c, 0))
    inner = Part.makeBox(xe - xi, y1 - y0 + 2 * F, top - (FLOOR + 0.05), V(xi, y0 - F, FLOOR + 0.05))
    end = base_outer().common(Part.makeBox(xi - x0 + 1, y1 - y0 + 2 * F, SLOT_H - c, V(x0 - 1, y0 - F, 0)))
    d = plate.fuse(inner).fuse(end)
    for yd in (y0 - F / 2, y1 + F / 2):
        bump = Part.makeSphere(DETENT_R, V(DOOR_X1 - 2.0, yd, top + DETENT_PROUD - DETENT_R))
        d = d.fuse(bump.common(Part.makeBox(2, 2, 1, V(DOOR_X1 - 3.0, yd - 1, top - 0.05))))   # cap only
    for i in range(GRIP_N):                       # grip grooves across the slide direction
        gx = x0 + 2.5 + i * GRIP_PITCH
        d = d.cut(Part.makeBox(GRIP_W, y1 - y0 - 2 * c - 2.0, GRIP_D, V(gx, y0 + c + 1.0, 0)))
    return d.removeSplitter()


def speaker_grille():
    """Base cuts: pill recess and hex holes in the end wall, the air pocket behind them,
    and a channel at pit height from the pocket into the pit."""
    cx = SPK_C[0]
    y_out = IN_Y[0] - WALL                                         # outer face of the end wall
    y_pk = y_out + WALL - PLENUM_T - 0.05                          # pocket outer face (skin 0.9)
    pill = stadium_y(GRILLE_L, GRILLE_H, GRILLE_RECESS + 1, cx, GRILLE_ZC, y_out - 1)
    holes = [Part.makeCylinder(GRILLE_D / 2, 2, V(cx + u, y_pk + 0.3, GRILLE_ZC + v), V(0, -1, 0))
             for u, v in fp.grille_points(GRILLE_L, GRILLE_H, GRILLE_D, GRILLE_PITCH, 0.25)]
    z0 = FLOOR + 0.4
    pocket = box(GRILLE_L - 0.6, PLENUM_T, GRILLE_ZC + GRILLE_H / 2 - 0.2 - z0, cx, y_pk + PLENUM_T / 2, z0)
    channel = box(SPK_W - 1.6, 4.0, SPK_PIT, cx, y_pk + PLENUM_T / 2 + 2.0, FLOOR)
    return pill.fuse(pocket).fuse(channel).multiFuse(holes)


def build_base():
    outer = base_outer()
    base = outer.fuse(rrect(TONGUE_T, TONGUE_TOP))
    base = base.cut(rrect(0, TONGUE_TOP, FLOOR))
    # lanyard loop on the short side opposite the USB-C
    lx = (IN_X[0] + IN_X[1]) / 2           # centred on the short side
    y_out = IN_Y[0] - WALL
    loop = fp.lanyard_tab(2.5)                      # shared tab, wall face at y_out, pointing -y
    loop.rotate(V(), V(0, 0, 1), 180)
    loop.translate(V(lx, y_out, 0))
    base = base.fuse(loop.cut(rrect(0, fp.TAB_T, FLOOR)))
    # board rails under both short edges of the board pair (clear of the edge pads)
    for ry in (BOARD_TOP_Y - 0.6, BOARD_BOT_Y + 0.6):
        base = base.fuse(box(BFF_X[1] - BFF_X[0] - 2, 1.0, WIRE_GAP - 0.3, (BFF_X[0] + BFF_X[1]) / 2, ry, FLOOR))
        base = base.fuse(box(XIAO_X[1] - XIAO_X[0] - 6, 1.0, WIRE_GAP - 0.3, 0, ry, FLOOR))  # XIAO pads stand 0.25 proud
    # battery ribs: lane side and far end
    bx, by = BAT_C
    base = base.fuse(box(0.8, 14.0, 1.0, bx - 10.1 - 0.7, by + 6.0, FLOOR))
    base = base.fuse(box(14.0, 0.8, 1.0, bx, by - BAT_L / 2 - 0.7, FLOOR))
    # speaker chamber (triangle style): speaker face down on a ledge over a pit,
    # pit vents only through the grille in the end wall
    cx, cy = SPK_C
    sbox = spk_outline(SPK_BOX_TOP - FLOOR, FLOOR)
    sb = sbox.BoundBox
    scy = (sb.YMin + sb.YMax) / 2
    base = base.fuse(sbox)
    base = base.cut(box(SPK_W + 0.4, SPK_L + 0.4, SPK_BOX_TOP - SPK_LEDGE_Z + 1, cx, scy, SPK_LEDGE_Z))
    base = base.cut(box(SPK_W - 1.6, SPK_L - 1.6, SPK_PIT, cx, scy, FLOOR))
    base = base.cut(speaker_grille())
    # wire notch at the top of the box wall facing the battery (closed by the seal plate)
    base = base.cut(box(3, 1.6, 1.0, sb.XMax - 0.5, scy + 4, SPK_BOX_TOP - 1.0))
    # snap bumps
    zc = (WALL_TOP + TONGUE_TOP) / 2
    for px, py in snap_points():
        base = base.fuse(Part.makeSphere(SNAP_R, V(px, py, zc)))
    base = base.cut(usb_cut())
    base = base.fuse(door_rails()).cut(door_cuts())
    return base                  # removeSplitter() corrupts this solid


def lid_envelope():
    env = rrect(WALL, Z_TOP - WALL_TOP, WALL_TOP)
    env = env.cut(fp.teardrop_ring(edge_path(Z_TOP), EDGE_R_TOP, up=False))   # lid prints top face down
    return max(env.Solids, key=lambda x: x.Volume)


def web_inlay():
    """Black part filling the web grooves (frame, threads, spokes, hole rings), so the web
    stands out. The button's flex ring stays open so the lid still flexes there."""
    slab = rrect(WALL + 1, GROOVE_D + 0.01, Z_TOP - GROOVE_D - 0.01)
    return web_grooves().common(lid_envelope()).common(slab)


def build_lid(clear):
    env = lid_envelope()
    lid = env.cut(rrect(TONGUE_T + clear, CEIL - WALL_TOP, WALL_TOP))
    mx, my = MIC
    lid = lid.fuse(ring(1.55, HOLE_D / 2, 1.2, z=CEIL - 1.2, x=mx, y=my))
    lid = lid.cut(cyl(HOLE_D / 2, Z_TOP + 1, mx, my))
    for lx, ly in LEDS:
        lid = lid.cut(cyl(HOLE_D / 2, Z_TOP + 1, lx, ly))
    rx, ry = RESET
    lid = lid.fuse(ring(1.1, RESET_HOLE_D / 2, 1.0, z=CEIL - 1.0, x=rx, y=ry))
    lid = lid.cut(cyl(RESET_HOLE_D / 2, Z_TOP + 1, rx, ry))
    lid = lid.cut(usb_cut())
    lid = lid.cut(ring(FLEX_GROOVE_R + 0.6, FLEX_GROOVE_R, 0.5, z=Z_TOP - 0.5, x=BTN[0], y=BTN[1]))
    # snap groove and pry notch (on the lane side, away from the USB-C)
    zc = (WALL_TOP + TONGUE_TOP) / 2
    lid = lid.cut(rrect(TONGUE_T + clear + 0.35, 2 * SNAP_R, zc - SNAP_R).cut(
        rrect(TONGUE_T + clear - 0.01, 2 * SNAP_R, zc - SNAP_R)))
    lid = lid.cut(box(5.0, 3.0, 0.7, IN_X[0] - WALL, (IN_Y[0] + IN_Y[1]) / 2, WALL_TOP))
    return lid.cut(web_grooves()).removeSplitter()


_WEB = []


def web_grooves():
    if _WEB:
        return _WEB[0]
    _WEB.append(_web_grooves())
    return _WEB[0]


def _web_grooves():
    """Spider web on the lid top, centred on the button flex ring. Every line ends
    in a groove: a frame round the flat top (curving round the LED holes) and rings
    round the mic and reset holes."""
    cx, cy = BTN
    at = lambda a, r: (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
    angs = [i * 360 / WEB_SPOKES + 360 / WEB_SPOKES / 2 for i in range(WEB_SPOKES)]
    lines = [[at(a, FLEX_GROOVE_R + 0.3), at(a, 80)] for a in angs]
    for r in WEB_RINGS:
        for a0, a1 in zip(angs, angs[1:] + angs[:1]):
            p, q = at(a0, r), at(a1, r)
            lines.append(fp.sag(p, q, WEB_SAG * math.hypot(q[0] - p[0], q[1] - p[1]), (cx, cy), 6))
    z0 = Z_TOP - 5
    frame_off = WALL - EDGE_R_TOP - 0.6
    region = rrect(frame_off, 10, z0)                              # lines run up to the frame centre
    # The LED holes sit too close to the lid edge for a ring inside the frame, so the frame
    # curves round them instead: the LEDs sit in the border, which stays one piece.
    led_cap = fp.solid_of(fp.capsule(LEDS, WEB_HOLE_R), z0, 10)
    region = region.cut(led_cap)
    rings = [fp.capsule(g, WEB_HOLE_R) for g in ([MIC], [RESET])]
    keep = [fp.solid_of(r, z0, 10) for r in rings]
    web = fp.grooves(lines, GROOVE_W, GROOVE_D, Z_TOP, region, keep)
    top = max([f for f in region.Faces if abs(f.BoundBox.ZMin - (z0 + 10)) < 1e-6], key=lambda f: f.Area)
    frame = [(p.x, p.y) for p in top.OuterWire.discretize(Distance=0.2)]   # fine steps: smooth corners
    frame.append(frame[0])
    outer = rrect(frame_off + GROOVE_W, 10, z0)
    g = web.fuse(fp.grooves(rings + [frame], GROOVE_W, GROOVE_D, Z_TOP, outer))
    return fp.fill_slivers(g, rrect(frame_off, 0.2, Z_TOP - 0.2).cut(led_cap), Z_TOP, GROOVE_D)


def build_speaker_cover():
    sb = spk_outline(1, 0).BoundBox
    return box(sb.XLength, sb.YLength, SPK_COVER_T - 0.1, (sb.XMin + sb.XMax) / 2,
               (sb.YMin + sb.YMax) / 2, SPK_BOX_TOP).removeSplitter()


# ------------------------------------------------------------ reference parts
def _xiao_model():
    s = Part.read(os.path.join(PARTS, "xiao_nrf52840_v15.step"))
    s = s.transformed(App.Matrix(0, 0, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1))
    s.translate(V(6.11, BOARD_BOT_Y + 8.67, Z_BOARD))
    return s


def _bff_model():
    """Flat and face up, joined to the XIAO's D0 to D6 edge (as the triangle)."""
    s = Part.read(os.path.join(PARTS, "audio_bff_5769.step"))
    s.translate(V(BFF_X[0], BOARD_BOT_Y + 0.125, Z_BOARD))
    # triangle guide Step 1: cut the top off the PicoBlade connector
    return s.common(box(40, 40, CEIL - 0.3 - Z_BOARD + 1, BFF_X[0] + 9, BOARD_BOT_Y + 10.5, Z_BOARD - 1))


def _battery_model():
    bx, by = BAT_C
    cell = box(20.0, BAT_L - 4.0, 5.0, bx, by - 1.75, FLOOR)
    try:
        cell = cell.makeFillet(1.2, [e for e in cell.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[-1].Point.z) > 1])
    except Exception:
        pass
    pcm = box(18.0, 3.5, 3.6, bx, by + BAT_L / 2 - 2.0, FLOOR + 0.7)
    return cell.fuse(pcm)


def _speaker_model():
    sb = spk_outline(1, 0).BoundBox
    cx, cy = SPK_C[0], (sb.YMin + sb.YMax) / 2
    return box(SPK_W, SPK_L, SPK_T, cx, cy, SPK_LEDGE_Z)


def _button_model():
    bx, by = BTN
    zb = Z_BOARD + 3.0
    return box(4.0, 4.0, 1.0, bx, by, zb).fuse(cyl(0.8, 0.5, bx, by, zb + 1.0))


def ghosts():
    g = {"battery_" + BATTERY: _battery_model(), "xiao": _xiao_model(), "audio_bff_down": _bff_model(),
         "button": _button_model(), "speaker": _speaker_model()}
    g["sd_card"] = box(11, 15, 0.7, SD_X, BOARD_BOT_Y - 3.0 + 7.5, Z_BOARD + 1.57 + 0.3)
    return g


def interference_report(shapes, parts):
    out = []
    for name, s in parts.items():
        for pn, p in shapes.items():
            v = s.common(p).Volume
            if v > 0.01:
                out.append(f"  {name} intersects {pn}: {v:.2f} mm3")
    return out or ["  no interferences"]


def build(doc_name="OmiRect" if BATTERY == "502030" else "OmiRect" + BATTERY, export=True):
    base, lid_hi, lid_lo, cover = build_base(), build_lid(FIT_HI), build_lid(FIT_LO), build_speaker_cover()
    door = build_door()
    inl = web_inlay()
    print(f"web inlay {inl.Volume:.1f} mm3, overlap with lid {inl.common(lid_hi).Volume:.4f} mm3")
    parts = ghosts()
    if doc_name in App.listDocuments():
        App.closeDocument(doc_name)
    doc = App.newDocument(doc_name)
    N = fp.north_matrix(base, NORTH_DEG)          # saved and exported with the tab pointing +y
    doc.addObject("App::Placement", "model_to_doc").Placement = App.Placement(N)
    for n, s in (("base", base), ("lid_high_tolerance", lid_hi), ("lid_low_tolerance", lid_lo),
                 ("speaker_back_cover", cover), ("sd_door", door), ("lid_inlay", inl)):
        doc.addObject("Part::Feature", n).Shape = s.transformed(N)
    grp = doc.addObject("App::DocumentObjectGroup", "components_reference")
    for n, s in parts.items():
        o = doc.addObject("Part::Feature", n)
        o.Shape = s.transformed(N)
        grp.addObject(o)
    doc.recompute()
    bb = base.BoundBox
    bb.add(lid_hi.BoundBox)
    print(f"outer {IN_X[1] - IN_X[0] + 2 * WALL:.1f} x {IN_Y[1] - IN_Y[0] + 2 * WALL:.1f} mm "
          f"(with loop {bb.YLength:.1f}), thickness {Z_TOP:.1f} mm")
    sp = parts["speaker"].BoundBox
    print(f"mic to nearest speaker edge {math.hypot(max(sp.XMin - MIC[0], 0, MIC[0] - sp.XMax), max(sp.YMin - MIC[1], 0, MIC[1] - sp.YMax)):.1f} mm")
    print("\n".join(interference_report({"base": base, "lid": lid_hi, "cover": cover, "door": door}, parts)))
    print(f"door vs base {door.common(base).Volume:.3f} mm3")
    for d in (5, 10, 15, 18):
        print(f"door slid out {d} mm: vs base {door.translated(V(-d, 0, 0)).common(base).Volume:.3f} mm3")
    card = parts["sd_card"]
    for d in (5, 9, 13):
        print(f"card slid {d} mm: vs base {card.translated(V(0, -d, 0)).common(base).Volume:.2f} mm3")
    if export:
        os.makedirs(os.path.join(OUT, "export"), exist_ok=True)
        import Mesh
        for n, s in (("base", base), ("lid_high_tolerance", lid_hi), ("lid_low_tolerance", lid_lo),
                     ("speaker_back_cover", cover), ("sd_door", door), ("lid_inlay", inl)):
            s = s.transformed(N)
            s.exportStep(os.path.join(OUT, "export", n + ".step"))
            m = Mesh.Mesh(s.tessellate(0.02))
            if n.startswith("lid"):
                m.rotate(math.pi, 0, 0)
            m.write(os.path.join(OUT, "export", n + ".stl"))
        doc.saveAs(os.path.join(OUT, "omi_rect.FCStd" if BATTERY == "502030" else f"omi_rect_{BATTERY}.FCStd"))
    return doc


build()
