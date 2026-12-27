#!/bin/bash
# V218 quality test clip: shots 0-4 (+9) rendered, cut out of the build. Run from ~/Downloads/RobloxToongineer.
set -e
E=my/episodes/V218-wind-up-key; RES=${RES:-50}; SPP=${SPP:-12}
(cd $E && ../../.venv/bin/python src/mk_anim.py >/dev/null && python3 src/mk_faces.py >/dev/null && ../../.venv/bin/python src/faces_pack.py >/dev/null)
rm -rf $E/draft
my/.venv/bin/python $E/src/run.py draft tw $RES $SPP "shots:0,1,2,3,4" $E/logT_tw.txt
export STUDIO_ROOT=$PWD/engine PATH=$PWD/my/mac/bin:$PATH
cd $E && ../../.venv/bin/python -X utf8 build.py draft _testfull.mp4
N=$(python3 -c "import json;print(json.load(open('shots.json'))[5][0])"); T=$(python3 -c "print(($N-1)/30)")
ffmpeg -nostdin -v error -y -i _testfull.mp4 -t $T -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k ${OUT:-V218_test_v2.mp4}
echo TEST_DONE $T
