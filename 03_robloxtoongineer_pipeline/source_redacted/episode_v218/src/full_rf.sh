#!/bin/bash
# V218 REF1 full draft: all 90 shots (loc rf) -> V218_ref_draft1.mp4. Run from ~/Downloads/RobloxToongineer.
set -e
E=my/episodes/V218-wind-up-key; RES=${RES:-60}; SPP=${SPP:-16}
(cd $E && ../../.venv/bin/python src/mk_anim.py >/dev/null && python3 src/mk_faces.py >/dev/null && ../../.venv/bin/python src/faces_pack.py >/dev/null 2>&1 && python3 src/pills.py)
rm -rf $E/draft
S=$(python3 -c "import json;print(','.join(str(k) for k in range(len(json.load(open('$E/shots.json'))))))")
my/.venv/bin/python $E/src/run.py draft rf $RES $SPP "shots:$S" $E/logF_rf.txt
export STUDIO_ROOT=$PWD/engine PATH=$PWD/my/mac/bin:$PATH
cd $E && ../../.venv/bin/python -X utf8 build.py draft ${OUT:-V218_ref_draft1.mp4} && echo DRAFT_DONE
