#!/bin/bash
# Prints GPU when the Ryzen box's card is free to render on (no ComfyUI model loaded in llama-swap,
# utilisation under 20 %, at least 3 GB free), otherwise CPU. Reads only; never touches llama-swap.
running=$(curl -s --max-time 5 localhost:8090/running)
util=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits | head -1)
free=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1)
if echo "$running" | grep -q '"model":"comfyui"' || [ "${util:-100}" -ge 20 ] || [ "${free:-0}" -lt 3000 ]; then
  echo CPU
else
  echo GPU
fi
