#!/bin/bash
# Every film, 60 pictures a second: the frames in Blender (the graphics card), then the mix (the processor). What is already there is kept, so it can
# be stopped and started again; to make one anew, delete it from studio/work/film/out (and its frames, if those should change too).
# bash 43-films.sh <blender.exe> <project folder> <frames|mix|all> [step ...]      about 7 hours for everything on an RTX 2060
#   steps: enter:<dusk|day>:<wide|tall>   the storeys above lift off, onto each of the six floors (and backwards; by day only backwards)
#          villa:.. deck:.. ground:.. lounge:.. rooms:.. spa:..     the same for one of them only
#          storeys:<dusk|day>:<wide|tall> the villa's film started from other storeys of the tower (after the villa's own of the same)
#          change:<dusk|day>:<wide|tall>  one floor lowered onto another (and backwards)
# The two can run side by side: 'frames' in one window and, with PV_WAIT=1, 'mix' in another, where each mix waits for its frames.
# Before the first of them: python -I 21-plan-pictures.py <project folder> films
B="$1"; N="$2"; DO="$3"; shift 3; T="$N/studio/tools"; W="$N/studio/work/film"; export PV_RESUME=1
frames() { [ "$DO" = mix ] || "$B" -b --factory-startup -P "$T/41-film-frames.py" -- "$@" 2>&1 | grep -E "FILM|MAPS|Error:|Traceback|out of memory"; }
mix() { local o="$1" l="$2"; shift 2; [ "$DO" = frames ] || [ -f "$W/out/$o" ] && return; [ -z "$PV_WAIT" ] || until [ -f "$l" ]; do sleep 5; done; [ -z "$PV_WAIT" ] || sleep 8; python -I "$T/$1" "${@:2}" --workers ${PV_WORKERS:-4}; }
enter() { local w=$1 a=$2 f O n c l; shift 2; for f in "$@"; do O="$W/$f-$w-$a"; case $f in villa) n=91; c=32; l=089;; villa*) n=91; c=32; l=041;; deck) n=97; c=11; l=095;; ground) n=97; c=7; l=095;; *) n=97; c=11; l=095;; esac
  frames $f $w $a floor "$O" $n 40 100; frames $f $w $a city "$O" $n 24 60 $c; mix leave-$f-$w-$a-s.mp4 "$O/city-$l.exr" 42-film-mix.py $f $w $a "$O" "$W/out"; done; }
UP=(ground lounge rooms spa deck villa)          # from the street upwards: each pair's upper floor is the one that moves
change() { local w=$1 a=$2 i j l h; for h in "${UP[@]:1}"; do frames $h $w $a plate "$W/plate-$h-$w-$a" 49 40 100; done
  for i in 5 4 3 2 1; do for ((j = 0; j < i; j++)); do l=${UP[j]}; h=${UP[i]}; mix $h-$l-$w-$a-s.mp4 "$W/plate-$h-$w-$a/map-047.exr" 44-change-mix.py $l $h $w $a "$W/plate-$h-$w-$a" "$W/out"; done; done; }
[ $# = 0 ] && set -- enter:dusk:wide enter:dusk:tall change:dusk:wide change:dusk:tall storeys:dusk:wide storeys:dusk:tall enter:day:wide enter:day:tall change:day:wide change:day:tall storeys:day:wide storeys:day:tall
for s in "$@"; do IFS=: read -r k w a <<< "$s"; echo "--- $DO $s $(date +%H:%M)"
  case $k in enter) enter $w $a villa deck ground lounge rooms spa;; villa*|deck|ground|lounge|rooms|spa) enter $w $a $k;; change) change $w $a;; storeys) enter $w $a villa20 villa46 villa29 villa12;; esac; done; echo "all $DO done $(date +%H:%M)"
