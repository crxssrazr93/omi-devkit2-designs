"""Assembly sheets for builders (plain Python with Pillow; run after wiring.py, wiring_renders.py
and render_showcase.py).

  python3 compare/assembly.py

Writes compare/wiring/<design>_assembly.png: the labelled inside view, numbered build steps
with wire lengths, the pin by pin wiring diagram and the exploded fitting order. The steps
come from each design's README; wire lengths are the model's routes plus slack (the
triangle uses Omi's own proven lengths). Not tested.
"""
import os
import json
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W_DIR = os.path.join(HERE, "wiring")
SHOW = os.path.join(HERE, "showcase")
L = json.load(open(os.path.join(W_DIR, "wire_lengths.json")))
BG, INK, GREY, WARN = (247, 247, 245), (30, 30, 32), (95, 95, 100), (180, 40, 40)


def font(size, bold=False):
    f = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/TTF/DejaVuSans.ttf"
    return ImageFont.truetype(f, size) if os.path.exists(f) else ImageFont.load_default()


def cut(slug, key, slack):
    """Cut length suggestion: the model route (longest of the pair) plus slack, rounded up to 5 mm."""
    v = max(L[slug][key + "_plus" if key == "wire_bat" else key + "_a"], L[slug][key + "_minus" if key == "wire_bat" else key + "_b"])
    return int(-(-(v + slack) // 5) * 5)


def steps(slug):
    spk, bat = cut(slug, "wire_spk", 12), cut(slug, "wire_bat", 10)
    prep = [("Audio BFF", "Cut the top off the PicoBlade connector. Solder the short jumper from 5V to 3V."),
            ("Speaker wires", f"Solder two wires to the BFF speaker pads, about {spk} mm long." if slug != "triangle" else
             "Solder the speaker wires to the BFF speaker pads (Omi Step 5).")]
    if slug == "triangle":
        return prep + [
            ("Join the boards", "Lay both boards face up side by side. Solder the 6 joined edge pads (A0 to SCL onto D0 to D5)."),
            ("Button", "Glue the 4 x 4 button on the XIAO shield by the joined edge; solder one leg to the SDA-D4 pads and the other to the SCL-D5 pads (Omi Step 3)."),
            ("Far edge wires", "Cut five solid core wires with exactly 34 mm insulated. Join G-GND, 3V-3V3, MO-D10, MI-D9, SCK-D8 (Omi Step 4)."),
            ("Battery", "Cut black to 33 mm and red to 37 mm, strip 1 mm. Red to BAT+, black to BAT- on the XIAO underside. Check polarity twice."),
            ("Clean and test", "Clean off the flux (gently near the mic). Power it over USB-C and test before closing."),
            ("Fit", "Tape the battery centred under the boards. Drop the boards in with the USB-C in the notch."),
            ("Speaker", "Press the speaker face down on its ledge, glue the speaker seal on and seal the wire inlet."),
            ("Close", "Optional foam on the mic. Line the lid up with the USB-C notch and press until the four bumps click. Pry notch to open; the microSD is reached with the lid off.")]
    if slug == "circle":
        return prep[:1] + [
            ("Speaker wires", f"Solder two wires to the BFF speaker pads, about {max(spk, 45)} mm long (the speaker rides in the lid, so leave enough to open it)."),
            ("Battery", f"Red to BAT+, black to BAT- on the XIAO underside, about {bat} mm. Lay them flat to leave at a side edge."),
            ("Insulate", "One layer of kapton over the XIAO back and over the BFF back."),
            ("Stack", "BFF face down, XIAO face up on top, USB-C over the PicoBlade end. Gap about 0.8 mm (wires and tape)."),
            ("Link the pads", "Eleven bare 4 mm wire links in the lined up half holes: the 6 joined edge pairs, then the 5 far edge pairs (see the diagram)."),
            ("Button", "Glue the button on the XIAO shield by the joined edge; one leg to the SDA-D4 link, the other to the SCL-D5 link (Omi Step 3)."),
            ("Check and test", "Continuity on every link, no shorts to neighbours. Clean flux. Test over USB-C before closing."),
            ("Fit", "Battery between the floor ribs, PCM end to the open side, taped. Stack on top, USB-C in the notch. microSD in through the slot."),
            ("Speaker", "Wires into the notch of the lid box, speaker port up, rim sealed all round. Glue the back cover on; glue the notch."),
            ("Close", "Optional mic foam. Line up with the USB-C notch, press until the four bumps click. Pry notch to open.")]
    return prep + [
        ("Join the boards", "Same as Omi's guide: side by side, 6 joined edge pads soldered, five far edge wires (G-GND, 3V-3V3, MO-D10, MI-D9, SCK-D8)."),
        ("Button", "Glue the button on the XIAO shield by the joined edge; one leg to the SDA-D4 pads, the other to the SCL-D5 pads (Omi Step 3)."),
        ("Battery", f"Thin wire (30 AWG or thinner), about {bat} mm: it runs in the 1.0 mm gap under the XIAO. Red to BAT+, black to BAT-."),
        ("Clean and test", "Clean the flux. Test over USB-C before closing."),
        ("Speaker", "Press it face down onto its ledge, glue the seal plate on, glue the wire notch shut."),
        ("Fit", "Boards on the two rails with the USB-C in the notch. Battery into its column between the ribs."),
        ("Close", "Snap the lid on (four bumps); pry notch to open."),
        ("microSD", "Card in, then slide the door into its slot in the side wall, grip grooves out, until it clicks.")]


def wrap(d, text, f, width):
    words, line, out = text.split(" "), "", []
    for w in words:
        if d.textlength((line + " " + w).strip(), font=f) > width:
            out.append(line); line = w
        else:
            line = (line + " " + w).strip()
    return out + [line]


def fit(im, w):
    return im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)


NAMES = {"triangle": "Triangle v2 plus", "circle": "Circle", "rectangle_502030": "Rectangle 502030",
         "rectangle_502040": "Rectangle 502040"}
for slug, name in NAMES.items():
    inside = Image.open(os.path.join(W_DIR, f"{slug}_inside.png")).convert("RGB")
    diag = Image.open(os.path.join(W_DIR, "wiring_folded.png" if slug == "circle" else "wiring_side_by_side.png")).convert("RGB")
    expl = Image.open(os.path.join(SHOW, f"{slug}_3_exploded.png")).convert("RGB")
    LW, RW, PAD = 1640, 1080, 40
    inside, diag, expl = fit(inside, LW), fit(diag, LW), fit(expl, RW)
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    fs, fb = font(25), font(27, True)
    rows = []
    for i, (h, t) in enumerate(steps(slug)):
        rows.append((i + 1, h, wrap(probe, t, fs, RW - 110)))
    steps_h = 70 + sum(48 + 33 * len(r[2]) for r in rows)
    top_h = max(inside.height, steps_h)
    H = 170 + top_h + PAD + max(diag.height, expl.height + 50) + 60
    S = Image.new("RGB", (PAD * 3 + LW + RW, H), BG)
    d = ImageDraw.Draw(S)
    d.text((PAD, 30), f"{name}: assembly", fill=INK, font=font(52, True))
    d.text((PAD, 100), "Not built or tested yet. Check every connection against Omi's circuit diagram, and dry fit "
                       "before soldering to length. Wire lengths are from the model plus slack: measure in place.",
           fill=WARN, font=font(24))
    y0 = 170
    S.paste(inside, (PAD, y0))
    x = PAD * 2 + LW
    d.text((x, y0), "Build steps", fill=INK, font=font(34, True))
    y = y0 + 64
    for n, h, lines in rows:
        d.ellipse([x, y, x + 40, y + 40], fill=(40, 40, 44))
        d.text((x + 20, y + 20), str(n), fill=(255, 255, 255), font=font(22, True), anchor="mm")
        d.text((x + 56, y + 4), h, fill=INK, font=fb)
        for j, l in enumerate(lines):
            d.text((x + 56, y + 42 + j * 33), l, fill=GREY, font=fs)
        y += 48 + 33 * len(lines)
    y1 = y0 + top_h + PAD
    S.paste(diag, (PAD, y1))
    d.text((x, y1), "Fitting order, bottom to top", fill=INK, font=font(30, True))
    S.paste(expl, (x, y1 + 50))
    S.save(os.path.join(W_DIR, f"{slug}_assembly.png"))
print("assembly sheets written")
