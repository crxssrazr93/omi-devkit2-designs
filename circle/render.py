"""Render the image sheets. Run inside the FreeCAD GUI after omi_circle.py."""
import os, FreeCAD as App, FreeCADGui as Gui, Part
from PIL import Image, ImageDraw, ImageFont, ImageChops
HERE = globals().get("RENDER_DIR", "/home/crxssrazr93/Desktop/Tools/omi-devkit2/circle/renders")
DOC = globals().get("RENDER_DOC", "OmiCircle")
d = App.getDocument(DOC); vo = Gui.getDocument(DOC); v = vo.activeView()
v.setAnimationEnabled(False)
R = App.Rotation; X = App.Vector(1, 0, 0); Z = App.Vector(0, 0, 1)
RED = (0.93, 0.93, 0.91)   # case colour: off white
for n in ("base", "lid_high_tolerance", "lid_low_tolerance", "sd_door"):
    if d.getObject(n): vo.getObject(n).ShapeColor = RED
if d.getObject("lid_inlay"): vo.getObject("lid_inlay").ShapeColor = (0.12, 0.12, 0.14)
if d.getObject("speaker_back_cover"): vo.getObject("speaker_back_cover").ShapeColor = RED
# components in their real colours (components_coloured, written by compare/colour_models.py)
def leaves(o):
    out = []
    for c in getattr(o, "Group", []):
        out += leaves(c) if hasattr(c, "Group") else ([c] if c.TypeId.startswith("Part::") and c.Shape.Faces else [])
    return out
G = [o.Name for o in leaves(d.getObject("components_coloured"))]; tmp = []
def gshape(n):          # shape in global coordinates (board parts sit inside App::Part containers)
    o = d.getObject(n); s = o.Shape.copy(); s.Placement = o.getGlobalPlacement(); return s
def colours_of(n):
    o = vo.getObject(n); dc = list(o.DiffuseColor)
    return dc if len(dc) == len(d.getObject(n).Shape.Faces) else None
def main_colour(n):
    dc = colours_of(n)
    if not dc: return vo.getObject(n).ShapeColor
    return max(set(tuple(c) for c in dc), key=lambda c: sum(1 for x in dc if tuple(x) == c))
v.viewIsometric(); Gui.updateGui(); ISO = v.getCameraOrientation()
def add(name, shape, color):
    o = d.addObject("Part::Feature", name); o.Shape = shape; vo.getObject(name).ShapeColor = color; tmp.append(name); return name
def show(names):
    for o in d.Objects:
        if o.TypeId.startswith("Part::"): vo.getObject(o.Name).Visibility = o.Name in names
def snap(path, rot):
    v.setCameraOrientation(rot); Gui.updateGui(); v.fitAll(); Gui.updateGui()
    v.saveImage(path, 1200, 900, "White")
def sheet(folder, out, cols, tw, th):
    files = sorted(f for f in os.listdir(folder) if f[0].isdigit())
    tiles = []
    for f in files:
        im = Image.open(os.path.join(folder, f)).convert("RGB")
        bb = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).getbbox()
        if bb: im = im.crop((max(bb[0]-30, 0), max(bb[1]-30, 0), min(bb[2]+30, im.width), min(bb[3]+30, im.height)))
        im.thumbnail((tw-20, th-50)); t = Image.new("RGB", (tw, th), "white"); t.paste(im, ((tw-im.width)//2, 40))
        ImageDraw.Draw(t).text((10, 10), f[3:-4].replace("_", " "), fill="black", font=ImageFont.load_default(size=20)); tiles.append(t)
    rows = (len(tiles)+cols-1)//cols; S = Image.new("RGB", (tw*cols, th*rows), "white")
    for i, t in enumerate(tiles): S.paste(t, ((i % cols)*tw, (i//cols)*th))
    S.save(out)
main = os.path.join(HERE, "views"); ang = os.path.join(HERE, "angles")
for f in (main, ang):
    os.makedirs(f, exist_ok=True)
    for x in os.listdir(f):
        os.remove(os.path.join(f, x))
both = [n for n in ("base", "lid_high_tolerance", "lid_inlay", "sd_door", "speaker_back_cover") if d.getObject(n)]
O = {"top": R(), "bottom": R(X, 180), "front": R(X, 90), "rear": R(Z, 180).multiply(R(X, 90)),
     "left": R(Z, -90).multiply(R(X, 90)), "iso": ISO, "iso_usb": R(Z, 180).multiply(ISO)}
show(both)
snap(f"{main}/01_assembled_iso.png", O["iso"]); snap(f"{main}/02_assembled_iso_from_north.png", O["iso_usb"])
snap(f"{main}/03_top.png", O["top"]); snap(f"{main}/04_bottom.png", O["bottom"])
snap(f"{main}/05_north_side_tab.png", O["rear"]); snap(f"{main}/06_south_side.png", O["front"])
show(["base"]); snap(f"{main}/07_base_open_iso.png", O["iso"])
show(["base"]+G); snap(f"{main}/08_base_with_parts_iso.png", O["iso"]); snap(f"{main}/09_base_with_parts_top.png", O["top"])
fl = d.lid_high_tolerance.Shape.copy(); fl.rotate(App.Vector(0, 0, 15), X, 180)
show([add("flip_lid", fl, RED)]); snap(f"{main}/10_lid_underside_iso.png", O["iso"]); snap(f"{main}/11_lid_underside.png", O["top"])
ex = []
for n, dz in [x for x in [("base", 0), ("lid_high_tolerance", 16), ("lid_inlay", 16), ("sd_door", 0), ("speaker_back_cover", 12)] if d.getObject(x[0])]+[(g, 0 if d.getObject(g).Label.startswith("battery") else (16 if d.getObject(g).Label.startswith("speaker") else 8)) for g in G]:
    s = gshape(n); s.translate(App.Vector(0, 0, dz)); ex.append(add("ex_"+n, s, main_colour(n)))
    if colours_of(n): vo.getObject("ex_"+n).DiffuseColor = colours_of(n)
show(ex); snap(f"{main}/12_exploded.png", O["iso"])
half = Part.makeBox(200, 200, 60, App.Vector(globals().get("SECTION_X", 0), -100, -5)); sec = []
for n in both+G:
    cut = gshape(n).common(half)
    if cut.Faces: sec.append(add("sec_"+n, cut, main_colour(n)))
show(sec); snap(f"{main}/13_section_side.png", O["left"])
snap(f"{main}/14_section_iso.png", R(Z, -120).multiply(R(X, 65)))
for t in tmp: d.removeObject(t)
show(both)
# models are saved with the lanyard tab pointing +y (north)
names = {0: "south", 45: "southwest", 90: "west", 135: "northwest", 180: "north_tab", 225: "northeast", 270: "east", 315: "southeast"}
i = 1
for a, n in names.items(): snap(f"{ang}/{i:02d}_side_{a:03d}_{n}.png", R(Z, -a).multiply(R(X, 90))); i += 1
for a in (0, 90, 180, 270): snap(f"{ang}/{i:02d}_above_{a:03d}.png", R(Z, -a).multiply(R(X, 55))); i += 1
for a in (0, 90, 180, 270): snap(f"{ang}/{i:02d}_below_{a:03d}.png", R(Z, -a).multiply(R(X, 125))); i += 1
for name, (shape, view_dir) in globals().get("EXTRA_VIEWS", {}).items():   # design specific close-ups (cropped shapes)
    n = add("x_" + name, shape, RED); show([n]); snap(f"{main}/{name}.png", App.Rotation(App.Vector(0, 0, -1), view_dir))
    d.removeObject(n)
show(both)
sheet(main, os.path.join(HERE, "contact_sheet.png"), 3, 580, 450)
sheet(ang, os.path.join(HERE, "contact_sheet_angles.png"), 4, 460, 350)
v.viewIsometric(); v.fitAll()
print("rendered")
