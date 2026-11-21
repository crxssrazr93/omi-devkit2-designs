"""Hardware overview sheets (plain Python with Pillow; run after overview_views.py).

  python3 compare/overview.py

For every design writes compare/overview/<design>.png: the closed case from the top and from
the sides that carry something, with every outside feature named. Plain features get a red
leader line; the places you press, poke, plug or pry get an orange ring and an action tag.
Anchor points are fractions of each cropped view; the lid holes, button, USB-C and microSD
positions come from the boards in the FreeCAD models. Not tested.
"""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VIEWS = os.path.join(HERE, "overview", "views")
OUT = os.path.join(HERE, "overview")
BG, INK, GREY = (246, 246, 244), (30, 30, 32), (110, 110, 115)
RED, ACT = (205, 40, 40), (232, 105, 20)


def font(size, bold=False):
    f = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/TTF/DejaVuSans.ttf"
    return ImageFont.truetype(f, size) if os.path.exists(f) else ImageFont.load_default()


F, FB, FS, FT = font(27), font(24, True), font(22), font(50, True)

# label: (x, y, side, verb or None, text). verb None = plain feature.
TAB = "Lanyard tab"
PIN = ("INSERT PIN", "Reset button: a SIM tool or a paperclip")
USB = ("PLUG IN", "USB-C: charging and data")
PRY = ("PRY", "Notch: lift the lid here with a nail")
TRI = {
    "top": [(0.50, 0.05, "L", None, TAB), (0.575, 0.205, "R", *PIN), (0.835, 0.22, "R", None, "Status LED"),
            (0.835, 0.585, "R", None, "Microphone"), (0.50, 0.52, "L", "PRESS", "Button: the centre panel flexes")],
    "n": [(0.19, 0.51, "L", *USB), (0.58, 0.87, "R", None, TAB)],
    "s": [(0.50, 0.87, "R", None, "Speaker grille")],
    "e": [(0.28, 0.535, "L", *PRY)],
}
CIR = {
    "top": [(0.50, 0.05, "L", None, TAB), (0.85, 0.41, "R", "INSERT PIN", "Reset button: a SIM tool, about 4 mm deep"),
            (0.87, 0.69, "R", None, "Status LEDs (RGB and charge)"), (0.42, 0.655, "L", None, "Microphone"),
            (0.60, 0.46, "L", "PRESS", "Button: the face flexes over it")],
    "e": [(0.48, 0.56, "R", *USB)],
    "w": [(0.56, 0.665, "L", None, "Speaker grille"),
          (0.63, 0.78, "R", "INSERT CARD", "microSD slot: push with tweezers or a tape tab")],
    "s": [(0.52, 0.555, "R", *PRY)],
}


def rect(top_y, under):
    """Rectangle labels; top_y = (button, mic, led, reset) y fractions, under = door anchor."""
    b, m, l, r = top_y
    return {
        "top": [(0.50, 0.04, "R", None, TAB), (0.17, m, "L", None, "Microphone"), (0.14, l, "L", None, "Status LEDs"),
                (0.42, r, "R", *PIN), (0.41, b, "R", "PRESS", "Button: the web hub flexes")],
        "s": [(0.20, 0.88, "L", *USB)],
        "n": [(0.27, 0.75, "L", None, "Speaker grille"), (0.51, 0.88, "R", None, TAB)],
        "w": [(0.55, 0.80, "R", *PRY)],
        "under": [(under[0], under[1], "R", "SLIDE OUT", "microSD door: thumb on the grip grooves; clicks shut")],
    }


DESIGNS = [
    ("triangle", "Triangle v2 plus, arc reactor face", TRI, [("n", "North side (tab end)"), ("s", "South side"), ("e", "East side")]),
    ("triangle_tron", "Triangle v2 plus, Tron Ares face", TRI, [("n", "North side (tab end)"), ("s", "South side"), ("e", "East side")]),
    ("circle", "Circle, arc reactor face", CIR, [("e", "East side"), ("w", "West side"), ("s", "South side")]),
    ("circle_tron", "Circle, Tron Legacy face", CIR, [("e", "East side"), ("w", "West side"), ("s", "South side")]),
    ("rectangle_502030", "Rectangle, 502030 battery", rect((0.786, 0.675, 0.954, 0.936), (0.70, 0.56)),
     [("s", "South side"), ("n", "North side (tab end)"), ("w", "West side"), ("under", "Underside")]),
    ("rectangle_502040", "Rectangle, 502040 battery", rect((0.801, 0.71, 0.956, 0.94), (0.64, 0.52)),
     [("s", "South side"), ("n", "North side (tab end)"), ("w", "West side"), ("under", "Underside")]),
]
LZ = 400          # label zone each side of a view


def wrap(d, text, f, width):
    out, line = [], ""
    for w in text.split(" "):
        if d.textlength((line + " " + w).strip(), font=f) > width:
            out.append(line); line = w
        else:
            line = (line + " " + w).strip()
    return out + [line]


def panel(view, caption, labels, size):
    """A view with its labels in the zones left and right of it."""
    im = Image.open(os.path.join(VIEWS, view)).convert("RGBA")
    s = min(size[0] / im.width, size[1] / im.height)
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    probe = ImageDraw.Draw(Image.new("RGB", (4, 4)))
    blocks = []
    for (fx, fy, side, verb, text) in labels:
        lines = wrap(probe, text, F, LZ - 40)
        h = (38 if verb else 0) + 34 * len(lines)
        blocks.append([fx * im.width, fy * im.height, side, verb, lines, h])
    top = 20
    for side in "LR":
        bs = sorted([b for b in blocks if b[2] == side], key=lambda b: b[1])
        y = -1e9
        for b in bs:
            b.append(max(b[1] - b[5] / 2, y))
            y = b[6] + b[5] + 26
        top = max([top] + [-(b[6]) + 20 for b in bs])
    bottom = max([im.height] + [b[6] + b[5] for b in blocks])
    W, H = im.width + 2 * LZ, int(top + bottom + 60)
    P = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(P)
    ox, oy = LZ, int(top)
    P.paste(im, (ox, oy), im)
    d.text((ox + im.width / 2, oy + im.height + 14), caption, fill=GREY, font=FS, anchor="mt")
    for px, py, side, verb, lines, h, ty in blocks:
        px, py, ty = ox + px, oy + py, oy + ty
        col = ACT if verb else RED
        ex = ox - 16 if side == "L" else ox + im.width + 16              # elbow at the view edge
        lx = LZ - 20 if side == "L" else ox + im.width + 20              # label edge
        my = ty + (19 if verb else 17)
        d.line([(px, py), (ex, my), (lx, my)], fill=col, width=3)
        if verb:
            d.ellipse([px - 24, py - 24, px + 24, py + 24], outline=ACT, width=5)
            d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=ACT)
            tw = d.textlength(verb, font=FB) + 24
            x0 = lx - tw if side == "L" else lx
            d.rounded_rectangle([x0, ty, x0 + tw, ty + 36], 8, fill=ACT)
            d.text((x0 + tw / 2, ty + 18), verb, fill=(255, 255, 255), font=FB, anchor="mm")
            ty += 44
        else:
            d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=RED)
        for j, l in enumerate(lines):
            d.text((lx, ty + j * 34), l, fill=INK, font=F, anchor="ra" if side == "L" else "la")
    return P


for slug, title, spec, walls in DESIGNS:
    if not os.path.exists(os.path.join(VIEWS, f"{slug}_top.png")):
        continue
    top = panel(f"{slug}_top.png", "Top", spec["top"], (760, 760))
    sides = [panel(f"{slug}_{v}.png", cap, spec[v], (620, 430)) for v, cap in walls]
    rows = [sides[i:i + 2] for i in range(0, len(sides), 2)]
    W = max([top.width] + [sum(p.width for p in r) for r in rows])
    H = 210 + top.height + sum(max(p.height for p in r) for r in rows) + 40
    S = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(S)
    d.text((40, 30), f"{title}: hardware overview", fill=INK, font=FT)
    d.text((40, 100), "Not tested: built and checked in the CAD model only.", fill=RED, font=FS)
    lx = 40
    d.ellipse([lx, 150, lx + 16, 166], fill=RED)
    d.text((lx + 28, 158), "feature", fill=INK, font=FS, anchor="lm")
    lx += 160
    d.ellipse([lx - 4, 144, lx + 24, 172], outline=ACT, width=4)
    d.text((lx + 38, 158), "something you press, poke, plug in, pry or slide", fill=INK, font=FS, anchor="lm")
    S.paste(top, ((W - top.width) // 2, 200))
    y = 200 + top.height
    for r in rows:
        x = (W - sum(p.width for p in r)) // 2
        for p in r:
            S.paste(p, (x, y)); x += p.width
        y += max(p.height for p in r)
    S.save(os.path.join(OUT, f"{slug}.png"))
print("overview sheets written")
