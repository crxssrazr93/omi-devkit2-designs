"""Put real coloured components into every design's FreeCAD file (run in the FreeCAD GUI
after the builds, which run headless and cannot store colours).

  exec(open("/home/crxssrazr93/Desktop/Tools/omi-devkit2/compare/colour_models.py").read())

Each file gets a group "components_coloured": the XIAO and the Audio BFF from the makers'
models, recoloured face by face like the real boards (part_colours.py), and the battery,
speaker, button and microSD card built up like the real parts. The plain
"components_reference" group (used for the fit checks) is kept but hidden. The printed
parts get the case colours (off white, dark inlay).
"""
import FreeCAD as App
import FreeCADGui as Gui

ROOT = "/home/crxssrazr93/Desktop/Tools/omi-devkit2/"
_src = open(ROOT + "compare/render_compare.py").read()
exec(_src[:_src.index("ISO = R(")])          # DESIGNS, design_parts, board_matrices, insert_coloured, dress

for label, path in DESIGNS + VARIANTS:
    doc = open_doc(path)
    def drop(o):                              # delete a group and everything under it
        for c in list(getattr(o, "Group", [])):
            drop(c)
        if doc.getObject(o.Name):
            doc.removeObject(o.Name)
    old = doc.getObject("components_coloured")
    if old:
        drop(old)
    shell, comps, N = design_parts(label, doc)
    mats = board_matrices(label, comps)
    grp = doc.addObject("App::DocumentObjectGroup", "components_coloured")
    for step, key in (("xiao_nrf52840_v15.step", "xiao"), ("audio_bff_5769.step", "audio_bff")):
        for o in insert_coloured(doc, step, N.multiply(mats[key])):
            o.Label = key + "_model"
            grp.addObject(o)
    for n, s in comps.items():
        if n.startswith(("xiao", "audio_bff")):
            continue
        for k, (piece, col, what) in enumerate(dress(n, s.transformed(N))):
            o = doc.addObject("Part::Feature", f"{n}_{k}")
            o.Label = f"{n} ({what})"
            o.Shape = piece
            o.ViewObject.ShapeColor = col
            grp.addObject(o)
    ref = doc.getObject("components_reference")
    if ref:
        for o in ref.Group:
            o.ViewObject.Visibility = False
    for n in ("base", "lid_high_tolerance", "lid_low_tolerance", "sd_door", "speaker_back_cover"):
        if doc.getObject(n):
            doc.getObject(n).ViewObject.ShapeColor = RED
    if doc.getObject("lid_low_tolerance"):
        doc.getObject("lid_low_tolerance").ViewObject.Visibility = False
    if doc.getObject("lid_inlay"):
        doc.getObject("lid_inlay").ViewObject.ShapeColor = DARK
    doc.recompute()
    doc.save()
    print(label, "coloured components saved")
