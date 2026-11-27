"""OrcaSlicer process presets for printing the Omi DK2 cases, one per printer.

  python3 tools/print_profiles.py          # writes print_settings/orca/*.json

Each preset inherits the printer's stock 0.20 mm process and changes only what follows. Import one
in OrcaSlicer with File > Import > Import Configs, then pick it as the process. The values come from
the print research summarised in PRINTING.md; tools/print_check.py slices every part with them.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "print_settings", "orca")
VERSION = "2.5.2.0"

# Shared by every printer. The 0.24 mm first layer plus 0.16 mm layers puts a layer boundary at
# exactly 0.40 mm, the depth of every inlay and faceplate groove (the lids print face down).
COMMON = {
    "layer_height": "0.16",
    "initial_layer_print_height": "0.24",
    "wall_loops": "3",                       # 1 to 2 mm walls come out all perimeter: strongest per gram
    "top_shell_layers": "5",
    "bottom_shell_layers": "4",
    "sparse_infill_density": "20%",
    "sparse_infill_pattern": "gyroid",
    "wall_generator": "arachne",             # varies the line width for the 0.6 mm grooves and thin ribs
    "precise_outer_wall": "1",
    "seam_position": "back",                 # the back is the lanyard tab side on every case
    "elefant_foot_compensation": "0.1",      # keeps the face edge and the lid rim from spreading
    "elefant_foot_compensation_layers": "1",
    "enable_support": "0",                   # no part needs support (see PRINTING.md)
    "brim_type": "no_brim",
    "enable_overhang_speed": "1",
}
# Per printer: outer, inner and first layer speeds (mm/s) for the best visible walls.
SPEEDS = {
    "a1": (80, 150, 30), "a1mini": (80, 150, 30), "ender3v3se": (45, 70, 25), "ender3v2": (28, 40, 18),
    "mk4s": (45, 80, 25),
}


def process_overrides(printer):
    outer, inner, first = SPEEDS[printer]
    return {**COMMON, "outer_wall_speed": [str(outer)], "inner_wall_speed": [str(inner)],
            "initial_layer_speed": [str(first)]}


def preset_name(label):
    return f"Omi DK2 enclosure @{label}"


def main():
    from print_check import PRINTERS
    os.makedirs(OUT, exist_ok=True)
    for key, (label, machine, process, filament) in PRINTERS.items():
        name = preset_name(label)
        p = {"type": "process", "name": name, "inherits": process, "from": "User", "instantiation": "true",
             "print_settings_id": name, "version": VERSION, **process_overrides(key)}
        json.dump(p, open(os.path.join(OUT, name + ".json"), "w"), indent=4)
        print("wrote", os.path.relpath(os.path.join(OUT, name + ".json"), ROOT))


if __name__ == "__main__":
    main()
