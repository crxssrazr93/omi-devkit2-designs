"""Write the smooth pod's print files to circle_smooth_pod/export/.

  python3 tools/smooth_frame/export_smooth.py          # from the repo root

The puck parts come from circle_smooth_pod/solidcraft/circle_smooth_pod.sc through
tools/solidcraft/export.py (base, the 0.10 and 0.25 mm lids turned top face down, the speaker
cover). The frames come from sdf_frame.py's meshes (run regen_frames.sh first), turned over to
print front edge down: then only the strap loops (and the pendant's cord loop) need support.
"""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "solidcraft"))
import export as E                                                     # noqa: E402

DESIGN = "circle_smooth_pod"
E.DESIGNS[DESIGN] = (f"{DESIGN}/solidcraft/{DESIGN}.sc",
                     [("base", ["Base"], False), ("lid_high_tolerance", ["Lid"], False),
                      ("lid_low_tolerance", ["Lid"], True), ("speaker_back_cover", ["Speaker cover"], False)])
FRAMES = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "blender")   # where sdf_frame.py wrote them


def main():
    out = os.path.join(ROOT, DESIGN, "export")
    os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        E.export(DESIGN, out, tmp)
    for kind in ("watch", "pendant"):
        dst = os.path.join(out, f"frame_{kind}.stl")
        shutil.copyfile(os.path.join(FRAMES, f"frame_{kind}.stl"), dst)
        E.flip_stl(dst)
    print("frames ->", os.path.relpath(out, ROOT))


if __name__ == "__main__":
    main()
