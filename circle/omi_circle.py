"""Omi DK2 "circle" enclosure (round remix of Omi Triangle v2 with memory).

Parametric FreeCAD script. Run inside FreeCAD (GUI or freecadcmd):
    exec(open("omi_circle.py").read())
It builds the base, two lid variants and ghost components, then exports
STEP/STL files next to this script.

Starting point: the vertical stack, wall, tongue and lid numbers are measured
from the Omi Triangle v2 STEP files (base.step, top_cover-*.step), which are
proven to fit the real parts. The only new height is the Audio BFF layer that
now sits folded under the XIAO.

Coordinate system: z = 0 is the outside bottom of the base. +y points to the
USB-C port. Units: mm. Values marked (MEASURE) are not in the triangle model
and should be checked with calipers on your own parts.
"""
import os
import math
import sys
import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else \
    "/home/crxssrazr93/Desktop/Tools/omi-devkit2/circle"
V = App.Vector
sys.path.insert(0, os.path.dirname(HERE))
import faceplate as fp

# ------------------------------------------------- triangle v2 (measured)
TRI_FLOOR = 0.6            # base.step floor thickness
TRI_BAT = 5.0              # battery bay: floor top 0.6 -> 5.6
TRI_BOARD_Z = 7.6          # board support ledges (XIAO/BFF PCB bottom)
TRI_USB_NOTCH = 8.9        # USB-C notch bottom = board bottom + 1.3
TRI_CEIL = 12.2            # lid skin underside = board bottom + 4.6
TRI_TONGUE_H = 1.3         # wall top 10.9 -> tongue top 12.2
TRI_TONGUE_T = 0.9
TRI_RIM_H = 1.5            # lid rim (skirt) height
TRI_RIM_T = 0.95
TRI_LID_SKIN = 1.0
TRI_HOLE_D = 1.5           # mic / light holes in the lid

# ------------------------------------------------------------ parameters
FLOOR = TRI_FLOOR + 0.2     # 0.8: four 0.2 mm layers under the battery (triangle: 0.6)
BAT_T = TRI_BAT
BAT_SWELL = 0.2            # headroom for the LiPo pouch to swell with age
TAPE = 0.1
BFF_COMP = 1.45            # SD socket height, from Adafruit's 5769 CAD model
BFF_PCB = 1.57             # from Adafruit's 5769 CAD model
STACK_GAP = 0.8            # between the PCB backs: thin battery wires laid flat + kapton
Z_XIAO_BOT = FLOOR + BAT_T + BAT_SWELL + TAPE + BFF_COMP + BFF_PCB + STACK_GAP
CEIL = Z_XIAO_BOT + (TRI_CEIL - TRI_BOARD_Z)                         # 14.1
Z_TOP = CEIL + TRI_LID_SKIN                                          # 15.1
USB_NOTCH_Z = Z_XIAO_BOT + (TRI_USB_NOTCH - TRI_BOARD_Z)            # 10.8

R_IN = 18.8                # battery diagonal (30.5 x 20.2) sets this
FIT_HI, FIT_LO = 0.10, 0.25
WALL = TRI_TONGUE_T + FIT_HI + TRI_RIM_T
EXTRA_R = 1.0              # extra outside material so the edges can curve a long way
R_OUT = R_IN + WALL + EXTRA_R   # 21.75 -> 43.5 mm
WALL_TOP = CEIL - TRI_RIM_H            # lid rim rests here
TONGUE_TOP = CEIL - 0.2                # small gap under the lid skin
R_TONGUE = R_IN + TRI_TONGUE_T

# plan layout (board stack 17.8 x 21, USB end on +y)
BOARD_TOP_Y = 16.4
BOARD_BOT_Y = BOARD_TOP_Y - 21.0
USB_W = 9.6
USB_H = 3.9                            # rounded USB-C opening (shell 8.94 x 3.26)

SD_SLOT_W, SD_SLOT_H = 12.6, 1.9       # microSD is 11 x 15 x 0.8
SD_FLARE = 1.2                         # rounded 45 degree flared mouth so a card or tool finds the slot

SPK_L, SPK_W, SPK_T = 16.0, 9.0, 3.0
SPK_C = (0.0, -10.7)
# Two sealed chambers, as on the triangle v2:
#  * front chamber: between the speaker port face and the lid, sealed by the
#    speaker's adhesive rim, vents ONLY through a duct to a hole grille in the side
#    (microSD side). The triangle vents its front chamber through a slit at the
#    bottom of its side wall the same way. No holes in the face with the mic.
#  * back chamber: behind the speaker, closed by a printed cover (the triangle's
#    "speaker seal"); the wire hole is sealed with glue.
SPK_FRONT = 1.6                # front chamber height (speaker face to lid)
SPK_SEAT = 0.6                 # continuous seat the adhesive rim seals against
SPK_PORT_W = 10.0              # duct width (height = SPK_FRONT - SPK_SEAT)
# Speaker grille (phone style): a pill recess on the straight side wall, above the
# microSD slot, with a hex pattern of holes. Behind it a hidden air pocket inside the
# wall rises to the wall top, where the lid's duct comes down onto it.
GRILLE_L, GRILLE_H, GRILLE_ZC = 10.4, 2.8, 11.1  # pill size and centre height
GRILLE_D, GRILLE_PITCH = 0.9, 1.25              # holes
GRILLE_RECESS = 0.3
PLENUM_R = (19.95, 20.85)                        # air pocket inside the wall (inner skin 1.15, outer 0.9)
SPK_BACK = 1.5                 # back chamber depth
SPK_BOX_WALL = 1.0
SPK_COVER_T = 0.8              # same thickness as the triangle speaker seal
SPK_BOX_BOT = CEIL - SPK_FRONT - SPK_T - SPK_BACK
DUCT_FLOOR = 0.6

MIC = (4.6, BOARD_BOT_Y + 1.55)         # XIAO mic, from Seeed's CAD model
# from Seeed's CAD model (circle coordinates)
LEDS = [(5.7, 13.56),                    # RGB user LED
        (5.7, 15.72)]                    # charge LED
RESET = (-5.72, 14.48)                   # XIAO reset button (0.73 mm tall)
RESET_HOLE_D = 1.2                       # poke with a SIM tool or paperclip
BTN = (-5.4, BOARD_TOP_Y - 12.0)        # same spot as the triangle build (edge of
                                        # the shield, legs on the joined-edge pads)
# Faceplate (arc reactor style): outer ring with segments, an upside down triangle
# whose groove is also the button flex groove (the button sits inside it), and a
# small core triangle.
REACTOR_R = 15.8                # inner ring; main triangle corners sit on it
TRI_ROT = 0                      # triangles point to +x, away from the lanyard loop at -x (down when worn)
CORE_R = 6.5                    # core triangle (its edge runs into the mic ring)
TICKS = 24
GROOVE_W, GROOVE_D, FLEX_D = 0.6, 0.4, 0.5
HOLE_RING_R = 1.9               # ring groove round each lid hole; the reactor lines end in it
# Dark inlay (second colour or paint): the band outside the inner ring and the big
# triangle round the core. Recessed 0.3 mm (the triangle is also the button flex
# panel, so it stays 0.7 mm thick even when painted instead of inlaid).
INLAY_D = 0.3
FLEX_GROOVE_R = 4.2                     # groove that lets the lid flex (as triangle)

BOT_A, BOT_B = 3.0, 5.5                     # bottom edge: quarter ellipse 3 in and 5.5 up (ends below the microSD slot)
BOT_T = 1.2                                 # wall along the curve (floor stays 0.8)
EDGE_R_TOP = 2.5                            # lid edge: one quarter round over the whole lid height
LOOP_ANGLE = 180                            # at the battery end (-x)
NORTH_DEG = 90 - LOOP_ANGLE                 # the saved model is turned so the tab points +y
# Edges are printable without supports: each quarter ellipse turns into a 45 degree
# line where it would overhang more than that (a "teardrop" edge). The bottom stays
# round because the battery corners (radius 18.2) leave no room for a deeper curve.

SNAP_ANGLES = (30, 150, 210, 330)           # clear of USB-C, SD slot and speaker slit
SNAP_R, SNAP_PROUD = 0.6, 0.3               # bump radius and how far it stands proud
PRY_ANGLE = 0                               # fingernail / spudger notch to open the lid

# Faceplate style: "reactor" (default) or "tron" (Tron Legacy identity disc look), set
# with OMI_CIRCLE_FACE. The tron lid is built by ../circle_tron/build.py into that folder.
FACE = os.environ.get("OMI_CIRCLE_FACE", "reactor")
OUT = HERE if FACE == "reactor" else os.path.join(os.path.dirname(HERE), "circle_" + FACE)
# Tron face (model frame; "up" when worn is -x, towards the tab). The lights are the lid
# colour; everything else is the dark inlay. Like the Legacy disc: the whole rim glows, one
# bold inner ring split at the top (it is also the button flex groove), a dark body and
# centre, and faint rails up and down that end in small bright ticks on the rim.
TRON_RIM_IN = 17.6              # lid colour from here out to the edge: the glowing rim
TRON_INNER_R, TRON_INNER_W = 11.3, 3.0   # inner ring (a 0.5 deep groove, so the lid flexes): bold, outer edge 0.6 clear of the LED rim
TRON_GAP = 14.0                 # half angle of the split at the top
TRON_CHORD_Y = 9.8              # the rails (about half the radius out, as on the disc)
TRON_RAIL_W = 0.35
TRON_TICK_L, TRON_TICK_W = 1.4, 0.8   # bright ticks where the rails meet the rim
TRON_HOLE_RIM = 1.3             # lid colour round the mic and LED holes
TRON_RESET_RIM = 1.1            # smaller round the reset hole (it sits close to the rim)


def cyl(r, h, x=0, y=0, z=0):
    return Part.makeCylinder(r, h, V(x, y, z))


def ring(r_out, r_in, h, z=0, x=0, y=0):
    return cyl(r_out, h, x, y, z).cut(cyl(r_in, h, x, y, z))


def box(lx, ly, lz, cx=0, cy=0, z=0):
    return Part.makeBox(lx, ly, lz, V(cx - lx / 2, cy - ly / 2, z))


def stadium_y(w, h, depth, cx, cz, y0):
    """Rounded slot (long axis X) extruded along +y from y0, as one clean outline."""
    return fp.pill_solid(w, h, depth).translated(V(cx, y0, cz))


def _quarter(cx, cz, a, b, n=24):
    """Lower outer quarter of an ellipse, from the bottom to the side, with the part
    flatter than 45 degrees replaced by a 45 degree line (prints without supports)."""
    t0 = math.atan2(a, b)                                   # slope reaches 45 degrees here
    x0, z0 = cx + a * math.sin(t0), cz - b * math.cos(t0)
    zb = cz - b
    line = [V(x0 - (z0 - zb) * (1 - k / 4), 0, zb + (z0 - zb) * k / 4) for k in range(4)]
    return line + [V(cx + a * math.sin(t), 0, cz - b * math.cos(t)) for t in [t0 + i * (math.pi / 2 - t0) / n for i in range(n + 1)]]


def revolve_profile(pts_curve, z_top, r0_bottom_z):
    """Solid of revolution: flat bottom at r0_bottom_z, curve, straight side to z_top."""
    c = Part.BSplineCurve()
    c.interpolate(pts_curve)
    p0, p1 = pts_curve[0], pts_curve[-1]
    edges = [Part.makeLine(V(0, 0, r0_bottom_z), p0), c.toShape()]
    if z_top - p1.z > 1e-6:
        edges.append(Part.makeLine(p1, V(p1.x, 0, z_top)))
    edges += [Part.makeLine(V(p1.x, 0, z_top), V(0, 0, z_top)), Part.makeLine(V(0, 0, z_top), V(0, 0, r0_bottom_z))]
    f = Part.Face(Part.Wire(edges))
    return f.revolve(V(), V(0, 0, 1), 360)


def base_outer():
    return revolve_profile(_quarter(R_OUT - BOT_A, BOT_B, BOT_A, BOT_B), WALL_TOP, 0)


def cavity(h):
    """Inside of the base: R_IN cylinder above the floor, following the curved back."""
    # revolved to at least the curve's end: a profile topped below it folds back on itself
    # (that left a lump of the lanyard tab inside the battery bay)
    inner = revolve_profile(_quarter(R_OUT - BOT_T - BOT_A, BOT_B, BOT_A, BOT_B - FLOOR), max(h, BOT_B), FLOOR)
    return inner.common(cyl(R_IN, h, z=FLOOR))


def usb_cut():
    """Rounded USB-C opening through the wall. Its top is above the base wall,
    so the base side is still open from above (the board drops in) and the lid
    rim closes the top of the round."""
    return stadium_y(USB_W, USB_H, 8, 0, USB_NOTCH_Z + 1.65, R_IN - 2)


def build_base():
    base = base_outer().fuse(cyl(R_TONGUE, TONGUE_TOP - WALL_TOP + 1, z=WALL_TOP - 1))   # tongue only near the top
    base = base.cut(cavity(TONGUE_TOP))
    # lanyard tab (shared with the other designs), wall face at R_OUT, turned to LOOP_ANGLE
    loop = fp.lanyard_tab(BOT_A + 1.0).translated(V(0, R_OUT, 0))
    loop.rotate(V(), V(0, 0, 1), LOOP_ANGLE - 90)
    loop = loop.cut(cavity(fp.TAB_T))
    base = base.fuse(loop)
    # battery locating ribs along the long sides (the PCM end is left open for the wires)
    rib_h = 1.0
    base = base.fuse(box(24.0, 0.8, rib_h, 0, 10.8, FLOOR))
    for sx in (-9.65, 9.65):
        base = base.fuse(box(4.7, 0.8, rib_h, sx, -10.8, FLOOR))
    # snap bumps on the outside of the tongue
    zc = (WALL_TOP + TONGUE_TOP) / 2
    for a in SNAP_ANGLES:
        r = R_TONGUE - SNAP_R + SNAP_PROUD
        base = base.fuse(Part.makeSphere(SNAP_R, V(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), zc)))
    # microSD access: a floor ramp level with the battery top carries the card
    # from the wall to the BFF socket, and a slot opens through the wall.
    zb = FLOOR + BAT_T + BAT_SWELL
    ramp = box(SD_SLOT_W + 2.0, R_IN, zb - FLOOR, 0, -(10.4 + R_IN / 2), FLOOR)
    base = base.fuse(ramp.common(cyl(R_IN + 0.1, zb)).common(base_outer()))
    base = base.cut(box(SD_SLOT_W, 2 * (R_OUT - R_IN) + 2, SD_SLOT_H, 0, -R_OUT, zb - 0.05))
    base = base.cut(sd_mouth(zb - 0.05 + SD_SLOT_H / 2))
    base = base.cut(usb_cut())
    base = base.cut(speaker_duct_notch())
    base = base.cut(speaker_grille())
    return base                  # removeSplitter() corrupts this solid (as in the rectangle)


def build_lid(clear):
    # quarter round from the parting line to the top (mirror of the bottom profile)
    h = Z_TOP - WALL_TOP
    env = revolve_profile(_quarter(R_OUT - EDGE_R_TOP, Z_TOP, EDGE_R_TOP, h), Z_TOP, WALL_TOP)
    env = env.mirror(V(0, 0, (WALL_TOP + Z_TOP) / 2), V(0, 0, 1))
    lid = env.cut(cyl(R_TONGUE + clear, CEIL - WALL_TOP, z=WALL_TOP))
    # sealed speaker box hanging from the lid, with its side duct
    cx, cy = SPK_C
    z_face = CEIL - SPK_FRONT
    duct_y0 = cy - SPK_W / 2 - 0.2                     # inner edge of the box wall
    duct_block = box(SPK_PORT_W + 1.6, R_OUT, SPK_FRONT - SPK_SEAT + DUCT_FLOOR, cx,
                     duct_y0 - R_OUT / 2 + 0.5, z_face + SPK_SEAT - DUCT_FLOOR).common(cyl(PLENUM_R[1], Z_TOP))  # inside the lid edge
    lid = lid.fuse(speaker_box_outline(CEIL - SPK_BOX_BOT, SPK_BOX_BOT)).fuse(duct_block)
    lid = lid.cut(box(SPK_L + 0.4, SPK_W + 0.4, z_face - SPK_BOX_BOT, cx, cy, SPK_BOX_BOT))  # speaker + back chamber
    lid = lid.cut(box(SPK_L - 1.6, SPK_W - 1.6, SPK_FRONT, cx, cy, z_face))                   # front chamber (inside the rim)
    duct = box(SPK_PORT_W, R_OUT, SPK_FRONT - SPK_SEAT, cx,
               cy - (SPK_W - 1.6) / 2 - R_OUT / 2 + 0.01, z_face + SPK_SEAT)       # duct above the rim seat
    lid = lid.cut(duct.common(cyl(PLENUM_R[1], Z_TOP)))                                # duct out over the wall pocket
    lid = lid.cut(plenum_footprint(z_face + SPK_SEAT - DUCT_FLOOR - 1, DUCT_FLOOR + 1.01))  # and down into it
    # wire notch at the bottom edge of the +x wall: lay the wires in, the back
    # cover closes it, a drop of glue seals it (no threading through a hole)
    lid = lid.cut(speaker_wire_notch())
    # snap groove inside the rim + pry notch
    zc = (WALL_TOP + TONGUE_TOP) / 2
    lid = lid.cut(ring(R_TONGUE + clear + 0.35, R_TONGUE + clear - 0.01, 2 * SNAP_R, z=zc - SNAP_R))
    pa = math.radians(PRY_ANGLE)
    pry = box(3.0, 5.0, 0.7, R_OUT - 0.5, 0, WALL_TOP)
    pry.rotate(V(0, 0, 0), V(0, 0, 1), PRY_ANGLE)
    lid = lid.cut(pry)
    # mic: ring under the lid presses the foam gasket (like the triangle insert)
    mx, my = MIC
    lid = lid.fuse(ring(1.55, TRI_HOLE_D / 2, 1.2, z=CEIL - 1.2, x=mx, y=my))
    lid = lid.cut(cyl(TRI_HOLE_D / 2, Z_TOP + 1, mx, my, 0))
    for lx, ly in LEDS:
        lid = lid.cut(cyl(TRI_HOLE_D / 2, Z_TOP + 1, lx, ly, 0))
    # reset: pin hole with a short guide tube so the pin lands on the button
    rx, ry = RESET
    lid = lid.fuse(ring(1.1, RESET_HOLE_D / 2, 1.0, z=CEIL - 1.0, x=rx, y=ry))
    lid = lid.cut(cyl(RESET_HOLE_D / 2, Z_TOP + 1, rx, ry, 0))
    lid = lid.cut(usb_cut())
    if FACE == "tron":
        return lid.cut(tron_grooves()).cut(tron_pocket())
    # flex groove around the button + outer decorative groove (0.5 deep, as triangle)
    lid = lid.cut(reactor_grooves())
    lid = lid.cut(outer_groove())
    lid = lid.cut(inlay_pocket())
    return lid                   # removeSplitter() fails on this lid


def reactor_grooves():
    """Arc reactor faceplate on the lid top; lines that meet a hole end in a ring round it."""
    pol = lambda a, r: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
    lines = [fp.arc((0, 0), REACTOR_R, 0, 360, 72)]
    lines[0][-1] = lines[0][0]
    lines.append(fp.tri((0, 0), CORE_R, TRI_ROT))
    r_out = R_OUT - EDGE_R_TOP - 1.5                       # middle of the existing outer groove
    for i in range(TICKS):                                 # segments between the two rings
        a = i * 360 / TICKS + 360 / TICKS / 2
        lines.append([pol(a, REACTOR_R), pol(a, r_out)])
    region = cyl(R_OUT - EDGE_R_TOP - 0.3, 10, z=Z_TOP - 5)
    rings = [fp.capsule(g_, HOLE_RING_R) for g_ in ([MIC], LEDS, [RESET])]
    keep = ring_keepouts()           # lines stop just inside each ring groove, which is the deepest (0.5),
    g = fp.grooves(lines, GROOVE_W, GROOVE_D, Z_TOP, region, keep)   # so every ring stays one clean band
    flex = fp.grooves([fp.tri((0, 0), REACTOR_R, TRI_ROT)], GROOVE_W, FLEX_D, Z_TOP, region, keep)
    return g.fuse(flex).fuse(fp.grooves(rings, GROOVE_W, FLEX_D, Z_TOP, region))


def ring_keepouts():
    """Hole ring outlines (0.1 inside the groove's outer edge) that other grooves stop at."""
    return [fp.solid_of(fp.capsule(g_, HOLE_RING_R + GROOVE_W / 2 - 0.1), Z_TOP - 5, 10) for g_ in ([MIC], LEDS, [RESET])]


def outer_groove():
    g = ring(R_OUT - EDGE_R_TOP - 1.2, R_OUT - EDGE_R_TOP - 1.8, 0.5, z=Z_TOP - 0.5)
    for k in ring_keepouts():
        g = g.cut(k)
    return g


def inlay_pocket():
    """Recess in the lid top: the band outside the inner ring and the big triangle
    round the core, clear of the hole rings."""
    z = Z_TOP - INLAY_D
    band = ring(R_OUT - EDGE_R_TOP - 0.2, REACTOR_R + GROOVE_W / 2, INLAY_D + 1, z=z)
    tri_in = Part.Face(Part.makePolygon([V(x, y, z) for x, y in fp.tri((0, 0), REACTOR_R, TRI_ROT)]).makeOffset2D(-GROOVE_W / 2, 2))
    core = Part.Face(Part.makePolygon([V(x, y, z) for x, y in fp.tri((0, 0), CORE_R, TRI_ROT)]).makeOffset2D(GROOVE_W / 2, 2))
    s = band.fuse(tri_in.cut(core).extrude(V(0, 0, INLAY_D + 1)))
    for g_ in ([MIC], LEDS, [RESET]):
        s = s.cut(fp.solid_of(fp.capsule(g_, HOLE_RING_R + GROOVE_W / 2 - 0.1), z - 1, 3))   # edge inside the ring groove: no thin wall, no coincident faces
    return s


def _tron_inner_arc():
    return fp.arc((0, 0), TRON_INNER_R, 180 + TRON_GAP, 540 - TRON_GAP, 96)


def _tron_rails():
    """The four rail segments, from the inner ring out to the ticks: list of (inner, outer) points."""
    y = TRON_CHORD_Y
    x0 = math.sqrt(TRON_INNER_R ** 2 - y * y)
    x1 = math.sqrt((TRON_RIM_IN - TRON_TICK_L) ** 2 - y * y)
    x2 = math.sqrt((TRON_RIM_IN + 0.3) ** 2 - y * y)
    return [((sx * x0, sy * y), (sx * x1, sy * y), (sx * x2, sy * y)) for sx in (1, -1) for sy in (1, -1)]


def tron_grooves():
    """Tron face grooves: the split inner ring (also the button flex groove) and the rails."""
    ring_g = fp.grooves([_tron_inner_arc()], TRON_INNER_W, FLEX_D, Z_TOP)
    return ring_g.fuse(fp.grooves([[a, b] for a, b, _ in _tron_rails()], TRON_RAIL_W, GROOVE_D, Z_TOP))


def tron_pocket():
    """Dark inlay recess: the flat top inside the rim, less the ticks and the rims round the holes."""
    z = Z_TOP - INLAY_D
    s = cyl(TRON_RIM_IN, INLAY_D + 1, z=z)
    s = s.cut(fp.grooves([[b, c] for _, b, c in _tron_rails()], TRON_TICK_W, INLAY_D + 0.5, Z_TOP))
    for g_, rim in (([MIC], TRON_HOLE_RIM), (LEDS, TRON_HOLE_RIM), ([RESET], TRON_RESET_RIM)):
        s = s.cut(fp.solid_of(fp.capsule(g_, rim), z - 1, 3))
    return s


def inlay():
    """Dark inlay part: fills the recess up to the lid top; grooves stay lid colour."""
    if FACE == "tron":
        return tron_pocket().common(cyl(R_OUT, INLAY_D, z=Z_TOP - INLAY_D)).cut(tron_grooves())
    s = inlay_pocket().common(cyl(R_OUT, INLAY_D, z=Z_TOP - INLAY_D))
    return s.cut(reactor_grooves()).cut(outer_groove())


def speaker_wire_notch():
    cx, cy = SPK_C
    return box(3.0, 1.6, 1.0, cx + SPK_L / 2 + 0.7, cy + 2.5, SPK_BOX_BOT)


def sd_mouth(zc):
    """Rounded pill shaped flare round the outside of the microSD slot (matches the grille)."""
    def pill(w, h, y):
        r = h / 2
        e = Part.Wire([Part.makeLine(V(-w / 2 + r, y, zc - r), V(w / 2 - r, y, zc - r)),
                       Part.Arc(V(w / 2 - r, y, zc - r), V(w / 2, y, zc), V(w / 2 - r, y, zc + r)).toShape(),
                       Part.makeLine(V(w / 2 - r, y, zc + r), V(-w / 2 + r, y, zc + r)),
                       Part.Arc(V(-w / 2 + r, y, zc + r), V(-w / 2, y, zc), V(-w / 2 + r, y, zc - r)).toShape()])
        return e
    y_in = -(R_OUT - SD_FLARE)
    d = SD_FLARE + 1.0                                   # continue past the outer surface at 45 degrees
    return Part.makeLoft([pill(SD_SLOT_W, SD_SLOT_H, y_in), pill(SD_SLOT_W + 2 * d, SD_SLOT_H + 2 * d, y_in - d)], True)


def plenum_footprint(z0, h):
    """The air pocket's plan shape (a band inside the wall behind the grille), z0 to z0 + h."""
    band = cyl(PLENUM_R[1], h, z=z0).cut(cyl(PLENUM_R[0], h, z=z0))
    return band.common(box(SPK_PORT_W, 30, h, SPK_C[0], -15, z0))


def speaker_grille():
    """Base cuts: pill recess, hex holes and the air pocket behind them up to the duct."""
    cx = SPK_C[0]
    zc = GRILLE_ZC
    pill = stadium_y(GRILLE_L, GRILLE_H, 4, cx, zc, -R_OUT - 2)
    recess = pill.common(cyl(R_OUT + 2, 30).cut(cyl(R_OUT - GRILLE_RECESS, 30)))
    holes = [Part.makeCylinder(GRILLE_D / 2, 4, V(cx + u, -PLENUM_R[0] - 0.3, zc + v), V(0, -1, 0))
             for u, v in fp.grille_points(GRILLE_L, GRILLE_H, GRILLE_D, GRILLE_PITCH)]
    z0 = zc - GRILLE_H / 2 + 0.1
    top = CEIL - SPK_FRONT + SPK_SEAT - DUCT_FLOOR      # bottom of the lid's duct block
    pocket = plenum_footprint(z0, top - z0 + 0.2)
    return recess.fuse(pocket).multiFuse(holes)


def speaker_duct_notch():
    """Opening in the base wall top/tongue that the lid's speaker duct block sits in.
    The outer skin stays, so nothing shows from outside."""
    cx, cy = SPK_C
    z0 = CEIL - SPK_FRONT + SPK_SEAT - DUCT_FLOOR - 0.1
    return box(SPK_PORT_W + 1.6 + 0.4, 6, Z_TOP - z0 + 1, cx, -R_OUT + 1, z0).common(cyl(PLENUM_R[1] + 0.1, Z_TOP + 1))


def speaker_box_outline(h, z):
    cx, cy = SPK_C
    o = box(SPK_L + 0.4 + 2 * SPK_BOX_WALL, SPK_W + 0.4 + 2 * SPK_BOX_WALL, h, cx, cy, z)
    return o.common(cyl(R_IN - 0.05, h, z=z))


def build_speaker_cover():
    """Flat plate glued under the speaker box (closes the back chamber)."""
    return speaker_box_outline(SPK_COVER_T, SPK_BOX_BOT - SPK_COVER_T).removeSplitter()


PARTS = os.path.join(HERE, "parts")


def _xiao_model():
    """Seeed XIAO nRF52840 v15 STEP, placed face up with USB-C towards +y."""
    s = Part.read(os.path.join(PARTS, "xiao_nrf52840_v15.step"))
    # model: x along the board (USB at +x), y up, z across. PCB x -8.67..12.28, z -15..2.78
    m = App.Matrix(0, 0, 1, 0,
                   1, 0, 0, 0,
                   0, 1, 0, 0,
                   0, 0, 0, 1)          # (x, y, z) -> (z, x, y)
    s = s.transformed(m)
    s.translate(V(-(-15.0 + 2.78) / 2, BOARD_BOT_Y - (-8.67), Z_XIAO_BOT))
    return s


def _bff_model():
    """Adafruit 5769 STEP, folded face down under the XIAO."""
    s = Part.read(os.path.join(PARTS, "audio_bff_5769.step"))
    # model: PCB x 0..17.78, y 0..20.7 (SD edge at y=0, PicoBlade at y=20.7), z up
    s.rotate(V(17.78 / 2, 0, 0), V(0, 1, 0), 180)      # the fold: 180 deg about the hinge axis
    s.translate(V(-17.78 / 2, BOARD_BOT_Y + (20.95 - 20.7) / 2, Z_XIAO_BOT - STACK_GAP))
    return s


def _battery_model():
    """502030 pouch: 5 x 20 x 30 incl. protection board at one end, rounded edges, wire stubs."""
    cell = box(26.5, 20.0, 5.0, -1.75, 0, FLOOR)
    try:
        cell = cell.makeFillet(1.2, [e for e in cell.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[-1].Point.z) > 1])
    except Exception:
        pass
    pcm = box(3.5, 18.0, 3.6, 13.25, 0, FLOOR + 0.7)
    tape = box(3.6, 20.0, 4.4, 13.2, 0, FLOOR + 0.3).cut(pcm)
    wires = Part.makeCylinder(0.5, 2.5, V(15.0, 2.5, FLOOR + 2.5), V(1, 0, 0)).fuse(
        Part.makeCylinder(0.5, 2.5, V(15.0, 4.5, FLOOR + 2.5), V(1, 0, 0)))
    return cell.fuse(pcm).fuse(wires)


def _speaker_model():
    """OWS-091630W50A-8: 16 x 9 x 3 frame, top cover with port, foam rim."""
    cx, cy = SPK_C
    top = CEIL - SPK_FRONT
    z0 = top - SPK_T
    frame = box(SPK_L, SPK_W, SPK_T - 0.3, cx, cy, z0)
    rim = box(SPK_L, SPK_W, 0.3, cx, cy, top - 0.3).cut(box(SPK_L - 1.6, SPK_W - 1.6, 0.3, cx, cy, top - 0.3))
    cover = box(SPK_L - 2.0, SPK_W - 2.0, 0.2, cx, cy, top - 0.5).cut(box(6, 1.2, 0.2, cx, cy, top - 0.5))
    return frame.fuse(rim).fuse(cover)


def _button_model():
    bx, by = BTN
    zb = Z_XIAO_BOT + 1.0 + 2.0          # top of the XIAO shield (Seeed model)
    body = box(4.0, 4.0, 1.0, bx, by, zb)
    cap = Part.makeCylinder(0.8, 0.5, V(bx, by, zb + 1.0))
    return body.fuse(cap)


def ghosts():
    g = {}
    zb = FLOOR + BAT_T + BAT_SWELL + TAPE
    have_models = all(os.path.exists(os.path.join(PARTS, f)) for f in
                      ("xiao_nrf52840_v15.step", "audio_bff_5769.step"))
    g["battery_502030"] = _battery_model()
    if have_models:
        g["xiao"] = _xiao_model()
        g["audio_bff_down"] = _bff_model()
    else:
        by = BOARD_BOT_Y + 10.5
        g["xiao"] = box(17.8, 21.0, 1.0, 0, by, Z_XIAO_BOT)
        g["audio_bff_down"] = box(17.7, 21.0, BFF_COMP + BFF_PCB, 0, by, zb)
    g["button"] = _button_model()
    g["speaker"] = _speaker_model()
    # card centred on the BFF socket, ~3 mm sticking out of the socket edge
    g["sd_card"] = box(11, 15, 0.7, 0, BOARD_BOT_Y - 3.0 + 7.5, zb + 0.35)
    return g


def interference_report(base, lid, parts):
    out = []
    for name, s in parts.items():
        for pn, p in (("base", base), ("lid", lid)):
            v = s.common(p).Volume
            if v > 0.01:
                out.append(f"  {name} intersects {pn}: {v:.2f} mm3")
    return out or ["  no interferences"]


def build(doc_name="OmiCircle", export=True):
    base = build_base()
    lid_hi = build_lid(FIT_HI)
    lid_lo = build_lid(FIT_LO)
    cover = build_speaker_cover()
    parts = ghosts()
    gm = parts["speaker"].BoundBox
    mic_d = min(math.hypot(MIC[0] - x, MIC[1] - y) for x in (gm.XMin, gm.XMax) for y in (gm.YMin, gm.YMax))
    print(f"mic port to nearest speaker corner {mic_d:.1f} mm")
    if doc_name in App.listDocuments():
        App.closeDocument(doc_name)
    doc = App.newDocument(doc_name)
    inl = inlay()
    N = fp.north_matrix(base, NORTH_DEG)          # saved and exported with the tab pointing +y
    doc.addObject("App::Placement", "model_to_doc").Placement = App.Placement(N)
    for n, s in (("base", base), ("lid_high_tolerance", lid_hi), ("lid_low_tolerance", lid_lo),
                 ("speaker_back_cover", cover), ("lid_inlay", inl)):
        doc.addObject("Part::Feature", n).Shape = s.transformed(N)
    grp = doc.addObject("App::DocumentObjectGroup", "components_reference")
    for n, s in parts.items():
        o = doc.addObject("Part::Feature", n)
        o.Shape = s.transformed(N)
        grp.addObject(o)
    doc.recompute()
    print(f"outer diameter {2 * R_OUT:.1f} mm, height {Z_TOP:.1f} mm "
          f"(XIAO bottom z {Z_XIAO_BOT:.1f}, lid underside {CEIL:.1f})")
    print("\n".join(interference_report(base, lid_hi, parts)))
    print("\n".join(interference_report(base, cover, {k: v for k, v in parts.items() if k != "speaker"})))
    if export:
        os.makedirs(os.path.join(OUT, "export"), exist_ok=True)
        import Mesh
        for n, s in (("base", base), ("lid_high_tolerance", lid_hi), ("lid_low_tolerance", lid_lo),
                     ("speaker_back_cover", cover), ("lid_inlay", inl)):
            s = s.transformed(N)
            s.exportStep(os.path.join(OUT, "export", n + ".step"))
            m = Mesh.Mesh(s.tessellate(0.02))
            if n.startswith("lid"):
                m.rotate(math.pi, 0, 0)   # top face on the print bed
            m.write(os.path.join(OUT, "export", n + ".stl"))
        doc.saveAs(os.path.join(OUT, "omi_circle.FCStd" if FACE == "reactor" else f"omi_circle_{FACE}.FCStd"))
    return doc


build()
