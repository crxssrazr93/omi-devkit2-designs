"""Coloured wiring diagrams (plain Python with Pillow, no FreeCAD needed).

  python3 compare/wiring.py

Writes compare/wiring/wiring_side_by_side.png (triangle and rectangle: the two boards lie
flat next to each other, as in Omi's guide) and compare/wiring/wiring_folded.png (circle: the
Audio BFF folded face down under the XIAO). The circuit is Omi's triangle v2 circuit
(omi/hardware/triangle v2 w memory/pics/circuit.jpg); only the way the boards are joined
changes. Not tested: check against Omi's diagram before soldering.
"""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "wiring")
os.makedirs(OUT, exist_ok=True)

BG = (247, 247, 245)
PCB = (22, 22, 24)
GOLD = (214, 172, 96)
STEEL = (190, 192, 196)
CREAM = (238, 222, 190)
LABEL = (236, 236, 232)
INK = (35, 35, 38)
GREY = (110, 110, 115)
EDGE = (232, 120, 30)       # joined edge links
LONG = (225, 190, 40)       # far edge wires (yellow, as in Omi's photos)
FOLD = (40, 100, 210)       # far edge links when folded
RED, BLACK = (210, 40, 40), (30, 30, 30)
JUMP = (200, 40, 160)
BTN = (40, 150, 90)          # button legs
WARN = (180, 40, 40)

BFF_L = ["5V", "G", "3V", "MO", "MI", "SCK", "RX"]
BFF_R = ["A0", "A1", "A2", "A3", "SDA", "SCL", "TX"]
XIAO_L = ["D0", "D1", "D2", "D3", "D4", "D5", "D6"]
XIAO_R = ["5V", "GND", "3V3", "D10", "D9", "D8", "D7"]
FAR = [("G", "GND"), ("3V", "3V3"), ("MO", "D10"), ("MI", "D9"), ("SCK", "D8")]


def font(size, bold=False):
    names = ["DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"]
    for d in ("/usr/share/fonts/TTF/", "/usr/share/fonts/truetype/dejavu/"):
        for n in names:
            if os.path.exists(d + n):
                return ImageFont.truetype(d + n, size)
    return ImageFont.load_default()


F, FB, FS, FT = font(22), font(24, True), font(19), font(40, True)
PITCH, BW, BH = 54, 300, 470


def board(d, x, y, name, left, right, top_label, bottom_label, kind):
    """Board outline with castellated pads; returns {pad name: (x, y)} for both columns."""
    d.rounded_rectangle([x, y, x + BW, y + BH], 26, fill=PCB)
    d.text((x + BW / 2, y + BH + 16), name, fill=INK, font=FB, anchor="mt")
    pads = {}
    for i, (l, r) in enumerate(zip(left, right)):
        py = y + 88 + i * PITCH
        for px, n, side in ((x, l, "l"), (x + BW, r, "r")):
            d.ellipse([px - 13, py - 13, px + 13, py + 13], fill=GOLD)
            d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=PCB)
            tx = px + 22 if side == "l" else px - 22
            d.text((tx, py), n, fill=LABEL, font=F, anchor="lm" if side == "l" else "rm")
            pads[(side, n)] = (px, py)
    if kind == "xiao":
        d.rectangle([x + BW / 2 - 50, y - 12, x + BW / 2 + 50, y + 46], fill=STEEL)          # USB-C
        d.text((x + BW / 2, y + 17), "USB-C", fill=INK, font=FS, anchor="mm")
        d.rectangle([x + 80, y + 120, x + BW - 80, y + 300], fill=(205, 207, 210))          # shield
        d.text((x + BW / 2, y + 210), "shield", fill=GREY, font=FS, anchor="mm")
    else:
        d.rectangle([x + 95, y + 16, x + 175, y + 60], fill=CREAM)                          # cut PicoBlade
        d.text((x + 135, y + 70), "speaker pads", fill=LABEL, font=FS, anchor="mt")
        d.rectangle([x + 70, y + 200, x + BW - 70, y + 390], fill=STEEL)                    # microSD socket
        d.text((x + BW / 2, y + 295), "microSD", fill=INK, font=FS, anchor="mm")
    if bottom_label:
        d.text((x + BW / 2, y + BH - 22), bottom_label, fill=LABEL, font=FS, anchor="mm")
    return pads


def battery(d, x, y):
    d.rounded_rectangle([x, y, x + 300, y + 190], 14, fill=(184, 186, 192))
    d.rectangle([x, y, x + 46, y + 190], fill=(232, 178, 30))
    d.text((x + 175, y + 80), "LiPo 502030", fill=INK, font=FB, anchor="mm")
    d.text((x + 175, y + 114), "(or 502040)", fill=INK, font=F, anchor="mm")
    return (x + 23, y + 70), (x + 23, y + 120)       # red, black wire exits


def speaker(d, x, y):
    d.rounded_rectangle([x, y, x + 170, y + 100], 10, fill=(18, 18, 20))
    d.rectangle([x + 22, y + 18, x + 148, y + 82], fill=(105, 106, 110))
    d.text((x + 85, y + 120), "speaker 8 ohm", fill=INK, font=F, anchor="mt")
    return (x + 150, y + 30), (x + 150, y + 70)


def wire(d, pts, col, w=6):
    d.line(pts, fill=col, width=w, joint="curve")
    for p in (pts[0], pts[-1]):
        d.ellipse([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6], fill=col)


def diagram(folded):
    W, H = 1900, 1400
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    title = ("Wiring, circle (Audio BFF folded under the XIAO)" if folded else
             "Wiring, triangle and rectangle (boards side by side)")
    d.text((50, 30), title, fill=INK, font=FT)
    d.text((50, 86), "Same circuit as Omi's triangle v2 (circuit.jpg). NOT TESTED: check every connection "
                     "against Omi's diagram before soldering.", fill=WARN, font=F)
    bx, xx, by = 360, 760, 330
    bff = board(d, bx, by, "Audio BFF (face up)", BFF_L, BFF_R, "", "", "bff")
    xiao = board(d, xx, by, "XIAO nRF52840 Sense", XIAO_L, XIAO_R, "", "mic end", "xiao")
    # joined edge: A0..SCL to D0..D5
    for i in range(6):
        p, q = bff[("r", BFF_R[i])], xiao[("l", XIAO_L[i])]
        wire(d, [p, q], EDGE, 8)
    # far edges
    for k, (a, b) in enumerate(FAR):
        p, q = bff[("l", a)], xiao[("r", b)]
        if folded:
            for (px, py), sgn in ((p, -1), (q, 1)):
                d.line([(px, py), (px + sgn * 60, py)], fill=FOLD, width=6)
                d.text((px + sgn * 70, py), str(k + 1), fill=FOLD, font=FB, anchor="rm" if sgn < 0 else "lm")
        else:
            top = by - 70 - k * 24
            lx, rx = bx - 60 - k * 24, xx + BW + 60 + k * 24
            wire(d, [p, (lx, p[1]), (lx, top), (rx, top), (rx, q[1]), q], LONG, 6)
    # jumper 5V to 3V on the BFF
    p, q = bff[("l", "5V")], bff[("l", "3V")]
    d.line([p, (p[0] - 34, p[1]), (q[0] - 34, q[1]), q], fill=JUMP, width=6, joint="curve")
    # button between the D4 and D5 joined edge links (Omi Step 3 photo; DevKit firmware drives D4
    # high and reads the button on D5). Its legs solder onto those two pad pairs.
    bxm = (bx + BW + xx) / 2
    y4, y5 = xiao[("l", "D4")][1], xiao[("l", "D5")][1]
    by6 = xiao[("l", "D6")][1]
    top = by6 + 40
    d.rectangle([bxm - 26, top, bxm + 26, top + 52], fill=(18, 18, 20))
    d.ellipse([bxm - 10, top + 16, bxm + 10, top + 36], fill=STEEL)
    l5, l4 = bxm - 14, bxm + 14
    d.line([(l5, top), (l5, y5)], fill=BTN, width=5)                        # leg to D5
    d.ellipse([l5 - 7, y5 - 7, l5 + 7, y5 + 7], fill=BTN)
    d.line([(l4, top), (l4, y5 + 11)], fill=BTN, width=5)                   # leg to D4, hops the D5 link
    d.arc([l4 - 11, y5 - 11, l4 + 11, y5 + 11], 90, 270, fill=BTN, width=5)
    d.line([(l4, y5 - 11), (l4, y4)], fill=BTN, width=5)
    d.ellipse([l4 - 7, y4 - 7, l4 + 7, y4 + 7], fill=BTN)
    d.text((bxm, top + 58), "button", fill=INK, font=FS, anchor="mt")
    # speaker to the BFF speaker pads
    s1, s2 = speaker(d, 60, by + 560)
    pads = [(bx + 115, by + 38), (bx + 155, by + 38)]
    wire(d, [s1, (s1[0] + 60, s1[1]), (s1[0] + 60, by - 150), (pads[0][0], by - 150), pads[0]], RED, 5)
    wire(d, [s2, (s2[0] + 80, s2[1]), (s2[0] + 80, by - 175), (pads[1][0], by - 175), pads[1]], BLACK, 5)
    # battery to the XIAO back pads (inset of the underside)
    ix, iy = 1180, 760
    d.rounded_rectangle([ix, iy, ix + 220, iy + 330], 20, fill=PCB)
    d.text((ix + 110, iy - 14), "XIAO underside", fill=INK, font=FB, anchor="mb")
    plus, minus = (ix + 150, iy + 150), (ix + 150, iy + 200)
    for p, t in ((plus, "BAT+"), (minus, "BAT-")):
        d.rectangle([p[0] - 16, p[1] - 12, p[0] + 16, p[1] + 12], fill=GOLD)
        d.text((p[0] - 26, p[1]), t, fill=LABEL, font=FS, anchor="rm")
    r_out, b_out = battery(d, 1520, iy + 70)
    wire(d, [plus, (1470, plus[1]), (1470, r_out[1]), r_out], RED, 6)
    wire(d, [minus, (1490, minus[1]), (1490, b_out[1]), b_out], BLACK, 6)
    d.text((ix, iy + 350), "red to BAT+, black to BAT-.", fill=INK, font=F)
    d.text((ix, iy + 380), "Wrong polarity kills the XIAO.", fill=WARN, font=F)
    # legend
    lx, ly = 1290, 300
    rows = [(EDGE, "Joined edge, 6 links: A0-D0, A1-D1, A2-D2, A3-D3, SDA-D4, SCL-D5"
             + ("  (4 mm vertical links once folded)" if folded else "  (soldered edge to edge)")),
            (FOLD if folded else LONG, "Far edge, 5 links: G-GND, 3V-3V3, MO-D10, MI-D9, SCK-D8"
             + ("  (4 mm vertical links, matched by number)" if folded else "  (34 mm wires)")),
            (JUMP, "Jumper on the BFF: 5V to 3V"),
            (RED, "Speaker: 2 wires to the cut PicoBlade pads"),
            (BTN, "Button: legs on the SDA-D4 and SCL-D5 joined pads (Omi Step 3); press joins D4 and D5"),
            ((150, 150, 150), "Not connected: XIAO 5V and D7, BFF RX")]
    for i, (c, t) in enumerate(rows):
        y = ly + i * 70
        d.rectangle([lx, y + 4, lx + 34, y + 26], fill=c)
        words, line, lines = t.split(" "), "", []
        for w_ in words:
            if d.textlength(line + " " + w_, font=FS) > 540:
                lines.append(line); line = w_
            else:
                line = (line + " " + w_).strip()
        lines.append(line)
        for j, l in enumerate(lines):
            d.text((lx + 48, y + j * 24), l, fill=INK, font=FS)
    if folded:
        d.text((50, H - 90), "Solder the jumper, the speaker wires and the battery wires first; those pads end up inside "
                              "the stack. Then fold the BFF face down under the XIAO (USB-C over the PicoBlade end).",
               fill=INK, font=FS)
        d.text((50, H - 60), "See circle/docs/board_assembly.png for the stacked side view.", fill=INK, font=FS)
    else:
        d.text((50, H - 60), "Wire lengths and order as in Omi's guide (Steps 2 to 6). The rectangle uses the same "
                              "layout; its battery wires run in the gap under the XIAO.", fill=INK, font=FS)
    im.save(os.path.join(OUT, "wiring_folded.png" if folded else "wiring_side_by_side.png"))


diagram(False)
diagram(True)
print("wiring diagrams written")
