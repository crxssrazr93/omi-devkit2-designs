"""The current designs side by side, closed: compare/comparison.png.

  python3 compare/lineup.py      (after the showcase renders)
"""
import json, os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SHOW = os.path.join(HERE, "showcase")
SIZES = json.load(open(os.path.join(HERE, "dimensions", "sizes.json")))
POD = (51.9, 51.9, 13.7)
ITEMS = [("triangle", "Triangle v2 plus", SIZES["triangle"]), ("rectangle_502030", "Rectangle 502030", SIZES["rectangle_502030"]),
         ("rectangle_502040", "Rectangle 502040", SIZES["rectangle_502040"]), ("circle_smooth_pod", "Smooth pod", POD)]
TW, TH = 800, 600


def font(size):
    for f in ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/noto/NotoSans-Regular.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


top = 200
S = Image.new("RGB", (TW * len(ITEMS), top + TH), (245, 245, 243))
d = ImageDraw.Draw(S)
d.text((30, 24), "Omi DK2 enclosures, closed", fill=(30, 30, 30), font=font(52))
for i, (slug, title, (w, l, h)) in enumerate(ITEMS):
    x = i * TW
    d.text((x + 30, 110), title, fill=(30, 30, 30), font=font(38))
    d.text((x + 30, 156), f"{w} x {l} x {h} mm" if slug != "circle_smooth_pod" else f"{w} mm across, {h} thick", fill=(110, 110, 110), font=font(28))
    S.paste(Image.open(os.path.join(SHOW, slug + "_1_closed.png")).convert("RGB").resize((TW, TH), Image.LANCZOS), (x, top))
S.save(os.path.join(HERE, "comparison.png"))
print("comparison.png written", S.size)
