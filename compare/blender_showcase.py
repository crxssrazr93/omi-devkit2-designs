"""Product renders of the showcase shots in Blender (Cycles), from the same scenes and view plans as
compare/previews.py, which must have built the scenes first (`previews.py scenes`).

  python3 compare/blender_showcase.py export [design ...]   # each shot as a glTF file + its shot list
  (render them with compare/blender_render.py, on the Ryzen box: compare/blender_ryzen.sh)
  python3 compare/blender_showcase.py place [design ...]    # copy the renders into compare/showcase
                                                            # (and inverted/) and remake the sheets

A shot's moves (exploded, in a row) are applied in SolidCraft and exported; which bodies show, which
are case, inlay or electronics and the camera go in shots.json, and Blender does the rest: a white
sweep, soft area lights, and materials by role (white or black case, the other colour for the inlay).
The section shot (7) stays SolidCraft's.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import previews as pv  # noqa: E402

OUT = os.path.join(pv.SCENES, "blender")
SHOTS = ("1_closed", "2_open", "3_exploded", "4_exploded_line", "5_exploded_shell", "6_top", "8_wrist", "9_clip",
         "9_lineup")
POD_DESIGNS = ("circle_pod", "circle_tron_pod")


def roles(d):
    printed, inlay, other, elec, hide = pv.groups(d)
    r = {n: "frame" if n in pv.FRAMES else "case" for n in printed + other}     # the frames stay white
    r.update({n: "inlay" for n in inlay})
    r.update({b["name"]: "elec" for b in elec})
    return r, set(hide + other)


def export(names):
    for d in names:
        _, _, title, short = pv.DESIGNS[d]
        role, hidden0 = roles(d)
        _, _, showcase, _ = pv.view_plan(d)
        folder = os.path.join(OUT, short)
        os.makedirs(folder, exist_ok=True)
        shots, done = [], {}
        for name, label, cmds, cam, sec, wide in showcase:
            if name not in SHOTS:
                continue
            hidden = set(hidden0)
            geom = []
            for c in cmds:
                if c["command"] == "browser.visibility":
                    items = c["params"].get("items") or []
                    (hidden.update if not c["params"]["visible"] else hidden.difference_update)(items)
                else:
                    geom.append(c)
            key = hashlib.sha1(json.dumps(geom, sort_keys=True).encode()).hexdigest()[:10]
            glb = os.path.join(folder, key + ".glb")
            if key not in done:
                js = os.path.join(folder, key + ".json")
                json.dump(geom, open(js, "w"))
                args = ([js, "--in", pv.scene_path(d)] if geom else ["--in", pv.scene_path(d)])
                pv.cli("run", *args, "--out", glb, "--quiet")
                done[key] = glb
            shots.append({"name": name, "label": label, "glb": key + ".glb", "camera": cam, "wide": wide,
                          "visible": sorted(n for n in role if n not in hidden),
                          "inverted": d not in POD_DESIGNS})
            if name == "9_lineup":                  # Blender sets each piece on the floor, adds a cord and a strap
                own = pv.own_names(d)
                shots[-1]["lineup"] = {"groups": pv.lineup_groups(d, own, pv.groups(d)[1]), "x": pv.LINEUP_X,
                                       "pendant": pv.PF, "watch": pv.WF}
        json.dump({"design": d, "short": short, "roles": role, "shots": shots, "base_bbox": pv.bbox(d, ["Base"])},
                  open(os.path.join(folder, "shots.json"), "w"), indent=1)
        print(d, len(shots), "shots,", len(done), "scenes")


def place(names):
    for d in names:
        _, _, title, short = pv.DESIGNS[d]
        folder = os.path.join(OUT, short, "png")
        for sub in ("", "inverted"):
            dst = os.path.join(pv.SHOWCASE, sub)
            for f in sorted(os.listdir(folder)):
                pre = "inv_" if sub else "std_"
                if f.startswith(pre):
                    shutil.copy2(os.path.join(folder, f), os.path.join(dst, f"{short}_{f[len(pre):]}"))
            labels = {s[0]: s[1] for s in pv.view_plan(d)[2]}
            done = [(os.path.join(dst, f), labels[f[len(short) + 1:-4]]) for f in sorted(os.listdir(dst))
                    if f.startswith(short + "_") and f[len(short) + 1:len(short) + 2].isdigit()
                    and f[len(short) + 1:-4] in labels]
            pv.sheet(done, 2, (1200, 900), title, os.path.join(dst, short + "_sheet.png"), label_h=60, title_h=110)
        print(d, "placed")


if __name__ == "__main__":
    what, names = sys.argv[1], sys.argv[2:] or list(pv.DESIGNS)
    {"export": export, "place": place}[what](names)
