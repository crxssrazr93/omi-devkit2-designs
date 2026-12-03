"""Rectangle enclosure as a parametric SolidCraft design (generator).

    python3 tools/solidcraft/rect_build.py [502030|502040]

Writes one SolidCraft command script per build stage (JSON, as `solidcraft-cli run`
and the MCP `batch` tool take them) into rectangle/solidcraft/build (502030, the
default) or rectangle_502040/solidcraft/build. Run the stages in order on an empty
design. They rebuild rectangle/omi_rect.py with a real feature history: sketches whose
points are expressions of named parameters, extrudes, chamfers, fillets, patterns.
Everything is built in the script's own coordinates and turned and moved into the
published STEP files' coordinates by the last stage (Place).

The web faceplate is the one part drawn for one battery size: its threads are clipped
to the lid in this generator, so a design built for 502030 keeps a 502030 web when
bat_l is changed. Build the other size with its own run. Not tested on hardware.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BATTERY = sys.argv[1] if len(sys.argv) > 1 else "502030"
BAT_L = {"502030": 30.5, "502040": 40.5}[BATTERY]
EXTRA_L = BAT_L - 30.5
OUT = os.path.join(ROOT, "rectangle" if BATTERY == "502030" else "rectangle_" + BATTERY, "solidcraft", "build")


def mm(v):
    return f"{v:g} mm"


def plus(name, d):
    """'name + d mm' with a clean sign."""
    if abs(d) < 1e-9:
        return name
    return f"{name} + {d:.5f} mm" if d > 0 else f"{name} - {-d:.5f} mm"


def cmd(c, **p):
    return {"command": c, "params": p}


class Sk:
    """Counts the ids a sketch hands out (l1, a1, c1...), per kind."""

    def __init__(self, cmds, name, plane="XY", offset=None):
        self.c, self.n = cmds, {"l": 0, "a": 0, "c": 0}
        p = {"plane": plane, "name": name}
        if offset is not None:
            p["offset"] = offset
        cmds.append(cmd("sketch.create", **p))

    def line(self, p, q):
        self.c.append(cmd("sketch.line", points=[p, q]))
        self.n["l"] += 1
        return f"l{self.n['l']}"

    def arc(self, center, start, end, cw=False):
        p = {"center": center, "start": start, "end": end}
        if cw:
            p["clockwise"] = True
        self.c.append(cmd("sketch.arc.center_point", **p))
        self.n["a"] += 1
        return f"a{self.n['a']}"

    def circle(self, center, r):
        self.c.append(cmd("sketch.circle.center", center=center, radius=r))
        self.n["c"] += 1
        return f"c{self.n['c']}"

    def spline(self, pts):
        self.c.append(cmd("sketch.spline.control_point", points=pts))

    def finish(self):
        self.c.append(cmd("sketch.solve"))
        self.c.append(cmd("sketch.finish"))


def rrect(s, o):
    """Inner cavity outline grown by the expression o, corner radius in_r + o."""
    x0, x1 = f"(in_x0 - ({o}))", f"(in_x1 + ({o}))"
    y0, y1 = f"(in_y0 - ({o}))", f"(in_y1 + ({o}))"
    r = f"(in_r + ({o}))"
    l1 = s.line([f"{x0} + {r}", y0], [f"{x1} - {r}", y0])
    l2 = s.line([x1, f"{y0} + {r}"], [x1, f"{y1} - {r}"])
    l3 = s.line([f"{x1} - {r}", y1], [f"{x0} + {r}", y1])
    l4 = s.line([x0, f"{y1} - {r}"], [x0, f"{y0} + {r}"])
    s.arc([f"{x1} - {r}", f"{y0} + {r}"], f"{l1}.end", f"{l2}.start")
    s.arc([f"{x1} - {r}", f"{y1} - {r}"], f"{l2}.end", f"{l3}.start")
    s.arc([f"{x0} + {r}", f"{y1} - {r}"], f"{l3}.end", f"{l4}.start")
    s.arc([f"{x0} + {r}", f"{y0} + {r}"], f"{l4}.end", f"{l1}.start")


def pill(s, cx, cy, length, height):
    """Stadium, long axis along sketch x, centre (cx, cy) in sketch coordinates."""
    r, h = f"(({height})/2)", f"(({length})/2 - ({height})/2)"
    l1 = s.line([f"{cx} - {h}", f"{cy} + {r}"], [f"{cx} + {h}", f"{cy} + {r}"])
    l2 = s.line([f"{cx} + {h}", f"{cy} - {r}"], [f"{cx} - {h}", f"{cy} - {r}"])
    s.arc([f"{cx} + {h}", cy], f"{l1}.end", f"{l2}.start", cw=True)
    s.arc([f"{cx} - {h}", cy], f"{l2}.end", f"{l1}.start", cw=True)


def box(name, size, center, op, targets=None, body_name=None):
    p = {"length": size[0], "width": size[1], "height": size[2], "center": center, "operation": op, "name": name}
    if targets:
        p["targets"] = targets
    if body_name:
        p["body_name"] = body_name
    return cmd("solid.box", **p)


# ------------------------------------------------------------ parameters
PARAMS = [
    # vertical stack (triangle v2 numbers)
    ("floor_t", "0.8 mm"), ("wire_gap", "1 mm"), ("z_board", "floor_t + wire_gap"), ("ceil_z", "z_board + 4.6 mm"),
    ("lid_skin", "1 mm"), ("z_top", "ceil_z + lid_skin"),
    ("tongue_t", "0.9 mm"), ("rim_t", "0.95 mm"), ("rim_h", "1.5 mm"), ("fit_hi", "0.1 mm"),
    ("fit", "0.1 mm"),                     # lid fit: 0.10 high tolerance, 0.25 low tolerance
    ("wall_top", "ceil_z - rim_h"), ("tongue_top", "ceil_z - 0.2 mm"),
    # plan
    ("bat_l", mm(BAT_L)),                  # 502030 (30.5) or 502040 (40.5) with its protection board
    ("in_x0", "-27.2 mm"), ("in_x1", "9.4 mm"), ("in_y0", "-56 mm - (bat_l - 30.5 mm)"), ("in_y1", "0.4 mm"),
    ("in_r", "1.5 mm"), ("er_top", "1.8 mm"),
    ("board_top_y", "0 mm"), ("board_bot_y", "-21 mm"),
    ("xiao_x0", "-8.89 mm"), ("xiao_x1", "8.89 mm"), ("bff_x0", "-26.77 mm"), ("bff_x1", "-8.99 mm"),
    ("bat_cx", "-1.1 mm"), ("bat_cy", "-37 mm - (bat_l - 30.5 mm)/2"),
    # lanyard tab (shared by every design)
    ("tab_w", "10 mm"), ("tab_reach", "6.5 mm"), ("tab_t", "3 mm"), ("tab_slot_l", "5.5 mm"),
    ("tab_slot_h", "2.6 mm"), ("tab_slot_off", "1.7 mm"), ("tab_edge_r", "0.5 mm"),
    # speaker chamber and grille
    ("spk_l", "16 mm"), ("spk_w", "9 mm"), ("spk_t", "3 mm"), ("spk_cx", "-19.3 mm"),
    ("spk_cy", "-46.7 mm - (bat_l - 30.5 mm)"), ("spk_wall", "1 mm"), ("spk_pit", "1 mm"), ("spk_back", "0.8 mm"),
    ("spk_ledge_z", "floor_t + spk_pit"), ("spk_box_top", "spk_ledge_z + spk_t + spk_back"),
    ("grille_l", "7.4 mm"), ("grille_h", "2.4 mm"), ("grille_zc", "3.4 mm"), ("grille_d", "0.8 mm"),
    ("grille_recess", "0.3 mm"), ("plenum_t", "1 mm"),
    # openings and XIAO features
    ("usb_w", "9.6 mm"), ("usb_h", "3.9 mm"),
    ("mic_x", "4.6 mm"), ("mic_y", "board_bot_y + 1.55 mm"),
    ("led_x", "5.7 mm"), ("led_y0", "-2.84 mm"), ("led_y1", "-0.68 mm"),
    ("reset_x", "-5.72 mm"), ("reset_y", "-1.92 mm"),
    ("btn_x", "-5.4 mm"), ("btn_y", "-12 mm"),
    ("hole_d", "1.5 mm"), ("reset_hole_d", "1.2 mm"), ("flex_r", "4.2 mm"),
    ("snap_r", "0.6 mm"), ("snap_proud", "0.3 mm"),
    # case wall and bottom edge round
    ("wall", "tongue_t + fit_hi + rim_t"), ("er", "2 mm"),
    # microSD door: slot in the base and the drawer itself
    ("door_y0", "-36.3 mm"), ("door_y1", "-22.1 mm"), ("door_x1", "-12.6 mm"),
    ("rail_w", "1 mm"), ("rail_top", "2.2 mm"), ("groove_top", "1.4 mm"), ("slot_h", "1.45 mm"),
    ("c", "0.15 mm"), ("F", "0.5 mm"),                     # door clearance, flange width
    ("W", "door_y1 - door_y0"), ("L", "door_x1 - c - in_x0"), ("pt", "floor_t + 0.05 mm"),
    ("top", "groove_top - 0.1 mm"), ("dr", "0.45 mm"), ("proud", "0.2 mm"),
    ("grip_w", "0.5 mm"), ("grip_d", "0.3 mm"), ("grip_pitch", "1.2 mm"),
    # web faceplate
    ("groove_w", "0.6 mm"), ("groove_d", "0.4 mm"), ("web_hole_r", "1.9 mm"),
]


def stage_params():
    c = [cmd("parameters.add", name=n, expression=e) for n, e in PARAMS]
    c.append(cmd("parameters.add", name="grip_n", expression="5", unit=""))
    return c


def stage_door():
    """The drawer, drawn in its own frame (x from the wall's inner face, y from the slot
    centre) and moved into the case."""
    c = []
    s = Sk(c, "Side profile", plane="XZ")
    c.append(cmd("sketch.line", points=[["er - wall - sqrt(er^2 - (er - top)^2)", "-top"], ["L", "-top"],
                                        ["L", "-pt"], [0, "-pt"], [0, 0], ["2*er - wall - er*sqrt(2)", 0],
                                        ["er - wall - er/sqrt(2)", "-(er - er/sqrt(2))"]]))
    c.append(cmd("sketch.arc.center_point", center=["er - wall", "-er"], start="l6.end", end="l1.start"))
    s.finish()
    c.append(cmd("solid.extrude", distance="W + 2*F", direction="symmetric", name="Flanges and end",
                 body_name="SD door"))
    c.append(box("Plate", ["L", "W - 2*c", "pt"], ["L/2", 0, "pt/2"], "join", ["SD door"]))
    s = Sk(c, "Bump profile", plane="XZ", offset="W/2 + F/2")
    c.append(cmd("sketch.line", points=[["L + c - 2 mm", "-(top + proud)"], ["L + c - 2 mm", "-(top - 0.05 mm)"],
                                        ["L + c - 2 mm + sqrt(dr^2 - (proud - dr + 0.05 mm)^2)",
                                         "-(top - 0.05 mm)"]]))
    c.append(cmd("sketch.arc.center_point", center=["L + c - 2 mm", "-(top + proud - dr)"], start="l2.end",
                 end="l1.start", clockwise=True))
    s.finish()
    c.append(cmd("solid.revolve", axis="l1", angle="360 deg", operation="join", targets=["SD door"],
                 name="Detent bump"))
    c.append(cmd("solid.mirror", features=["Detent bump"], plane="XZ", combine=True, name="Detent bump mirror"))
    c.append(box("Grip groove", ["grip_w", "W - 2*c - 2 mm", "grip_d + 0.2 mm"],
                 ["2.5 mm - wall + grip_w/2", 0, "(grip_d - 0.2 mm)/2"], "cut", ["SD door"]))
    c.append(cmd("solid.pattern.rectangular", features=["Grip groove"], dir1=[1, 0, 0], count1="grip_n",
                 spacing1="grip_pitch", name="Grip grooves"))
    c.append(cmd("solid.move", bodies=["SD door"], axis=[0, 0, 1], angle="0 deg", origin=[0, 0, 0],
                 translate=["in_x0", "(door_y0 + door_y1)/2", "0 mm"], name="Door in case position"))
    return c


def stage_base_shell():
    c = []
    s = Sk(c, "Base outline")
    rrect(s, "wall")
    s.finish()
    c.append(cmd("solid.extrude", distance="wall_top", name="Base wall", body_name="Base"))
    # teardrop bottom edge: a 45 degree chamfer whose upper edge is rounded with r = er
    x_out = -27.2 - 1.95
    c.append(cmd("solid.chamfer", edges=[[x_out, -27.8, 0]], distance="er*(2 - sqrt(2))", body="Base",
                 name="Bottom edge chamfer"))
    c.append(cmd("solid.fillet", edges=[[x_out, -27.8, 2 * (2 - math.sqrt(2))]], radius="er", body="Base",
                 name="Bottom edge round"))
    s = Sk(c, "Tongue outline")
    rrect(s, "tongue_t")
    s.finish()
    c.append(cmd("solid.extrude", distance="tongue_top", operation="join", targets=["Base"], name="Tongue"))
    s = Sk(c, "Cavity outline", offset="floor_t")
    rrect(s, "0 mm")
    s.finish()
    c.append(cmd("solid.extrude", distance="tongue_top - floor_t + 1 mm", operation="cut", targets=["Base"],
                 name="Cavity"))
    return c


def stage_tab():
    c = []
    lx, yw = "((in_x0 + in_x1)/2)", "(in_y0 - wall)"
    yc = f"({yw} - (tab_reach - tab_w/2))"
    s = Sk(c, "Tab outline")
    l1 = s.line([f"{lx} - tab_w/2", "in_y0"], [f"{lx} - tab_w/2", yc])
    l2 = s.line([f"{lx} + tab_w/2", yc], [f"{lx} + tab_w/2", "in_y0"])
    l3 = s.line([f"{lx} + tab_w/2", "in_y0"], [f"{lx} - tab_w/2", "in_y0"])
    s.arc([lx, yc], f"{l1}.end", f"{l2}.start")
    pill(s, lx, f"({yc} - tab_slot_off)", "tab_slot_l", "tab_slot_h")
    s.finish()
    c.append(cmd("solid.extrude", distance="tab_t", operation="new", name="Tab", body_name="Tab"))
    # rounded top edges: the outline (sides and round end) and the cord slot
    c.append(cmd("solid.fillet", edges=[[-13.9, -57.725 - EXTRA_L, 3.0], [-8.9, -62.45 - EXTRA_L, 3.0]], radius="tab_edge_r",
                 body="Tab", name="Tab edges"))
    c.append(cmd("solid.combine", target="Base", tools=["Tab"], operation="join", name="Tab joined"))
    return c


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


def stage_inside():
    c = []
    B = ["Base"]
    h = "(wire_gap - 0.3 mm)"
    for ry in ("board_top_y - 0.6 mm", "board_bot_y + 0.6 mm"):
        tag = "USB end" if "top" in ry else "far end"
        c.append(box(f"BFF rail ({tag})", ["bff_x1 - bff_x0 - 2 mm", "1 mm", h],
                     ["(bff_x0 + bff_x1)/2", ry, f"floor_t + {h}/2"], "join", B))
        if tag == "USB end":
            c.append(box(f"XIAO rail ({tag})", ["xiao_x1 - xiao_x0 - 6 mm", "1 mm", h],
                         ["(xiao_x0 + xiao_x1)/2", ry, f"floor_t + {h}/2"], "join", B))
        else:
            # a gap from x -0.3 to 2.5 mm lets the battery leads into the wire guide under the XIAO
            # (tools/wire_guide); the two pieces still carry the board's far end
            for part, (a, b) in (("a", ("xiao_x0 + 3 mm", "-0.3 mm")), ("b", ("2.5 mm", "xiao_x1 - 3 mm"))):
                c.append(box(f"XIAO rail ({tag}, {part})", [f"({b}) - ({a})", "1 mm", h],
                             [f"(({a}) + ({b}))/2", ry, f"floor_t + {h}/2"], "join", B))
    # grooves in the floor for the battery leads (tools/wire_guide/paths.py): down through the rail gap,
    # under the wire guide and the other wires, to the pocket under the XIAO's BAT pads. Fixed to the
    # boards (the same for both battery sizes); 0.25 mm of floor stays under them
    gz0, gw = "0.25 mm", "0.8 mm"
    for tag, gx, gy in (("BAT-", 1.7, -8.306), ("BAT+", 0.5, -10.211)):
        c.append(box(f"Battery lead groove ({tag}, along)", [gw, f"{21.2 + gy + 0.4:.3f} mm", f"floor_t - {gz0} + 0.01 mm"],
                     [f"{gx} mm", f"{(gy + 0.4 - 21.2) / 2:.3f} mm", f"({gz0} + floor_t + 0.01 mm)/2"], "cut", B))
        c.append(box(f"Battery lead groove ({tag}, across)", [f"{gx + 2.0 + 0.4:.3f} mm", gw, f"floor_t - {gz0} + 0.01 mm"],
                     [f"{(gx + 0.4 - 2.0) / 2:.3f} mm", f"{gy} mm", f"({gz0} + floor_t + 0.01 mm)/2"], "cut", B))
        c.append(box(f"Battery lead groove ({tag}, bend)", ["1.6 mm", "1.6 mm", f"floor_t - {gz0} + 0.01 mm"],   # room for the bend
                     [f"{gx - 0.4:.3f} mm", f"{gy - 0.4:.3f} mm", f"({gz0} + floor_t + 0.01 mm)/2"], "cut", B))
    c.append(box("Battery rib (lane side)", ["0.8 mm", "14 mm", "1 mm"],
                 ["bat_cx - 10.8 mm", "bat_cy + 6 mm", "floor_t + 0.5 mm"], "join", B))
    c.append(box("Battery rib (far end)", ["14 mm", "0.8 mm", "1 mm"],
                 ["bat_cx", "bat_cy - bat_l/2 - 0.7 mm", "floor_t + 0.5 mm"], "join", B))
    # speaker chamber: box, speaker pocket on a ledge, pit under it
    sw, sl = "(spk_w + 0.4 mm + 2*spk_wall)", "(spk_l + 0.4 mm + 2*spk_wall)"
    c.append(box("Speaker box", [sw, sl, "spk_box_top - floor_t"],
                 ["spk_cx", "spk_cy", "(floor_t + spk_box_top)/2"], "join", B))
    ph = "(spk_box_top - spk_ledge_z + 1 mm)"
    c.append(box("Speaker pocket", ["spk_w + 0.4 mm", "spk_l + 0.4 mm", ph],
                 ["spk_cx", "spk_cy", f"spk_ledge_z + {ph}/2"], "cut", B))
    c.append(box("Speaker pit", ["spk_w - 1.6 mm", "spk_l - 1.6 mm", "spk_pit"],
                 ["spk_cx", "spk_cy", "floor_t + spk_pit/2"], "cut", B))
    # grille: pill recess in the end wall, hex holes, air pocket in the wall, channel to the pit
    s = Sk(c, "Grille recess", plane="XZ", offset="in_y0 - wall")
    pill(s, "spk_cx", "(-grille_zc)", "grille_l", "grille_h")
    s.finish()
    c.append(cmd("solid.extrude", distance="grille_recess", operation="cut", targets=B, name="Grille recess"))
    ypk = "(in_y0 - plenum_t - 0.05 mm)"
    s = Sk(c, "Grille holes", plane="XZ", offset=f"{ypk} + 0.3 mm")
    for u, v in grille_points(7.4, 2.4, 0.8, 1.2, 0.25):
        s.circle([plus("spk_cx", u), f"-({plus('grille_zc', v)})"], "grille_d/2")
    s.finish()
    c.append(cmd("solid.extrude", distance="2 mm", direction="negative", operation="cut", targets=B,
                 name="Grille holes"))
    pk_h = "(grille_zc + grille_h/2 - 0.2 mm - floor_t - 0.4 mm)"
    c.append(box("Grille air pocket", ["grille_l - 0.6 mm", "plenum_t", pk_h],
                 ["spk_cx", f"{ypk} + plenum_t/2", f"floor_t + 0.4 mm + {pk_h}/2"], "cut", B))
    c.append(box("Grille channel", ["spk_w - 1.6 mm", "4 mm", "spk_pit"],
                 ["spk_cx", f"{ypk} + plenum_t/2 + 2 mm", "floor_t + spk_pit/2"], "cut", B))
    c.append(box("Speaker wire notch", ["3 mm", "1.6 mm", "1 mm"],
                 [f"spk_cx + {sw}/2 - 0.5 mm", "spk_cy + 4 mm", "spk_box_top - 0.5 mm"], "cut", B))
    # snap bumps on the tongue (long sides, either side of the middle)
    zc = "((wall_top + tongue_top)/2)"
    rr = "(tongue_t - snap_r + snap_proud)"
    for i, (x, dy) in enumerate(((f"in_x0 - {rr}", "- 10 mm"), (f"in_x0 - {rr}", "+ 10 mm"),
                                 (f"in_x1 + {rr}", "- 10 mm"), (f"in_x1 + {rr}", "+ 10 mm"))):
        c.append(cmd("solid.sphere", radius="snap_r", center=[x, f"(in_y0 + in_y1)/2 {dy}", zc],
                     operation="join", targets=B, name=f"Snap bump {i + 1}"))
    # USB-C opening
    s = Sk(c, "USB opening", plane="XZ", offset="in_y1 - 2 mm")
    pill(s, "0 mm", "(-(z_board + 0.9 mm + 1.65 mm))", "usb_w", "usb_h")
    s.finish()
    c.append(cmd("solid.extrude", distance="8 mm", operation="cut", targets=B, name="USB opening"))
    return c


def stage_door_slot():
    c = []
    B = ["Base"]
    rh = "(rail_top - floor_t)"
    rl = "(door_x1 + 0.6 mm - in_x0)"
    for tag, y in (("near", "door_y0 - rail_w/2"), ("far", "door_y1 + rail_w/2")):
        c.append(box(f"Door rail ({tag})", [rl, "rail_w", rh], [f"in_x0 + {rl}/2", y, f"floor_t + {rh}/2"], "join", B))
    x0 = "(in_x0 - wall)"
    c.append(box("Door opening in the floor", [f"door_x1 - {x0} + 1 mm", "door_y1 - door_y0", "floor_t + 1 mm"],
                 [f"({x0} - 1 mm + door_x1)/2", "(door_y0 + door_y1)/2", "(floor_t - 1 mm)/2"], "cut", B))
    c.append(box("Door wall slot", ["wall + 1.01 mm", "door_y1 - door_y0 + 2*(F + c)", "slot_h + 1 mm"],
                 [f"({x0} - 1 mm + in_x0 + 0.01 mm)/2", "(door_y0 + door_y1)/2", "(slot_h - 1 mm)/2"], "cut", B))
    gl = "(door_x1 - in_x0 + 0.01 mm)"
    for tag, y in (("near", "door_y0 - (F + c)/2"), ("far", "door_y1 + (F + c)/2")):
        c.append(box(f"Door groove ({tag})", [gl, "F + c", "groove_top - floor_t"],
                     [f"in_x0 - 0.01 mm + {gl}/2", y, "(floor_t + groove_top)/2"], "cut", B))
        c.append(cmd("solid.sphere", radius="dr + 0.05 mm", center=["door_x1 - 2 mm", y, "groove_top"],
                     operation="cut", targets=B, name=f"Door detent dimple ({tag})"))
    return c


def stage_cover():
    sw, sl = "(spk_w + 0.4 mm + 2*spk_wall)", "(spk_l + 0.4 mm + 2*spk_wall)"
    h = "(ceil_z - spk_box_top - 0.1 mm)"
    return [box("Speaker seal plate", [sw, sl, h], ["spk_cx", "spk_cy", f"spk_box_top + {h}/2"], "new",
                body_name="Speaker cover")]


def stage_lid():
    c = []
    L = ["Lid"]
    s = Sk(c, "Lid outline", offset="wall_top")
    rrect(s, "wall")
    s.finish()
    c.append(cmd("solid.extrude", distance="z_top - wall_top", operation="new", name="Lid shell", body_name="Lid"))
    x_out = -27.2 - 1.95
    c.append(cmd("solid.chamfer", edges=[[x_out, -27.8, 7.4]], distance="er_top*(2 - sqrt(2))", body="Lid",
                 name="Top edge chamfer"))
    c.append(cmd("solid.fillet", edges=[[x_out, -27.8, 7.4 - 1.8 * (2 - math.sqrt(2))]], radius="er_top",
                 body="Lid", name="Top edge round"))
    s = Sk(c, "Lid pocket outline", offset="wall_top")
    rrect(s, "tongue_t + fit")
    s.finish()
    c.append(cmd("solid.extrude", distance="ceil_z - wall_top", operation="cut", targets=L, name="Lid pocket"))
    # light pipe bosses under the mic and reset holes, then the holes through the skin
    for tag, x, y, ro, ri, h in (("Mic", "mic_x", "mic_y", "hole_d/2 + 0.8 mm", "hole_d/2", "1.2 mm"),
                                 ("Reset", "reset_x", "reset_y", "reset_hole_d/2 + 0.5 mm", "reset_hole_d/2", "1 mm")):
        s = Sk(c, f"{tag} boss", offset=f"ceil_z - {h}")
        s.circle([x, y], ro)
        s.circle([x, y], ri)
        s.finish()
        c.append(cmd("solid.extrude", distance=h, operation="join", targets=L, name=f"{tag} boss"))
    for tag, x, y, d in (("Mic", "mic_x", "mic_y", "hole_d"), ("LED 1", "led_x", "led_y0", "hole_d"),
                         ("LED 2", "led_x", "led_y1", "hole_d"), ("Reset", "reset_x", "reset_y", "reset_hole_d")):
        c.append(cmd("solid.cylinder", diameter=d, height="z_top + 1 mm", base=[x, y, "0 mm"], operation="cut",
                     targets=L, name=f"{tag} hole"))
    c.append(cmd("solid.extrude", sketch="USB opening", distance="8 mm", operation="cut", targets=L,
                 name="USB opening (lid)"))
    s = Sk(c, "Button flex ring", offset="z_top")
    s.circle(["btn_x", "btn_y"], "flex_r + 0.6 mm")
    s.circle(["btn_x", "btn_y"], "flex_r")
    s.finish()
    c.append(cmd("solid.extrude", distance="0.5 mm", direction="negative", operation="cut", targets=L,
                 name="Button flex ring"))
    zc = "((wall_top + tongue_top)/2)"
    s = Sk(c, "Snap groove", offset=f"{zc} - snap_r")
    rrect(s, "tongue_t + fit + 0.35 mm")
    rrect(s, "tongue_t + fit - 0.01 mm")
    s.finish()
    c.append(cmd("solid.extrude", distance="2*snap_r", operation="cut", targets=L, name="Snap groove"))
    c.append(box("Pry notch", ["5 mm", "3 mm", "0.7 mm"], ["in_x0 - wall", "(in_y0 + in_y1)/2", "wall_top + 0.35 mm"],
                 "cut", L))
    return c


# ------------------------------------------------------------ web faceplate
WEB_SPOKES = 16
WEB_RINGS = (7.6, 10.2, 13.4, 17.4, 22.3, 28.3, 35.6, 44.5, 55.0)
WEB_SAG = 0.14
BTN = (-5.4, -12.0)
FRAME = (-27.2 + 0.45, 9.4 - 0.45, -56.0 - EXTRA_L + 0.45, 0.4 - 0.45, 1.5 - 0.45)   # cavity grown by wall - er_top - 0.6
LEDS = ((5.7, -2.84), (5.7, -0.68))
KEEP = ((4.6, -19.45), (-5.72, -1.92))     # mic, reset: ring grooves the lines end in
HOLE_R = 1.9


def inside(x, y):
    x0, x1, y0, y1, r = FRAME
    dx, dy = max(x0 + r - x, 0, x - (x1 - r)), max(y0 + r - y, 0, y - (y1 - r))
    if x < x0 or x > x1 or y < y0 or y > y1 or math.hypot(dx, dy) > r:
        return False
    (lx, ly0), (_, ly1) = LEDS
    if math.hypot(x - lx, max(ly0 - y, 0, y - ly1)) < HOLE_R:
        return False
    return all(math.hypot(x - kx, y - ky) >= HOLE_R for kx, ky in KEEP)


def clip(f, n=600):
    """Parameter intervals of t in [0, 1] where f(t) lies in the web region."""
    ts = [i / n for i in range(n + 1)]
    ins = [inside(*f(t)) for t in ts]
    out, start = [], None

    def edge(a, b):           # inside at a, outside at b (or the reverse)
        ia = inside(*f(a))
        for _ in range(60):
            m = (a + b) / 2
            if inside(*f(m)) == ia:
                a = m
            else:
                b = m
        return (a + b) / 2
    for i, t in enumerate(ts):
        if ins[i] and start is None:
            start = 0.0 if i == 0 else edge(ts[i - 1], t)
        if not ins[i] and start is not None:
            out.append((start, edge(ts[i - 1], t)))
            start = None
    if start is not None:
        out.append((start, 1.0))
    return out


def web_curves():
    """Clipped spokes (lines) and threads (quadratic Beziers as cubic control points), in case coordinates."""
    cx, cy = BTN
    at = lambda a, r: (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
    angs = [i * 360 / WEB_SPOKES + 360 / WEB_SPOKES / 2 for i in range(WEB_SPOKES)]
    lines, beziers = [], []
    for a in angs:
        p, q = at(a, 4.2 + 0.3), at(a, 80)
        f = lambda t, p=p, q=q: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        for t0, t1 in clip(f, 4000):
            a0, a1 = f(t0), f(t1)
            if math.dist(a0, a1) > 0.3:
                lines.append((a0, a1))
    for ring, r in enumerate(WEB_RINGS):
        for a0, a1 in zip(angs, angs[1:] + angs[:1]):
            p, q = at(a0, r), at(a1, r)
            depth = WEB_SAG * math.dist(p, q)
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            dx, dy = cx - mx, cy - my
            L = math.hypot(dx, dy)
            C = (mx + dx / L * depth * 2, my + dy / L * depth * 2)

            def bz(t, p=p, q=q, C=C):
                return ((1 - t) ** 2 * p[0] + 2 * t * (1 - t) * C[0] + t * t * q[0],
                        (1 - t) ** 2 * p[1] + 2 * t * (1 - t) * C[1] + t * t * q[1])

            def blossom(u, v, p=p, q=q, C=C):
                w0, w1, w2 = (1 - u) * (1 - v), (1 - u) * v + u * (1 - v), u * v
                return (w0 * p[0] + w1 * C[0] + w2 * q[0], w0 * p[1] + w1 * C[1] + w2 * q[1])
            for t0, t1 in clip(bz, 2000):
                P0, P2, C1 = bz(t0), bz(t1), blossom(t0, t1)
                if math.dist(P0, P2) < 0.3:
                    continue
                k = 2 / 3
                beziers.append((ring, (P0, (P0[0] + k * (C1[0] - P0[0]), P0[1] + k * (C1[1] - P0[1])),
                                       (P2[0] + k * (C1[0] - P2[0]), P2[1] + k * (C1[1] - P2[1])), P2)))
    return lines, beziers


def bezier_length(b, n=60):
    pts = []
    for i in range(n + 1):
        t = i / n
        w = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
        pts.append((sum(c * p[0] for c, p in zip(w, b)), sum(c * p[1] for c, p in zip(w, b))))
    return sum(math.dist(p, q) for p, q in zip(pts, pts[1:]))


def rel(pt):
    """A point that follows the button: [btn_x + dx, btn_y + dy]."""
    return [plus("btn_x", pt[0] - BTN[0]), plus("btn_y", pt[1] - BTN[1])]


def web_sketch(c):
    s = Sk(c, "Web", offset="z_top")
    lines, beziers = web_curves()
    for p, q in lines:
        s.line(rel(p), rel(q))
    for _, b in beziers:
        s.spline([rel(p) for p in b])
    # frame round the flat top, curving round the LED holes
    fo = "(wall - er_top - 0.6 mm)"
    x0, x1 = f"(in_x0 - {fo})", f"(in_x1 + {fo})"
    y0, y1 = f"(in_y0 - {fo})", f"(in_y1 + {fo})"
    r = f"(in_r + {fo})"
    dxn = f"sqrt(web_hole_r^2 - ({y1} - led_y1)^2)"
    l1 = s.line([f"{x0} + {r}", y0], [f"{x1} - {r}", y0])
    l2 = s.line([x1, f"{y0} + {r}"], [x1, f"{y1} - {r}"])
    l3 = s.line([f"{x1} - {r}", y1], [f"led_x + {dxn}", y1])
    l4 = s.line(["led_x + web_hole_r", "led_y1"], ["led_x + web_hole_r", "led_y0"])
    l5 = s.line(["led_x - web_hole_r", "led_y0"], ["led_x - web_hole_r", "led_y1"])
    l6 = s.line([f"led_x - {dxn}", y1], [f"{x0} + {r}", y1])
    l7 = s.line([x0, f"{y1} - {r}"], [x0, f"{y0} + {r}"])
    s.arc([f"{x1} - {r}", f"{y0} + {r}"], f"{l1}.end", f"{l2}.start")
    s.arc([f"{x1} - {r}", f"{y1} - {r}"], f"{l2}.end", f"{l3}.start")
    s.arc(["led_x", "led_y1"], f"{l3}.end", f"{l4}.start", cw=True)
    s.arc(["led_x", "led_y0"], f"{l4}.end", f"{l5}.start", cw=True)
    s.arc(["led_x", "led_y1"], f"{l5}.end", f"{l6}.start", cw=True)
    s.arc([f"{x0} + {r}", f"{y1} - {r}"], f"{l6}.end", f"{l7}.start")
    s.arc([f"{x0} + {r}", f"{y0} + {r}"], f"{l7}.end", f"{l1}.start")
    s.circle(["mic_x", "mic_y"], "web_hole_r")
    s.circle(["reset_x", "reset_y"], "web_hole_r")
    s.finish()
    return lines, beziers


def web_groups(lines, beziers):
    """Curve id groups for the groove cuts, with the groove volume each should remove
    (length x width x depth, before overlaps).

    SolidCraft 0.50 quirks found while building this: one thin extrude of every curve fails
    (SMLib status 1005), and a thin extrude joins curves that meet end to end into chains
    and can silently drop the end of a long chain (a whole ring lost two threads, still
    reporting success). Each thread cuts correctly on its own, so the threads are split
    into groups in which no two share an end point (a greedy colouring)."""
    n = len(lines)
    g = [("spokes", [f"l{i + 1}" for i in range(n)], sum(math.dist(p, q) for p, q in lines) * 0.24),
         ("frame and hole rings", [f"l{n + i + 1}" for i in range(7)] + [f"a{i + 1}" for i in range(7)] + ["c1", "c2"],
          None)]
    ends = [(b[0], b[3]) for _, b in beziers]
    touch = lambda i, j: any(math.dist(p, q) < 1e-6 for p in ends[i] for q in ends[j])
    colour = []
    for i in range(len(beziers)):
        used = {colour[j] for j in range(i) if touch(i, j)}
        colour.append(min(k for k in range(len(beziers) + 1) if k not in used))
    for k in sorted(set(colour)):
        idx = [i for i in range(len(beziers)) if colour[i] == k]
        g.append((f"threads {k + 1}", [f"s{i + 1}" for i in idx],
                  sum(bezier_length(beziers[i][1]) for i in idx) * 0.24))
    return g


def stage_web():
    c = []
    lines, beziers = web_sketch(c)
    groups = web_groups(lines, beziers)
    thin = dict(sketch="Web", distance="groove_d", direction="negative", thin=True, thickness="groove_w",
                side="center")
    for tag, curves, _ in groups:
        c.append(cmd("solid.extrude", operation="cut", targets=["Lid"], curves=curves, name=f"Web {tag}", **thin))
    # the inlay starts from spokes and frame together (the spokes end in the frame, so it is
    # one body; spokes alone would be one body each), then the thread groups join it
    c.append(cmd("solid.extrude", operation="new", curves=groups[0][1] + groups[1][1],
                 name="Inlay spokes, frame and hole rings", body_name="Lid inlay", **thin))
    for tag, curves, _ in groups[2:]:
        c.append(cmd("solid.extrude", operation="join", targets=["Lid inlay"], curves=curves,
                     name=f"Inlay {tag}", **thin))
    return c, (len(lines), len(beziers), groups)


def stage_place():
    return [cmd("solid.move", bodies=["Base", "Lid", "Lid inlay", "Speaker cover", "SD door"], axis=[0, 0, 1],
                angle="180 deg", origin=[0, 0, 0],
                # FreeCAD's loose bounding box of the base put the published files 0.20598 mm off centre
                translate=["(in_x0 + in_x1)/2", "(in_y0 + in_y1)/2 - 0.20598 mm", "0 mm"],
                name="Place (lanyard tab +y, as the published STEP files)")]


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith(".json"):
            os.remove(os.path.join(OUT, f))
    web, n = stage_web()
    stages = [("01_params", stage_params()), ("02_door", stage_door()), ("03_base_shell", stage_base_shell()),
              ("04_tab", stage_tab()), ("05_inside", stage_inside()), ("06_door_slot", stage_door_slot()),
              ("07_cover", stage_cover()), ("08_lid", stage_lid()), ("09_web", web), ("10_place", stage_place())]
    for name, cmds in stages:
        with open(os.path.join(OUT, name + ".json"), "w") as f:
            json.dump(cmds, f, indent=1)
        print(f"{name}: {len(cmds)} commands")
    print(f"web: {n[0]} spokes, {n[1]} thread curves")
    for tag, ids, vol in n[2]:
        print(f"  {tag}: {len(ids)} curves" + (f", groove volume before overlaps {vol:.1f} mm3" if vol else ""))


if __name__ == "__main__":
    main()
