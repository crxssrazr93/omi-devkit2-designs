"""Circle enclosure as a parametric SolidCraft design (generator).

    python3 tools/solidcraft/circle_build.py [reactor|tron|plain] [pod]

Writes one SolidCraft command script per build stage into circle/solidcraft/build
(arc reactor face, the default) or circle_tron/solidcraft/build (Tron Legacy face).
With `pod` it writes circle_pod (or circle_tron_pod)/solidcraft/build: the same case without
its lanyard tab, with three bayonet lugs on its side, and three rings that twist onto it (a
pendant ring with the cord loop, a wrist ring for a 20 mm strap, and a plain ring that a
separate spring clip hooks over).
`plain pod` writes circle_smooth_pod/solidcraft/build: the pod with a smooth domed lid and no
faceplate (one ring groove over the button is the flex hinge), and two rounded rings: a pendant
ring with a round cord loop, and a wrist holder whose strap runs flat under the pod's back.
Run the stages in order on an empty design (or join them with `jq -s add` and give them
to `solidcraft-cli run`). They rebuild circle/omi_circle.py with a feature history:
revolved profiles, sketches whose points are expressions of named parameters, extrudes,
a loft, and cutting tools kept as bodies until they are used. Everything is built in the
script's own frame (lanyard tab at -x) and turned so the tab points +y by the last stage,
as in the published STEP files. Not tested on hardware.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FACE = sys.argv[1] if len(sys.argv) > 1 else "reactor"
assert FACE in ("reactor", "tron", "plain")
# the smooth pod: flat top plate with a rounded shoulder, boards end to end; `plain` is its stock lid,
# `reactor smooth` and `tron smooth` put the arc reactor or Tron Legacy faceplate on the same lid
SMOOTH = FACE == "plain" or "smooth" in sys.argv[2:]
POD = "pod" in sys.argv[2:] or SMOOTH
assert POD or not SMOOTH, "the plain face is made as a pod only: plain pod"
# The smooth pod lays the boards end to end (XIAO with USB-C at +x, the Audio BFF face up beyond its
# far end with the microSD edge at -x, the speaker beside them at -y) instead of folding the BFF under
# the XIAO: 1.8 mm thinner, about 51 mm across, USB-C and microSD still centred on the wall.
END = SMOOTH
if SMOOTH:
    OUT = os.path.join(ROOT, "circle_smooth_pod", "solidcraft", "build" if FACE == "plain" else "build_" + FACE)
else:
    OUT = os.path.join(ROOT, {"reactor": "circle", "tron": "circle_tron"}[FACE] + ("_pod" if POD else ""),
                       "solidcraft", "build")


def mm(v):
    return f"{v:g} mm"


def plus(name, d):
    if abs(d) < 1e-9:
        return name
    return f"{name} + {d:.5f} mm" if d > 0 else f"{name} - {-d:.5f} mm"


def neg(e):
    return f"-({e})"


def cmd(c, **p):
    return {"command": c, "params": p}


def placed(p):
    """Model frame (tab at -x) to the placed frame (tab at +y, see stage_place)."""
    if not isinstance(p, list):
        return p                                    # a point id such as "l1.end"
    x, y = (f"({v})" if isinstance(v, str) else mm(v) for v in p)
    return [f"{y} + r_out*0", f"-{x} - 0.20598 mm + r_out*0"]     # r_out*0: names a parameter, so the point is fixed


class Sk:
    """Sketch helper. xf maps every [x, y] point given to it (placed: the faceplate is drawn
    in model coordinates on a lid that has already been placed)."""

    def __init__(self, cmds, name, plane="XY", offset=None, xf=None):
        self.c, self.n = cmds, {"l": 0, "a": 0, "c": 0, "s": 0}
        self.xf = xf or (lambda p: p)
        p = {"plane": plane, "name": name}
        if offset is not None:
            p["offset"] = offset
        cmds.append(cmd("sketch.create", **p))

    def _id(self, k):
        self.n[k] += 1
        return f"{k}{self.n[k]}"

    def line(self, p, q):
        self.c.append(cmd("sketch.line", points=[self.xf(p), self.xf(q)]))
        return self._id("l")

    def arc(self, center, start, end, cw=False):
        p = {"center": self.xf(center), "start": self.xf(start), "end": self.xf(end)}
        if cw:
            p["clockwise"] = True
        self.c.append(cmd("sketch.arc.center_point", **p))
        return self._id("a")

    def arc3(self, start, through, end):
        self.c.append(cmd("sketch.arc.three_point", start=self.xf(start), through=self.xf(through), end=self.xf(end)))
        return self._id("a")

    def circle(self, center, r):
        self.c.append(cmd("sketch.circle.center", center=self.xf(center), radius=r))
        return self._id("c")

    def spline(self, pts):
        self.c.append(cmd("sketch.spline.fit_point", points=pts))
        return self._id("s")

    def finish(self):
        self.c.append(cmd("sketch.solve"))
        self.c.append(cmd("sketch.finish"))


def pill(s, cx, cy, length, height):
    """Stadium, long axis along sketch x, overall length `length`, centre (cx, cy)."""
    r, h = f"(({height})/2)", f"(({length})/2 - ({height})/2)"
    l1 = s.line([f"{cx} - {h}", f"{cy} + {r}"], [f"{cx} + {h}", f"{cy} + {r}"])
    l2 = s.line([f"{cx} + {h}", f"{cy} - {r}"], [f"{cx} - {h}", f"{cy} - {r}"])
    s.arc([f"{cx} + {h}", cy], f"{l1}.end", f"{l2}.start", cw=True)
    s.arc([f"{cx} - {h}", cy], f"{l2}.end", f"{l1}.start", cw=True)


def vpill(s, cx, cy0, cy1, r):
    """Capsule round two points on one vertical line (cy0 < cy1), radius r."""
    r = f"({r})"
    l1 = s.line([f"{cx} + {r}", cy0], [f"{cx} + {r}", cy1])
    l2 = s.line([f"{cx} - {r}", cy1], [f"{cx} - {r}", cy0])
    a1 = s.arc([cx, cy1], f"{l1}.end", f"{l2}.start")
    a2 = s.arc([cx, cy0], f"{l2}.end", f"{l1}.start")
    return [l1, l2, a1, a2]


def box(name, size, center, op, targets=None, body_name=None):
    p = {"length": size[0], "width": size[1], "height": size[2], "center": center, "operation": op, "name": name}
    if targets:
        p["targets"] = targets
    if body_name:
        p["body_name"] = body_name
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


# ------------------------------------------------------------ parameters
# names follow omi_circle.py (lower case); the numbers are the published design's
PARAMS = [
    # vertical stack (triangle v2 numbers, plus the folded Audio BFF layer)
    ("floor_t", "0.8 mm"), ("bat_t", "5 mm"), ("bat_swell", "0.2 mm"), ("tape", "0.1 mm"),
    ("bff_comp", "1.45 mm"), ("bff_pcb", "1.57 mm"), ("stack_gap", "0.8 mm"),
    ("z_xiao", "floor_t + bat_t + bat_swell + tape + bff_comp + bff_pcb + stack_gap"),
    ("ceil_z", "z_xiao + 4.6 mm"), ("lid_skin", "1 mm"), ("z_top", "ceil_z + lid_skin"),
    ("usb_notch_z", "z_xiao + 1.3 mm"),
    # plan and wall
    ("r_in", "18.8 mm"), ("tongue_t", "0.9 mm"), ("rim_t", "0.95 mm"), ("rim_h", "1.5 mm"),
    ("fit_hi", "0.1 mm"), ("fit", "0.1 mm"),          # lid fit: 0.10 high tolerance, 0.25 low tolerance
    ("extra_r", "1 mm"), ("r_out", "r_in + tongue_t + fit_hi + rim_t + extra_r"),
    ("wall_top", "ceil_z - rim_h"), ("tongue_top", "ceil_z - 0.2 mm"), ("r_tongue", "r_in + tongue_t"),
    ("bot_a", "3 mm"), ("bot_b", "5.5 mm"), ("bot_t", "1.2 mm"), ("edge_r_top", "2.5 mm"),
    # lanyard tab (shared by every design)
    ("tab_w", "10 mm"), ("tab_reach", "6.5 mm"), ("tab_t", "3 mm"), ("tab_slot_l", "5.5 mm"),
    ("tab_slot_h", "2.6 mm"), ("tab_slot_off", "1.7 mm"), ("tab_edge_r", "0.5 mm"),
    # board and openings
    ("board_top_y", "16.4 mm"), ("board_bot_y", "board_top_y - 21 mm"),
    ("usb_w", "9.6 mm"), ("usb_h", "3.9 mm"),
    ("sd_slot_w", "12.6 mm"), ("sd_slot_h", "1.9 mm"), ("sd_flare", "1.2 mm"),
    ("sd_z", "floor_t + bat_t + bat_swell"),
    # speaker: sealed box under the lid, duct to a grille in the side wall
    ("spk_l", "16 mm"), ("spk_w", "9 mm"), ("spk_t", "3 mm"), ("spk_cx", "0 mm"), ("spk_cy", "-10.7 mm"),
    ("spk_front", "1.6 mm"), ("spk_seat", "0.6 mm"), ("spk_port_w", "10 mm"), ("spk_back", "1.5 mm"),
    ("spk_box_wall", "1 mm"), ("spk_cover_t", "0.8 mm"), ("duct_floor", "0.6 mm"),
    ("spk_face_z", "ceil_z - spk_front"), ("spk_box_bot", "spk_face_z - spk_t - spk_back"),
    ("grille_l", "10.4 mm"), ("grille_h", "2.8 mm"), ("grille_zc", "11.1 mm"), ("grille_d", "0.9 mm"),
    ("grille_recess", "0.3 mm"), ("plenum_r0", "r_in + 1.15 mm"), ("plenum_r1", "r_in + 2.05 mm"),
    # XIAO features under the lid
    ("mic_x", "4.6 mm"), ("mic_y", "board_bot_y + 1.55 mm"),
    ("led_x", "5.7 mm"), ("led_y0", "13.56 mm"), ("led_y1", "15.72 mm"),
    ("reset_x", "-5.72 mm"), ("reset_y", "14.48 mm"),
    ("hole_d", "1.5 mm"), ("reset_hole_d", "1.2 mm"),
    ("snap_r", "0.6 mm"), ("snap_proud", "0.3 mm"),
    # faceplate
    ("groove_w", "0.6 mm"), ("groove_d", "0.4 mm"), ("flex_d", "0.5 mm"), ("inlay_d", "0.4 mm"),
]
if END:
    # boards end to end at z_xiao, a 2 mm wire gap over the battery (the triangle's numbers); the
    # XIAO's features under the lid turned with it (USB-C +x): Seeed's model points measured back
    # from the USB-C end and across the board
    END_PARAMS = {
        # 1 mm under the boards: thin (30 AWG) battery wire and tape, as the folded stack has 0.8
        "stack_gap": "1 mm", "z_xiao": "floor_t + bat_t + bat_swell + tape + stack_gap",
        "r_in": "23.4 mm", "extra_r": "0.6 mm",
        "sd_z": "z_xiao + bff_pcb",
        "spk_cy": "-16.2 mm", "grille_zc": "ceil_z - 3.42 mm",
        "mic_x": "xiao_x0 + 1.55 mm", "mic_y": "-4.6 mm",
        "reset_x": "xiao_x1 - 1.92 mm", "reset_y": "5.72 mm",
    }
    PARAMS = [(n, END_PARAMS.get(n, e)) for n, e in PARAMS]
    i = [n for n, _ in PARAMS].index("board_top_y")
    PARAMS[i:i] = [("xiao_x1", "21.1 mm"), ("xiao_x0", "xiao_x1 - 20.95 mm"),     # XIAO PCB, USB-C end at +x
                   ("bff_x0", "xiao_x0 - 0.3 mm - 20.7 mm"),                      # BFF PCB's microSD end
                   ("led_y", "-5.7 mm"), ("led_x0", "xiao_x1 - 2.84 mm"), ("led_x1", "xiao_x1 - 0.68 mm"),
                   ("ledge_l", "1.5 mm"), ("ledge_w", "7 mm")]          # board end ledges
if SMOOTH:
    # dome: z = wall_top + dome_h * (1 - (r/r_out)^DOME_N)^(1/DOME_N), vertical where it meets the side
    # (end to end: the flat top plate and its shoulder); face_r: the flat top's edge
    PARAMS += [("dome_h", "3.5 mm"), ("button_r", "11.3 mm"), ("button_groove_w", "0.7 mm"),
               ("flex_r", "10.5 mm")] + ([("face_r", "r_out - 1.5 mm")] if FACE != "plain" else [])
# The faceplates. On the smooth pod's larger flat top (24.45 mm radius against 19.25) the art is the
# circle's scaled by 1.27, the holes keep their size, and the Tron inner ring stays on the button
# (button_r), where the lid's 1 mm skin flexes.
if FACE == "reactor":
    PARAMS += ([("reactor_r", "20.1 mm"), ("core_r", "8.25 mm")] if SMOOTH else
               [("reactor_r", "15.8 mm"), ("core_r", "6.5 mm")]) + [("hole_ring_r", "1.9 mm")]
elif FACE == "tron":
    PARAMS += [("tron_rim_in", "22.35 mm" if SMOOTH else "17.6 mm"),
               ("tron_inner_r", "button_r" if SMOOTH else "11.3 mm"), ("tron_inner_w", "3.4 mm" if SMOOTH else "3 mm"),
               ("tron_gap", "14 deg"), ("tron_rail_y", "9.8 mm"), ("tron_rail_w", "0.4 mm" if SMOOTH else "0.35 mm"),
               ("tron_tick_l", "1.8 mm" if SMOOTH else "1.4 mm"), ("tron_tick_w", "1 mm" if SMOOTH else "0.8 mm"),
               ("tron_hole_rim", "1.3 mm"), ("tron_reset_rim", "1.1 mm")]

# numbers the curve points are worked out from (as the FreeCAD script does)
R_IN, WALL, EXTRA_R = (23.4, 0.9 + 0.1 + 0.95, 0.6) if END else (18.8, 0.9 + 0.1 + 0.95, 1.0)
R_OUT = R_IN + WALL + EXTRA_R
BOT_A, BOT_B, BOT_T, FLOOR, EDGE_R = 3.0, 5.5, 1.2, 0.8, 2.5
LID_H = 1.0 + 1.5                         # z_top - wall_top
TICKS = 24

# pod: bayonet lugs on the case side, rings that twist onto them (model frame, degrees from +x;
# the lanyard side is 180, the microSD mouth 270 and must stay clear of the lugs)
if POD:
    PARAMS += [("lug_w", "3 mm" if END else "4 mm"), ("lug_p", "0.8 mm" if END else "1 mm"),     # end to end: small, so the
               ("lug_z0", "6 mm" if END else "6.8 mm"), ("lug_z1", "9 mm" if END else "8.2 mm"),       # entry slots stay small;
               # end to end: 3 mm tall for strength (height does not show; width and depth do)
               ("ring_fit", "0.2 mm"), ("ring_t", "2.2 mm" if SMOOTH else "2.4 mm"), ("ring_z0", "bot_b"),
               ("ring_z1", "wall_top - 0.2 mm" if SMOOTH else "9.2 mm"),     # smooth: the whole side, a bezel
               ("ring_ri", "r_out + ring_fit"), ("ring_ro", "ring_ri + ring_t"), ("click", "0.2 mm"),
               ("strap_w", "20 mm"), ("strap_gap", "2.2 mm"), ("bar_t", "2 mm" if not SMOOTH else "1.4 mm")]
    if SMOOTH:
        # rounding of the ring's outer edges (back, front), the cord loop, the wrist holder's keepers
        PARAMS += [("ring_round_back", "1.6 mm"), ("ring_round_front", "0.8 mm"),
                   ("loop_hole_r", "2 mm"), ("loop_wall", "2.2 mm"),
                   ("keeper_x", "16 mm"), ("keeper_l", "6 mm")]
    else:
        PARAMS += [("clip_w", "12 mm"), ("clip_t", "1.8 mm"), ("clip_gap", "0.7 mm"), ("clip_len", "12 mm")]
LUGS, TURN = (330, 90, 210), 20           # lug angles when locked; the pod turns 20 degrees to lock
if END:     # clear of USB-C (0), microSD (180) and grille (270): uneven, so the puck goes in one way only;
    LUGS, TURN = (235, 340, 80), -20       # it locks turning anticlockwise (seen from the front)
RING_RI, RING_RO, RING_Z1 = R_OUT + 0.2, R_OUT + 0.2 + 2.4, 9.2
LATCH = os.environ.get("LATCH", "1") == "1"      # smooth pod: press to release latch (see stage_pod)
LATCH_TIP, LATCH_ARC = 130.4, 22.4             # the latch arm's free end (model deg; placed 40.4) and its length (deg)

DOME_N = 8.0                               # a flat top plate with a rounded shoulder (the frame hugs it)
# smooth lid shoulder, printable top face down with no support (mm): the side runs on vertically
# SH_V above wall_top, then an arc of radius SH_ARC turns it to 45 deg, a 45 deg line, and a fillet
# of radius SH_FIL into the flat top; no part of it is flatter than 45 deg except inside the fillet's
# first 0.2 mm (the first layer)
SH_V, SH_ARC, SH_FIL, SH_H = 1.9, 1.5, 1.2, 3.5     # SH_H: wall_top to the top face (= dome_h)


def shoulder(n=6):
    """The smooth lid's shoulder as (dr, dz) points from the flat top's edge to where it turns
    vertical: dr inward from r_out, dz above wall_top."""
    s45 = math.sqrt(0.5)
    pts = []
    zf = SH_H - SH_FIL                                       # fillet centre height
    for k in range(n + 1):                                   # fillet, from the flat top to 45 deg
        a = math.radians(45 * k / n)
        pts.append([0.0, SH_H - SH_FIL + SH_FIL * math.cos(a), math.sin(a)])
    for k in range(n + 1):                                   # arc, from 45 deg to vertical at SH_V
        a = math.radians(45 + 45 * k / n)
        pts.append([SH_ARC - SH_ARC * math.sin(a), SH_V + SH_ARC * math.cos(a), None])
    # place the fillet so its 45 deg end meets the arc's 45 deg start along a 45 deg line
    arc_top = pts[n + 1]                                     # (dr, dz) where the arc starts
    fil_end_dz = pts[n][1]
    line = fil_end_dz - arc_top[1]                           # the 45 deg line's height (= its width)
    fil_end_dr = arc_top[0] + line
    out = []
    for k in range(n + 1):
        a = math.radians(45 * k / n)
        out.append((fil_end_dr + SH_FIL * (s45 - math.sin(a)), pts[k][1]))
    out += [(p[0], p[1]) for p in pts[n + 1:]]
    assert zf > 0 and line >= 0, "shoulder does not fit in SH_H"
    return out
CUP_GAP, CUP_T, KEEPER_X = 0.3, 1.2, 16.0  # wrist cup: gap to the case's back, wall; keeper centre (mm)


def dome(u):
    """The smooth lid's height, as a share of dome_h, at r = u * r_out."""
    if END:                                     # the printable shoulder: flat inside its fillet
        dr = R_OUT * (1 - min(u, 1.0))
        sh = shoulder()
        if dr >= sh[0][0]:
            return 1.0
        for (r0, z0), (r1, z1) in zip(sh, sh[1:]):
            if r1 <= dr <= r0:
                return (z1 + (z0 - z1) * (dr - r1) / max(r0 - r1, 1e-9)) / SH_H
        return SH_V / SH_H
    return (1 - min(u, 1.0) ** DOME_N) ** (1 / DOME_N)


def quarter(a, b, n=24):
    """omi_circle._quarter about (0, 0): offsets (dx from the ellipse centre, dz from its centre)
    of the 45 degree line and the quarter ellipse, from the bottom to the side."""
    t0 = math.atan2(a, b)
    x0, z0 = a * math.sin(t0), -b * math.cos(t0)
    zb = -b
    line = [(x0 - (z0 - zb) * (1 - k / 4), zb + (z0 - zb) * k / 4) for k in range(4)]
    ts = [t0 + i * (math.pi / 2 - t0) / n for i in range(n + 1)]
    return line + [(a * math.sin(t), -b * math.cos(t)) for t in ts]


# ------------------------------------------------------------ stages
def stage_params():
    return [cmd("parameters.add", name=n, expression=e) for n, e in PARAMS]


def stage_base_shell():
    c = []
    B = ["Base"]
    # outer: flat bottom, 45 degree line, quarter ellipse, straight side (revolved about Z)
    q = quarter(BOT_A, BOT_B)
    pts = [[plus("r_out", -BOT_A + dx), neg(plus("bot_b", dz))] for dx, dz in q]
    s = Sk(c, "Base profile", plane="XZ")
    s.line(["0 mm", "-(floor_t*0)"], pts[0])
    sp = s.spline(pts)
    s.line(f"{sp}.end", ["r_out", "-wall_top"])
    s.line(["r_out", "-wall_top"], ["0 mm", "-wall_top"])
    s.line(["0 mm", "-wall_top"], ["0 mm", "-(floor_t*0)"])
    s.finish()
    c.append(cmd("solid.revolve", axis="Z", angle="360 deg", operation="new", name="Base body", body_name="Base"))
    c.append(cmd("solid.cylinder", radius="r_tongue", height="tongue_top - wall_top + 1 mm",
                 base=[0, 0, "wall_top - 1 mm"], operation="join", targets=B, name="Tongue"))
    # lanyard tab at -x, wall face at r_out, reaching bot_a + 1 back into the wall
    if not POD:                                     # the pod hangs from a ring instead
        c += tab()
    # inside: the curved floor edge follows the outside (bot_t thick), clipped to r_in
    qi = quarter(BOT_A, BOT_B - FLOOR)
    cx = R_OUT - BOT_T - BOT_A
    inner = [(cx + dx, BOT_B + dz) for dx, dz in qi]
    pts = []
    for (x, z), (x2, z2) in zip(inner, inner[1:]):     # up to where it crosses r_in
        pts.append([plus("r_in", x - R_IN), neg(plus("bot_b", z - BOT_B))])
        if x2 >= R_IN:
            zc = z + (z2 - z) * (R_IN - x) / (x2 - x)
            pts.append(["r_in", neg(plus("bot_b", zc - BOT_B))])
            break
    s = Sk(c, "Cavity profile", plane="XZ")
    s.line(["0 mm", "-floor_t"], pts[0])
    sp = s.spline(pts)
    s.line(f"{sp}.end", ["r_in", "-tongue_top"])
    s.line(["r_in", "-tongue_top"], ["0 mm", "-tongue_top"])
    s.line(["0 mm", "-tongue_top"], ["0 mm", "-floor_t"])
    s.finish()
    c.append(cmd("solid.revolve", axis="Z", angle="360 deg", operation="cut", targets=B, name="Cavity"))
    return c


def tab():
    """The shared lanyard tab (as faceplate.lanyard_tab), at -x."""
    c = []
    xw = "(-r_out)"                                   # wall face
    xc = f"({xw} - (tab_reach - tab_w/2))"            # centre of the round end
    xe = "(-r_out + bot_a + 1 mm)"                    # back end, inside the wall
    s = Sk(c, "Tab outline")
    l1 = s.line([xe, "-tab_w/2"], [xc, "-tab_w/2"])
    l2 = s.line([xc, "tab_w/2"], [xe, "tab_w/2"])
    s.line([xe, "tab_w/2"], [xe, "-tab_w/2"])
    s.arc([xc, "0 mm"], f"{l1}.end", f"{l2}.start", cw=True)
    # cord slot: pill along y (across the tab), offset outboard of the round end centre
    cxs = f"({xc} - tab_slot_off)"
    r, h = "(tab_slot_h/2)", "(tab_slot_l/2 - tab_slot_h/2)"
    m1 = s.line([f"{cxs} + {r}", f"-{h}"], [f"{cxs} + {r}", h])
    m2 = s.line([f"{cxs} - {r}", h], [f"{cxs} - {r}", f"-{h}"])
    s.arc([cxs, h], f"{m1}.end", f"{m2}.start")
    s.arc([cxs, f"-{h}"], f"{m2}.end", f"{m1}.start")
    s.finish()
    c.append(ext("Tab", "tab_t", "new", body_name="Tab"))
    xo = -R_OUT - (6.5 - 5.0)                       # outline round end, top edge
    c.append(cmd("solid.fillet", edges=[[xo - 5.0, 0.0, 3.0], [xo - 1.7 - 1.3, 0.0, 3.0]], radius="tab_edge_r",
                 body="Tab", name="Tab edges"))
    c.append(combine("Tab joined", "Base", ["Tab"], "join"))
    return c


def stage_inside():
    c = []
    B = ["Base"]
    c.append(box("Battery rib (long side)", ["24 mm", "0.8 mm", "1 mm"], ["0 mm", "10.8 mm", "floor_t + 0.5 mm"], "join", B))
    for tag, x in (("+x", "9.65 mm"), ("-x", "-9.65 mm")):
        c.append(box(f"Battery rib (PCM side, {tag})", ["4.7 mm", "0.8 mm", "1 mm"], [x, "-10.8 mm", "floor_t + 0.5 mm"],
                     "join", B))
    zc = "((wall_top + tongue_top)/2)"
    rr = "(r_tongue - snap_r + snap_proud)"
    for i, a in enumerate((30, 150, 210, 330)):
        c.append(cmd("solid.sphere", radius="snap_r", center=[f"{rr}*cos({a} deg)", f"{rr}*sin({a} deg)", zc],
                     operation="join", targets=B, name=f"Snap bump {i + 1}"))
    c += inside_end_to_end() if END else inside_folded()
    # notch in the wall top that the lid's speaker duct block sits in
    s = Sk(c, "Speaker duct notch", offset="ceil_z - spk_front + spk_seat - duct_floor - 0.1 mm")
    hw = "(spk_port_w/2 + 1 mm)"
    rr = "(plenum_r1 + 0.1 mm)"
    yb = f"-sqrt({rr}^2 - {hw}^2)"
    l1 = s.line([hw, "-r_out + 4 mm"], [f"-{hw}", "-r_out + 4 mm"])
    l2 = s.line([f"-{hw}", "-r_out + 4 mm"], [f"-{hw}", yb])
    l3 = s.line([hw, yb], [hw, "-r_out + 4 mm"])
    s.arc(["0 mm", "0 mm"], f"{l2}.end", f"{l3}.start")
    s.finish()
    c.append(ext("Speaker duct notch", "z_top - ceil_z + spk_front - spk_seat + duct_floor + 1.1 mm", "cut", B))
    # speaker grille: pill recess in the round wall, hex holes, air pocket inside the wall
    s = Sk(c, "Grille recess", plane="XZ", offset="-r_out - 2 mm")
    pill(s, "spk_cx", "-grille_zc", "grille_l", "grille_h")
    s.finish()
    c.append(ext("Grille recess tool", "4 mm", "new", body_name="Grille recess tool"))
    c.append(cmd("solid.cylinder", radius="r_out - grille_recess", height="30 mm", operation="new",
                 body_name="Grille recess limit", name="Grille recess limit"))
    c.append(combine("Grille recess depth", "Grille recess tool", ["Grille recess limit"]))
    c.append(combine("Grille recess", "Base", ["Grille recess tool"]))
    s = Sk(c, "Grille holes", plane="XZ", offset="-plenum_r0 - 0.3 mm")
    for u, v in grille_points(10.4, 2.8, 0.9, 1.25):
        s.circle([plus("spk_cx", u), neg(plus("grille_zc", v))], "grille_d/2")
    s.finish()
    c.append(ext("Grille holes", "4 mm", "cut", B, direction="negative"))
    c += plenum("Grille air pocket", "grille_zc - grille_h/2 + 0.1 mm",
                "ceil_z - spk_front + spk_seat - duct_floor + 0.2 mm - (grille_zc - grille_h/2 + 0.1 mm)", "Base")
    return c


def inside_folded():
    """Folded stack: the microSD card sits at the battery top, the slot at -y, USB-C at +y."""
    c = []
    B = ["Base"]
    # microSD: a ramp level with the battery top carries the card to the socket; slot and flared mouth
    s = Sk(c, "microSD ramp", offset="floor_t")
    hw = "(sd_slot_w/2 + 1 mm)"
    rr2 = "(r_in + 0.1 mm)"
    yb = f"-sqrt({rr2}^2 - {hw}^2)"
    l1 = s.line([hw, "-10.4 mm"], [f"-{hw}", "-10.4 mm"])
    l2 = s.line([f"-{hw}", "-10.4 mm"], [f"-{hw}", yb])
    l3 = s.line([hw, yb], [hw, "-10.4 mm"])
    s.arc(["0 mm", "0 mm"], f"{l2}.end", f"{l3}.start")
    s.finish()
    c.append(ext("microSD ramp", "sd_z - floor_t", "join", B))
    c.append(box("microSD slot", ["sd_slot_w", "2*(r_out - r_in) + 2 mm", "sd_slot_h"],
                 ["0 mm", "-r_out", "sd_z - 0.05 mm + sd_slot_h/2"], "cut", B))
    zm = "(sd_z - 0.05 mm + sd_slot_h/2)"
    s = Sk(c, "microSD mouth (slot end)", plane="XZ", offset="-(r_out - sd_flare)")
    pill(s, "0 mm", f"-{zm}", "sd_slot_w", "sd_slot_h")
    s.finish()
    s = Sk(c, "microSD mouth (outside)", plane="XZ", offset="-(r_out - sd_flare) - sd_flare - 1 mm")
    pill(s, "0 mm", f"-{zm}", "sd_slot_w + 2*(sd_flare + 1 mm)", "sd_slot_h + 2*(sd_flare + 1 mm)")
    s.finish()
    c.append(cmd("solid.loft", sections=[{"sketch": "microSD mouth (slot end)"}, {"sketch": "microSD mouth (outside)"}],
                 operation="cut", targets=B, name="microSD mouth"))
    # USB-C opening (its top is above the wall: the lid rim closes the round)
    s = Sk(c, "USB opening", plane="XZ", offset="r_in - 2 mm")
    pill(s, "0 mm", "-(usb_notch_z + 1.65 mm)", "usb_w", "usb_h")
    s.finish()
    c.append(ext("USB opening", "8 mm", "cut", B))
    return c


def end_ledge(c, name, xa, sign, top):
    """A ledge from the wall in to x = xa (expression; sign +1 at +x, -1 at -x), |y| <= ledge_w,
    from the floor up to `top`: a board end rests on it."""
    s = Sk(c, f"{name} outline", offset="floor_t")
    w, rr = "ledge_w", "(r_in + 0.1 mm)"
    xw = f"{'' if sign > 0 else '-'}sqrt({rr}^2 - {w}^2)"
    a, b = [xa, f"-{w}"], [xa, w]
    l1 = s.line(a, b)
    l2 = s.line(b, [xw, w])
    l3 = s.line([xw, f"-{w}"], a)
    s.arc(["0 mm", "0 mm"], f"{l2}.end", f"{l3}.start", cw=sign > 0)
    s.finish()
    c.append(ext(name, f"{top} - floor_t", "join", ["Base"]))


def inside_end_to_end():
    """Boards end to end: ledges under both board ends, a shelf that carries the microSD card from
    the BFF's socket to its slot at -x, and the USB-C opening at +x."""
    c = []
    B = ["Base"]
    end_ledge(c, "XIAO end ledge", "xiao_x1 - ledge_l", 1, "z_xiao")
    end_ledge(c, "BFF end ledge", "bff_x0 + ledge_l", -1, "z_xiao")
    # the card leaves the socket level with the BFF's top: a shelf at that height from the board end out
    end_ledge(c, "microSD shelf", "bff_x0 - 0.3 mm", -1, "sd_z")
    c.append(box("microSD slot", ["2*(r_out - r_in) + 2 mm", "sd_slot_w", "sd_slot_h"],
                 ["-r_out", "0 mm", "sd_z - 0.05 mm + sd_slot_h/2"], "cut", B))
    zm = "(sd_z - 0.05 mm + sd_slot_h/2)"
    s = Sk(c, "microSD mouth (slot end)", plane="YZ", offset="-(r_out - sd_flare)")
    pill(s, "0 mm", zm, "sd_slot_w", "sd_slot_h")
    s.finish()
    s = Sk(c, "microSD mouth (outside)", plane="YZ", offset="-(r_out - sd_flare) - sd_flare - 1 mm")
    pill(s, "0 mm", zm, "sd_slot_w + 2*(sd_flare + 1 mm)", "sd_slot_h + 2*(sd_flare + 1 mm)")
    s.finish()
    c.append(cmd("solid.loft", sections=[{"sketch": "microSD mouth (slot end)"}, {"sketch": "microSD mouth (outside)"}],
                 operation="cut", targets=B, name="microSD mouth"))
    # USB-C opening at +x (its top is above the wall: the lid rim closes the round)
    s = Sk(c, "USB opening", plane="YZ", offset="r_in - 2 mm")
    pill(s, "0 mm", "(usb_notch_z + 1.65 mm)", "usb_w", "usb_h")
    s.finish()
    c.append(ext("USB opening", "8 mm", "cut", B))
    return c


def plenum(name, z0, h, target):
    """The air pocket's plan shape: a band inside the wall behind the grille."""
    c = []
    s = Sk(c, name, offset=z0)
    hw = "(spk_port_w/2)"
    yo, yi = f"-sqrt(plenum_r1^2 - {hw}^2)", f"-sqrt(plenum_r0^2 - {hw}^2)"
    l1 = s.line([hw, yi], [hw, yo])
    l2 = s.line([f"-{hw}", yo], [f"-{hw}", yi])
    s.arc(["0 mm", "0 mm"], f"{l1}.end", f"{l2}.start", cw=True)
    s.arc(["0 mm", "0 mm"], f"{l2}.end", f"{l1}.start")
    s.finish()
    c.append(ext(name, h, "cut", [target]))
    return c


def box_outline(s):
    """Speaker box outline (box round the speaker, clipped by a circle just inside r_in)."""
    hx, hy = "(spk_l/2 + 0.2 mm + spk_box_wall)", "(spk_w/2 + 0.2 mm + spk_box_wall)"
    rc = "(r_in - 0.05 mm)"
    y0, y1 = f"(spk_cy - {hy})", f"(spk_cy + {hy})"
    yc = f"-sqrt({rc}^2 - {hx}^2)"                       # circle meets the sides
    xc = f"sqrt({rc}^2 - {y0}^2)"                        # circle meets the bottom
    l1 = s.line([f"-{hx}", y1], [hx, y1])
    l2 = s.line([hx, y1], [hx, yc])
    l3 = s.line([xc, y0], [f"-{xc}", y0])
    l4 = s.line([f"-{hx}", yc], [f"-{hx}", y1])
    s.arc(["0 mm", "0 mm"], f"{l2}.end", f"{l3}.start", cw=True)
    s.arc(["0 mm", "0 mm"], f"{l3}.end", f"{l4}.start", cw=True)


def stage_cover():
    c = []
    s = Sk(c, "Speaker cover outline", offset="spk_box_bot - spk_cover_t")
    box_outline(s)
    s.finish()
    c.append(ext("Speaker cover", "spk_cover_t", "new", body_name="Speaker cover"))
    return c


def stage_lid():
    c = []
    L = ["Lid"]
    if END:
        # envelope: flat top, the printable shoulder (fillet, 45 deg, arc), vertical down to wall_top
        pts = [[plus("r_out", -dr), neg(plus("wall_top", dz))] for dr, dz in shoulder()]
        s = Sk(c, "Lid profile", plane="XZ")
        s.line(["0 mm", "-(wall_top + dome_h)"], pts[0])
        sp = s.spline(pts)
        s.line(f"{sp}.end", ["r_out", "-wall_top"])
        s.line(["r_out", "-wall_top"], ["0 mm", "-wall_top"])
        s.line(["0 mm", "-wall_top"], ["0 mm", "-(wall_top + dome_h)"])
    elif SMOOTH:
        # envelope: one smooth dome from the centre down to r_out, vertical where it meets the side
        us = (0.0, 0.25, 0.45, 0.6, 0.72, 0.82, 0.89, 0.94, 0.97, 0.99, 1.0)
        pts = [[f"r_out*{u:.4f}", neg(f"wall_top + dome_h*{dome(u):.5f}")] for u in us]
        s = Sk(c, "Lid profile", plane="XZ")
        sp = s.spline(pts)
        s.line(f"{sp}.end", ["0 mm", "-wall_top"])
        s.line(["0 mm", "-wall_top"], f"{sp}.start")
    else:
        # envelope: flat top, 45 degree line, quarter ellipse down to r_out at the parting line
        q = quarter(EDGE_R, LID_H)
        pts = [[plus("r_out", -EDGE_R + dx), neg(plus("wall_top", -dz))] for dx, dz in q]   # mirrored: z = wall_top - dz
        s = Sk(c, "Lid profile", plane="XZ")
        s.line(["0 mm", "-z_top"], pts[0])
        sp = s.spline(pts)
        s.line(f"{sp}.end", ["0 mm", "-wall_top"])
        s.line(["0 mm", "-wall_top"], ["0 mm", "-z_top"])
    s.finish()
    c.append(cmd("solid.revolve", axis="Z", angle="360 deg", operation="new", name="Lid body", body_name="Lid"))
    c.append(cmd("solid.cylinder", radius="r_tongue + fit", height="ceil_z - wall_top", base=[0, 0, "wall_top"],
                 operation="cut", targets=L, name="Lid pocket"))
    if SMOOTH:
        # the dome makes the skin thicker than the flat lid's 1 mm; hollow it back to lid_skin over
        # the button, clear of the sealed speaker box and of the mic's sealed path to its hole
        fu = dome(10.5 / R_OUT)                     # the dome's height share at flex_r (10.5 mm)
        c.append(cmd("solid.cylinder", radius="flex_r", height=f"wall_top + dome_h*{fu:.5f} - lid_skin - ceil_z",
                     base=[0, 0, "ceil_z - 0.01 mm"], operation="new", body_name="Flex hollow", name="Flex hollow"))
        c.append(box("Flex hollow clear of the speaker box", ["spk_l + 2.6 mm", "spk_w + 2.6 mm", "4 mm"],
                     ["spk_cx", "spk_cy", "ceil_z + 1 mm"], "cut", ["Flex hollow"]))
        c.append(cmd("solid.cylinder", radius="2 mm", height="4 mm", base=["mic_x", "mic_y", "ceil_z - 1 mm"],
                     operation="cut", targets=["Flex hollow"], name="Flex hollow clear of the mic"))
        c.append(combine("Flex hollow cut", "Lid", ["Flex hollow"]))
    if FACE == "plain":
        # the flex hinge round the button: one ring groove in the dome, flex_d deep (a faceplate
        # draws its own: the reactor's triangle, the Tron inner ring)
        fb = dome(11.3 / R_OUT)
        s = Sk(c, "Button groove", offset=f"wall_top + dome_h*{fb:.5f} - flex_d")
        s.circle(["0 mm", "0 mm"], "button_r + button_groove_w/2")
        s.circle(["0 mm", "0 mm"], "button_r - button_groove_w/2")
        s.finish()
        c.append(ext("Button groove", "flex_d + 1 mm", "cut", L))
    # sealed speaker box hanging from the lid, with its side duct
    s = Sk(c, "Speaker box outline", offset="spk_box_bot")
    box_outline(s)
    s.finish()
    c.append(ext("Speaker box", "ceil_z - spk_box_bot", "join", L))
    s = Sk(c, "Duct block", offset="spk_face_z + spk_seat - duct_floor")
    hw = "(spk_port_w/2 + 0.8 mm)"
    yt = "(spk_cy - spk_w/2 - 0.2 mm + 0.5 mm)"
    yb = f"-sqrt(plenum_r1^2 - {hw}^2)"
    l1 = s.line([hw, yt], [f"-{hw}", yt])
    l2 = s.line([f"-{hw}", yt], [f"-{hw}", yb])
    l3 = s.line([hw, yb], [hw, yt])
    s.arc(["0 mm", "0 mm"], f"{l2}.end", f"{l3}.start")
    s.finish()
    c.append(ext("Duct block", "spk_front - spk_seat + duct_floor", "join", L))
    h = "(spk_face_z - spk_box_bot)"
    c.append(box("Speaker and back chamber", ["spk_l + 0.4 mm", "spk_w + 0.4 mm", h],
                 ["spk_cx", "spk_cy", f"spk_box_bot + {h}/2"], "cut", L))
    c.append(box("Front chamber", ["spk_l - 1.6 mm", "spk_w - 1.6 mm", "spk_front"],
                 ["spk_cx", "spk_cy", "spk_face_z + spk_front/2"], "cut", L))
    s = Sk(c, "Duct", offset="spk_face_z + spk_seat")
    hw = "(spk_port_w/2)"
    yt = "(spk_cy - (spk_w - 1.6 mm)/2 + 0.01 mm)"
    yb = f"-sqrt(plenum_r1^2 - {hw}^2)"
    l1 = s.line([hw, yt], [f"-{hw}", yt])
    l2 = s.line([f"-{hw}", yt], [f"-{hw}", yb])
    l3 = s.line([hw, yb], [hw, yt])
    s.arc(["0 mm", "0 mm"], f"{l2}.end", f"{l3}.start")
    s.finish()
    c.append(ext("Duct", "spk_front - spk_seat", "cut", L))
    c += plenum("Duct down into the wall pocket", "spk_face_z + spk_seat - duct_floor - 1 mm", "duct_floor + 1.01 mm",
                "Lid")
    c.append(box("Speaker wire notch", ["3 mm", "1.6 mm", "1 mm"],
                 ["spk_cx + spk_l/2 + 0.7 mm", "spk_cy + 2.5 mm", "spk_box_bot + 0.5 mm"], "cut", L))
    # snap groove inside the rim, pry notch
    s = Sk(c, "Snap groove", offset="(wall_top + tongue_top)/2 - snap_r")
    s.circle(["0 mm", "0 mm"], "r_tongue + fit + 0.35 mm")
    s.circle(["0 mm", "0 mm"], "r_tongue + fit - 0.01 mm")
    s.finish()
    c.append(ext("Snap groove", "2*snap_r", "cut", L))
    if END:                                         # +x is the USB-C side: the notch goes to +y
        c.append(box("Pry notch", ["5 mm", "3 mm", "0.7 mm"], ["0 mm", "r_out - 0.5 mm", "wall_top + 0.35 mm"], "cut", L))
    else:
        c.append(box("Pry notch", ["3 mm", "5 mm", "0.7 mm"], ["r_out - 0.5 mm", "0 mm", "wall_top + 0.35 mm"], "cut", L))
    # mic: ring under the lid presses the foam gasket; light holes; reset pin hole with a guide tube
    s = Sk(c, "Mic ring", offset="ceil_z - 1.2 mm")
    s.circle(["mic_x", "mic_y"], "1.55 mm + hole_d*0")
    s.circle(["mic_x", "mic_y"], "hole_d/2")
    s.finish()
    c.append(ext("Mic ring", "1.2 mm", "join", L))
    s = Sk(c, "Reset guide", offset="ceil_z - 1 mm")
    s.circle(["reset_x", "reset_y"], "1.1 mm + reset_hole_d*0")
    s.circle(["reset_x", "reset_y"], "reset_hole_d/2")
    s.finish()
    c.append(ext("Reset guide", "1 mm", "join", L))
    s = Sk(c, "Lid holes")
    leds = (("led_x0", "led_y"), ("led_x1", "led_y")) if END else (("led_x", "led_y0"), ("led_x", "led_y1"))
    for x, y, d in (("mic_x", "mic_y", "hole_d"), *(l + ("hole_d",) for l in leds),
                    ("reset_x", "reset_y", "reset_hole_d")):
        s.circle([x, y], f"{d}/2")
    s.finish()
    c.append(ext("Lid holes", "z_top + 1 mm", "cut", L))
    c.append(ext("USB opening (lid rim)", "8 mm", "cut", L, sketch="USB opening"))
    return c


# ------------------------------------------------------------ faceplates
# The faceplate is drawn after the case is placed (stage_place), in model coordinates mapped by
# `placed`. Each cutting tool is ONE body: its pieces are joined to a thin carrier disc that
# lies above the lid top, so a tool never falls apart into bodies that would have to be named.
ONE = {"touching": "one_body"}
# the lid's top face, the flat top's edge, and the scale of the circle's offsets from that edge
T = "(wall_top + dome_h)" if SMOOTH else "z_top"
FR = "face_r" if SMOOTH else "r_out - edge_r_top"
K = 1.27 if SMOOTH else 1.0


def off(v):
    return mm(round(v * K, 3))


def art(p):
    """The faceplate art's frame: the circle's art has its top (the lanyard side) at -x; the smooth
    pod hangs from its cord at +y, so there the art turns 90 degrees clockwise. The holes do not turn."""
    if not SMOOTH or not isinstance(p, list):
        return placed(p)
    x, y = (f"({v})" if isinstance(v, str) else mm(v) for v in p)
    return placed([y, f"-{x}"])


def led_pill(s, r):
    """The capsule round the LED pair: across the board on the folded circle, along it end to end."""
    if not END:
        return vpill(s, "led_x", "led_y0", "led_y1", r)
    r = f"({r})"
    l1 = s.line(["led_x0", f"led_y - {r}"], ["led_x1", f"led_y - {r}"])
    l2 = s.line(["led_x1", f"led_y + {r}"], ["led_x0", f"led_y + {r}"])
    a1 = s.arc(["led_x1", "led_y"], f"{l1}.end", f"{l2}.start")
    a2 = s.arc(["led_x0", "led_y"], f"{l2}.end", f"{l1}.start")
    return [l1, l2, a1, a2]


def carrier(c, name, z0, r="r_out"):
    c.append(cmd("solid.cylinder", radius=r, height="0.1 mm", base=[0, "-0.20598 mm", z0], operation="new",
                 body_name=name, name=name + " carrier"))


def keepouts(c, r, name):
    """Capsules round the mic, the LED pair and reset (one body), that grooves stop at."""
    carrier(c, name, f"{T} + 4.5 mm")
    s = Sk(c, name, offset=f"{T} - 5 mm", xf=placed)
    s.circle(["mic_x", "mic_y"], r)
    led_pill(s, r)
    s.circle(["reset_x", "reset_y"], r)
    s.finish()
    c.append(ext(name, "10 mm", "join", [name], **ONE))


def tri_pts(rexpr, off=None):
    """Equilateral triangle pointing +x, circumradius rexpr (with an outward offset `off` of its edges)."""
    R = rexpr if off is None else f"({rexpr} + 2*({off}))"
    return [[f"{R}*cos({a} deg)", f"{R}*sin({a} deg)"] for a in (0, 120, 240)]


def triangle(s, pts):
    ids = [s.line(pts[i], pts[(i + 1) % 3]) for i in range(3)]
    return ids


def stage_reactor():
    c = []
    keepouts(c, "hole_ring_r + groove_w/2 - 0.1 mm", "Hole keepouts")
    G = ["Face grooves"]
    carrier(c, "Face grooves", f"{T} + 0.5 mm")
    # reactor lines: inner ring, core triangle, 24 segments to the outer groove (0.4 deep)
    s = Sk(c, "Reactor lines", offset=f"{T} - groove_d", xf=art)
    ring = s.circle(["0 mm", "0 mm"], "reactor_r")
    core = triangle(s, tri_pts("core_r"))
    ticks = []
    r_o = f"({FR} - {off(1.5)})"
    for i in range(TICKS):
        a = i * 360 / TICKS + 360 / TICKS / 2
        ticks.append(s.line([f"reactor_r*cos({a:g} deg)", f"reactor_r*sin({a:g} deg)"],
                            [f"{r_o}*cos({a:g} deg)", f"{r_o}*sin({a:g} deg)"]))
    s.finish()
    thin = {"thin": True, "thickness": "groove_w", "side": "center"}
    c.append(ext("Reactor lines", "groove_d + 1 mm", "join", G, curves=[ring] + core + ticks, **thin, **ONE))
    # the big triangle is also the button flex groove (0.5 deep)
    s = Sk(c, "Flex triangle", offset=f"{T} - flex_d", xf=art)
    tri = triangle(s, tri_pts("reactor_r"))
    s.finish()
    c.append(ext("Flex triangle", "flex_d + 1 mm", "join", G, curves=tri, **thin, **ONE))
    # outer decorative groove (0.5 deep)
    s = Sk(c, "Outer groove", offset=f"{T} - 0.5 mm", xf=placed)
    s.circle(["0 mm", "0 mm"], f"{FR} - {off(1.2)}")
    s.circle(["0 mm", "0 mm"], f"{FR} - {off(1.8)}")
    s.finish()
    c.append(ext("Outer groove", "1.5 mm", "join", G, **ONE))
    c.append(combine("Grooves stop at the hole rings", "Face grooves", ["Hole keepouts"], keep=True))
    # ring grooves round the holes (0.5 deep)
    s = Sk(c, "Hole rings", offset=f"{T} - flex_d", xf=placed)
    r1 = s.circle(["mic_x", "mic_y"], "hole_ring_r")
    led = led_pill(s, "hole_ring_r")
    r3 = s.circle(["reset_x", "reset_y"], "hole_ring_r")
    s.finish()
    c.append(ext("Hole rings", "flex_d + 1 mm", "join", G, curves=[r1] + led + [r3], **thin, **ONE))
    # dark inlay: the band outside the inner ring and the big triangle round the core
    s = Sk(c, "Inlay field", offset=f"{T} - inlay_d", xf=art)
    s.circle(["0 mm", "0 mm"], f"{FR} - {off(0.2)}")
    s.circle(["0 mm", "0 mm"], "reactor_r + groove_w/2")
    triangle(s, tri_pts("reactor_r", "-groove_w/2"))
    triangle(s, tri_pts("core_r", "groove_w/2"))
    s.finish()
    c.append(ext("Inlay field", "inlay_d", "new", body_name="Lid inlay"))   # two bodies: the band and the triangle
    F = ["Lid inlay", "Lid inlay (2)"]
    c.append(combine("Band clear of the hole rings", F[0], ["Hole keepouts"], keep=True))
    c.append(combine("Triangle clear of the hole rings", F[1], ["Hole keepouts"]))
    c.append(combine("Inlay recess", "Lid", F, keep=True))
    c.append(combine("Faceplate grooves", "Lid", G, keep=True))
    c.append(combine("Grooves through the inlay band", F[0], G, keep=True))
    c.append(combine("Grooves through the inlay triangle", F[1], G))
    return c


def stage_tron():
    c = []
    th = "(tron_inner_r + tron_inner_w/2)"
    tl = "(tron_inner_r - tron_inner_w/2)"
    a0, a1 = "(180 deg + tron_gap)", "(180 deg - tron_gap)"
    P = lambda r, a: [f"{r}*cos({a})", f"{r}*sin({a})"]
    # inner light ring: a 3 mm wide groove, split at the top, round ends (also the button flex groove)
    s = Sk(c, "Inner ring", offset=f"{T} - flex_d", xf=art)
    s.arc(["0 mm", "0 mm"], P(th, a0), P(th, a1))
    s.arc(P("tron_inner_r", a1), P(th, a1), P(tl, a1))
    s.arc(["0 mm", "0 mm"], P(tl, a1), P(tl, a0), cw=True)
    s.arc(P("tron_inner_r", a0), P(tl, a0), P(th, a0))
    s.finish()
    c.append(ext("Inner ring", "flex_d + 1 mm", "new", body_name="Tron grooves"))
    # rails, from the inner ring out to the ticks (0.4 deep)
    x0 = "sqrt(tron_inner_r^2 - tron_rail_y^2)"
    x1 = "sqrt((tron_rim_in - tron_tick_l)^2 - tron_rail_y^2)"
    x2 = "sqrt((tron_rim_in + 0.3 mm)^2 - tron_rail_y^2)"
    s = Sk(c, "Rails", offset=f"{T} - groove_d", xf=art)
    for sx in ("", "-"):
        for sy in ("", "-"):
            pill(s, f"{sx}(({x0} + {x1})/2)", f"{sy}tron_rail_y", f"({x1} - {x0} + tron_rail_w)", "tron_rail_w")
    s.finish()
    c.append(ext("Rails", "groove_d + 1 mm", "join", ["Tron grooves"]))
    # dark inlay: everything inside the glowing rim, less the bright ticks and the rims round the holes
    s = Sk(c, "Inlay field", offset=f"{T} - inlay_d", xf=placed)
    s.circle(["0 mm", "0 mm"], "tron_rim_in")
    s.finish()
    c.append(ext("Inlay field", "inlay_d", "new", body_name="Lid inlay"))
    s = Sk(c, "Ticks", offset=f"{T} - inlay_d - 0.5 mm", xf=art)
    for sx in ("", "-"):
        for sy in ("", "-"):
            pill(s, f"{sx}(({x1} + {x2})/2)", f"{sy}tron_rail_y", f"({x2} - {x1} + tron_tick_w)", "tron_tick_w")
    s.finish()
    c.append(ext("Ticks", "inlay_d + 1 mm", "cut", ["Lid inlay"]))
    s = Sk(c, "Hole rims", offset=f"{T} - inlay_d - 1 mm", xf=placed)
    s.circle(["mic_x", "mic_y"], "tron_hole_rim")
    led_pill(s, "tron_hole_rim")
    s.circle(["reset_x", "reset_y"], "tron_reset_rim")
    s.finish()
    c.append(ext("Hole rims", "3 mm", "cut", ["Lid inlay"]))
    c.append(combine("Inlay recess", "Lid", ["Lid inlay"], keep=True))
    c.append(combine("Faceplate grooves", "Lid", ["Tron grooves"], keep=True))
    c.append(combine("Grooves through the inlay", "Lid inlay", ["Tron grooves"]))
    return c


def polar(r, a, t="0 mm"):
    """Point at radius expression r and angle a (deg), moved t (expression) along the tangent."""
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [f"({r})*{c:.6f} - ({t})*{s:.6f}", f"({r})*{s:.6f} + ({t})*{c:.6f}"]


def sector(s, r0, r1, a0, a1):
    """Closed ring sector between radius expressions r0 < r1, from a0 to a1 degrees."""
    s.line(polar(r0, a0), polar(r1, a0))
    s.arc3(polar(r1, a0), polar(r1, (a0 + a1) / 2), polar(r1, a1))
    s.line(polar(r1, a1), polar(r0, a1))
    s.arc3(polar(r0, a1), polar(r0, (a0 + a1) / 2), polar(r0, a0))


def stage_pod():
    """Bayonet: three lugs on the case side (45 degree underside, prints without support), and
    two rings with matching L slots: in from the ring top at the entry, then a 20 degree turn into
    a pocket with a small click (a bump on the roof for the smooth pod, a rib on the outer wall for
    the others). The rings print upside down (front face on the bed)."""
    c = []
    RINGS = ["Pendant ring", "Wrist ring"] if SMOOTH else ["Pendant ring", "Wrist ring", "Clip ring"]
    # lugs: flat blocks from inside the wall to lug_p proud, the bottom outer edge chamfered 45 deg
    s = Sk(c, "Bayonet lugs", offset="lug_z0")
    for a in LUGS:
        r0, r1, t = "r_out - 0.5 mm", "r_out + lug_p", "lug_w/2"
        s.line(polar(r0, a, f"-{t}"), polar(r1, a, f"-{t}"))
        s.line(polar(r1, a, f"-{t}"), polar(r1, a, t))
        s.line(polar(r1, a, t), polar(r0, a, t))
        s.line(polar(r0, a, t), polar(r0, a, f"-{t}"))
    s.finish()
    c.append(ext("Bayonet lugs", "lug_z1 - lug_z0", "join", ["Base"]))
    lp, lz0 = (0.8, 6.0) if END else (1.0, 6.8)
    e = [[(R_OUT + lp) * math.cos(math.radians(a)), (R_OUT + lp) * math.sin(math.radians(a)), lz0] for a in LUGS]
    c.append(cmd("solid.chamfer", edges=e, distance="lug_p - 0.15 mm", tangent_chain=False, body="Base",
                 name="Lug undersides (45 deg)"))
    if END and LATCH:
        # press to release latch, pod half: a spring arm cut in the side wall (10 mm along the wall,
        # 1 mm thick, z 6 to 9.4) with a tooth 0.6 mm proud at its free end. A hidden 0.8 mm gap
        # behind the arm keeps a 0.75 mm inner skin, so the case stays sealed. Turning in, the tooth
        # rides the frame's inner wall and snaps into a notch; the frame's button pushes it back in.
        # Its locking face is on the root side, so a forced unlock pulls the arm in tension.
        a1, a0, ae = LATCH_TIP, LATCH_TIP - LATCH_ARC, LATCH_TIP + 1.1
        # one pocket for the gap and the slits, then the arm put back (into the wall at its root)
        # Printing (back face down): the arm's underside has a 45 degree slope across it and a thin
        # tie across the end slit at its lowest corner, so the printer bridges it from the root to the
        # tie instead of laying a 10 mm overhang in the air (the first press snaps the tie); the
        # pocket's roof is 1 mm above the arm so a sagging bridge there cannot fuse onto it; the
        # tooth has a 45 degree underside like the lugs
        s = Sk(c, "Latch pocket", offset="5.5 mm")
        sector(s, "24.15 mm", "26.5 mm", a0, ae)
        s.finish()
        c.append(ext("Latch pocket", "4.9 mm", "cut", ["Base"]))
        s = Sk(c, "Latch arm", offset="6 mm")
        sector(s, "24.95 mm", "25.94 mm", a0 - 0.6, a1)
        s.finish()
        c.append(ext("Latch arm", "3.4 mm", "join", ["Base"]))
        am = math.radians((a0 + a1) / 2)
        c.append(cmd("solid.chamfer", edges=[[24.95 * math.cos(am), 24.95 * math.sin(am), 6.0]],
                     distance="0.85 mm", tangent_chain=False, body="Base", name="Latch arm underside (45 deg)"))
        s = Sk(c, "Latch tooth", offset="6.5 mm")
        pts = [polar("25.9 mm", a1 - 4.5), polar("26.55 mm", a1 - 4.5), polar("26.55 mm", a1 - 2.2),
               polar("25.9 mm", a1 - 0.1)]
        for p, q in zip(pts, pts[1:] + pts[:1]):
            s.line(p, q)
        s.finish()
        c.append(ext("Latch tooth", "2.4 mm", "join", ["Base"]))
        at = math.radians(a1 - 3.35)
        c.append(cmd("solid.chamfer", edges=[[26.55 * math.cos(at), 26.55 * math.sin(at), 6.5]],
                     distance="0.6 mm", tangent_chain=False, body="Base", name="Latch tooth underside (45 deg)"))
        s = Sk(c, "Latch print tie", offset="6.05 mm")
        sector(s, "25.4 mm", "25.9 mm", a1 - 0.5, ae + 0.5)
        s.finish()
        c.append(ext("Latch print tie", "0.4 mm", "join", ["Base"]))
    # the rings: a band round the case side with small chamfers on all four edges (smooth: the
    # outer edges rounded instead, the back one large so it runs on into the case's rounded back)
    for name in RINGS:
        s = Sk(c, f"{name} profile", plane="XZ")
        if SMOOTH:
            round_band(s, "ring_ri", "ring_ro", "ring_z0", "ring_z1", "ring_round_back", "ring_round_front")
        else:
            k = "0.4 mm"
            p = [["ring_ri + " + k, "-ring_z0"], ["ring_ro - " + k, "-ring_z0"], ["ring_ro", f"-(ring_z0 + {k})"],
                 ["ring_ro", f"-(ring_z1 - {k})"], ["ring_ro - " + k, "-ring_z1"], ["ring_ri + " + k, "-ring_z1"],
                 ["ring_ri", f"-(ring_z1 - {k})"], ["ring_ri", f"-(ring_z0 + {k})"]]
            for a, b in zip(p, p[1:] + p[:1]):
                s.line(a, b)
        s.finish()
        c.append(cmd("solid.revolve", axis="Z", angle="360 deg", operation="new", name=name, body_name=name))
    if SMOOTH:                                  # the bayonet first: its entry meets the USB notch
        c += bayonet(RINGS)
        c += smooth_ring_extras()
    else:
        c += ring_extras()
        c += bayonet(RINGS)
    return c


def round_band(s, ri, ro, z0, z1, rb, rf, k="0.4 mm"):
    """Band profile between radii ri < ro and heights z0 < z1 (expressions), its outer edges
    rounded (rb at z0, the back; rf at z1, the front), its inner edges chamfered k."""
    c45 = 0.707107
    s.line([f"{ri} + {k}", f"-({z0})"], [f"{ro} - {rb}", f"-({z0})"])
    s.arc3([f"{ro} - {rb}", f"-({z0})"], [f"{ro} - {rb} + {rb}*{c45}", f"-({z0} + {rb} - {rb}*{c45})"],
           [ro, f"-({z0} + {rb})"])
    s.line([ro, f"-({z0} + {rb})"], [ro, f"-({z1} - {rf})"])
    s.arc3([ro, f"-({z1} - {rf})"], [f"{ro} - {rf} + {rf}*{c45}", f"-({z1} - {rf} + {rf}*{c45})"],
           [f"{ro} - {rf}", f"-({z1})"])
    s.line([f"{ro} - {rf}", f"-({z1})"], [f"{ri} + {k}", f"-({z1})"])
    s.line([f"{ri} + {k}", f"-({z1})"], [ri, f"-({z1} - {k})"])
    s.line([ri, f"-({z1} - {k})"], [ri, f"-({z0} + {k})"])
    s.line([ri, f"-({z0} + {k})"], [f"{ri} + {k}", f"-({z0})"])


def smooth_ring_extras():
    """The smooth pod's bezel notches, pendant loop and wrist holder loops."""
    c = []
    R = ["Pendant ring", "Wrist ring"]
    # the bezel covers the case side, so it has notches in its front edge where the USB-C port
    # (+y) and the speaker grille (-y) sit when the pod is locked (the microSD stays covered, as
    # on the other pods: take the pod out to change the card)
    if END:                                     # USB-C at +x; meets the bayonet entry at 350 deg
        s = Sk(c, "USB notch", plane="YZ", offset="ring_ri - 1 mm")
        pill(s, "0 mm", "(usb_notch_z + 1.65 mm)", "usb_w + 3 mm", "usb_h + 1.4 mm")
    else:
        s = Sk(c, "USB notch", plane="XZ", offset="ring_ri - 1 mm")
        pill(s, "0 mm", "-(usb_notch_z + 1.65 mm)", "usb_w + 3 mm", "usb_h + 1.4 mm")     # meets the bayonet entry at 110 deg
    s.finish()
    c.append(ext("USB notch", "ring_t + 2 mm", "cut", R))
    s = Sk(c, "Grille notch", plane="XZ", offset="-(ring_ro + 1 mm)")
    pill(s, "spk_cx", "-grille_zc", "grille_l + 1.6 mm", "grille_h + 1.6 mm")
    s.finish()
    c.append(ext("Grille notch", "ring_t + 2 mm", "cut", R))
    # pendant: a round loop for the cord at -x (up when worn), its hole along the pod's axis: a
    # rounded band revolved round the hole, slimmer than the bezel, overlapping it by 1.2 mm
    s = Sk(c, "Cord loop profile", plane="XZ")
    round_band(s, "loop_hole_r", "loop_hole_r + loop_wall", "ring_z0 + 1 mm", "ring_z1 - 1 mm", "1.4 mm", "1 mm")
    s.finish()
    c.append(cmd("solid.revolve", axis="Z", angle="360 deg", operation="new", name="Cord loop", body_name="Cord loop"))
    c.append(cmd("solid.move", bodies=["Cord loop"], translate=["-(ring_ro + loop_hole_r + loop_wall - 1.2 mm)",
                                                                  "0 mm", "0 mm"], name="Cord loop placed"))
    c.append(combine("Cord loop joined", "Pendant ring", ["Cord loop"], "join"))
    # wrist: a cup under the bezel that follows the case's rounded back (cup_gap from it, cup_t
    # thick), so the wrist side is one smooth shell. The strap (along x, round the wrist) runs
    # flat under the cup through two keepers near its edges: a bar under the strap, held by a
    # post each side of it. Fabric and the smooth cup are what touch the skin.
    g, t = CUP_GAP, CUP_T
    q = quarter(BOT_A, BOT_B)
    base = [(R_OUT - BOT_A + dx, BOT_B + dz) for dx, dz in q]            # the case's back, bottom to side
    pt = lambda r, z, d: [plus("r_out", r - R_OUT + d), neg(plus("bot_b", z - BOT_B - d))]
    inner, outer = [pt(r, z, g) for r, z in base], [pt(r, z, g + t) for r, z in base]
    s = Sk(c, "Wrist cup profile", plane="XZ")
    s.line(["0 mm", f"-(-{g} mm)"], inner[0])
    si = s.spline(inner)
    top = f"-(ring_z0 + 0.6 mm)"
    s.line(f"{si}.end", [plus("r_out", g), top])
    s.line([plus("r_out", g), top], [plus("r_out", g + t), top])
    s.line([plus("r_out", g + t), top], outer[-1])
    so = s.spline(outer[::-1])
    s.line(f"{so}.end", ["0 mm", f"-(-{g + t} mm)"])
    s.line(["0 mm", f"-(-{g + t} mm)"], ["0 mm", f"-(-{g} mm)"])
    s.finish()
    c.append(cmd("solid.revolve", axis="Z", angle="360 deg", operation="new", name="Wrist cup", body_name="Wrist cup"))
    c.append(combine("Wrist cup joined", "Wrist ring", ["Wrist cup"], "join"))
    zc = f"(-{g + t} mm)"                                              # the cup's underside
    zbar = f"({zc} - strap_gap - bar_t)"
    for tag, sg in (("+x", ""), ("-x", "-")):
        xc = f"{sg}keeper_x"
        c.append(box(f"Keeper bar ({tag})", ["keeper_l", "strap_w + 5 mm", "bar_t"],
                     [xc, "0 mm", f"{zbar} + bar_t/2"], "join", ["Wrist ring"]))
        for ty, sy in (("+y", ""), ("-y", "-")):
            h = f"({zc} + 0.6 mm - {zbar})"                             # up into the cup's floor
            c.append(box(f"Keeper post ({tag}, {ty})", ["keeper_l", "2 mm", h],
                         [xc, f"{sy}(strap_w/2 + 1.5 mm)", f"{zbar} + {h}/2"], "join", ["Wrist ring"]))
    zb_v = -(g + t + 2.2 + 1.4)
    bottom = [[sx * x, 0.0, zb_v] for sx in (1, -1) for x in (KEEPER_X - 3.0, KEEPER_X + 3.0)]
    c.append(cmd("solid.fillet", edges=bottom, radius="0.6 mm", body="Wrist ring", name="Keeper bars rounded"))
    return c


def ring_extras():
    c = []
    # pendant: the lanyard tab of the other cases, on the ring at -x (up when worn)
    xw, xe = "(-ring_ro)", "(-ring_ri - 0.5 mm)"
    xc = f"({xw} - (tab_reach - tab_w/2))"
    s = Sk(c, "Ring tab outline", offset="ring_z1 - tab_t")      # flush with the face that prints on the bed
    l1 = s.line([xe, "-tab_w/2"], [xc, "-tab_w/2"])
    l2 = s.line([xc, "tab_w/2"], [xe, "tab_w/2"])
    s.line([xe, "tab_w/2"], [xe, "-tab_w/2"])
    s.arc([xc, "0 mm"], f"{l1}.end", f"{l2}.start", cw=True)
    cxs = f"({xc} - tab_slot_off)"
    r, h = "(tab_slot_h/2)", "(tab_slot_l/2 - tab_slot_h/2)"
    m1 = s.line([f"{cxs} + {r}", f"-{h}"], [f"{cxs} + {r}", h])
    m2 = s.line([f"{cxs} - {r}", h], [f"{cxs} - {r}", f"-{h}"])
    s.arc([cxs, h], f"{m1}.end", f"{m2}.start")
    s.arc([cxs, f"-{h}"], f"{m2}.end", f"{m1}.start")
    s.finish()
    c.append(ext("Ring tab", "tab_t", "new", body_name="Ring tab"))
    xo, zt = -RING_RO - (6.5 - 5.0), RING_Z1 - 3.0               # round the edges that print on top
    c.append(cmd("solid.fillet", edges=[[xo - 5.0, 0.0, zt], [xo - 1.7 - 1.3, 0.0, zt]], radius="tab_edge_r",
                 body="Ring tab", name="Ring tab edges"))
    c.append(combine("Ring tab joined", "Pendant ring", ["Ring tab"], "join"))
    # wrist: a strap loop each side (along the arm), slot for a strap_w strap
    for tag, sg in (("+x", ""), ("-x", "-")):
        ln = "(ring_ro + strap_gap + bar_t - ring_ri)"
        c.append(box(f"Strap loop ({tag})", [ln, "strap_w + 4 mm", "ring_z1 - ring_z0"],
                     [f"{sg}(ring_ri + {ln}/2)", "0 mm", "(ring_z0 + ring_z1)/2"], "join", ["Wrist ring"]))
        c.append(box(f"Strap slot ({tag})", ["strap_gap", "strap_w + 1 mm", "ring_z1 - ring_z0 + 2 mm"],
                     [f"{sg}(ring_ro + strap_gap/2)", "0 mm", "(ring_z0 + ring_z1)/2"], "cut", ["Wrist ring"]))
    # clip ring: a flat on the outside at -x (top when worn) that keys the clip so it cannot slide round
    c.append(box("Clip flat", ["2 mm", "clip_w + 0.4 mm", "ring_z1 - ring_z0 + 2 mm"],
                 ["-(ring_ro - 0.5 mm) - 1 mm", "0 mm", "(ring_z0 + ring_z1)/2"], "cut", ["Clip ring"]))
    # the clip: a side profile extruded clip_w wide (it prints lying on its side). A C hook over the
    # ring band at the flat (put it on before the pod; the pod then stops it sliding off), a spine
    # down past the pod's back, and a spring arm under the back, clip_gap from it, with a lead in
    so, si, li = "(ring_ro + 1.65 mm)", "(ring_ro - 0.35 mm)", "(ring_ri + 0.65 mm)"
    zf1, zf2, zb1, zb2 = "ring_z1 + 0.15 mm", "ring_z1 + 1.35 mm", "ring_z0 - 0.15 mm", "ring_z0 - 1.35 mm"
    pts = [(f"-{so}", zf2), (f"-{li}", zf2), (f"-{li}", zf1), (f"-{si}", zf1), (f"-{si}", zb1), (f"-{li}", zb1),
           (f"-{li}", zb2), (f"-{si}", zb2), (f"-{si}", "2 mm - clip_gap"), (f"-({si} - 2 mm)", "-clip_gap"),
           ("clip_len - 4 mm", "-clip_gap"), ("clip_len", "-(clip_gap + 0.9 mm)"),
           ("clip_len", "-(clip_gap + 0.9 mm + clip_t)"), ("clip_len - 4 mm", "-(clip_gap + clip_t)"),
           (f"-{so}", "-(clip_gap + clip_t)")]
    s = Sk(c, "Clip profile", plane="XZ", offset="-clip_w/2")
    for (x0, z0), (x1, z1) in zip(pts, pts[1:] + pts[:1]):
        s.line([x0, f"-({z0})"], [x1, f"-({z1})"])
    s.finish()
    c.append(ext("Clip", "clip_w", "new", body_name="Clip"))
    return c


def bayonet(RINGS):
    c = []
    # bayonet pockets, cut into every ring: the lug turns in them. Their floor follows the lug's
    # 45 degree underside 0.15 mm below it, so with the ring printed upside down it is a 45 degree
    # overhang, and the flat roof becomes a floor
    r0, r1 = "ring_ri - 0.5 mm", "ring_ri + lug_p + 0.2 mm"
    half = math.degrees((1.8 if END else 2.3) / RING_RI)      # lug half width + 0.3 mm clearance
    zf, zr = "lug_z0 - 0.15 mm", "lug_z1 + 0.15 mm"
    for i, a in enumerate(LUGS):
        s = Sk(c, f"Bayonet pocket {i + 1} profile", plane="XZ")
        p = [[r0, f"-({zf})"], ["r_out + 0.3 mm", f"-({zf})"],
             [r1, f"-({zf} + ring_fit + lug_p - 0.1 mm)"], [r1, f"-({zr})"], [r0, f"-({zr})"]]
        for u, v in zip(p, p[1:] + p[:1]):
            s.line(u, v)
        s.finish()
        tool = f"Bayonet pocket {i + 1}"
        c.append(cmd("solid.revolve", axis="Z", angle=f"{abs(TURN) + 2 * half:.4f} deg", operation="new", name=tool,
                     body_name=tool))
        c.append(cmd("solid.move", bodies=[tool], axis=[0, 0, 1], angle=f"{a + min(TURN, 0) - half:.4f} deg", origin=[0, 0, 0],
                     translate=["0 mm", "0 mm", "0 mm"], name=f"{tool} turned"))
        for j, ring in enumerate(RINGS):          # the last ring uses the tool up
            c.append(combine(f"{tool} ({ring.split()[0].lower()})", ring, [tool], keep=j < len(RINGS) - 1))
    # the way in, from the ring's front face down to the pocket
    s = Sk(c, "Bayonet entries", offset=zf)
    for a in LUGS:
        # smooth rings: the entry's outer wall 0.05 mm inside the pocket's (the lug still clears it
        # by 0.35 mm); on the same cylinder as the pocket's, the cut at 350 deg fails in the kernel
        sector(s, r0, "ring_ri + lug_p + 0.15 mm" if SMOOTH else r1, a + TURN - half, a + TURN + half)
    s.finish()
    c.append(ext("Bayonet entries", "ring_z1 - lug_z0 + 1 mm", "cut", RINGS))
    for name in RINGS:
        for i, a in enumerate(LUGS):
            ca, sa = math.cos(math.radians(a + math.copysign(7, TURN))), math.sin(math.radians(a + math.copysign(7, TURN)))
            if SMOOTH:
                # click: a bump on each pocket roof, `click` into the lug's path, that the lug rides over just
                # before it locks (it prints standing up, as the ring is printed upside down)
                c.append(cmd("solid.sphere", radius="0.4 mm", operation="join", targets=[name],
                             center=[f"(ring_ri + 0.5 mm)*{ca:.6f}", f"(ring_ri + 0.5 mm)*{sa:.6f}",
                                     "lug_z1 + 0.4 mm - click"], name=f"{name} click {i + 1}"))
            else:
                # click: a round rib (r 0.8) standing up the pocket's outer wall, reaching `click` inside the
                # lug's outer face, that the lug pushes past just before it locks; the whole ring gives a
                # little (outwards at the three ribs). A bump on the roof could not click: the pod has
                # 0.2 mm of play front to back in the pockets and just moves away from it, and 0.2 mm
                # layers round it off. Side to side there is no such play, and the rib prints as walls.
                rc = "(ring_ri - ring_fit + lug_p - click + 0.8 mm)"
                c.append(cmd("solid.cylinder", radius="0.8 mm", height="lug_z1 - lug_z0 + 0.6 mm",
                             base=[f"{rc}*{ca:.6f}", f"{rc}*{sa:.6f}", "lug_z0 - 0.3 mm"], axis="Z",
                             operation="join", targets=[name], name=f"{name} click {i + 1}"))
    return c


def stage_place(bodies):
    # FreeCAD's loose bounding box of the base put the published files 0.20598 mm off centre
    return [cmd("solid.move", bodies=bodies, axis=[0, 0, 1], angle="-90 deg", origin=[0, 0, 0],
                translate=["0 mm", "-0.20598 mm", "0 mm"], name="Place (lanyard tab +y, as the published STEP files)")]


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith(".json"):
            os.remove(os.path.join(OUT, f))
    face = {"reactor": stage_reactor, "tron": stage_tron, "plain": lambda: []}[FACE]()
    rings = (["Pendant ring", "Wrist ring"] if SMOOTH else ["Pendant ring", "Wrist ring", "Clip ring", "Clip"]) if POD else []
    stages = [("01_params", stage_params()), ("02_base_shell", stage_base_shell()), ("03_inside", stage_inside()),
              ("04_cover", stage_cover()), ("05_lid", stage_lid()),
              *([("05b_pod", stage_pod())] if POD else []),
              ("06_place", stage_place(["Base", "Lid", "Speaker cover"] + rings)),
              *([("07_face", face)] if face else [])]
    for name, cmds in stages:
        with open(os.path.join(OUT, name + ".json"), "w") as f:
            json.dump(cmds, f, indent=1)
        print(f"{name}: {len(cmds)} commands")


if __name__ == "__main__":
    main()
