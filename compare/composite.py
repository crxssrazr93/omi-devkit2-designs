"""Stack the rendered views into labelled sheets (run with plain python3 after render_compare.py).

comparison.png        closed cases: iso, side, top
components_sd_in.png  lid off, boards, battery, speaker, button and the microSD card inserted
components_sd_out.png the same with the card removed
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
LABELS = ["Triangle v2 plus  47 x 42 x 13.4 mm", "Circle  43.5 dia x 15.5 mm",
          "Rectangle 502030  40.5 x 60.3 x 7.4 mm", "Rectangle 502040  40.5 x 70.3 x 7.4 mm"]
LEGEND = [("LiPo battery", (179, 184, 191)),
          ("speaker", (18, 18, 20)), ("button", (15, 15, 18)), ("microSD card", (41, 77, 168))]


def font(size):
    for f in ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "/usr/share/fonts/noto/NotoSans-Regular.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def crop(path, pad=30):
    im = Image.open(path).convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    box = ImageChops.difference(im, bg).getbbox()
    im = im.crop(box)
    out = Image.new("RGB", (im.width + 2 * pad, im.height + 2 * pad), (255, 255, 255))
    out.paste(im, (pad, pad))
    return out


def columns(im, gap=40):
    """Horizontal extents of the separate objects in a cropped render (split at white gaps)."""
    w, h = im.size
    px = im.convert("L").load()
    filled = [any(px[x, y] < 245 for y in range(0, h, 3)) for x in range(w)]
    spans, start, last = [], None, -gap
    for x, f in enumerate(filled):
        if f:
            if start is None or x - last > gap:
                if start is not None:
                    spans.append((start, last))
                start = x
            last = x
    if start is not None:
        spans.append((start, last))
    return spans


def sheet(rows, title, out, legend=False):
    ims = [crop(os.path.join(HERE, r)) for r in rows]
    w = max(i.width for i in ims)
    ims = [i.resize((w, int(i.height * w / i.width))) if i.width != w else i for i in ims]
    fl, fs = font(40), font(32)
    head = 230 + (70 if legend else 0)
    h = head + sum(i.height for i in ims) + 40
    s = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(s)
    d.text((40, 30), title, fill=(20, 20, 20), font=font(60))
    spans = columns(ims[-1])
    if len(spans) != len(LABELS):                      # fall back to equal columns
        spans = [(k * w // len(LABELS), (k + 1) * w // len(LABELS)) for k in range(len(LABELS))]
    for (x0, x1), lab in zip(spans, LABELS):
        name, size = lab.split("  ")
        cx = (x0 + x1) / 2
        for k, (txt, f, col) in enumerate(((name, fl, (40, 40, 44)), (size, fs, (90, 90, 90)))):
            d.text((cx - d.textlength(txt, font=f) / 2, 120 + k * 50), txt, fill=col, font=f)
    if legend:
        x, fz = 40, font(32)
        for name, c in LEGEND:
            d.rectangle((x, 245, x + 32, 277), fill=c, outline=(60, 60, 60))
            d.text((x + 44, 243), name, fill=(40, 40, 40), font=fz)
            x += 90 + int(d.textlength(name, font=fz))
        note = "XIAO and Audio BFF: makers' 3D models in their real colours"
        d.text((x + 10, 243), note, fill=(90, 90, 90), font=fz)
    y = head
    for i in ims:
        s.paste(i, (0, y))
        y += i.height
    s.save(os.path.join(HERE, out))


sheet(["iso.png", "side.png", "top.png"], "Omi DK2 enclosures, closed", "comparison.png")
sheet(["components_sd_in_iso.png", "components_sd_in_top.png"], "Inside, microSD card inserted (lid off)",
      "components_sd_in.png", legend=True)
sheet(["components_sd_out_iso.png", "components_sd_out_top.png"], "Inside, microSD card removed (lid off)",
      "components_sd_out.png", legend=True)
print("sheets written")
