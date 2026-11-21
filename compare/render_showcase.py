"""Product style renders: hero shots and exploded views (run inside the FreeCAD GUI).

  exec(open("/home/crxssrazr93/Desktop/Tools/omi-devkit2/compare/render_showcase.py").read())

For every design writes compare/showcase/<design>_<view>.png:
  1_closed           closed case, three quarter view
  2_open             lid off, parts inside
  3_exploded         vertical exploded stack with the parts (boards in the makers' colours)
  4_exploded_line    the same stack laid out in a line
  5_exploded_shell   printed parts only
  6_top, 7_side      closed, straight down and level from the side (for faceplates.png)
and one sheet per design (<design>_sheet.png). With SHOWCASE_INVERT=1 in the environment
the printed colours swap (black case, white inlay) and everything goes to showcase/inverted/.
"""
import os
import math
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = "/home/crxssrazr93/Desktop/Tools/omi-devkit2/"
_src = open(ROOT + "compare/render_compare.py").read()
exec(_src[:_src.index("ISO = R(")])          # shared helpers: DESIGNS, design_parts, board_matrices, ...

INVERT = os.environ.get("SHOWCASE_INVERT") == "1"
if INVERT:
    RED, DARK = (0.10, 0.10, 0.11), (0.93, 0.93, 0.91)     # case black, inlay white
SHOW = ROOT + "compare/showcase/" + ("inverted/" if INVERT else "")
os.makedirs(SHOW, exist_ok=True)
W, H = 2400, 1800
SHELL_COLOURS = {"base": RED, "lid_high_tolerance": RED, "sd_door": RED, "speaker_back_cover": RED,
                 "lid_inlay": DARK}
# exploded order, bottom to top (layer index); anything not listed goes with the boards
LAYERS = [("base", "sd_door"), ("battery",), ("speaker",), ("speaker_back_cover",),
          ("xiao", "audio_bff", "sd_card", "button"), ("lid_high_tolerance",), ("lid_inlay",)]
SLUG = {"Triangle v2 plus": "triangle", "Circle": "circle",
        "Rectangle (502030)": "rectangle_502030", "Rectangle (502040)": "rectangle_502040",
        "Triangle v2 plus, Tron Ares face": "triangle_tron", "Circle, Tron Legacy face": "circle_tron"}


def layer_of(name):
    for i, keys in enumerate(LAYERS):
        if name.startswith(keys):
            return i
    return 4


def camera(d, right=None):
    """Camera looking along d. Screen up follows +z unless `right` (a world axis) is given."""
    d = V(d).normalize()
    cz = d * -1
    if right is None:
        up = V(0, 0, 1)
        cy = (up - d * up.dot(d)).normalize()
        cx = cy.cross(cz)
    else:
        cx = (right - d * right.dot(d)).normalize()
        cy = cz.cross(cx)
    m = App.Matrix(cx.x, cy.x, cz.x, 0, cx.y, cy.y, cz.y, 0, cx.z, cy.z, cz.z, 0, 0, 0, 0, 1)
    return App.Placement(m).Rotation


def scene(label, mode, gap=12.0):
    """mode: closed, open, exploded, shell."""
    if "Showcase" in App.listDocuments():
        App.closeDocument("Showcase")
    sc = App.newDocument("Showcase")
    path = dict(DESIGNS + VARIANTS)[label]
    doc = open_doc(path)
    shell, comps, N = design_parts(label, doc)
    explode = mode in ("exploded", "shell")
    cover = doc.getObject("speaker_back_cover")
    # each layer sits GAP above the top of the layer below it (layers measured in the saved frame)
    items = dict(shell)
    if cover:
        items["speaker_back_cover"] = cover.Shape
    if mode == "exploded":
        items.update({k: v.transformed(N) for k, v in comps.items()})
    boxes = {}
    for n, sh in items.items():
        if mode == "shell" and n not in SHELL_COLOURS:
            continue
        b = sh.BoundBox
        i = layer_of(n)
        lo, hi = boxes.get(i, (b.ZMin, b.ZMax))
        boxes[i] = (min(lo, b.ZMin), max(hi, b.ZMax))
    dz, top = {}, None
    for i in sorted(boxes):
        lo, hi = boxes[i]
        dz[i] = 0.0 if top is None else max(0.0, top + gap - lo)
        top = hi + dz[i]
    lift = lambda n: App.Vector(0, 0, dz.get(layer_of(n), 0.0) if explode else 0)
    if mode != "closed":
        shell = {k: v for k, v in shell.items() if not (mode == "open" and k in ("lid_high_tolerance", "lid_inlay"))}
    if mode in ("open", "exploded"):
        mats = board_matrices(label, comps)
        for step, key in (("xiao_nrf52840_v15.step", "xiao"), ("audio_bff_5769.step", "audio_bff")):
            m = App.Matrix(); m.move(lift(key))
            insert_coloured(sc, step, m.multiply(N).multiply(mats[key]))
        comps = {k: v.transformed(N) for k, v in comps.items() if not k.startswith(("xiao", "audio_bff"))}
    else:
        comps = {}
    for n, s in shell.items():
        o = sc.addObject("Part::Feature", "p_" + n)
        o.Shape = s.translated(lift(n))
        o.ViewObject.ShapeColor = SHELL_COLOURS[n]
    for n, s in comps.items():
        for k, (piece, col, _) in enumerate(dress(n, s)):
            o = sc.addObject("Part::Feature", f"c_{n}_{k}")
            o.Shape = piece.translated(lift(n))
            o.ViewObject.ShapeColor = col
    if mode in ("exploded", "shell") and doc.getObject("speaker_back_cover"):
        o = sc.addObject("Part::Feature", "p_speaker_back_cover")
        o.Shape = doc.getObject("speaker_back_cover").Shape.translated(lift("speaker_back_cover"))
        o.ViewObject.ShapeColor = RED
    sc.recompute()
    for o in sc.Objects:                       # product look: shaded, no edge lines
        vo = getattr(o, "ViewObject", None)
        if vo and "Shaded" in vo.listDisplayModes():
            vo.DisplayMode = "Shaded"
    return sc


def shoot(sc, fname, rot, size=(W, H)):
    v = Gui.getDocument(sc.Name).ActiveView
    v.setAnimationEnabled(False)
    v.setCameraType("Perspective")
    v.getCameraNode().heightAngle.setValue(0.28)   # long lens: gentle perspective, like a product shot
    v.setCameraOrientation(rot)
    Gui.updateGui()
    v.fitAll()
    Gui.updateGui()
    v.saveImage(fname, size[0], size[1], "Transparent")


def stage(png, out, dark=False, size=(W, H)):
    """Put a transparent render on a soft studio background with a floor shadow."""
    W, H = size
    fg = Image.open(png).convert("RGBA")
    bb = fg.getbbox()
    fg = fg.crop(bb)
    s = min((W * 0.8) / fg.width, (H * 0.78) / fg.height)
    fg = fg.resize((int(fg.width * s), int(fg.height * s)), Image.LANCZOS)
    top, bot = ((58, 60, 66), (22, 23, 27)) if dark else ((236, 236, 233), (196, 197, 196))
    bg = Image.new("RGB", (W, H))
    px = ImageDraw.Draw(bg)
    for y in range(H):
        t = y / H
        px.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bot)))
    x0, y0 = (W - fg.width) // 2, (H - fg.height) // 2 - 30
    sh = Image.new("L", (W, H), 0)
    alpha = fg.split()[3].resize((fg.width, max(1, fg.height // 7)))
    sh.paste(alpha.point(lambda a: 120 if a else 0), (x0, y0 + fg.height - fg.height // 14))
    sh = sh.filter(ImageFilter.GaussianBlur(40))
    bg.paste((0, 0, 0), (0, 0), sh.point(lambda a: int(a * (0.55 if dark else 0.35))))
    bg.paste(fg, (x0, y0), fg)
    bg.save(out)


def font(size):
    for f in ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/noto/NotoSans-Regular.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def sheet(slug, title, files):
    """Closed and open on top, the two stacks in the middle, the line view full width below."""
    tw, th = 1200, 900
    ims = [Image.open(f) for f in files]
    line = ims.pop(3).resize((2 * tw, tw), Image.LANCZOS)
    ims = [im.resize((tw, th), Image.LANCZOS) for im in ims]
    S = Image.new("RGB", (tw * 2, 110 + 2 * th + tw), (245, 245, 243))
    ImageDraw.Draw(S).text((40, 28), title, fill=(30, 30, 30), font=font(56))
    for i, im in enumerate(ims):
        S.paste(im, ((i % 2) * tw, 110 + (i // 2) * th))
    S.paste(line, (0, 110 + 2 * th))
    S.save(SHOW + slug + "_sheet.png")


VIEW_34 = camera(V(-0.55, 0.62, -0.56))                    # three quarter, from the south east, above
VIEW_STACK = camera(V(-0.55, 0.72, -0.42))                 # exploded stack, lower so the gaps read
VIEW_LINE = camera(V(0.62, 0.55, -0.56), right=V(0, 0, -1))   # stack laid out left (lid) to right (base)
VIEW_TOP = camera(V(0, 0, -1), right=V(1, 0, 0))              # straight down, tab up
VIEW_SIDE = camera(V(0, 1, 0))                                # from the south, level
for label, path in DESIGNS + VARIANTS:
    if not os.path.exists(path):
        continue
    slug = SLUG[label]
    shots = [("1_closed", "closed", VIEW_34, False, 0), ("2_open", "open", VIEW_34, False, 0),
             ("3_exploded", "exploded", VIEW_STACK, False, 12.0), ("4_exploded_line", "exploded", VIEW_LINE, True, 24.0),
             ("5_exploded_shell", "shell", VIEW_STACK, False, 12.0),
             ("6_top", "closed", VIEW_TOP, False, 0), ("7_side", "closed", VIEW_SIDE, False, 0)]
    files = []
    for tag, mode, rot, dark, gap in shots:
        sc = scene(label, mode, gap)
        raw = SHOW + f"_{slug}_{tag}_raw.png"
        size = (W, W // 2) if tag == "4_exploded_line" else (W, H)
        shoot(sc, raw, rot, size)
        out = SHOW + f"{slug}_{tag}.png"
        stage(raw, out, dark, size)
        os.remove(raw)
        files.append(out)
    sheet(slug, label + (", inverted colours" if INVERT else ""), files[:5])
App.closeDocument("Showcase")
print("showcase rendered")
