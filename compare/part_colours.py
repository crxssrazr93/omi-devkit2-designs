"""Real world colours for every component (shared by the renders and the FreeCAD files).

The makers' STEP files carry colours, but not the real ones (Adafruit's Audio BFF comes
in olive with a grey connector; the real board is black with gold pads and a cream JST).
These rules recolour the imported models face by face to match the product photos:

  Seeed XIAO nRF52840   black PCB, gold castellated pads, steel shield with a white
                        printed label on top, steel USB-C, blue chip antenna
  Adafruit Audio BFF    black PCB, gold (ENIG) pads, steel microSD socket, cream JST/PicoBlade
                        connector, black QFN amplifier, tin ends on the small passives
The stand-ins (battery, speaker, button, card) are built up like the real parts by dress().
"""
import FreeCAD as App
import Part

V = App.Vector
BLACK_PCB = (0.07, 0.07, 0.08)
GOLD = (0.85, 0.68, 0.40)
STEEL = (0.76, 0.77, 0.79)
TIN = (0.80, 0.80, 0.80)
CREAM = (0.94, 0.87, 0.74)
LABEL_WHITE = (0.93, 0.93, 0.91)
SILK = (0.90, 0.90, 0.88)


def _key(c):
    return tuple(round(x, 2) for x in c[:3])


def _rule_bff(label, key, face):
    if label.startswith("53398"):                    # Molex PicoBlade (speaker plug): cream body
        return CREAM
    return {(0.47, 0.43, 0.27): BLACK_PCB,           # board
            (0.98, 0.83, 0.66): GOLD,                # pads
            (0.63, 0.63, 0.63): STEEL,               # microSD socket shell
            (0.96, 0.96, 0.96): TIN, (1.0, 1.0, 1.0): TIN,
            (0.89, 0.71, 0.05): (0.78, 0.66, 0.48)}.get(key)   # 0805 ceramic body


def _rule_xiao(label, key, face, top):
    if key == (0.63, 0.63, 0.63):                    # shield, USB-C, caps
        try:                                         # the big flat top of the shield carries the label
            if face.Area > 60 and face.Surface.TypeId == "Part::GeomPlane" and face.BoundBox.YMin > top - 0.05:
                return LABEL_WHITE
        except Exception:
            pass
        return STEEL
    return {(0.96, 0.9, 0.65): GOLD,                 # castellated pads
            (0.51, 0.45, 0.37): SILK,                # silkscreen
            (0.1, 0.1, 0.1): BLACK_PCB}.get(key)


def recolour(objs, board):
    """Recolour imported STEP objects (board: 'xiao' or 'audio_bff') face by face."""
    parts = [o for o in objs if o.TypeId.startswith("Part::") and getattr(o, "Shape", None) and o.Shape.Faces]
    top = None
    if board == "xiao":                              # raw STEP: y is up; shield top is the highest big grey face
        cand = []
        for o in parts:
            vo = o.ViewObject
            dc = list(vo.DiffuseColor)
            if len(dc) != len(o.Shape.Faces):
                dc = [vo.ShapeColor] * len(o.Shape.Faces)
            for f, c in zip(o.Shape.Faces, dc):
                if _key(c) == (0.63, 0.63, 0.63) and f.Area > 60:
                    cand.append(f.BoundBox.YMin)
        top = max(cand) if cand else 1e9
    for o in parts:
        vo = o.ViewObject
        dc = list(vo.DiffuseColor)
        if len(dc) != len(o.Shape.Faces):
            dc = [vo.ShapeColor] * len(o.Shape.Faces)
        new = []
        for f, c in zip(o.Shape.Faces, dc):
            k = _key(c)
            col = _rule_bff(o.Label, k, f) if board == "audio_bff" else _rule_xiao(o.Label, k, f, top)
            new.append((col + (c[3] if len(c) > 3 else 0.0,)) if col else tuple(c))
        vo.DiffuseColor = new


def _box(b, x0=0, x1=1, y0=0, y1=1, z0=0, z1=1):
    return Part.makeBox((x1 - x0) * b.XLength, (y1 - y0) * b.YLength, (z1 - z0) * b.ZLength,
                        V(b.XMin + x0 * b.XLength, b.YMin + y0 * b.YLength, b.ZMin + z0 * b.ZLength))


def dress(name, shape):
    """Stand-in parts built up like the real ones: list of (shape, colour, label)."""
    b = shape.BoundBox
    if name.startswith("button"):            # 4 x 4 tactile switch: black body, steel plate, black actuator
        c = b.Center
        return [(_box(b, z1=0.62), (0.06, 0.06, 0.07), "switch body"),
                (_box(b, 0.04, 0.96, 0.04, 0.96, 0.62, 0.74), STEEL, "switch plate"),
                (Part.makeCylinder(0.25 * min(b.XLength, b.YLength), 0.26 * b.ZLength,
                                   V(c.x, c.y, b.ZMin + 0.74 * b.ZLength)), (0.10, 0.10, 0.11), "switch actuator")]
    if name.startswith("battery"):           # LiPo pouch, yellow kapton over the protection board end
        along_x = b.XLength > b.YLength
        ends = [(0, 0.12), (0.88, 1)]

        def part(f):
            return shape.common(_box(b, *(f if along_x else (0, 1)), *((0, 1) if along_x else f)))
        pcm = min(ends, key=lambda f: part(f).BoundBox.ZMax if part(f).Solids else 0)
        tape = part(pcm)
        return [(shape.cut(tape), (0.70, 0.72, 0.75), "LiPo pouch"), (tape, (0.93, 0.70, 0.12), "kapton over PCM")]
    if name.startswith("speaker"):           # black frame, grey back plate
        return [(shape, (0.07, 0.07, 0.08), "speaker frame"),
                (_box(b, 0.12, 0.88, 0.1, 0.9, 1.0, 1.03), (0.42, 0.43, 0.46), "speaker back plate")]
    if name.startswith("sd_card"):           # black microSD with a printed label
        return [(shape, (0.08, 0.08, 0.09), "microSD card"),
                (_box(b, 0.1, 0.9, 0.1, 0.9, 1.0, 1.06), (0.16, 0.30, 0.66), "microSD label")]
    return [(shape, (0.6, 0.6, 0.6), name)]
