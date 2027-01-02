#!/bin/bash
# finish.sh <film> <dur>: render with HyperFrames, add the mix at -14 LUFS
set -e; d=$1; FF=${FFMPEG:-ffmpeg}
npx hyperframes render $d -o $d/out/silent.mp4 -f 30 -q delivery --quiet > $d/out/render.log 2>&1 || { tail -20 $d/out/render.log; exit 1; }
M=$($FF -hide_banner -i $d/out/mix.wav -af loudnorm=I=-14:TP=-1.2:LRA=9:print_format=json -f null - 2>&1 | sed -n '/{/,/}/p')
g(){ echo "$M" | python3 -c "import json,sys;print(json.load(sys.stdin)['$1'])"; }
$FF -v error -y -i $d/out/silent.mp4 -i $d/out/mix.wav -map 0:v -map 1:a -c:v copy -af "loudnorm=I=-14:TP=-1.2:LRA=9:measured_I=$(g input_i):measured_TP=$(g input_tp):measured_LRA=$(g input_lra):measured_thresh=$(g input_thresh):offset=$(g target_offset):linear=true,aresample=48000" -c:a aac -b:a 256k -t $2 -movflags +faststart $d/out/final.mp4
$FF -hide_banner -i $d/out/final.mp4 -af ebur128=peak=true -f null - 2>&1 | grep -E "I:|Peak:" | tail -2; ls -la $d/out/final.mp4
