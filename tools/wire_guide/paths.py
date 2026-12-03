"""Wire paths and guide layouts for every flat design (mm, each design's own frame).

A path is a list of 3D waypoints, pad to pad. `round_path` turns every corner into a circular arc of
radius BEND (1 mm, four times the 30 AWG conductor), so no wire is bent over an edge: height changes
are ramps (at most 45 degrees) with rounded tops and bottoms, turns in plan are arcs.

Pads (castellated half holes, 2.54 mm pitch) come from the board models:
  triangle: XIAO D row x 0.653 (D0..D6, next to the BFF), P row x 18.433 (5V, GND, 3V3, D10, D9, D8, D7);
            BFF J row x 0.433 (A0, A1, A2, A3, SDA, SCL, TX), F row x -17.347 (5V, G, 3V, MO, MI, SCK, RX);
            row k at y = 14.666 - 2.54 k (k 0 next to the USB-C end). Battery pads on the XIAO's back
            (2.1 x 1.1 mm, beside pins 1 to 3, silkscreen BAT): BAT- (5.095, 9.33) nearer the USB-C, BAT+
            (5.095, 7.425). (The two pads at the far end, (13.355, -2.1) and (15.255, -2.1), are NFC.)
  rectangle: the triangle's layout turned 180 degrees: XIAO x' = 0.65 - x, BFF x' = 0.52 - x, y' = -10.37 - y.
  smooth pod (placed frame): XIAO D row x 8.887, P row x -8.893, y = -18.382 + 2.54 k; BFF J row
            x -8.893, F row x 8.887, y = 2.738 + 2.54 k; BAT- (4.445, -13.046), BAT+ (4.445, -11.141).
The battery pads lie between the 3V3 and D10 rows, so the leads reach them on a second level, under the
other wires: in grooves on the guide's underside (triangle, smooth pod) or in the case floor (rectangle,
whose guide sits on the floor), rising into a pocket under the pads. 3V3 and D10 bend round the pocket.
Side by side boards (triangle, rectangle): D0..D5 meet A0..SCL across the joint (solder bridges);
GND, 3V3, D10, D9, D8 run across both boards to G, 3V, MO, MI, SCK. Smooth pod (end to end): every
wire runs board to board, all under the boards in two stencil guides (D0..D5 in guide 1, the other five
and the battery leads in guide 2); the button sits on its seat on top.
"""
import math

BEND = 1.0
WIRE_D = 0.55
NAMES_A = [("D0", "A0"), ("D1", "A1"), ("D2", "A2"), ("D3", "A3"), ("D4", "SDA"), ("D5", "SCL")]
NAMES_B = {1: ("GND", "G"), 2: ("3V3", "3V"), 3: ("D10", "MO"), 4: ("D9", "MI"), 5: ("D8", "SCK")}
BAT_NAMES = ("black battery lead to BAT-", "red battery lead to BAT+")


def _sub(a, b):
    return [a[i] - b[i] for i in range(3)]


def _norm(v):
    n = math.sqrt(sum(c * c for c in v))
    return [c / n for c in v], n


def round_path(pts, r=BEND, step=0.05):
    """Densely sampled path with every corner replaced by an arc of radius r (or as large as the
    two segments allow)."""
    pts = [list(p) for p in pts]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        u, la = _norm(_sub(a, b))
        v, lb = _norm(_sub(c, b))
        cosang = max(-1.0, min(1.0, sum(u[j] * v[j] for j in range(3))))
        ang = math.acos(cosang)                      # angle between the two legs at b
        if ang > math.pi - 1e-3:
            out.append(b)
            continue
        t = r / math.tan(ang / 2)                    # tangent length
        t = min(t, la * 0.49, lb * 0.49)
        rr = t * math.tan(ang / 2)
        p0 = [b[j] + u[j] * t for j in range(3)]
        p1 = [b[j] + v[j] * t for j in range(3)]
        bis, _ = _norm([u[j] + v[j] for j in range(3)])
        cen = [b[j] + bis[j] * rr / math.sin(ang / 2) for j in range(3)]
        e0, _ = _norm(_sub(p0, cen))
        e1, _ = _norm(_sub(p1, cen))
        sweep = math.pi - ang
        n = max(2, int(rr * sweep / step))
        for s in range(n + 1):
            f = s / n
            # slerp between e0 and e1
            w0 = math.sin((1 - f) * sweep) / math.sin(sweep)
            w1 = math.sin(f * sweep) / math.sin(sweep)
            out.append([cen[j] + rr * (w0 * e0[j] + w1 * e1[j]) for j in range(3)])
    out.append(pts[-1])
    dense = [out[0]]
    for p in out[1:]:
        q = dense[-1]
        d = math.dist(p, q)
        n = max(1, int(d / step))
        for s in range(1, n + 1):
            dense.append([q[j] + (p[j] - q[j]) * s / n for j in range(3)])
    return dense


def length(dense):
    return sum(math.dist(dense[i], dense[i + 1]) for i in range(len(dense) - 1))


def max_slope(dense, skip=0.0):
    worst = 0.0
    run = 0.0
    for i in range(len(dense) - 1):
        a, b = dense[i], dense[i + 1]
        h = math.hypot(b[0] - a[0], b[1] - a[1])
        run += math.dist(a, b)
        if h < 1e-6 or run < skip:
            continue
        worst = max(worst, math.degrees(math.atan2(abs(b[2] - a[2]), h)))
    return worst


# ----------------------------------------------------------------------------- triangle / rectangle

TRI_Y = [14.666 - 2.54 * k for k in range(7)]


def side_by_side(kind, exit_x=1.48):
    """Guide layout for the side by side boards. Returns a dict with the plate, wire paths, pockets.
    The battery's two leads leave its protection board at one corner, sideways along the board (as the
    502030 cells are made); turning the cell over picks which corner. exit_x: the rectangle's protection
    board end (1.48 for the 502030 cell, 2.2 for the 502040)."""
    if kind == "triangle":
        xr, xf, xj = 17.175, -16.05, 0.543              # XIAO P row holes, BFF F row holes, the joint
        zb, z0 = 7.35, 6.05                             # board underside, guide underside (battery top 6.0)
        outline = (-16.95, -3.0, 18.05, 16.95)
        bat_pads = [(5.095, 9.33), (5.095, 7.425)]      # BAT-, BAT+
        pocket = (3.0, 6.45, 6.55, 10.2)                # through the guide, round both pads
        jog_x = (8.6, 7.0, 2.6, 1.0)                    # 3V3 and D10 bend out between these x
        jog_y = {2: 10.85, 3: 5.85}
        battery = {"pouch": (-11.05, 15.79, -2.99, 17.21, 1.0, 6.0), "protection board": (-14.71, -11.05, -2.99, 17.21, 1.0, 6.0)}
    else:                                               # rectangle and rectangle_502040 (same boards)
        xr, xf, xj = 0.65 - 17.175, 0.52 + 16.05, 0.04
        zb, z0 = 1.8, 0.8
        outline = (-17.5, -26.6, 17.6, -7.3)
        bat_pads = [(-4.445, -19.70), (-4.445, -17.795)]
        pocket = (-6.2, -2.75, -20.57, -16.92)
        jog_x = (-8.2, -6.6, -2.35, -0.75)
        jog_y = {2: -21.22, 3: -16.22}
        battery = {"pouch": (-17.8, 2.2, -2.41, 23.99, 0.8, 5.8), "protection board": (-17.8, exit_x, -6.01, -2.41, 0.8, 5.8)}
    zw = zb - 0.3
    wires = []
    for k in range(1, 6):
        y = TRI_Y[k] if kind == "triangle" else -10.37 - TRI_Y[k]
        a, b = NAMES_B[k]
        pts = [(xr, y, zw), (xf, y, zw)]
        if k in jog_y:                                  # 3V3 out past the pocket's far side, D10 past its near side
            j = jog_y[k]
            pts = [(xr, y, zw), (jog_x[0], y, zw), (jog_x[1], j, zw), (jog_x[2], j, zw), (jog_x[3], y, zw), (xf, y, zw)]
        wires.append({"name": f"{a} to {b}", "from": a, "to": b, "group": "long", "pts": pts})
    pockets = [(xr, (TRI_Y[k] if kind == "triangle" else -10.37 - TRI_Y[k])) for k in range(1, 6)]
    pockets += [(xf, p[1]) for p in pockets]
    groove = None
    if kind == "triangle":
        groove = (xj, -1.2, 16.0)                       # solder bridges along the joint, under the boards
        # the leads leave the protection board's corner on the XIAO's side (y -2.99), turn along the
        # battery's side and climb to the battery's top, then run under the guide (in grooves in its
        # underside, under the other wires) to the pocket, and rise to their pads in it
        zu = 6.31                                       # on the battery's top, under the guide
        for (px, py), name, ex, lane, top in zip(bat_pads, BAT_NAMES, (-12.4, -13.4), (-3.75, -4.45), (-8.2, -7.2)):
            pts = [(ex, -2.99, 3.5), (ex, lane, 3.5), (-11.4, lane, 3.5), (top, lane, zu),
                   (0.6, py, zu), (1.6, py, zu), (3.9, py, zw), (px, py, zw)]
            wires.append({"name": name, "group": "battery", "pts": pts})
    else:
        groove = (xj, -26.0, -11.0)
        # the protection board faces the boards (y -6.01). Its corner on the XIAO's side is against the
        # case wall, so the leads leave the other corner (x exit_x), turn into the 1.1 mm gap between the
        # protection board and the boards' end rails, one above the other, run along it sloping down, come
        # in through the gap in the XIAO's far rail (rect_build.py) and run nested to the two pads
        # then down through the rail gap into grooves in the case floor (rect_build.py), under the guide
        # and the other wires, and up into the pocket under their pads
        zf = 0.625                                                      # in the floor groove (0.25 mm of floor under it)
        for (px, py), name, lx, ey, cx, zl in zip(bat_pads, BAT_NAMES, (-10.6, -9.4), (-3.8, -4.6), (3.4, 2.7), (1.95, 1.35)):
            zg = zl + 1.95                                              # height along the gap at its start
            sd = min(cx, 2.0)                                           # the upper lead stays up past the lower's turn
            pts = [(exit_x, ey, 3.3), (cx, ey, 3.3), (cx, -6.55, zg)] + ([(sd, -6.55, zg)] if sd < cx else []) + \
                [(sd - 4.0, -6.55, zl), (lx, -6.55, zl), (lx, -8.6, zf), (lx, py, zf), (-8.6, py, zf), (-6.0, py, zw), (px, py, zw)]
            wires.append({"name": name, "group": "battery", "pts": pts})
    extra = [(-11.4, -8.5, -8.6, -7.1)] if kind != "triangle" else []
    fences = []
    if kind == "triangle":
        bff, xiao = (-17.35, -3.24, 0.43, 17.46), (0.65, -3.37, 18.43, 17.59)
        # a straight wall across both boards' ends at each end, over the joint (the wire ends in the pad
        # holes hold the guide sideways); against the end that stands out further
        fences = [end_fence(min(bff[1], xiao[1]), -1, bff[2] - R_BFF - 1.8, xiao[0] + R_XIAO + 3.0, zb, foot=0.45),
                  end_fence(max(bff[3], xiao[3]), 1, bff[2] - R_BFF - 3.0, xiao[0] + R_XIAO + 3.0, zb, foot=0.75)]
    else:                                   # the 502030 boards (scene); on the arc where the case falls away
        bff, xiao, t = (0.09, -27.83, 17.87, -7.13), (-17.79, -27.96, -0.01, -7.00), 0.5
        # the boards are bridged by now: the four outer corners hold them, the BFF's on the case's long side,
        # the XIAO's on the other
        fences = [corner_fence(bff, R_BFF, 1.80, 1, sy, 40, 60, foot=1.6, t=t) for sy in (-1, 1)] + \
                 [corner_fence(xiao, R_XIAO, 1.55, -1, -1, 40, 55, foot=1.6, t=0.4), corner_fence(xiao, R_XIAO, 1.55, -1, 1, 10, 55, foot=1.6, t=t)]
    return {"fences": fences, "plate": {"outline": outline if kind == "triangle" else (-17.5, -26.7, 17.6, -8.3), "z0": z0, "z1": zb,
                      "r": 1.5, "extra": extra}, "wires": wires,
            "pockets": pockets, "bat_pads": bat_pads, "bat_pocket": pocket, "groove": groove, "zw": zw,
            "battery": battery, "floor_leads": kind != "triangle"}


def bridge_seat(kind):
    """The button seat of the side by side builds. The button sits between the BFF's cut down PicoBlade
    connector and the XIAO's shield, and the seat is located by both: a block drops in between their two
    faces (0.12 mm clear of each) and rests on both boards, and a plate over the shield's top hooks a lip
    down its front and its back face (0.12 mm clear), so it can only go in one place. A channel under the
    block clears the solder bridges along the joint. The button's two leads leave its legs in grooves in
    the seat's top and go down two holes into that channel, to the D4 and D5 bridges (the switch joins
    its two sides).

    triangle: lid underside flat at 12.40 over the button. The button is lifted 0.4 mm (floor 10.75), so
    its actuator stops 0.15 mm under the lid and the plate (0.4 mm) clears both ledge tops.
    rectangle: lid underside 6.40, actuator 6.30, so the button stays on the shield (z 4.80) where it
    is; the seat is a collar round it whose block carries the part of the button past the shield's edge."""
    if kind == "triangle":
        xj, xc, xs = 0.543, -2.61, 3.24                 # the joint, the connector's face, the shield's face
        shield_y, shield_top = (0.05, 10.65), 10.6
        conn_top = 10.37
        rest = {"lo": 8.92, "hi": 8.6}                  # board tops: x below the joint (BFF), above it (XIAO)
        button, floor, lift = (-0.01, 2.13), 10.75, 0.4
        top = floor + 0.3
        ys = [14.666 - 2.54 * k for k in range(7)]
        yd4, yd5 = ys[4], ys[5]                         # 4.506, 1.966
        zc = 9.0
        y = (-0.95, 5.15)
        legs = {"D4": (1.2, button[1] + 2.0), "D5": (-1.2, button[1] - 2.0)}
        holes = {"D4": (xj, 4.6), "D5": (xj, -0.3)}
        plate_x = (xs - 0.12, xs + 2.2)                 # over the shield's left edge
        over_conn = (xc - 1.0, xc + 0.12)               # and a ledge over the connector's top
    else:
        xj, xc, xs = 0.04, 3.13, -2.60                  # here the connector is at +x and the shield at -x
        shield_y, shield_top = (-21.02, -10.42), 4.80
        conn_top = 4.82
        rest = {"lo": 2.8, "hi": 3.37}                  # XIAO below the joint, BFF above it
        button, floor, lift = (-3.5, -16.01), 4.80, 0.0
        top = 5.40
        ys = [-10.37 - (14.666 - 2.54 * k) for k in range(7)]
        yd4, yd5 = ys[4], ys[5]                         # -14.876, -12.336
        zc = 3.45
        y = (-19.1, -11.7)
        legs = {"D5": (button[0] + 1.2, button[1] + 2.0), "D4": (button[0] - 1.2, button[1] - 2.0)}
        holes = {"D5": (xj, -13.5), "D4": (xj, -18.6)}
        plate_x = (button[0] - 3.1, xs + 0.12)          # over the shield round the button
        over_conn = (xc - 0.12, xc + 1.0)
    x = tuple(sorted((xc + 0.12 * (1 if xc < xs else -1), xs - 0.12 * (1 if xc < xs else -1))))
    zt = floor + 0.27                                   # a lead's centre where it leaves the button's leg
    lead_y = {"D4": yd4, "D5": yd5}
    wires = []
    for to in ("D4", "D5"):
        (lx, ly), (hx, hy) = legs[to], holes[to]
        wires.append({"name": f"button to {to}", "from": "button", "to": to, "group": "button",
                      "pts": [(lx, ly, zt), (hx, hy, zt), (hx, hy, zc), (xj, lead_y[to], zc)]})
    y0, y1 = shield_y
    plates = [(plate_x[0], plate_x[1], y0 - 0.6, y1 + 0.6, shield_top + 0.05),
              (over_conn[0], over_conn[1], y[0], y[1], conn_top + 0.05)]
    lips = [(plate_x[0], plate_x[1], y0 - 0.6, y0 - 0.12, shield_top - 0.8),
            (plate_x[0], plate_x[1], y1 + 0.12, y1 + 0.6, shield_top - 0.8)]
    return {"kind": kind, "button": button, "half": 2.0, "floor": floor, "top": top, "lift": lift,
            "x": x, "y": y, "xj": xj, "rest": rest, "channel": (xj - 0.9, xj + 0.9, max(rest.values()) + 0.45),
            "holes": list(holes.values()), "plates": plates, "lips": lips, "wires": wires}


def tri_seat():
    return bridge_seat("triangle")


# ----------------------------------------------------------------------------- smooth pod

S_XR, S_XL = 7.64, -7.59      # the hole rows (15.24 mm apart, measured in the board models; the board edges are at +-8.89)
S_YD = [-18.382 + 2.54 * k for k in range(7)]
S_YF = [2.738 + 2.54 * k for k in range(7)]
S_BAT = [(4.445, -13.046), (4.445, -11.141)]          # BAT-, BAT+
S_POCKET = (2.75, 6.1, -13.95, -10.25)
# top side parts of the boards (smooth pod placed frame): x0, x1, y0, y1, top
S_PARTS = {
    "XIAO shield": (-6.30, 6.30, -14.37, -3.77, 10.35),
    "chip at the XIAO's far end": (-6.34, -2.84, -3.22, -0.57, 9.29),
    "XIAO antenna": (0.20, 3.41, -2.22, -0.62, 8.85),
    "USB-C": (-4.47, 4.47, -22.83, -15.53, 11.56),
    "XIAO reset button": (4.91, 6.51, -20.73, -18.13, 9.08),
    "XIAO parts by the USB-C": (-3.55, 3.55, -15.93, -14.93, 8.65),
    "speaker connector": (-3.07, 4.58, -0.05, 5.15, 12.07),
    "BFF amplifier": (-5.76, -2.76, 4.03, 7.03, 9.67),
    "BFF 0805 part": (3.82, 5.07, 4.66, 6.66, 9.67),
    "microSD socket": (-5.85, 6.10, 8.09, 19.49, 10.12),
}
# --- locating walls: short walls on the wire guide round the boards' rounded corners, so the boards
# drop into place on the guide instead of being lined up by eye. Measured clear of the case, lid,
# battery and USB-C in each scene. The rectangles' case is 0.05 to 0.4 mm off the boards' straight edges, so
# theirs are thinner walls on the stretch of each corner arc where it falls away (about 40 to 60 degrees).
FENCE_T, FENCE_C, FENCE_H = 0.6, 0.12, 1.0                    # thickness, clearance to the board, height over its underside
R_XIAO, R_BFF = 1.90, 2.55                                    # the boards' corner radii (measured on the makers' models)


def _arc_line(rect, R, sx, sy, a0, a1, off, end=0.0, side=0.0):
    """Centre line `off` mm outside the outline of a board (rect x0, y0, x1, y1, corner radius R) round its
    corner (sx, sy = +-1): arc a0..a1 degrees (0 faces along the end's normal, 90 the side's), with `end` mm
    along the end before it (when a0 is 0) and `side` mm along the side after it (when a1 is 90)."""
    x0, y0, x1, y1 = rect
    cx, cy, ro = (x1 - R) if sx > 0 else (x0 + R), (y1 - R) if sy > 0 else (y0 + R), R + off
    pts = [(cx - sx * end, cy + sy * ro)] if (end and a0 == 0) else []
    for a in [math.radians(a0 + (a1 - a0) * k / 11) for k in range(12)]:
        pts.append((cx + sx * ro * math.sin(a), cy + sy * ro * math.cos(a)))
    if side and a1 == 90:
        pts.append((cx + sx * ro, cy - sy * side))
    return pts


def corner_fence(rect, R, zb, sx, sy, a0, a1, end=0.0, side=0.0, foot=0.7, t=FENCE_T):
    """A wall `t` thick round one corner and its footing into the plate (reaching `foot` mm in under the board)."""
    w = _arc_line(rect, R, sx, sy, a0, a1, FENCE_C + t / 2, end, side)
    f = _arc_line(rect, R, sx, sy, a0, a1, (FENCE_C + t - foot) / 2, end, side)
    return {"wall": w, "foot": f, "foot_w": t + FENCE_C + foot, "zb": zb, "t": t}


def end_fence(y, sy, x0, x1, zb, foot=0.45):
    """A straight wall across the boards' ends at y (sy: which way is out), x0..x1."""
    o = sy * (FENCE_C + FENCE_T / 2)
    of = sy * (FENCE_C + FENCE_T - foot) / 2
    return {"wall": [(x0, y + o), (x1, y + o)], "foot": [(x0, y + of), (x1, y + of)], "foot_w": FENCE_T + FENCE_C + foot, "zb": zb, "t": FENCE_T}


def side_fence(x, sx, y0, y1, zb, foot=0.3):
    """A straight wall along a side at x (sx: which way is out), y0..y1."""
    o = sx * (FENCE_C + FENCE_T / 2)
    of = sx * (FENCE_C + FENCE_T - foot) / 2
    return {"wall": [(x + o, y0), (x + o, y1)], "foot": [(x + of, y0), (x + of, y1)], "foot_w": FENCE_T + FENCE_C + foot, "zb": zb, "t": FENCE_T}


XIAO_TOP, BFF_TOP = 8.35, 8.67


Z_PAD_X = XIAO_TOP + 0.3                                    # a wire's end on a castellated pad's top (XIAO)
S_XIAO, S_BFF = (-8.89, -21.30, 8.89, -0.35), (-8.89, -0.06, 8.89, 20.64)   # the boards' outlines (scene)
S_OUTLINE = (-8.79, -21.2, 8.79, 20.54)                      # both boards' outline, 0.1 mm inside their edges
# plated slots on the XIAO's back (the USB-C shell's legs and two more): flush in the model, but solder
# leaves a small bump on a real board, so guide 1 has a 0.3 mm relief over each in its top face
S_RELIEFS = [(-6.25, -5.4), (6.25, -5.4), (-4.3, -16.0), (4.3, -16.0), (-4.3, -20.1), (4.3, -20.1)]


def smooth_guides():
    """Two stencil plates under the boards, in the 1.3 mm between the boards (z 7.1) and the battery (5.8).
    Guide 1 (z 6.45..7.10): D0..D5 to A0..SCL, against the boards' backs. Guide 2 (5.80..6.45): the five
    wires from the XIAO's P row (GND..D8) to the BFF's F row (G..SCK), and the battery leads, lying on the
    battery. The slots go through each plate; where guide 2's wires rise to their holes, guide 1 has a slot
    too. Guide 2's wires cross under guide 1's; the battery leads run along the USB-C end, below the five
    wires, and rise through guide 1's pocket to the BAT pads (red to BAT+, the pad farther from the USB-C)."""
    zb = 7.1
    zA, zU = zb - 0.275, 6.11                                # guide 1's wires against the boards, guide 2's on the battery
    wires = []
    lanes = [-1.1, 0.05, 1.2, 2.35, 3.5, 4.65]
    for k in range(6):
        a, b = NAMES_A[k]
        y = S_YD[k]
        pre = []
        if k == 2:                                           # D2 and D3 step clear of the BAT pocket
            pre, y = [(6.6, -14.6, zA)], -14.6
        elif k == 3:
            pre, y = [(6.6, -9.6, zA)], -9.6
        wires.append({"name": f"{a} to {b}", "from": a, "to": b, "group": "A", "guide": 1,
                      "pts": [(S_XR, S_YD[k], zA)] + pre + [(lanes[k], y, zA), (lanes[k], S_YF[k], zA), (S_XL, S_YF[k], zA)]})
    # the five: nested lanes up the far side (the innermost starts lowest), across between the BFF's rows,
    # and up to their holes on a diagonal
    lane = {1: -1.85, 2: -3.0, 3: -4.15, 4: -5.3, 5: -6.45}
    for j in range(1, 6):
        a, b = NAMES_B[j]
        y0, y1 = S_YD[j], S_YF[j]
        yt = y1 - 1.27
        wires.append({"name": f"{a} to {b}", "from": a, "to": b, "group": "B", "guide": 2,
                      "pts": [(S_XL, y0, zA), (S_XL + 0.8, y0, zU), (lane[j], y0, zU), (lane[j], yt, zU),
                              (6.3, yt, zU), (S_XR, y1, zA)]})
    # the battery leads leave the protection board's corner on the speaker's side (x -10.1), go down the
    # battery's side to its USB-C end, run under the boards there (the red one inside) and turn up into
    # the pocket; the red one turns first, so they never cross
    (bmx, bmy), (bpx, bpy) = S_BAT
    wires.append({"name": BAT_NAMES[1], "group": "battery", "guide": 2,
                  "pts": [(-10.1, -14.5, 3.3), (-11.0, -14.5, 3.3), (-11.0, -17.6, zU), (3.2, -17.6, zU),
                          (3.2, bpy - 0.5, zU), (4.0, bpy, zA), (bpx, bpy, zA)]})
    wires.append({"name": BAT_NAMES[0], "group": "battery", "guide": 2,
                  "pts": [(-10.1, -15.3, 3.3), (-11.55, -15.3, 3.3), (-11.55, -18.3, zU), (3.9, -18.3, zU),
                          (3.9, bmy - 0.9, zU), (bmx, bmy, zA)]})
    holes = [(S_XR, S_YD[k]) for k in range(6)] + [(S_XL, S_YF[k]) for k in range(6)] \
        + [(S_XL, S_YD[j]) for j in range(1, 6)] + [(S_XR, S_YF[j]) for j in range(1, 6)]
    return {"zb": zb, "wires": wires, "holes": holes, "bat_pads": S_BAT, "bat_pocket": S_POCKET,
            "fences": [corner_fence(S_XIAO, R_XIAO, zb, sx, -1, 35, 90, side=2.0, foot=0.2) for sx in (-1, 1)] +
                      [corner_fence(S_BFF, R_BFF, zb, sx, 1, 35, 90, side=2.0, foot=0.2) for sx in (-1, 1)] +
                      [side_fence(sx * 8.89, sx, -4.5, 4.0, zb, foot=0.2) for sx in (-1, 1)],
            "plates": {1: (6.45, 7.10), 2: (5.80, 6.45)}, "reliefs": S_RELIEFS, "outline": S_OUTLINE,
            "battery": {"pouch": (-10.1, 10.1, -13.05, 13.79, 0.8, 5.8), "protection board": (-10.1, 10.1, -16.71, -13.05, 0.8, 5.8)}}


def smooth_seat():
    """The button's seat, on the XIAO's shield. The button is centred across the pod (x 0) and as near the
    pod's centre as the speaker connector allows (it starts at y -0.05 and stands above the button). The
    seat's top is 0.3 mm over the button's underside (z 11.2, where the lid presses it), with a recess the
    button sits in; it rests on the shield, hooks over its front and left edges with lips, and stands on one
    foot on bare board between the XIAO's capacitors (to y -2.87) and its antenna (from x 0.2). An arm over
    the shield carries the button's leads to D4 and D5; they leave it at the shield's edge and go down into
    the holes from above (guide 1's D4 and D5 wires come up the same holes)."""
    bx, by = 0.0, -2.4
    z0, z1 = 10.36, 11.5
    zw = z1 - 0.32
    legs = [(bx - 1.4, by - 2.4), (bx + 1.4, by - 2.4)]
    wires = [{"name": "button to D4", "from": "button", "to": "D4", "group": "button",
              "pts": [(legs[0][0], legs[0][1], zw), (legs[0][0], S_YD[4], zw), (S_XR, S_YD[4], zw), (S_XR, S_YD[4], Z_PAD_X)]},
             {"name": "button to D5", "from": "button", "to": "D5", "group": "button",
              "pts": [(legs[1][0], legs[1][1], zw), (legs[1][0] + 0.8, S_YD[5], zw), (S_XR, S_YD[5], zw), (S_XR, S_YD[5], Z_PAD_X)]}]
    # The speaker's leads (S1 to the connector's pin nearer the amplifier, S2 to the other) leave the speaker
    # box under the lid through its notch (heading -y), go round the box's end, up the XIAO's left margin and
    # into two grooves in a wing of the seat over the BFF's left end, then over the cut connector and down
    # onto its pins from the +y side (along the pin row they would cross). The wing keeps clear of the XIAO's
    # microphone (x -6.34..-2.84, y -3.22..-0.57) and of the lid's mic ring round it (r 1.55 at (-4.6, -1.9)),
    # joins the seat by a bridge at its corner, and stands on two feet on bare BFF board.
    zl = zw
    pins = {"S1": 0.13, "S2": 1.38}
    lanes = {"S1": 3.3, "S2": 4.45}
    exit_x = {"S1": -13.7, "S2": -13.0}                       # in the notch (S2 turns inside S1 all the way)
    round_y = {"S1": -10.7, "S2": -10.0}                      # along the box's end
    up_x = {"S1": -7.95, "S2": -8.7}                          # up the XIAO's left margin
    speaker = []
    for no in ("S1", "S2"):
        px, ly = pins[no], lanes[no]
        speaker.append({"no": no, "name": f"speaker to the {'pin nearer the amplifier' if no == 'S1' else 'other pin'}",
                        "from": "speaker", "to": "pin", "group": "speaker",
                        "pts": [(exit_x[no], -9.4, 6.1), (exit_x[no], round_y[no], 6.35), (exit_x[no] + 2.2, round_y[no], 7.3),
                                (up_x[no], round_y[no], 8.9), (up_x[no], -6.6, zl), (up_x[no], ly, zl), (-3.6, ly, zl),
                                (px, ly, zl), (px, 2.55, 10.9), (px, 2.55, 10.4)]})
    return {"button": (bx, by), "z0": z0, "z1": z1, "recess": 0.3, "seat": (bx - 2.6, bx + 2.6, by - 2.6, -0.4),
            "foot": (-1.30, -0.20, -2.62, -0.55), "shield": (-6.30, 6.30, -14.37, -3.77, 10.35), "wires": wires,
            "speaker": speaker,
            "wing": {"box": (-6.9, -3.25, -0.05, 5.0), "bridge": [(-3.4, -2.4, -0.55, -0.2), (-3.4, -3.25, -0.25, 0.0)],
                     "feet": [(-4.2, -3.45, 0.2, 1.8), (-6.9, -6.4, 0.2, 1.6)], "keep_out": (-3.22, 4.73, -0.2, 5.3)}}
