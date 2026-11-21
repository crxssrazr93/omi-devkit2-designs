"""Mockup renders of each closed case for the hardware overview sheets (FreeCAD GUI, after
the builds and colour_models.py).

  exec(open("/home/crxssrazr93/Desktop/Tools/omi-devkit2/compare/overview_views.py").read())

Writes compare/overview/views/<design>_<view>.png: the closed case in the showcase look
(white case, black faceplate, soft perspective), seen low from each side (s, n, e, w),
straight down (top) and from below (under), cropped to the case on a transparent
background. compare/overview.py adds the labels.
"""
import os
import FreeCAD as App
import FreeCADGui as Gui
from PIL import Image

ROOT = "/home/crxssrazr93/Desktop/Tools/omi-devkit2/"
_src = open(ROOT + "compare/render_showcase.py").read()
exec(_src[:_src.index("VIEW_34 = camera(")])     # scene(), camera(), shoot(), SLUG
OUTV = ROOT + "compare/overview/views/"
os.makedirs(OUTV, exist_ok=True)
V = App.Vector
VIEWS = {"s": camera(V(0, 1, -0.4)), "n": camera(V(0, -1, -0.4)),
         "e": camera(V(-1, 0, -0.4)), "w": camera(V(1, 0, -0.4)),
         "usb": camera(V(0.87, -0.5, -0.4)),        # square to the triangle USB-C wall (faces 150 degrees)
         "top": camera(V(0, 0, -1), right=V(1, 0, 0)), "under": camera(V(-0.45, 0.55, 0.7))}
WANT = os.environ.get("OVERVIEW_VIEWS")
for label, path in DESIGNS + VARIANTS:
    if not os.path.exists(path):
        continue
    slug = SLUG[label]
    sc = scene(label, "closed")
    for tag, rot in VIEWS.items():
        if WANT and tag not in WANT.split(","):
            continue
        f = OUTV + f"{slug}_{tag}.png"
        shoot(sc, f, rot, (1800, 1400))
        im = Image.open(f).convert("RGBA")
        im.crop(im.getbbox()).save(f)
App.closeDocument("Showcase")
print("overview views written")
