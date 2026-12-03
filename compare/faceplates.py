"""Faceplate overview: every design closed (three quarter, top down, side), normal and inverted colours.

  python3 compare/faceplates.py      (after render_showcase.py, run normal and with SHOWCASE_INVERT=1)

Writes compare/faceplates.png.
"""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SHOW = os.path.join(HERE, "showcase")
ROWS = [("triangle", "Triangle v2 plus, arc reactor"), ("triangle_tron", "Triangle v2 plus, Tron Ares"),
        ("rectangle_502030", "Rectangle 502030, spider web"), ("rectangle_502040", "Rectangle 502040, spider web"),
        ("circle_smooth_pod", "Smooth pod, stock"), ("circle_smooth_pod_reactor", "Smooth pod, arc reactor"),
        ("circle_smooth_pod_tron", "Smooth pod, Tron Legacy")]
TW, TH, LABEL = 900, 675, 70


def font(size):
    for f in ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/noto/NotoSans-Regular.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


cols = [("", "White case, black inlay"), ("inverted", "Black case, white inlay")]
views = [("1_closed", "three quarter"), ("6_top", "top down"), ("7_side", "side")]
TW, TH = 620, 465
rows = [r for r in ROWS if os.path.exists(os.path.join(SHOW, r[0] + "_1_closed.png"))]
S = Image.new("RGB", (6 * TW, 170 + len(rows) * (TH + LABEL)), (245, 245, 243))
d = ImageDraw.Draw(S)
d.text((30, 20), "Faceplates", fill=(30, 30, 30), font=font(52))
for j, (_, t) in enumerate(cols):
    d.text((j * 3 * TW + 30, 92), t, fill=(60, 60, 60), font=font(34))
    for k, (_, vt) in enumerate(views):
        d.text(((j * 3 + k) * TW + 30, 136), vt, fill=(120, 120, 120), font=font(24))
for i, (slug, title) in enumerate(rows):
    y = 170 + i * (TH + LABEL)
    d.text((30, y + 18), title, fill=(30, 30, 30), font=font(36))
    for j, (sub, _) in enumerate(cols):
        for k, (v, _) in enumerate(views):
            f = os.path.join(SHOW, sub, f"{slug}_{v}.png")
            if os.path.exists(f):
                S.paste(Image.open(f).convert("RGB").resize((TW, TH), Image.LANCZOS), ((j * 3 + k) * TW, y + LABEL))
            elif k == 1:                               # no render in this colourway (the pods come in the case colour only)
                d.text(((j * 3 + k) * TW + 40, y + LABEL + TH // 2 - 20), "not rendered in this colourway", fill=(150, 150, 150), font=font(28))
S.save(os.path.join(HERE, "faceplates.png"))
print("faceplates.png written")
