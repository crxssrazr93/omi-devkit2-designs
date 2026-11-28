"""Circle enclosure as a parametric SolidCraft design (generator).

    python3 tools/solidcraft/circle_build.py [reactor|tron] [pod]

Writes one SolidCraft command script per build stage into circle/solidcraft/build
(arc reactor face, the default) or circle_tron/solidcraft/build (Tron Legacy face).
With `pod` (arc reactor face) it writes circle_pod/solidcraft/build: the same case without
its lanyard tab, with three bayonet lugs on its side, and two rings that twist onto it (a
pendant ring with the cord loop and a wrist ring for a 20 mm strap).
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
assert FACE in ("reactor", "tron")
POD = "pod" in sys.argv[2:]
assert not (POD and FACE == "tron")
OUT = os.path.join(ROOT, "circle_pod" if POD else "circle" if FACE == "reactor" else "circle_tron", "solidcraft", "build")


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
if FACE == "reactor":
    PARAMS += [("reactor_r", "15.8 mm"), ("core_r", "6.5 mm"), ("hole_ring_r", "1.9 mm")]
else:
    PARAMS += [("tron_rim_in", "17.6 mm"), ("tron_inner_r", "11.3 mm"), ("tron_inner_w", "3 mm"),
               ("tron_gap", "14 deg"), ("tron_rail_y", "9.8 mm"), ("tron_rail_w", "0.35 mm"),
               ("tron_tick_l", "1.4 mm"), ("tron_tick_w", "0.8 mm"), ("tron_hole_rim", "1.3 mm"),
               ("tron_reset_rim", "1.1 mm")]

# numbers the curve points are worked out from (as the FreeCAD script does)
R_IN, WALL, EXTRA_R = 18.8, 0.9 + 0.1 + 0.95, 1.0
R_OUT = R_IN + WALL + EXTRA_R
BOT_A, BOT_B, BOT_T, FLOOR, EDGE_R = 3.0, 5.5, 1.2, 0.8, 2.5
LID_H = 1.0 + 1.5                         # z_top - wall_top
TICKS = 24

# pod: bayonet lugs on the case side, rings that twist onto them (model frame, degrees from +x;
# the lanyard side is 180, the microSD mouth 270 and must stay clear of the lugs)
if POD:
    PARAMS += [("lug_w", "4 mm"), ("lug_p", "1 mm"), ("lug_z0", "6.8 mm"), ("lug_z1", "8.2 mm"),
               ("ring_fit", "0.2 mm"), ("ring_t", "2.4 mm"), ("ring_z0", "bot_b"), ("ring_z1", "9.2 mm"),
               ("ring_ri", "r_out + ring_fit"), ("ring_ro", "ring_ri + ring_t"), ("click", "0.2 mm"),
               ("strap_w", "20 mm"), ("strap_gap", "2.2 mm"), ("bar_t", "2 mm")]
LUGS, TURN = (330, 90, 210), 20           # lug angles when locked; the pod turns 20 degrees to lock
RING_RI, RING_RO, RING_Z1 = R_OUT + 0.2, R_OUT + 0.2 + 2.4, 9.2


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
    for x, y, d in (("mic_x", "mic_y", "hole_d"), ("led_x", "led_y0", "hole_d"), ("led_x", "led_y1", "hole_d"),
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


def carrier(c, name, z0, r="r_out"):
    c.append(cmd("solid.cylinder", radius=r, height="0.1 mm", base=[0, "-0.20598 mm", z0], operation="new",
                 body_name=name, name=name + " carrier"))


def keepouts(c, r, name):
    """Capsules round the mic, the LED pair and reset (one body), that grooves stop at."""
    carrier(c, name, "z_top + 4.5 mm")
    s = Sk(c, name, offset="z_top - 5 mm", xf=placed)
    s.circle(["mic_x", "mic_y"], r)
    vpill(s, "led_x", "led_y0", "led_y1", r)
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
    carrier(c, "Face grooves", "z_top + 0.5 mm")
    # reactor lines: inner ring, core triangle, 24 segments to the outer groove (0.4 deep)
    s = Sk(c, "Reactor lines", offset="z_top - groove_d", xf=placed)
    ring = s.circle(["0 mm", "0 mm"], "reactor_r")
    core = triangle(s, tri_pts("core_r"))
    ticks = []
    r_o = "(r_out - edge_r_top - 1.5 mm)"
    for i in range(TICKS):
        a = i * 360 / TICKS + 360 / TICKS / 2
        ticks.append(s.line([f"reactor_r*cos({a:g} deg)", f"reactor_r*sin({a:g} deg)"],
                            [f"{r_o}*cos({a:g} deg)", f"{r_o}*sin({a:g} deg)"]))
    s.finish()
    thin = {"thin": True, "thickness": "groove_w", "side": "center"}
    c.append(ext("Reactor lines", "groove_d + 1 mm", "join", G, curves=[ring] + core + ticks, **thin, **ONE))
    # the big triangle is also the button flex groove (0.5 deep)
    s = Sk(c, "Flex triangle", offset="z_top - flex_d", xf=placed)
    tri = triangle(s, tri_pts("reactor_r"))
    s.finish()
    c.append(ext("Flex triangle", "flex_d + 1 mm", "join", G, curves=tri, **thin, **ONE))
    # outer decorative groove (0.5 deep)
    s = Sk(c, "Outer groove", offset="z_top - 0.5 mm", xf=placed)
    s.circle(["0 mm", "0 mm"], "r_out - edge_r_top - 1.2 mm")
    s.circle(["0 mm", "0 mm"], "r_out - edge_r_top - 1.8 mm")
    s.finish()
    c.append(ext("Outer groove", "1.5 mm", "join", G, **ONE))
    c.append(combine("Grooves stop at the hole rings", "Face grooves", ["Hole keepouts"], keep=True))
    # ring grooves round the holes (0.5 deep)
    s = Sk(c, "Hole rings", offset="z_top - flex_d", xf=placed)
    r1 = s.circle(["mic_x", "mic_y"], "hole_ring_r")
    led = vpill(s, "led_x", "led_y0", "led_y1", "hole_ring_r")
    r3 = s.circle(["reset_x", "reset_y"], "hole_ring_r")
    s.finish()
    c.append(ext("Hole rings", "flex_d + 1 mm", "join", G, curves=[r1] + led + [r3], **thin, **ONE))
    # dark inlay: the band outside the inner ring and the big triangle round the core
    s = Sk(c, "Inlay field", offset="z_top - inlay_d", xf=placed)
    s.circle(["0 mm", "0 mm"], "r_out - edge_r_top - 0.2 mm")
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
    s = Sk(c, "Inner ring", offset="z_top - flex_d", xf=placed)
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
    s = Sk(c, "Rails", offset="z_top - groove_d", xf=placed)
    for sx in ("", "-"):
        for sy in ("", "-"):
            pill(s, f"{sx}(({x0} + {x1})/2)", f"{sy}tron_rail_y", f"({x1} - {x0} + tron_rail_w)", "tron_rail_w")
    s.finish()
    c.append(ext("Rails", "groove_d + 1 mm", "join", ["Tron grooves"]))
    # dark inlay: everything inside the glowing rim, less the bright ticks and the rims round the holes
    s = Sk(c, "Inlay field", offset="z_top - inlay_d", xf=placed)
    s.circle(["0 mm", "0 mm"], "tron_rim_in")
    s.finish()
    c.append(ext("Inlay field", "inlay_d", "new", body_name="Lid inlay"))
    s = Sk(c, "Ticks", offset="z_top - inlay_d - 0.5 mm", xf=placed)
    for sx in ("", "-"):
        for sy in ("", "-"):
            pill(s, f"{sx}(({x1} + {x2})/2)", f"{sy}tron_rail_y", f"({x2} - {x1} + tron_tick_w)", "tron_tick_w")
    s.finish()
    c.append(ext("Ticks", "inlay_d + 1 mm", "cut", ["Lid inlay"]))
    s = Sk(c, "Hole rims", offset="z_top - inlay_d - 1 mm", xf=placed)
    s.circle(["mic_x", "mic_y"], "tron_hole_rim")
    vpill(s, "led_x", "led_y0", "led_y1", "tron_hole_rim")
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
    a pocket with a small click bump. The rings print upside down (front face on the bed)."""
    c = []
    RINGS = ["Pendant ring", "Wrist ring"]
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
    e = [[(R_OUT + 1.0) * math.cos(math.radians(a)), (R_OUT + 1.0) * math.sin(math.radians(a)), 6.8] for a in LUGS]
    c.append(cmd("solid.chamfer", edges=e, distance="lug_p - 0.15 mm", tangent_chain=False, body="Base",
                 name="Lug undersides (45 deg)"))
    # the two rings: a band round the case side with small chamfers on all four edges
    for name in RINGS:
        s = Sk(c, f"{name} profile", plane="XZ")
        k = "0.4 mm"
        p = [["ring_ri + " + k, "-ring_z0"], ["ring_ro - " + k, "-ring_z0"], ["ring_ro", f"-(ring_z0 + {k})"],
             ["ring_ro", f"-(ring_z1 - {k})"], ["ring_ro - " + k, "-ring_z1"], ["ring_ri + " + k, "-ring_z1"],
             ["ring_ri", f"-(ring_z1 - {k})"], ["ring_ri", f"-(ring_z0 + {k})"]]
        for a, b in zip(p, p[1:] + p[:1]):
            s.line(a, b)
        s.finish()
        c.append(cmd("solid.revolve", axis="Z", angle="360 deg", operation="new", name=name, body_name=name))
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
    # bayonet pockets, cut into both rings: the lug turns in them. Their floor follows the lug's
    # 45 degree underside 0.15 mm below it, so with the ring printed upside down it is a 45 degree
    # overhang, and the flat roof becomes a floor
    r0, r1 = "ring_ri - 0.5 mm", "ring_ri + lug_p + 0.2 mm"
    half = math.degrees(2.3 / RING_RI)                        # lug half width + 0.3 mm clearance
    zf, zr = "lug_z0 - 0.15 mm", "lug_z1 + 0.15 mm"
    for i, a in enumerate(LUGS):
        s = Sk(c, f"Bayonet pocket {i + 1} profile", plane="XZ")
        p = [[r0, f"-({zf})"], ["r_out + 0.3 mm", f"-({zf})"],
             [r1, f"-({zf} + ring_fit + lug_p - 0.1 mm)"], [r1, f"-({zr})"], [r0, f"-({zr})"]]
        for u, v in zip(p, p[1:] + p[:1]):
            s.line(u, v)
        s.finish()
        tool = f"Bayonet pocket {i + 1}"
        c.append(cmd("solid.revolve", axis="Z", angle=f"{TURN + 2 * half:.4f} deg", operation="new", name=tool,
                     body_name=tool))
        c.append(cmd("solid.move", bodies=[tool], axis=[0, 0, 1], angle=f"{a - half:.4f} deg", origin=[0, 0, 0],
                     translate=["0 mm", "0 mm", "0 mm"], name=f"{tool} turned"))
        c.append(combine(f"{tool} (pendant)", "Pendant ring", [tool], keep=True))
        c.append(combine(f"{tool} (wrist)", "Wrist ring", [tool]))
    # the way in, from the ring's front face down to the pocket
    s = Sk(c, "Bayonet entries", offset=zf)
    for a in LUGS:
        sector(s, r0, r1, a + TURN - half, a + TURN + half)
    s.finish()
    c.append(ext("Bayonet entries", "ring_z1 - lug_z0 + 1 mm", "cut", RINGS))
    # click: a bump on each pocket roof, `click` into the lug's path, that the lug rides over just
    # before it locks (it prints standing up, as the ring is printed upside down)
    for name in RINGS:
        for i, a in enumerate(LUGS):
            ca, sa = math.cos(math.radians(a + 7)), math.sin(math.radians(a + 7))
            c.append(cmd("solid.sphere", radius="0.4 mm", operation="join", targets=[name],
                         center=[f"(ring_ri + 0.5 mm)*{ca:.6f}", f"(ring_ri + 0.5 mm)*{sa:.6f}",
                                 "lug_z1 + 0.4 mm - click"], name=f"{name} click {i + 1}"))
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
    face = stage_reactor() if FACE == "reactor" else stage_tron()
    stages = [("01_params", stage_params()), ("02_base_shell", stage_base_shell()), ("03_inside", stage_inside()),
              ("04_cover", stage_cover()), ("05_lid", stage_lid()),
              *([("05b_pod", stage_pod())] if POD else []),
              ("06_place", stage_place(["Base", "Lid", "Speaker cover"] + (["Pendant ring", "Wrist ring"] if POD else []))),
              ("07_face", face)]
    for name, cmds in stages:
        with open(os.path.join(OUT, name + ".json"), "w") as f:
            json.dump(cmds, f, indent=1)
        print(f"{name}: {len(cmds)} commands")


if __name__ == "__main__":
    main()
