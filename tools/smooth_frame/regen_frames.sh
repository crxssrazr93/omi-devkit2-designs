#!/bin/bash
# Rebuild both smooth pod frames (0.12 mm voxels, simplified to 12 % of the triangles) under a
# memory cap; they go to tools/smooth_frame/blender/. PY is a Python with requirements.txt installed.
cd "$(dirname "$0")" || exit 1
PY=${PY:-python3}
CAP="systemd-run --user --scope --quiet -p MemoryMax=3G -p MemorySwapMax=0"
mkdir -p blender
Z_PEAK=7.0 P_LOW=1.7 LOOP_DROP=1.8 $CAP $PY sdf_frame.py watch 0.12 | tail -2 || exit 1
Z_PEAK=7.0 P_LOW=1.7 $CAP $PY sdf_frame.py pendant 0.12 | tail -2 || exit 1
