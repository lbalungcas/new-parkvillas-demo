#!/bin/bash
# The evening of the three floors set (16-evening.py), then their final light layers (2880 px) and those of the city below them (1440 px,
# it is shown out of focus).
# bash 20-render-all.sh <blender.exe> <project folder>      about 20 minutes on an RTX 2060
B="$1"; N="$2"; W="$N/studio/work"; H=$(python -c "print(','.join(f'sun@{12.3333+i*6.41667/23:.3f}' for i in range(21)))")
p() { "$B" -b --factory-startup -P "$N/studio/tools/10-passes.py" -- "$1" "$2" "$3" "$4" "$5" 2>&1 | grep -E "PASS|Error:" | tail -1; }
for f in villa deck ground; do "$B" -b --factory-startup -P "$N/studio/tools/16-evening.py" -- $f 2>&1 | grep -E "Error:"; p "$W/$f/$f-scene.blend" "$W/$f/final" 2880 64 "sky,west,sky-dusk,west-dusk,$H"; p "$W/$f/$f-scene.blend" "$W/$f/final" 2880 110 lamps; echo "$f done"; done
p "$W/city/city-scene.blend" "$W/city/final-villa" 1440 32 "sky,west,lamps,$H"; p "$W/city/city-deck.blend" "$W/city/final-deck" 1440 32 "sky,west,lamps,$H"; echo "all done"
