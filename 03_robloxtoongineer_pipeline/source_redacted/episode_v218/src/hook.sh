#!/bin/bash
# V218 hook draft: shots 0-10 (tw 0-4,7-10 + hm 5,6), build with our mix, cut at shot 11. Run from ~/Downloads/RobloxToongineer.
set -e
E=my/episodes/V218-wind-up-key; RES=${RES:-50}; SPP=${SPP:-12}
(cd $E && ../../.venv/bin/python src/mk_anim.py && python3 src/mk_faces.py && ../../.venv/bin/python src/faces_pack.py | grep -i warn || true)
my/.venv/bin/python $E/src/run.py draft tw $RES $SPP "shots:0,1,2,3,4,7,8,9,10" $E/logH_tw.txt
my/.venv/bin/python $E/src/run.py draft hm $RES $SPP "shots:5,6" $E/logH_hm.txt
export STUDIO_ROOT=$PWD/engine PATH=$PWD/my/mac/bin:$PATH
cd $E && ../../.venv/bin/python -X utf8 build.py draft _hookfull.mp4
N=$(python3 -c "import json;print(json.load(open('shots.json'))[11][0])")
T=$(python3 -c "print(($N-1)/30)")
ffmpeg -nostdin -v error -y -i _hookfull.mp4 -t $T -af "afade=t=out:st=$(python3 -c "print($T-0.25)"):d=0.25" -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p -c:a aac -b:a 192k ${OUT:-V218_hook_v1.mp4}
echo HOOK_DONE ${OUT:-V218_hook_v1.mp4} $T
