#!/bin/bash
# Render the exported showcase shots on the Ryzen box (Blender 4.5, Cycles on the RTX 3060) and copy
# the pictures back. The GPU is used only when gpu_check.sh says the card is free; otherwise the CPU.
# Never touches llama-swap. The box's login shell is fish: every remote command goes through bash.
#   compare/blender_ryzen.sh [short name ...] [-- samples [only shot]]   (short names as in the showcase)
HOST=razr93@192.168.2.186
LOCAL=${PREVIEW_DIR:-/tmp/solidcraft-mcp-3456435-182087eb/previews}/blender
REMOTE=lab/showcase
HERE="$(cd "$(dirname "$0")" && pwd)"
names=(); samples=160; only=""
while [ $# -gt 0 ]; do
  if [ "$1" = "--" ]; then samples=$2; only=$3; break; fi
  names+=("$1"); shift
done
[ ${#names[@]} -eq 0 ] && names=($(ls "$LOCAL"))
ssh $HOST "mkdir -p $REMOTE" || exit 1
scp -q "$HERE/blender_render.py" "$HERE/gpu_check.sh" $HOST:$REMOTE/ || exit 1
for n in "${names[@]}"; do
  rsync -a --exclude png "$LOCAL/$n" $HOST:$REMOTE/ || exit 1
  dev=$(ssh $HOST "bash $REMOTE/gpu_check.sh")
  echo "$n on the ${dev:=CPU}"
  ssh $HOST "bash -c 'cd $REMOTE && blender -b -P blender_render.py -- $n $samples $dev $only 2>&1 | grep -E \"wrote|rror|Traceback|line [0-9]\" | tail -40'"
  mkdir -p "$LOCAL/$n/png"
  rsync -a $HOST:$REMOTE/$n/png/ "$LOCAL/$n/png/" || exit 1
done
