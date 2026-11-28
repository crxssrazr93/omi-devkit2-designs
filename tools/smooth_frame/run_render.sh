#!/bin/bash
# Render on the Ryzen box: GPU only when nothing is rendering (no ComfyUI model in llama-swap, GPU
# utilisation under 20 %) and at least 3 GB of VRAM is free; otherwise the CPU. Never touches llama-swap.
#   run_render.sh <frame.stl> <out.png> <view> [samples]
cd "$(dirname "$0")"
running=$(curl -s --max-time 5 localhost:8090/running)
util=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits | head -1)
free=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1)
dev=GPU
if echo "$running" | grep -q '"model":"comfyui"'; then dev=CPU; fi
if [ "${util:-100}" -ge 20 ] || [ "${free:-0}" -lt 3000 ]; then dev=CPU; fi
echo "gpu util ${util}% free ${free} MiB -> $dev"
blender -b -P render_pod.py -- "$1" "$2" "$3" "${4:-256}" "$dev" "${5:-100}" 2>&1 | grep -E "wrote|Error|error" | tail -3
