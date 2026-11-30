"""Preview images of every design, rendered with SolidCraft (FreeCAD is no longer used).

  python3 compare/previews.py scenes [design ...]    # build each design's preview scene (slow, about a minute each)
  python3 compare/previews.py views [design ...]     # render the views and put the sheets together

A scene is the design's own .sc (the print parts, exactly as the print files are made) with the
electronics (XIAO, Audio BFF, battery, speaker, microSD card, button) inserted from the design's
FreeCAD model, where they sit in the same coordinates. The scene is coloured (white case, black
inlay, boards in the makers' colours) and kept in SCENES. Each view is then one
`solidcraft-cli snapshot` of the scene with a short script on top (what to hide or move) and a
camera. It writes, per design:

  <design>/renders/views/NN_*.png and contact_sheet.png     (the 15 views, 18 for the pods)
  <design>/renders/angles/NN_*.png and contact_sheet_angles.png  (16 angles all round)
  compare/showcase/<name>_N_*.png and <name>_sheet.png       (the showcase set; again in
                                                             inverted/ with a black case and white inlay)
"""
import json
import math
import os
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "solidcraft"))
from export import flip_stl  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCENES = os.environ.get("PREVIEW_DIR", "/tmp/solidcraft-mcp-3456435-182087eb/previews")
SHOWCASE = os.path.join(ROOT, "compare", "showcase")

# design -> (.sc, FreeCAD model with the electronics, title, showcase file name)
DESIGNS = {
    "triangle": ("triangle/solidcraft/triangle.sc", "triangle/omi_triangle_plus.FCStd", "Triangle v2 plus", "triangle"),
    "triangle_tron": ("triangle_tron/solidcraft/triangle_tron.sc", "triangle_tron/omi_triangle_tron.FCStd",
                      "Triangle v2 plus, Tron Ares face", "triangle_tron"),
    "circle": ("circle/solidcraft/circle.sc", "circle/omi_circle.FCStd", "Circle", "circle"),
    "circle_tron": ("circle_tron/solidcraft/circle_tron.sc", "circle/omi_circle.FCStd", "Circle, Tron Legacy face",
                    "circle_tron"),
    "circle_pod": ("circle_pod/solidcraft/circle_pod.sc", "circle/omi_circle.FCStd", "Circle pod", "circle_pod"),
    "circle_tron_pod": ("circle_tron_pod/solidcraft/circle_tron_pod.sc", "circle/omi_circle.FCStd",
                        "Circle pod, Tron Legacy face", "circle_tron_pod"),
    "rectangle": ("rectangle/solidcraft/rectangle.sc", "rectangle/omi_rect.FCStd", "Rectangle (502030 battery)",
                  "rectangle_502030"),
    "rectangle_502040": ("rectangle_502040/solidcraft/rectangle_502040.sc", "rectangle_502040/omi_rect_502040.FCStd",
                         "Rectangle (502040 battery)", "rectangle_502040"),
    # the smooth pod, with its three faces: the triangle's electronics (both boards face up, every part
    # named and coloured) are moved into its end to end layout (SMOOTH_ELEC), and the watch and pendant
    # frames come in as meshes (they are made by tools/smooth_frame/sdf_frame.py, not in the .sc)
    "circle_smooth_pod": ("circle_smooth_pod/solidcraft/circle_smooth_pod.sc", "triangle/omi_triangle_plus.FCStd",
                          "Smooth pod", "circle_smooth_pod"),
    "circle_smooth_pod_reactor": ("circle_smooth_pod/solidcraft/circle_smooth_pod_reactor.sc",
                                  "triangle/omi_triangle_plus.FCStd", "Smooth pod, arc reactor face",
                                  "circle_smooth_pod_reactor"),
    "circle_smooth_pod_tron": ("circle_smooth_pod/solidcraft/circle_smooth_pod_tron.sc", "triangle/omi_triangle_plus.FCStd",
                               "Smooth pod, Tron Legacy face", "circle_smooth_pod_tron"),
}
# where each design's views go (default: <design>/renders)
RENDERS = {"circle_smooth_pod": "circle_smooth_pod/renders",
           "circle_smooth_pod_reactor": "circle_smooth_pod/renders/reactor",
           "circle_smooth_pod_tron": "circle_smooth_pod/renders/tron"}
# The triangle's electronics into the smooth pod's placed frame (mm; rows of a 3 x 4 matrix), from
# circle_build.py's end to end numbers: the XIAO's PCB from y -21.31 (USB-C end) to -0.36 and the
# BFF's from -0.06 to 20.64 (microSD end), both face up on z_xiao = 7.1, centred on x = 0; the
# battery under them (floor 0.8); the speaker face up in the lid's box at x = -16.2, 7.1 to 10.1;
# the button under the lid's flex skin (12.7), across the gap between the boards and beside the BFF's
# tall connector (3.4 mm, at the end next to the XIAO), clear of the mic.
SMOOTH_ELEC = [
    ("xiao_model", [[-1, 0, 0, 9.54], [0, -1, 0, -3.716], [0, 0, 1, -0.25]]),
    ("audio_bff_model", [[-1, 0, 0, -8.46], [0, -1, 0, 17.404], [0, 0, 1, -0.25]]),
    ("sd_card", [[-1, 0, 0, -8.46], [0, -1, 0, 17.404], [0, 0, 1, -0.25]]),
    ("battery_502030", [[0, -1, 0, 7.11], [1, 0, 0, -2.0], [0, 0, 1, -0.2]]),
    ("speaker", [[0, 1, 0, -3.5], [1, 0, 0, -0.206], [0, 0, -1, 15.5]]),
    ("button", [[1, 0, 0, 6.61], [0, 1, 0, -2.336], [0, 0, 1, 0.85]]),
]
PF, WF = "frame_pendant", "frame_watch"           # the frame meshes, named after their files
FRAMES = (PF, WF)
# The circles' FreeCAD model lost its part names (one plain battery block, no labels, kapton or
# silkscreen), so the circles use the triangle's parts too, in their folded layout: the XIAO face up
# (PCB z 9.67, USB-C at +x), the BFF face down under it (PCB z 7.55 to 9.12, microSD end at -x), the
# battery on the floor, the speaker face up under the lid, the button on the XIAO's shield. Matched to
# the old model's parts to 0.1 mm.
CIRCLE_ELEC = [
    ("xiao_model", [[0, 1, 0, -1.23], [-1, 0, 0, 9.34], [0, 0, 1, 2.32]]),
    ("audio_bff_model", [[0, 1, 0, -1.24], [1, 0, 0, 8.25], [0, 0, -1, 16.47]]),
    ("sd_card", [[0, 1, 0, -1.24], [1, 0, 0, 8.25], [0, 0, -1, 16.47]]),
    ("battery_502030", [[0, -1, 0, 7.11], [1, 0, 0, -2.0], [0, 0, 1, -0.2]]),
    ("speaker", [[0, 1, 0, 2.0], [1, 0, 0, -0.21], [0, 0, -1, 18.32]]),
    ("button", [[1, 0, 0, 4.41], [0, 1, 0, 3.06], [0, 0, 1, 2.57]]),
]
TRIANGLE_ELEC = "triangle/omi_triangle_plus.FCStd"


def layout(d):
    """The moves that put the triangle's electronics into a design, or None (the design's own model)."""
    return SMOOTH_ELEC if smooth(d) else CIRCLE_ELEC if d.startswith("circle") else None
SMOOTH_FRAMES = os.path.join(ROOT, "circle_smooth_pod", "export")      # frame_<kind>.stl, turned for printing


def smooth(d):
    return d.startswith("circle_smooth_pod")


def renders_dir(d):
    return os.path.join(ROOT, RENDERS.get(d, os.path.join(d, "renders")))
CASE = "#ecebe7"          # printed parts (white PLA)
INLAY = "#1c1c1f"         # faceplate inlay (black)
PRINTED = ("Base", "Lid", "Lid (high tolerance)", "Mic insert", "Speaker cover", "SD door", "Pendant ring")
LID = ("Lid", "Lid (high tolerance)", "Mic insert")
RINGS = ("Pendant ring", "Wrist ring", "Clip ring", "Clip")
W, H = 1200, 900
PI = math.pi


def cli(*args):
    r = subprocess.run(["solidcraft-cli", *args], cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"solidcraft-cli {' '.join(args)}:\n{r.stderr[-1500:]}")


def step(command, **params):
    return {"command": command, "params": params}


def scene_path(d):
    return os.path.join(SCENES, d + ".sc")


def bodies(d):
    return json.load(open(os.path.join(SCENES, d + "_bodies.json")))["bodies"]


def own_names(d):
    return set(json.load(open(os.path.join(SCENES, d + "_own.json"))))


# ---------------------------------------------------------------- scenes

def electronics_colour(b):
    """The colour of an electronics body, from its name (or, for a board part, its size)."""
    n, v = b["name"].lower(), b.get("volume_mm3") or 0
    for key, col in (("kapton", "#c8901f"), ("battery", "#aeb3bb"), ("speaker", "#2a2b30"), ("label", "#3d5a8a"),
                     ("sd_card", "#2b2e35"), ("actuator", "#d8d8d8"), ("switch body", "#202024"),
                     ("switch plate", "#b8bcc2"), ("button", "#202024"), ("silkscreen", "#f2f2f2"),
                     ("led", "#e8e2c0"), ("shield", "#c9ccd1")):
        if key in n:
            return col
    if v > 300:
        return "#15171c"       # the boards
    if v > 3:
        return "#c4c7cc"       # USB-C, shield cans, connectors
    if v > 0.03:
        return "#c9a24a"       # pads and pins
    return "#2a2a2a"           # small parts


def groups(d):
    """The scene's bodies: printed parts and inlay (shown), the design's other bodies (hidden: the
    low tolerance lid, the spare rings, tools), electronics (shown, coloured) and the FreeCAD
    model's own case (hidden)."""
    own = own_names(d)
    printed, inlay, other, elec, hide = [], [], [], [], []
    for b in bodies(d):
        n = b["name"]
        if n in FRAMES:                         # the smooth pod's frames: the pendant one shows
            (printed if n == PF else other).append(n)
        elif smooth(d) and n in ("Pendant ring", "Wrist ring"):
            hide.append(n)                      # the .sc's first rings, replaced by the frames
        elif n in own:
            (printed if n in PRINTED else inlay if n.startswith("Lid inlay") else other).append(n)
        elif n.startswith("omi_") or b.get("volume_mm3") is None:
            hide.append(n)
        else:
            elec.append(b)
    return printed, inlay, other, elec, hide


def setup_cmds(d):
    """Colour everything and hide what the previews never show."""
    printed, inlay, other, elec, hide = groups(d)
    c = [step("appearance.assign", bodies=printed + other, color=CASE,
              pbr={"metallic": 0, "roughness": 0.55, "dielectric_ior": 1.5})]
    if inlay:                                   # the smooth pod's stock lid has none
        c.append(step("appearance.assign", bodies=inlay, color=INLAY,
                      pbr={"metallic": 0, "roughness": 0.45, "dielectric_ior": 1.5}))
    by = {}
    for b in elec:
        by.setdefault(electronics_colour(b), []).append(b["name"])
    for col, ns in sorted(by.items()):
        metal = col in ("#c4c7cc", "#c9a24a", "#c9ccd1", "#b8bcc2", "#aeb3bb")
        c.append(step("appearance.assign", bodies=ns, color=col,
                      pbr={"metallic": 1 if metal else 0, "roughness": 0.35 if metal else 0.5, "dielectric_ior": 1.5}))
    if hide + other:
        c.append(step("browser.visibility", items=hide + other, visible=False))
    for f in ("sketches", "construction", "origin"):
        c.append(step("browser.visibility", folder=f, visible=False))
    return c


def build_scenes(names):
    os.makedirs(SCENES, exist_ok=True)
    for d in names:
        sc, fc, _, _ = DESIGNS[d]
        own = os.path.join(SCENES, d + "_own_eval.json")
        cli("eval", sc, "--quiet", "--json-out", own)
        names_ = [b["name"] for b in json.load(open(own))["bodies"]]
        json.dump(names_, open(os.path.join(SCENES, d + "_own.json"), "w"))
        if layout(d):
            fc = TRIANGLE_ELEC
        cmds = [step("file.insert_step", path=os.path.join(ROOT, fc), flatten=True, history="solids",
                     name="Electronics", link=False)]
        if d.startswith("triangle"):
            # Omi's lid is modelled in its print position (face down beside the base): turn it
            # over onto the base (checked: it then meets the base only at its four snap bumps)
            lid = ["Lid (high tolerance)", "Mic insert"] + [n for n in names_ if n.startswith("Lid inlay")]
            cmds.append(step("solid.move", bodies=lid, name="Lid onto base",
                             matrix=[[-1, 0, 0, 8.0773], [0, 1, 0, -21.2], [0, 0, -1, 13.4]]))
        if layout(d):
            # the electronics' names, from a first insert into an empty design
            probe = os.path.join(SCENES, "_triangle_elec.json")
            if not os.path.exists(probe):
                js = os.path.join(SCENES, "_probe.json")
                json.dump(cmds, open(js, "w"))
                cli("eval", js, "--quiet", "--json-out", probe)
            elec = [b["name"] for b in json.load(open(probe))["bodies"]]
            for pre, m in layout(d):
                ns = [n for n in elec if n.split(":")[0].split(" (")[0] == pre]
                cmds.append(step("solid.move", bodies=ns, matrix=m, name=f"{pre} placed"))
        if smooth(d):
            for name in FRAMES:                         # the body takes the file's name
                stl = os.path.join(SCENES, name + ".stl")
                shutil.copyfile(os.path.join(SMOOTH_FRAMES, name + ".stl"), stl)
                flip_stl(stl)                           # back from the print orientation
                cmds.append(step("file.insert_mesh", path=stl, crease_angle_degrees=80))   # smooth shading, no stray edges
        js = os.path.join(SCENES, d + "_scene.json")
        json.dump(cmds, open(js, "w"))
        cli("run", js, "--in", sc, "--save", scene_path(d), "--quiet")
        cli("eval", scene_path(d), "--quiet", "--json-out", os.path.join(SCENES, d + "_bodies.json"))
        js = os.path.join(SCENES, d + "_setup.json")
        json.dump(setup_cmds(d), open(js, "w"))
        cli("run", js, "--in", scene_path(d), "--save", scene_path(d), "--quiet")
        print(d, "scene:", len(bodies(d)), "bodies")


# ---------------------------------------------------------------- views

def bbox(d, names):
    bs = [b for b in bodies(d) if b["name"] in names]
    lo = [min(b["bbox"]["min"][i] for b in bs) for i in range(3)]
    hi = [max(b["bbox"]["max"][i] for b in bs) for i in range(3)]
    return lo, hi


def camera(lo, hi, yaw, pitch, fill=1.35, shift=(0, 0, 0)):
    """An orthographic camera on the box's centre that keeps the whole box in the picture
    (the picture's height is 0.828 of the distance)."""
    c = [(a + b) / 2 + s for a, b, s in zip(lo, hi, shift)]
    diag = math.dist(lo, hi)
    return {"target": c, "yaw": yaw, "pitch": pitch, "distance": diag * 1.08 / 0.828 / fill, "fov": 0}


def view_plan(d):
    """[(file name, label, script commands, camera, section or None)] for the contact sheet, the
    angles and the showcase."""
    own = own_names(d)
    _, inlay, _, elec, _ = groups(d)
    elec = [b["name"] for b in elec]
    sm = smooth(d)
    pod = "Pendant ring" in own
    lid = [n for n in own if n in LID] + inlay + (["Speaker cover"] if not d.startswith("triangle") else [])
    ring = ([PF] if sm else ["Pendant ring"]) if pod else []
    base = [n for n in own if n in ("Base", "SD door")]
    case = base + lid + ring
    lo, hi = bbox(d, case)
    blo, bhi = bbox(d, base)
    llo, lhi = bbox(d, lid)
    cy = (blo[1] + bhi[1]) / 2
    hide = lambda ns: [step("browser.visibility", items=ns, visible=False)] if ns else []
    show = lambda ns: [step("browser.visibility", items=ns, visible=True)] if ns else []
    move = lambda ns, z: [step("solid.move", bodies=ns, translate=[0, 0, z])] if ns else []
    up = 0.5
    v = []
    a = lambda *x: v.append(x)
    a("01_assembled_iso", "Assembled", [], camera(lo, hi, PI / 4, up), None)
    a("02_assembled_iso_from_north", "Assembled, from the north", [], camera(lo, hi, PI / 4 + PI, up), None)
    a("03_top", "Top", [], camera(lo, hi, 0, PI / 2), None)
    a("04_bottom", "Bottom", [], camera(lo, hi, 0, -PI / 2), None)
    a("05_north_side_tab" if not pod else "05_north_side", "North side" + ("" if pod else " (tab)"), [],
      camera(lo, hi, PI, 0), None)
    a("06_south_side", "South side", [], camera(lo, hi, 0, 0), None)
    a("07_base_open_iso", "Base, empty", hide(lid + ring + elec), camera(blo, bhi, PI / 4, 0.75), None)
    a("08_base_with_parts_iso", "Base with the parts", hide(lid + ring), camera(blo, bhi, PI / 4, 0.75), None)
    a("09_base_with_parts_top", "Base with the parts, top", hide(lid + ring), camera(blo, bhi, 0, PI / 2), None)
    a("10_lid_underside_iso", "Lid, underside", hide(base + ring + elec), camera(llo, lhi, PI / 4, -0.6), None)
    a("11_lid_underside", "Lid, underside, straight on", hide(base + ring + elec), camera(llo, lhi, 0, -PI / 2), None)
    gap = 0.9 * (hi[2] - lo[2])
    elo, ehi = list(lo), list(hi)
    ehi[2] += 2 * gap
    if pod:
        elo[2] -= gap
    a("12_exploded", "Exploded", move(lid, 2 * gap) + move(elec, gap) + move(ring, -gap),
      camera(elo, ehi, PI / 4, 0.35), None)
    sec = {"plane": "XZ", "at": cy, "flip": True}
    a("13_section_side", "Section, side", [], camera(lo, hi, 0, 0), sec)
    a("14_section_iso", "Section", [], camera(lo, hi, 0.5, 0.45), sec)
    if sm:
        wr = [WF]
        rlo, rhi = bbox(d, base + wr)
        a("15_pendant_frame", "Pendant frame (cord loop)", [], camera(lo, hi, PI * 0.85, 0.35), None)
        a("16_watch_frame", "Watch frame (20 mm strap)", hide(ring) + show(wr), camera(rlo, rhi, PI / 4, 0.5), None)
        a("17_watch_frame_back", "Watch frame, wrist side", hide(ring) + show(wr), camera(rlo, rhi, PI / 4, -0.7), None)
        a("18_frames_apart", "The pod and its two frames", hide(elec) + show(wr) + move(ring, -1.6 * gap)
          + move(wr, -3.2 * gap), camera([rlo[0], rlo[1], lo[2] - 3.4 * gap], hi, PI / 4, 0.35), None)
    elif pod:
        wr, clip = ["Wrist ring"], ["Clip ring", "Clip"]
        rlo, rhi = bbox(d, base + ["Wrist ring"])
        clo, chi = bbox(d, base + clip)
        a("15_pendant_ring", "Pendant ring (cord loop)", [], camera(lo, hi, PI * 0.85, 0.35), None)
        a("16_wrist_ring", "Wrist ring (20 mm strap)", hide(ring) + show(wr), camera(rlo, rhi, PI / 4, 0.5), None)
        a("17_clip_ring", "Clip ring with the clip", hide(ring) + show(clip), camera(clo, chi, -PI * 0.6, 0.3), None)
        a("18_rings_exploded", "Base with the three rings and the clip", hide(lid + elec) + show(wr + clip)
          + move(["Wrist ring"], -gap) + move(clip, -2 * gap),
          camera([lo[0], lo[1], lo[2] - 2.2 * gap], hi, PI / 4, 0.35), None)
    else:
        tlo, thi = list(blo), list(bhi)
        tlo[1] = bhi[1] - 14
        a("15_lanyard_tab", "Lanyard tab", [], camera(tlo, thi, PI * 0.8, 0.45), None)
    angles = []
    names = ["south", "southwest", "west", "northwest", "north", "northeast", "east", "southeast"]
    for k in range(8):
        tag = names[k] + ("_tab" if names[k] == "north" and not pod else "")
        angles.append((f"{k + 1:02d}_side_{45 * k:03d}_{tag}", f"Side, {names[k]}", [],
                       camera(lo, hi, k * PI / 4, 0.12), None))
    for j, (word, p) in enumerate((("above", 0.75), ("below", -0.75))):
        for k in range(4):
            angles.append((f"{9 + 4 * j + k:02d}_{word}_{90 * k:03d}", f"{word.capitalize()}, {90 * k} degrees", [],
                           camera(lo, hi, k * PI / 2 + PI / 8, p), None))
    # the parts in a row, left to right as they go together: inlay, lid, electronics, base (and ring)
    row = [g for g in (inlay, [n for n in lid if n not in inlay], elec, base + ring) if g]
    boxes = [bbox(d, g) for g in row]
    step_x = 1.25 * max(b[1][0] - b[0][0] for b in boxes)
    x0 = (blo[0] + bhi[0]) / 2 - step_x * (len(row) - 1)
    line = []
    for k, (g, (glo, ghi)) in enumerate(zip(row, boxes)):
        dx, dy = x0 + k * step_x - (glo[0] + ghi[0]) / 2, cy - (glo[1] + ghi[1]) / 2
        dz = lo[2] - glo[2]
        line.append(step("solid.move", bodies=g, translate=[dx, dy, dz]))
    span = step_x * (len(row) - 1) + (bhi[0] - blo[0])
    line_cam = {"target": [x0 + step_x * (len(row) - 1) / 2, cy, (lo[2] + hi[2]) / 2], "yaw": 0, "pitch": 0.55,
                "distance": span * 1.12 / (0.828 * 8 / 3), "fov": 0}
    # (name, label, commands, camera, section, wide on a dark ground)
    showcase = [("1_closed", "Closed", [], camera(lo, hi, PI / 4, up), None, False),
                ("2_open", "Open, with the parts", hide(lid + ring), camera(blo, bhi, PI / 4, 0.75), None, False),
                ("3_exploded", "Exploded", v[11][2], v[11][3], None, False),
                ("4_exploded_line", "The parts", line, line_cam, None, True),
                ("5_exploded_shell", "Printed parts", hide(elec) + move(lid, 1.2 * gap) + move(ring, -gap),
                 camera(elo, [hi[0], hi[1], hi[2] + 1.2 * gap], PI / 4, 0.35), None, False),
                ("6_top", "Top", [], camera(lo, hi, 0, PI / 2), None, False),
                ("7_side", "Section", [], camera(lo, hi, 0.5, 0.45), sec, False)]
    if sm:
        showcase += [("8_wrist", "Watch frame", v[15][2], v[15][3], None, False),
                     ("9_lineup", "Pendant frame, pod, watch frame", *lineup(d, own, inlay, elec), None, False)]
    elif pod:
        showcase += [("8_wrist", "Wrist ring", v[15][2], v[15][3], None, False),
                     ("9_clip", "Clip ring and clip", v[16][2], v[16][3], None, False)]
    inverted = [step("appearance.assign", bodies=[n for n in own if n in PRINTED or n in RINGS], color=INLAY,
                     pbr={"metallic": 0, "roughness": 0.3, "dielectric_ior": 1.5})]
    if inlay:
        inverted.append(step("appearance.assign", bodies=inlay, color=CASE,
                             pbr={"metallic": 0, "roughness": 0.5, "dielectric_ior": 1.5}))
    return v, angles, showcase, inverted


LINEUP_X = {PF: -68.0, "pod": 0.0, WF: 68.0}


def lineup_groups(d, own, inlay):
    """The lineup's three pieces: the pendant frame, the closed pod, the watch frame."""
    pod = [n for n in own if n in ("Base", "Speaker cover") or n in LID] + inlay
    return {PF: [PF], "pod": pod, WF: [WF]}


def lineup(d, own, inlay, elec):
    """Each piece stood on its edge, face to the camera, the cord (or the strap loops) up, side by
    side: (commands, camera). Blender then sets each piece down on the floor."""
    cmds = [step("browser.visibility", items=elec, visible=False),
            step("browser.visibility", items=[WF], visible=True)]
    c = (0.0, -0.20598, 6.85)                        # the pod's centre
    for key, ns in lineup_groups(d, own, inlay).items():
        th = math.radians(-45 if key == WF else 90)       # cord, or strap loops, to +y
        co, si = math.cos(th), math.sin(th)
        R = [[co, -si, 0], [0, 0, -1], [si, co, 0]]                  # turn about z, then stand up about x
        t = [LINEUP_X[key] - sum(R[i][j] * c[j] for j in range(3)) if i == 0 else
             (0.0 if i == 1 else 40.0) - sum(R[i][j] * c[j] for j in range(3)) for i in range(3)]
        cmds.append(step("solid.move", bodies=ns, matrix=[R[i] + [t[i]] for i in range(3)]))
    lo, hi = [-108.0, -15.0, 0.0], [108.0, 15.0, 80.0]
    return cmds, camera(lo, hi, 0.32, 0.14, fill=1.2)


def snap(d, out, cmds, cam, section, wide=False):
    """One view. A wide view is drawn on a transparent ground and put on a dark one."""
    js = os.path.join(SCENES, f"_view_{d}.json")
    json.dump(cmds, open(js, "w"))
    w, h = (2400, 900) if wide else (W, H)
    args = ["snapshot", js, "--in", scene_path(d), "--out", out, "--width", str(w), "--height", str(h),
            "--camera", json.dumps(cam), "--no-grid", "--no-axes", "--quality", "fine"]
    if section:
        args += ["--section", json.dumps(section)]
    if wide:
        args.append("--transparent")
    cli(*args)
    if wide:
        fg = Image.open(out).convert("RGBA")
        ground = Image.new("RGBA", fg.size)
        dr = ImageDraw.Draw(ground)
        for y in range(h):
            t = y / h
            dr.line([(0, y), (w, y)], fill=(int(48 - 26 * t), int(50 - 27 * t), int(56 - 28 * t), 255))
        Image.alpha_composite(ground, fg).convert("RGB").save(out, optimize=True)


def font(size):
    for f in ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default(size)


def sheet(images, cols, cell, title, out, label_h=40, title_h=0):
    rows = math.ceil(len(images) / cols)
    s = Image.new("RGB", (cols * cell[0], title_h + rows * (cell[1] + label_h)), "white")
    dr = ImageDraw.Draw(s)
    if title_h:
        dr.text((24, title_h / 2), title, fill=(30, 30, 34), font=font(int(title_h * 0.45)), anchor="lm")
    for i, (path, label) in enumerate(images):
        x, y = (i % cols) * cell[0], title_h + (i // cols) * (cell[1] + label_h)
        im = ImageOps.contain(Image.open(path).convert("RGB"), cell, Image.LANCZOS)
        s.paste(im, (x + (cell[0] - im.width) // 2, y + label_h + (cell[1] - im.height) // 2))
        dr.text((x + 12, y + label_h / 2), label, fill=(40, 40, 44), font=font(int(label_h * 0.5)), anchor="lm")
    s.save(out, optimize=True)


def render_showcase(names):
    """compare/showcase/<name>_N_*.png and <name>_sheet.png, and the same with a black case and a
    white inlay in compare/showcase/inverted/."""
    for d in names:
        _, _, title, short = DESIGNS[d]
        _, _, showcase, inverted = view_plan(d)
        for folder, pre in ((SHOWCASE, []), (os.path.join(SHOWCASE, "inverted"), inverted)):
            os.makedirs(folder, exist_ok=True)
            for f in os.listdir(folder):
                if f.startswith(short + "_") and f[len(short) + 1:len(short) + 2].isdigit():
                    os.remove(os.path.join(folder, f))
            done = []
            for name, label, cmds, cam, sec, wide in showcase:
                p = os.path.join(folder, f"{short}_{name}.png")
                snap(d, p, pre + cmds, cam, sec, wide)
                done.append((p, label))
            sheet(done, 2, (1200, 900), title, os.path.join(folder, short + "_sheet.png"), label_h=60, title_h=110)
        print(d, "showcase:", len(showcase))


def render_views(names):
    for d in names:
        _, _, title, short = DESIGNS[d]
        views, angles, _, _ = view_plan(d)
        sets = []
        for sub, plan in (("views", views), ("angles", angles)):
            folder = os.path.join(renders_dir(d), sub)
            os.makedirs(folder, exist_ok=True)
            for f in os.listdir(folder):            # earlier renders, some under names no longer made
                if f.endswith(".png"):
                    os.remove(os.path.join(folder, f))
            done = []
            for name, label, cmds, cam, sec in plan:
                p = os.path.join(folder, name + ".png")
                snap(d, p, cmds, cam, sec)
                done.append((p, label))
            sets.append(done)
        sheet(sets[0], 3, (580, 435), title, os.path.join(renders_dir(d), "contact_sheet.png"), title_h=70)
        sheet(sets[1], 4, (460, 345), title + ", all round",
              os.path.join(renders_dir(d), "contact_sheet_angles.png"), title_h=70)
        print(d, "views:", len(views), "angles:", len(angles))


def main():
    what, names = sys.argv[1], sys.argv[2:] or list(DESIGNS)
    if what == "all":
        render_views(names)
        render_showcase(names)
    else:
        {"scenes": build_scenes, "views": render_views, "showcase": render_showcase}[what](names)


if __name__ == "__main__":
    main()
