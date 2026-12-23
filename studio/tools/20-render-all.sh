#!/bin/bash
# The evening of each floor set (16-evening.py), then its final light layers (2880 px); and those of the city below them (1440 px, it is shown
# out of focus): one set under the villas, one under the deck, one under the three floors of the podium.
# bash 20-render-all.sh <blender.exe> <project folder> [villa deck ground lounge rooms spa city-villa city-deck city-podium]
#   about 7 minutes a floor on an RTX 2060, 2 for a city
B="$1"; N="$2"; shift 2; W="$N/studio/work"; H=$(python -c "print(','.join(f'sun@{12.3333+i*6.41667/23:.3f}' for i in range(21)))")
p() { "$B" -b --factory-startup -P "$N/studio/tools/10-passes.py" -- "$1" "$2" "$3" "$4" "$5" 2>&1 | grep -E "PASS|Error:" | tail -1; }
[ $# = 0 ] && set -- villa deck ground lounge rooms spa city-villa city-deck city-podium
for f in "$@"; do echo "--- $f $(date +%H:%M)"; case $f in
  city-*) s=$f; [ $f = city-villa ] && s=city-scene; p "$W/city/$s.blend" "$W/city/final-${f#city-}" 1440 32 "sky,west,lamps,$H";;
  *) "$B" -b --factory-startup -P "$N/studio/tools/16-evening.py" -- $f 2>&1 | grep -E "Error:"; p "$W/$f/$f-scene.blend" "$W/$f/final" 2880 64 "sky,west,sky-dusk,west-dusk,$H"; p "$W/$f/$f-scene.blend" "$W/$f/final" 2880 110 lamps;; esac; echo "$f done"; done
echo "all done $(date +%H:%M)"
