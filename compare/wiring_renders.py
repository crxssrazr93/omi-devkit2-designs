"""Labelled wiring mockups (run inside the FreeCAD GUI, after the builds and colour_models.py).

  exec(open("/home/crxssrazr93/Desktop/Tools/omi-devkit2/compare/wiring_renders.py").read())

For each case shape writes compare/wiring/<design>_inside.png: the case open with every
part in its real colours, the battery and speaker wires drawn in red and black, and
labels with leader lines. Wire routes are a guide only (not tested).
"""
import os
import math
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PIL import Image, ImageDraw, ImageFont

ROOT = "/home/crxssrazr93/Desktop/Tools/omi-devkit2/"
_src = open(ROOT + "compare/render_showcase.py").read()
exec(_src[:_src.index("VIEW_34 = camera(")])     # scene(), camera(), helpers from render_compare
OUTW = ROOT + "compare/wiring/"
os.makedirs(OUTW, exist_ok=True)
V = App.Vector
WIRE_R = 0.45
RED_W, BLACK_W = (0.85, 0.12, 0.12), (0.08, 0.08, 0.08)
SHAPES = [("Triangle v2 plus", "triangle", "side"), ("Circle", "circle", "folded"),
          ("Rectangle (502030)", "rectangle_502030", "side"), ("Rectangle (502040)", "rectangle_502040", "side")]


def tube(points, col, sc, name):
    """Wire as a chain of thin cylinders along a smooth curve through the points."""
    bs = Part.BSplineCurve()
    bs.interpolate([V(*p) for p in points])
    pts = [bs.value(bs.FirstParameter + (bs.LastParameter - bs.FirstParameter) * i / 40) for i in range(41)]
    parts = []
    for a, b in zip(pts[:-1], pts[1:]):
        if (b - a).Length > 1e-3:
            parts.append(Part.makeCylinder(WIRE_R, (b - a).Length, a, b - a))
        parts.append(Part.makeSphere(WIRE_R, b))
    LENGTHS.setdefault(CUR[0], {})[name] = round(sum((b - a).Length for a, b in zip(pts[:-1], pts[1:])), 1)
    o = sc.addObject("Part::Feature", name)
    o.Shape = Part.makeCompound(parts)
    o.ViewObject.ShapeColor = col
    return pts[20]


def raw_point(step, label_prefix):
    """Centre of a named part inside a maker's STEP file (raw STEP coordinates)."""
    import ImportGui
    d = App.newDocument("RawProbe")
    ImportGui.insert(ROOT + "rectangle/parts/" + step, d.Name)
    c = None
    for o in d.Objects:
        if o.Label.startswith(label_prefix) and getattr(o, "Shape", None) and o.Shape.Solids:
            c = Part.getShape(o, "", needSubElement=False, transform=True).BoundBox
            break
    App.closeDocument(d.Name)
    return c


def font(size, bold=False):
    for f in ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/TTF/DejaVuSans.ttf",
              "/usr/share/fonts/noto/NotoSans-Regular.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


PICO = raw_point("audio_bff_5769.step", "53398")          # the PicoBlade speaker connector on the BFF


def annotate(png, labels, title, note, out, scale):
    """Crop the render to the device and scale it to IMG_H px tall, then add side margins,
    leader lines and labels. labels: [(text, (sx, sy) in view px, colour)]."""
    im = Image.open(png).convert("RGBA")
    x0, y0, x1, y1 = im.getbbox()
    f_ = 1100 / (y1 - y0)
    im = im.crop((x0, y0, x1, y1)).resize((int((x1 - x0) * f_), 1100), Image.LANCZOS)
    labels = [(t, ((sx * scale - x0) * f_, (sy * scale - y0) * f_), c) for t, (sx, sy), c in labels]
    scale = 1
    M, T = 760, 170
    W, H = im.width + 2 * M, im.height + T + 90
    S = Image.new("RGB", (W, H), (246, 246, 244))
    S.paste(im, (M, T), im)
    d = ImageDraw.Draw(S)
    d.text((40, 28), title, fill=(30, 30, 30), font=font(46, True))
    d.text((40, 92), note, fill=(180, 40, 40), font=font(24))
    pts = [(t, (M + sx * scale, T + sy * scale), c) for t, (sx, sy), c in labels]
    cx = M + im.width / 2
    left = sorted([p for p in pts if p[1][0] < cx], key=lambda p: p[1][1])
    right = sorted([p for p in pts if p[1][0] >= cx], key=lambda p: p[1][1])
    while abs(len(left) - len(right)) > 2:              # balance the two columns by moving the most central points
        big, small = (left, right) if len(left) > len(right) else (right, left)
        m = min(big, key=lambda p: abs(p[1][0] - cx))
        big.remove(m); small.append(m); small.sort(key=lambda p: p[1][1])
    f = font(27)
    for side, group in (("l", left), ("r", right)):
        n = len(group)
        if not n:
            continue
        ys = [p[1][1] for p in group]
        gap = 84
        top0 = T + 20
        span = (H - 60) - top0
        ys = [top0 + (y - min(ys)) * 0 + i * span / max(n - 1, 1) if False else y for i, y in enumerate(ys)]
        slots, y_prev = [], top0 - gap
        for y in ys:                                  # keep label rows apart, in point order
            y = max(y, y_prev + gap)
            slots.append(y)
            y_prev = y
        over = slots[-1] - (H - 60)
        if over > 0:
            slots = [y - over for y in slots]
        for (t, (px, py), c), y in zip(group, slots):
            tx = 40 if side == "l" else W - 40
            ex = tx + d.textlength(t, font=f) + 16 if side == "l" else tx - d.textlength(t, font=f) - 16
            d.line([(ex, y), (px, py)], fill=c, width=3)
            d.ellipse([px - 8, py - 8, px + 8, py + 8], fill=c, outline=(255, 255, 255), width=2)
            d.rectangle([tx - 8 if side == "l" else ex + 8, y - 20, ex - 8 if side == "l" else tx + 8, y + 20],
                        fill=(255, 255, 255), outline=c, width=2)
            d.text((tx if side == "l" else tx, y), t, fill=(30, 30, 30), font=f, anchor="lm" if side == "l" else "rm")
    S.save(out)


LENGTHS, CUR = {}, [None]
for label, slug, layout in SHAPES:
    CUR[0] = slug
    path = dict(DESIGNS)[label]
    if not os.path.exists(path):
        continue
    sc = scene(label, "open")
    doc = open_doc(path)
    shell, comps, N = design_parts(label, doc)
    mats = board_matrices(label, comps)
    X = N.multiply(mats["xiao"])                       # raw XIAO STEP -> saved frame
    B = N.multiply(mats["audio_bff"])                  # raw BFF STEP -> saved frame
    # XIAO raw: x along the board (USB-C at +x), y up (PCB bottom at y = 0), z across
    bat_p, bat_n = X.multVec(V(2.8, -0.1, -5.5)), X.multVec(V(2.8, -0.1, -6.8))
    usb = X.multVec(V(12.0, 1.8, -6.1))
    mic = X.multVec(V(-6.8, 1.7, -2.0))
    xiao_top = X.multVec(V(3.0, 2.6, -6.1))
    pico = B.multVec(PICO.Center) if PICO else B.multVec(V(6.5, 19.5, 2.0))
    bff_c = B.multVec(V(8.9, 6.0, 0.8))
    cmp = {k: v.transformed(N) for k, v in comps.items()}
    bat = cmp[[k for k in cmp if k.startswith("battery")][0]]
    pieces = dress([k for k in cmp if k.startswith("battery")][0], bat)
    tape = [p for p, _, w in pieces if w.startswith("kapton")][0].BoundBox
    bb = bat.BoundBox
    # battery wires leave the protection board end, beside each other
    end = tape.Center
    along = V(tape.Center.x - bb.Center.x, tape.Center.y - bb.Center.y, 0).normalize()
    side = V(-along.y, along.x, 0)
    exit_p = end + along * (tape.XLength if abs(along.x) > 0.5 else tape.YLength) * 0.5 + side * 1.2
    exit_n = end + along * (tape.XLength if abs(along.x) > 0.5 else tape.YLength) * 0.5 - side * 1.2
    mid = lambda a, b, dz: ((a.x + b.x) / 2, (a.y + b.y) / 2, max(a.z, b.z) + dz)
    lift = 1.5 if layout == "side" else -1.0
    w1 = tube([exit_p, mid(exit_p, bat_p, lift), bat_p], RED_W, sc, "wire_bat_plus")
    tube([exit_n, mid(exit_n, bat_n, lift), bat_n], BLACK_W, sc, "wire_bat_minus")
    spk = cmp["speaker"].BoundBox
    s0 = V(spk.Center.x, spk.Center.y, spk.ZMax if layout != "folded" else spk.ZMin)
    s_dir = (pico - s0)
    s_dir.z = 0
    s_dir = s_dir.normalize() if s_dir.Length > 1e-6 else V(1, 0, 0)
    s_end = s0 + s_dir * (min(spk.XLength, spk.YLength) * 0.45)
    perp = V(-s_dir.y, s_dir.x, 0) * 0.5
    w2 = tube([s_end + perp, mid(s_end, pico, 2.0), pico + perp], RED_W, sc, "wire_spk_a")
    tube([s_end - perp, mid(s_end, pico, 2.3), pico - perp], BLACK_W, sc, "wire_spk_b")
    sc.recompute()
    for o in sc.Objects:
        vo = getattr(o, "ViewObject", None)
        if vo and "Shaded" in vo.listDisplayModes():
            vo.DisplayMode = "Shaded"
    view = Gui.getDocument(sc.Name).ActiveView
    view.setAnimationEnabled(False)
    view.setCameraType("Orthographic")
    view.setCameraOrientation(camera(V(-0.30, 0.40, -0.87)))
    Gui.updateGui()
    view.fitAll()
    Gui.updateGui()
    vw, vh = view.getSize()
    k = 3
    raw = OUTW + f"_{slug}_raw.png"
    view.saveImage(raw, vw * k, vh * k, "Transparent")
    scr = lambda p: (lambda q: (q[0], vh - q[1]))(view.getPointOnScreen(p))
    card = cmp["sd_card"].BoundBox
    btn = cmp["button"].BoundBox
    L = [("XIAO nRF52840 Sense", scr(xiao_top), (40, 110, 60)),
         ("USB-C port", scr(usb), (90, 90, 95)),
         ("Mic (under the lid mic hole)", scr(mic), (90, 90, 95)),
         ("Audio BFF (Adafruit 5769)" + (", folded under the XIAO" if layout == "folded" else ""), scr(bff_c), (40, 40, 44)),
         ("microSD card", scr(card.Center), (40, 80, 170)),
         ("Button (4 x 4 mm)", scr(V(btn.Center.x, btn.Center.y, btn.ZMax)), (40, 40, 44)),
         ("LiPo " + ("502040" if "502040" in label else "502030") + " battery"
          + (" (under the boards)" if not label.startswith("Rect") else ""), scr(bb.Center), (150, 120, 20)),
         ("Battery wires (red BAT+, black BAT-)", scr(w1), (200, 40, 40)),
         ("Speaker 8 ohm" + (" (in the lid box)" if layout == "folded" else ""), scr(spk.Center), (40, 40, 44)),
         ("Speaker wires to the BFF pads", scr(w2), (200, 40, 40))]
    if layout == "folded":
        L.append(("11 short vertical links join the boards", scr(X.multVec(V(3.0, 0.8, 2.6))), (230, 120, 30)))
    else:
        L.append(("Joined edge soldered, 5 x 34 mm wires", scr(X.multVec(V(3.0, 0.8, -15.0))), (230, 120, 30)))
    nice = {"Triangle v2 plus": "Triangle v2 plus", "Circle": "Circle", "Rectangle (502030)": "Rectangle 502030",
            "Rectangle (502040)": "Rectangle 502040"}[label]
    annotate(raw, L, f"{nice}: inside and wiring",
             "Mockup only. Not built or tested; wire routes are a guide. Pin by pin: see the wiring diagram.",
             OUTW + f"{slug}_inside.png", k)
    os.remove(raw)
    App.closeDocument(sc.Name)
import json
json.dump(LENGTHS, open(OUTW + "wire_lengths.json", "w"), indent=1)
print("wiring renders written", LENGTHS)
