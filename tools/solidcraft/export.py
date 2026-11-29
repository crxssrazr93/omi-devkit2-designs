"""Write every design's print files (export/*.step and *.stl) from its SolidCraft design.

  python3 tools/solidcraft/export.py [--out DIR] [design ...]       # from the repo root

The .sc designs are the source of the print files. Each part is the bodies named below, written
where the design has them; the STEP files keep that position. The circle and rectangle designs
hold their lids where they sit on the case, so those lids' STL files (and the inlay's) are turned
over, 180 degrees about x, to lie top face down for printing, as before. The triangle's lids are
already in Omi's print orientation. The low tolerance lid of the circle and the rectangle is the
same design with `fit` set to 0.25 mm; the triangle has Omi's two lids as bodies.
With --out the files go to DIR/<design>/ instead of <design>/export/.
"""
import json
import os
import struct
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOW_FIT = "0.25 mm"
INLAY = "Lid inlay*"          # every body whose name starts "Lid inlay"
FLIP = ("lid_high_tolerance", "lid_low_tolerance", "lid_inlay", "ring_pendant", "ring_wrist", "ring_clip")   # STL turned over (OWN designs)

# design folder -> (design file, parts); a part is (file name, bodies, low tolerance run?)
OWN = [("base", ["Base"], False), ("lid_high_tolerance", ["Lid"], False), ("lid_low_tolerance", ["Lid"], True),
       ("lid_inlay", [INLAY], False), ("speaker_back_cover", ["Speaker cover"], False)]
TRI = [("base", ["Base"], False), ("lid_high_tolerance", ["Lid (high tolerance)", "Mic insert"], False),
       ("lid_low_tolerance", ["Lid (low tolerance)", "Mic insert"], False), ("lid_inlay", [INLAY], False),
       ("speaker_seal", ["Speaker seal"], False)]
POD = [("ring_pendant", ["Pendant ring"], False), ("ring_wrist", ["Wrist ring"], False),
       ("ring_clip", ["Clip ring"], False), ("clip", ["Clip"], False)]
DESIGNS = {
    "triangle": ("triangle/solidcraft/triangle.sc", TRI),
    "triangle_tron": ("triangle_tron/solidcraft/triangle_tron.sc", TRI),
    "circle": ("circle/solidcraft/circle.sc", OWN),
    "circle_tron": ("circle_tron/solidcraft/circle_tron.sc", OWN),
    "circle_pod": ("circle_pod/solidcraft/circle_pod.sc", OWN + POD),
    "circle_tron_pod": ("circle_tron_pod/solidcraft/circle_tron_pod.sc", OWN + POD),
    "rectangle": ("rectangle/solidcraft/rectangle.sc", OWN + [("sd_door", ["SD door"], False)]),
    "rectangle_502040": ("rectangle_502040/solidcraft/rectangle_502040.sc", OWN + [("sd_door", ["SD door"], False)]),
}


def flip_stl(path):
    """Turn a binary STL 180 degrees about x: (x, y, z) -> (x, -y, -z). A rotation, so the facets keep
    their winding."""
    data = bytearray(open(path, "rb").read())
    n = struct.unpack_from("<I", data, 80)[0]
    for i in range(n):
        o = 84 + 50 * i
        v = list(struct.unpack_from("<12f", data, o))
        for k in range(0, 12, 3):
            v[k + 1], v[k + 2] = -v[k + 1], -v[k + 2]
        struct.pack_into("<12f", data, o, *v)
    open(path, "wb").write(data)


def side_stl(path):
    """Turn a binary STL 90 degrees about y, (x, y, z) -> (z, y, -x), so the clip lies on its side."""
    data = bytearray(open(path, "rb").read())
    n = struct.unpack_from("<I", data, 80)[0]
    for i in range(n):
        o = 84 + 50 * i
        v = list(struct.unpack_from("<12f", data, o))
        for k in range(0, 12, 3):
            v[k], v[k + 2] = v[k + 2], -v[k]
        struct.pack_into("<12f", data, o, *v)
    open(path, "wb").write(data)


def cli(*args):
    r = subprocess.run(["solidcraft-cli", *args], cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"solidcraft-cli {' '.join(args)} failed:\n{r.stderr[-2000:]}")


def body_names(sc, tmp):
    out = os.path.join(tmp, "eval.json")
    cli("eval", sc, "--quiet", "--json-out", out)
    return [b["name"] for b in json.load(open(out))["bodies"]]


def export(design, out_dir, tmp):
    sc, parts = DESIGNS[design]
    names = body_names(sc, tmp)
    os.makedirs(out_dir, exist_ok=True)
    for low in (False, True):
        cmds = []
        for fname, bodies, is_low in parts:
            if is_low != low:
                continue
            sel = [n for b in bodies for n in names if (n.startswith(b[:-1]) if b.endswith("*") else n == b)]
            missing = [b for b in bodies if not b.endswith("*") and b not in names]
            if missing or not sel:
                sys.exit(f"{design}: no body {missing or bodies} (bodies: {names})")
            for ext in ("step", "stl"):
                p = {"path": os.path.join(out_dir, f"{fname}.{ext}"), "bodies": sel}
                cmds.append({"command": "file.export", "params": p})
        if not cmds:
            continue
        script = os.path.join(tmp, f"{design}_{int(low)}.json")
        json.dump(cmds, open(script, "w"), indent=1)
        cli("run", script, "--in", sc, "--quiet", *(["--param", f"fit={LOW_FIT}"] if low else []))
    files = [p[0] for p in parts]
    if parts is not TRI:
        for fname in FLIP:
            if fname in files:
                flip_stl(os.path.join(out_dir, fname + ".stl"))
    if "clip" in files:
        side_stl(os.path.join(out_dir, "clip.stl"))
    print(f"{design}: {len(parts)} parts -> {os.path.relpath(out_dir, ROOT)}")


def main():
    args = sys.argv[1:]
    out = None
    if "--out" in args:
        i = args.index("--out")
        out = os.path.abspath(args[i + 1])
        del args[i:i + 2]
    with tempfile.TemporaryDirectory() as tmp:
        for d in args or DESIGNS:
            export(d, os.path.join(out, d) if out else os.path.join(ROOT, d, "export"), tmp)


if __name__ == "__main__":
    main()
