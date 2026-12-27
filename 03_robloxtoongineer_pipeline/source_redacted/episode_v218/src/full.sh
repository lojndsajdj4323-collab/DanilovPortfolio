#!/bin/bash
# V218 full draft: every shot of tw / pk / hm except those already rendered in draft/ (SKIP), then build -> V218_draft1.mp4.
# Run from ~/Downloads/RobloxToongineer.  Fix later: run.py draft <loc> 50 12 "shots:k,k" then only the build step.
set -e
E=my/episodes/V218-wind-up-key; RES=${RES:-50}; SPP=${SPP:-12}; SKIP=${SKIP:-""}
(cd $E && ../../.venv/bin/python src/mk_anim.py && python3 src/mk_faces.py && ../../.venv/bin/python src/faces_pack.py | grep -i warn || true)
for L in tw pk hm; do
  S=$(python3 -c "
import json; sk=set(int(x) for x in '$SKIP'.split(',') if x)
print(','.join(str(k) for k,s in enumerate(json.load(open('$E/shots.json'))) if s[3]=='$L' and k not in sk))")
  [ -n "$S" ] && my/.venv/bin/python $E/src/run.py draft $L $RES $SPP "shots:$S" $E/logD_$L.txt
done
export STUDIO_ROOT=$PWD/engine PATH=$PWD/my/mac/bin:$PATH
cd $E && ../../.venv/bin/python -X utf8 build.py draft ${OUT:-V218_draft1.mp4} && echo DRAFT_DONE
