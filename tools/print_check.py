"""Slice every print file with OrcaSlicer for a few common printers and report what each part needs.

  python3 tools/print_check.py [--printers a1,ender3v3se,...] [--parts circle,...] [--jobs 4] [--no-support] [--omi]

Needs OrcaSlicer 2.5 (`orca-slicer`) opened once with these printers ticked in its setup wizard, so
their profiles are in ~/.config/OrcaSlicer. Each part is sliced as exported (lids top face down) with
the printer's stock 0.20 mm profile, tree supports on and 100 % infill, and the report gives:
  * support: how much the slicer adds, and where (in the STL file's coordinates)
  * printed / model: extruded volume over the part's volume; well under 1 means features too thin
    to print were dropped
  * the slicer's own warnings
Writes print_check/report.md and report.json (print_check/no_support/ with --no-support); the G-code
is kept in the system temp folder only.
"""
import json
import math
import os
import re
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATADIR = os.path.expanduser("~/.config/OrcaSlicer")
OUT = os.path.join(ROOT, "print_check")
DESIGNS = ["triangle", "triangle_tron", "circle", "circle_tron", "rectangle", "rectangle_502040", "circle_pod", "circle_tron_pod"]
# key -> (label, machine preset, process preset, filament preset), all stock 0.4 mm nozzle profiles
PRINTERS = {
    "a1": ("Bambu Lab A1", "Bambu Lab A1 0.4 nozzle", "0.20mm Standard @BBL A1", "Bambu PLA Basic @BBL A1"),
    "a1mini": ("Bambu Lab A1 mini", "Bambu Lab A1 mini 0.4 nozzle", "0.20mm Standard @BBL A1M",
               "Bambu PLA Basic @BBL A1M"),
    "ender3v3se": ("Creality Ender-3 V3 SE", "Creality Ender-3 V3 SE 0.4 nozzle",
                   "0.20mm Standard @Creality Ender3V3SE 0.4", "CR-PLA @Ender-3 V3 SE-all"),
    "ender3v2": ("Creality Ender-3 V2", "Creality Ender-3 V2 0.4 nozzle", "0.20mm Standard @Creality Ender3V2",
                 "CR-PLA @Ender-3 V2-all"),
    "mk4s": ("Prusa MK4S", "Prusa MK4S 0.4 nozzle", "0.20mm SPEED @MK4S 0.4", "Generic PLA @Prusa MK4S"),
}
OVERRIDES = {"enable_support": "1", "support_type": "tree(auto)", "sparse_infill_density": "100%"}
OMI_SETTINGS = {}                 # with --omi: each printer's preset from print_profiles.py instead
VENDOR = {"a1": "BBL", "a1mini": "BBL", "ender3v3se": "Creality", "ender3v2": "Creality", "mk4s": "Prusa"}
# The installed OrcaSlicer keeps its profiles packed, and its command line only takes plain JSON
# files, so the same release's profiles are read from OrcaSlicer's source and merged with their parents.
PROFILES = "https://raw.githubusercontent.com/OrcaSlicer/OrcaSlicer/v2.5.2/resources/profiles/"
CACHE = os.path.expanduser("~/.cache/omi-print-check")
DROP = ("inherits", "instantiation", "setting_id", "base_id", "filament_id", "renamed_from", "compatible_printers",
        "compatible_printers_condition", "compatible_prints", "compatible_prints_condition", "description")


def fetch(path):
    import urllib.parse
    import urllib.request
    local = os.path.join(CACHE, path)
    if not os.path.exists(local):
        os.makedirs(os.path.dirname(local), exist_ok=True)
        with urllib.request.urlopen(PROFILES + urllib.parse.quote(path), timeout=60) as r:
            open(local, "wb").write(r.read())
    return json.load(open(local))


def resolve(vendor, kind, name):
    """A preset with everything it inherits merged in (the child's values win)."""
    for v in (vendor, "OrcaFilamentLibrary"):
        index = fetch(f"{v}.json")
        for entry in index.get(f"{kind}_list", []):
            if entry["name"] == name:
                p = fetch(f"{v}/{entry['sub_path']}")
                parent = resolve(vendor, kind, p["inherits"]) if p.get("inherits") else {}
                return {**parent, **p}
    raise KeyError(f"no {kind} preset {name!r} in {vendor}")


def preset_file(printer, kind, name, path, extra=None):
    p = {k: v for k, v in resolve(VENDOR[printer], kind, name).items() if k not in DROP}
    p.update({"type": kind, "name": f"check {name}", "from": "User", "inherits": ""}, **(extra or {}))
    json.dump(p, open(path, "w"), indent=1)
SUPPORT_TYPES = ("Support", "Support interface", "Support transition")
MODEL_TYPES = ("Outer wall", "Inner wall", "Overhang wall", "External perimeter", "Perimeter", "Overhang perimeter",
               "Bottom surface", "Top surface", "Internal solid infill", "Sparse infill", "Solid infill",
               "Internal infill", "Bridge", "Bridge infill", "Gap infill", "Gap fill", "Ironing")


def stl_info(path):
    """Bounding box and volume of a binary STL."""
    with open(path, "rb") as f:
        f.read(80)
        n = struct.unpack("<I", f.read(4))[0]
        lo, hi, vol = [math.inf] * 3, [-math.inf] * 3, 0.0
        for _ in range(n):
            d = struct.unpack("<12fH", f.read(50))
            a, b, c = d[3:6], d[6:9], d[9:12]
            for p in (a, b, c):
                for i in range(3):
                    lo[i], hi[i] = min(lo[i], p[i]), max(hi[i], p[i])
            vol += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
                    + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6
    return lo, hi, abs(vol)


def _along(x, y, nx, ny, v, arc, step=0.3):
    """Points every `step` mm along a line, or along a G2 (clockwise) / G3 arc with centre offset I, J."""
    if not arc:
        n = max(1, int(math.hypot(nx - x, ny - y) / step))
        return [(x + (nx - x) * k / n, y + (ny - y) * k / n) for k in range(1, n + 1)]
    cx, cy = x + v.get("I", 0), y + v.get("J", 0)
    r = math.hypot(x - cx, y - cy)
    a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
    sweep = (a0 - a1) % (2 * math.pi) if arc == "G2" else (a1 - a0) % (2 * math.pi)
    sweep = sweep or 2 * math.pi
    n = max(1, int(r * sweep / step))
    sign = -1 if arc == "G2" else 1
    return [(cx + r * math.cos(a0 + sign * sweep * k / n), cy + r * math.sin(a0 + sign * sweep * k / n))
            for k in range(1, n + 1)]


def parse_gcode(path):
    """Extruded points as (type, z, x, y), sampled every 0.3 mm along each line and G2/G3 arc."""
    pts, typ, z, x, y = [], "", 0.0, 0.0, 0.0
    num = re.compile(r"([XYZEIJ])(-?\d*\.?\d+)")
    with open(path, errors="replace") as f:
        for line in f:
            if line.startswith(";TYPE:"):                    # Creality, Prusa
                typ = line[6:].strip()
            elif line.startswith("; FEATURE: "):             # Bambu
                typ = line[11:].strip()
            elif line.startswith(";Z:"):
                z = float(line[3:])
            elif line.startswith("; Z_HEIGHT: "):
                z = float(line[12:])
            elif line[:3] in ("G1 ", "G2 ", "G3 ") or line[:3] == "G0 ":
                v = dict((k, float(n)) for k, n in num.findall(line.split(";")[0]))
                nx, ny = v.get("X", x), v.get("Y", y)
                if v.get("E", 0) > 0 and line[:2] != "G0":
                    arc = line[:2] if line[:2] in ("G2", "G3") else None
                    pts += [(typ, z, px, py) for px, py in _along(x, y, nx, ny, v, arc)]
                x, y = nx, ny
    return pts


def regions(points, cell=2.0):
    """Group support points into connected areas (in x and y) -> bbox and z range of each."""
    cells = {}
    for z, x, y in points:
        cells.setdefault((int(x // cell), int(y // cell)), []).append((z, x, y))
    seen, out = set(), []
    for start in cells:
        if start in seen:
            continue
        stack, members = [start], []
        seen.add(start)
        while stack:
            c = stack.pop()
            members += cells[c]
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    n = (c[0] + dx, c[1] + dy)
                    if n in cells and n not in seen:
                        seen.add(n)
                        stack.append(n)
        zs, xs, ys = zip(*members)
        out.append({"x": [min(xs), max(xs)], "y": [min(ys), max(ys)], "z": [min(zs), max(zs)], "points": len(members)})
    return sorted(out, key=lambda r: -r["points"])


def slice_part(design, part, printer):
    label, machine, process, filament = PRINTERS[printer]
    stl = os.path.join(ROOT, design, "export", part + ".stl")
    with tempfile.TemporaryDirectory() as tmp:
        m, p, f = (os.path.join(tmp, n) for n in ("m.json", "p.json", "f.json"))
        preset_file(printer, "machine", machine, m)
        preset_file(printer, "process", process, p, OMI_SETTINGS[printer] if OMI_SETTINGS else OVERRIDES)
        preset_file(printer, "filament", filament, f)
        out = os.path.join(tmp, "out")
        r = subprocess.run(["orca-slicer", "--datadir", DATADIR, "--load-settings", f"{m};{p}", "--load-filaments", f,
                            "--arrange", "1", "--slice", "0", "--export-statistics", "--outputdir", out, stl],
                           capture_output=True, text=True, timeout=900)
        res = {"design": design, "part": part, "printer": printer, "exit": r.returncode}
        try:
            rj = json.load(open(os.path.join(out, "result.json")))
            res["warnings"] = [w.get("msg", w) if isinstance(w, dict) else w for w in rj.get("warnings", [])]
            if rj.get("return_code", 0):
                res["error"] = rj.get("error_string")
        except (OSError, ValueError):
            res["warnings"] = []
        if r.returncode or not os.path.exists(os.path.join(out, "plate_1.gcode")):
            res["error"] = res.get("error") or (r.stdout + r.stderr).strip()[-400:]
            return res
        st = json.load(open(os.path.join(out, "plate_1.statistics.json")))
        fil = st["summary"]["filaments"][0]
        lo, hi, vol = stl_info(stl)
        pts = parse_gcode(os.path.join(out, "plate_1.gcode"))
    model = [(x, y) for t, z, x, y in pts if t in MODEL_TYPES]
    if not model:
        res["error"] = "no model extrusion found in the G-code"
        return res
    ox = min(x for x, _ in model) - lo[0]          # slicer bed -> the STL's x and y
    oy = min(y for _, y in model) - lo[1]
    sup = [(z, x - ox, y - oy) for t, z, x, y in pts if t in SUPPORT_TYPES]     # z: height above the bed
    res.update({
        "model_volume": round(vol, 2), "printed_volume": round(fil["model"]["volume"], 2),
        "ratio": round(fil["model"]["volume"] / vol, 3) if vol else None,
        "support_volume": round(fil["support"]["volume"], 2),
        "bridge_volume": round(sum(v.get("volume", 0) for k, v in st["summary"].get("features", {}).items()
                                   if "ridge" in k), 2),
        "support_regions": [{k: ([round(a, 1) for a in v] if isinstance(v, list) else v) for k, v in rg.items()}
                            for rg in regions(sup)][:8],
        "size": [round(hi[i] - lo[i], 1) for i in range(3)], "layers": st["summary"]["layer_count"],
        "minutes": round(st["summary"]["time"] / 60, 1), "grams": round(fil["weight"], 2),
    })
    return res


def report(results):
    lines = ["# Print check", "",
             "Each part sliced as exported, stock 0.20 mm profile, 0.4 mm nozzle, tree supports on, 100 % infill.",
             "Support regions: x and y in each STL file's own coordinates, z as height above the bed, in mm (the circle and rectangle lids are turned over from the STEP files).", ""]
    by_part = {}
    for r in results:
        by_part.setdefault((r["design"], r["part"]), []).append(r)
    for (design, part), rs in by_part.items():
        lines.append(f"## {design} / {part}")
        lines.append("")
        lines.append("| Printer | Support mm3 | Printed / model | Warnings |")
        lines.append("|---|---|---|---|")
        for r in sorted(rs, key=lambda r: list(PRINTERS).index(r["printer"])):
            if "error" in r:
                lines.append(f"| {PRINTERS[r['printer']][0]} | failed | | {r['error'][:120]} |")
                continue
            lines.append(f"| {PRINTERS[r['printer']][0]} | {r['support_volume']} | {r['ratio']} | "
                         f"{'; '.join(map(str, r['warnings']))[:200]} |")
        first = next((r for r in rs if r.get("support_regions")), None)
        if first:
            lines.append("")
            lines.append(f"Support regions ({PRINTERS[first['printer']][0]}):")
            for g in first["support_regions"]:
                lines.append(f"* x {g['x'][0]} to {g['x'][1]}, y {g['y'][0]} to {g['y'][1]}, "
                             f"z {g['z'][0]} to {g['z'][1]} ({g['points']} moves)")
        lines.append("")
    return "\n".join(lines)


def main():
    args = sys.argv[1:]
    opt = lambda k, d: args[args.index(k) + 1].split(",") if k in args else d
    printers, designs = opt("--printers", list(PRINTERS)), opt("--parts", DESIGNS)
    jobs = int(opt("--jobs", ["4"])[0])
    out = OUT
    if "--no-support" in args:                     # do the parts print with no support at all?
        OVERRIDES["enable_support"] = "0"
        out = os.path.join(OUT, "no_support")
    if "--omi" in args:                            # slice with the Omi DK2 presets (print_profiles.py)
        from print_profiles import process_overrides
        OMI_SETTINGS.update({k: process_overrides(k) for k in PRINTERS})
        out = os.path.join(OUT, "omi")
    tasks = [(d, f[:-4], p) for d in designs for f in sorted(os.listdir(os.path.join(ROOT, d, "export")))
             if f.endswith(".stl") for p in printers]
    with ThreadPoolExecutor(jobs) as ex:
        results = list(ex.map(lambda t: slice_part(*t), tasks))
    os.makedirs(out, exist_ok=True)
    json.dump(results, open(os.path.join(out, "report.json"), "w"), indent=1)
    open(os.path.join(out, "report.md"), "w").write(report(results))
    print(f"{len(results)} slices, {sum('error' in r for r in results)} failed -> {os.path.relpath(out, ROOT)}/report.md")


if __name__ == "__main__":
    main()
