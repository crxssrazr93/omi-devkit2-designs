"""Dimension sheets with mm rulers (run inside the FreeCAD GUI, after the builds).

  exec(open("/home/crxssrazr93/Desktop/Tools/omi-devkit2/compare/dimensions.py").read())

For every design writes compare/dimensions/<design>.png (black case, white inlay): the closed case seen from the
top, the front (south) and the side (east), all at the same scale, each with a ruler
along the bottom (horizontal size) and the left (vertical size). The rulers start at the
case edge, so the reading at the far edge is the size. The lanyard tab is included.
"""
import os
import FreeCAD as App
import FreeCADGui as Gui
from PIL import Image, ImageDraw, ImageFont

ROOT = "/home/crxssrazr93/Desktop/Tools/omi-devkit2/"
_src = open(ROOT + "compare/render_compare.py").read()
exec(_src[:_src.index("ISO = R(")])          # DESIGNS, VARIANTS, open_doc, RED, DARK
OUTD = ROOT + "compare/dimensions/"
os.makedirs(OUTD, exist_ok=True)
PPM = 16                                     # pixels per mm on the sheet
RULER = 70                                   # ruler band thickness in px
BG, INK, RULER_BG = (245, 245, 243), (70, 70, 72), (214, 214, 210)
SLUG = {"Triangle v2 plus": "triangle", "Circle": "circle", "Rectangle (502030)": "rectangle_502030",
        "Rectangle (502040)": "rectangle_502040", "Triangle v2 plus, Tron Ares face": "triangle_tron",
        "Circle, Tron Legacy face": "circle_tron"}


def font(size):
    for f in ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/noto/NotoSans-Regular.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def shot(sc, view, path):
    v = Gui.getDocument(sc.Name).ActiveView
    v.setAnimationEnabled(False)
    v.setCameraType("Orthographic")
    getattr(v, view)()
    Gui.updateGui()
    v.fitAll()
    Gui.updateGui()
    v.saveImage(path, 2400, 2400, "Transparent")
    im = Image.open(path).convert("RGBA")
    return im.crop(im.getbbox())


PAD = 24                                     # room for the "0" label before the first tick


def ruler(length_mm, horizontal):
    """A ruler image: mm ticks, longer every 5, numbered every 10 (closer when short), and
    the exact size in red at the far end. The first tick is PAD px in from the start."""
    L = int(round(length_mm * PPM))
    step = 2 if length_mm < 15 else (5 if length_mm < 30 else 10)
    f, fr = font(18), font(19)
    if horizontal:
        im = Image.new("RGB", (PAD + L + 110, RULER), RULER_BG)
        d = ImageDraw.Draw(im)
        for mm in range(int(length_mm) + 1):
            t = 10 if mm % 5 else (18 if mm % 10 else 26)
            p = PAD + int(round(mm * PPM))
            d.line([(p, 0), (p, t)], fill=INK, width=2)
            if mm % step == 0 and mm < length_mm - 1.5:
                d.text((p, t + 2), str(mm), fill=INK, font=f, anchor="mt")
        e = PAD + L
        d.line([(e, 0), (e, 40)], fill=(180, 40, 40), width=3)
        d.text((e, 44), f"{length_mm:.1f} mm", fill=(180, 40, 40), font=fr, anchor="mt")
    else:
        im = Image.new("RGB", (RULER + 30, PAD + L + 40), RULER_BG)
        W_, H_ = im.size
        d = ImageDraw.Draw(im)
        for mm in range(int(length_mm) + 1):
            t = 10 if mm % 5 else (18 if mm % 10 else 26)
            p = H_ - PAD - int(round(mm * PPM))
            d.line([(W_ - t, p), (W_ - 1, p)], fill=INK, width=2)
            if mm % step == 0 and mm < length_mm - 1.5:
                d.text((W_ - t - 4, p), str(mm), fill=INK, font=f, anchor="rm")
        e = H_ - PAD - L
        d.line([(W_ - 40, e), (W_ - 1, e)], fill=(180, 40, 40), width=3)
        d.text((W_ - 44, e), f"{length_mm:.1f}", fill=(180, 40, 40), font=fr, anchor="rm")
    return im


def panel(im, w_mm, h_mm, title):
    """View scaled to PPM with a ruler under it and one on its left (both start at the case edge)."""
    im = im.resize((int(round(w_mm * PPM)), int(round(h_mm * PPM))), Image.LANCZOS)
    hr, vr = ruler(w_mm, True), ruler(h_mm, False)
    x0, y0 = vr.width, 50 + 40                 # view position (vertical ruler has 40 px above its top tick)
    P = Image.new("RGB", (x0 + hr.width - PAD + 10, y0 + im.height + RULER + 10), BG)
    d = ImageDraw.Draw(P)
    d.text((x0, 8), title, fill=(30, 30, 30), font=font(26))
    P.paste(im, (x0, y0), im)
    P.paste(vr, (0, y0 + im.height + PAD - vr.height))
    P.paste(hr, (x0 - PAD, y0 + im.height))
    d.text((6, y0 + im.height + RULER - 22), "mm", fill=INK, font=font(18))
    return P


SIZES = {}
for label, path in DESIGNS + VARIANTS:
    if not os.path.exists(path):
        continue
    doc = open_doc(path)
    if "DimScene" in App.listDocuments():
        App.closeDocument("DimScene")
    sc = App.newDocument("DimScene")
    shapes = []
    for n in ("base", "lid_high_tolerance", "sd_door", "lid_inlay"):
        o = doc.getObject(n)
        if o:
            p = sc.addObject("Part::Feature", n)
            p.Shape = o.Shape
            p.ViewObject.ShapeColor = RED if n == "lid_inlay" else DARK      # black case, white inlay
            p.ViewObject.LineColor = (0.55, 0.55, 0.58)
            shapes.append(o.Shape)
    sc.recompute()
    bb = shapes[0].BoundBox
    for s in shapes[1:]:
        bb.add(s.BoundBox)
    tmp = OUTD + "_tmp.png"
    top = panel(shot(sc, "viewTop", tmp), bb.XLength, bb.YLength, "Top")
    front = panel(shot(sc, "viewFront", tmp), bb.XLength, bb.ZLength, "Front (south side)")
    side = panel(shot(sc, "viewRight", tmp), bb.YLength, bb.ZLength, "Side (east side)")
    os.remove(tmp)
    W = max(top.width, front.width + side.width + 20) + 40
    H = 110 + top.height + 20 + max(front.height, side.height) + 20
    S = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(S)
    d.text((30, 22), label, fill=(30, 30, 30), font=font(40))
    d.text((30, 72), f"{bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.1f} mm overall, lanyard tab included",
           fill=(90, 90, 90), font=font(22))
    S.paste(top, (20, 110))
    S.paste(front, (20, 110 + top.height + 20))
    S.paste(side, (20 + front.width + 20, 110 + top.height + 20))
    S.save(OUTD + SLUG[label] + ".png")
    SIZES[SLUG[label]] = [round(bb.XLength, 1), round(bb.YLength, 1), round(bb.ZLength, 1)]
    App.closeDocument("DimScene")
import json
json.dump(SIZES, open(OUTD + "sizes.json", "w"), indent=1)
print("dimension sheets written")
