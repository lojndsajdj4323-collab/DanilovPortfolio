#!/bin/bash
# ep.sh — запуск конвейера эпизода. Пути берутся из my/.env; эпизоды лежат в my/episodes или в EPISODES_DIR.
# Локации берутся из animate.py (строки `if LOC == "…"`).
#   tools/ep.sh new   <ep>                 — новый эпизод: копия episodes/_template в EPISODES_DIR
#   tools/ep.sh dry   <ep>                 — все локации: автокамера + JAM-проверка без рендера (≈ сборка сцен), сводка JAM
#   tools/ep.sh draft <ep> [N]             — черновик: хук + все локации 35%/8 spp (DRAFT_RES/DRAFT_SPP) → <EP>_draftN.mp4 + _720 + qc-лист + авто-QC
#   tools/ep.sh final <ep>                 — финал 100%/24 (FINAL_SPP) → final/<EP>.mp4, final/<EP>_4k.mp4 (2160×3840)
#   tools/ep.sh shots <ep> <loc> <k,k> <frames_dir> [res] [spp] — перерендер отдельных глобальных планов
#   tools/ep.sh build <ep> <frames_dir> <out.mp4> [hook_dir]      — только сборка
# Долгие режимы запускать в фоне: tools/ep.sh draft … > chain.txt 2>&1
set -u
ST=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export STUDIO_ROOT="$ST"
MY=${STUDIO_MY:-$(cd "$ST/.." && pwd)/my}

# .env читается как данные и не исполняется. Переменная окружения важнее строки из файла.
if [ -f "$MY/.env" ]; then
  while IFS= read -r line || [ -n "$line" ]; do
    line=${line%$'\r'}
    case "$line" in ''|\#*) continue ;; *=*) ;; *) continue ;; esac
    key=${line%%=*}; val=${line#*=}; val=${val#\"}; val=${val%\"}; val=${val#\'}; val=${val%\'}
    case "$key" in *[!A-Za-z0-9_]*|''|ELEVENLABS_*) continue ;; esac   # ключ не нужен рендеру и не уходит в окружение Blender
    if [ -z "${!key:-}" ]; then export "$key=$val"; fi
  done < "$MY/.env"
fi

need() {
  if [ -z "${!1:-}" ]; then echo "Setting $1 is missing. Run /start to finish setup." >&2; exit 2; fi
}
usage() { echo "usage: ep.sh new|dry|mid|draft|final|shots|build <ep-folder> …"; exit 1; }

[ $# -ge 2 ] || usage
CMD=$1; EPN=$2
EPISODES_DIR=${EPISODES_DIR:-$MY/episodes}; export EPISODES_DIR

if [ "$CMD" = new ]; then
  if [ -e "$EPISODES_DIR/$EPN" ]; then echo "Episode already exists: $EPISODES_DIR/$EPN" >&2; exit 2; fi
  mkdir -p "$EPISODES_DIR" && cp -r "$ST/episodes/_template" "$EPISODES_DIR/$EPN" && echo "NEW $EPISODES_DIR/$EPN"
  exit 0
fi

need BLENDER_EXE; need PYTHON_EXE
B=$BLENDER_EXE; PY=$PYTHON_EXE
FF=ffmpeg; if [ -n "${FFMPEG_DIR:-}" ] && [ -f "$FFMPEG_DIR/ffmpeg.exe" ]; then FF="$FFMPEG_DIR/ffmpeg.exe"; fi   # full path: a bare name works only if ffmpeg is on the system PATH
E=$EPISODES_DIR/$EPN
if [ ! -f "$E/animate.py" ]; then echo "No such episode: $E" >&2; exit 2; fi
EW=$(cd "$E" && pwd -W); EP=${EPN%%-*}
LOCS=$(grep -oE '^if LOC == "[a-z_]+"' "$E/animate.py" | sed -E 's/.*"(.*)"/\1/' | awk '!s[$0]++' | tr '\n' ' ')
HOOKLOCS=$(grep -oE '^HOOK_LOCS = .*' "$E/animate.py" | grep -oE '"[a-z_]+"' | tr -d '"' | tr '\n' ' ')
blend() {  # out loc res spp mode log
  "$B" -b -P "$E/animate.py" -- "$1" "$2" "$3" "$4" "$5" < /dev/null > "$6" 2>&1
  grep -aE "AUTOCAM|JAM|RENDER_DONE|HOOK_DONE|DRY_DONE|Traceback|Error:" "$6" | grep -v "^JAM " | tail -4
  grep -aqE "RENDER_DONE|HOOK_DONE|DRY_DONE" "$6" || echo "Error: location run did not finish, see $6"
}
"$PY" -X utf8 "$ST/tools/make_assets.py" || exit 3

case $CMD in
dry)
  for l in $LOCS; do echo "== $l $(date +%H:%M)"; blend "$EW/draft" $l 50 16 dry "$E/logD_$l.txt"; grep -a "^JAM " "$E/logD_$l.txt"; done; cat "$E/staging_check.txt" 2>/dev/null; echo DRY_FINISHED ;;
mid)  # один кадр из середины каждого плана: быстрая проверка постановки до черновика
  DR=${DRAFT_RES:-35}; DS=${DRAFT_SPP:-8}
  for l in $LOCS; do echo "== $l $(date +%H:%M)"; blend "$EW/mid" $l $DR $DS mid "$E/logM_$l.txt"; done
  "$PY" -X utf8 "$ST/tools/qc.py" "$E" mid; echo MID_DONE ;;
draft)
  N=${3:-1}; echo "draft $N: locs [$LOCS] hook [$HOOKLOCS] $(date +%H:%M)"
  DR=${DRAFT_RES:-35}; DS=${DRAFT_SPP:-8}
  for l in $HOOKLOCS; do blend "$EW/hook_frames" $l $DR $DS hook "$E/log_hook_$l.txt"; done
  for l in $LOCS; do echo "== $l $(date +%H:%M)"; blend "$EW/draft" $l $DR $DS "" "$E/log_$l.txt"; grep -a "^JAM " "$E/log_$l.txt"; done
  cd "$E" && "$PY" -X utf8 build.py draft ${EP}_draft$N.mp4 ${HOOKLOCS:+hook_frames} < /dev/null 2>&1 | tail -4
  "$FF" -nostdin -v error -y -i ${EP}_draft$N.mp4 -vf scale=720:960 -c:v libx264 -crf 27 -preset slow -c:a aac -b:a 128k ${EP}_draft${N}_720.mp4
  "$PY" -X utf8 "$ST/tools/qc.py" "$E" draft; "$PY" -X utf8 "$ST/tools/qc_auto.py" "$E" draft 4 > "$E/draft_auto_qc.log" 2>&1; head -40 "$E/draft_auto_qc.log"
  ls -la ${EP}_draft${N}_720.mp4; date; echo CHAIN_DONE ;;
final)
  FS=${FINAL_SPP:-24}   # 24: measured on real moving shots, 16 shows grain in shadows after encoding, 32 costs 15-25% more for almost nothing
  for l in $HOOKLOCS; do blend "$EW/final_hook" $l 100 $FS hook "$E/logF_hook_$l.txt"; done
  for l in $LOCS; do echo "== $l $(date +%H:%M)"; blend "$EW/final_frames" $l 100 $FS "" "$E/logF_$l.txt"; grep -a "^JAM " "$E/logF_$l.txt"; done
  cd "$E" && mkdir -p final && "$PY" -X utf8 build.py final_frames final/$EP.mp4 ${HOOKLOCS:+final_hook} < /dev/null 2>&1 | tail -4
  "$FF" -nostdin -v error -y -i final/$EP.mp4 -vf "scale=2160:3840:flags=lanczos" -c:v libx264 -crf 16 -preset slow -pix_fmt yuv420p -c:a copy final/${EP}_4k.mp4
  "$PY" -X utf8 "$ST/tools/qc.py" "$E" final_frames; "$PY" -X utf8 "$ST/tools/qc_auto.py" "$E" final_frames 4 > "$E/final_auto_qc.log" 2>&1; head -40 "$E/final_auto_qc.log"
  ls -la final; date; echo FINAL_DONE ;;
shots)
  [ -n "${5:-}" ] || { echo "shots needs a frames folder" >&2; exit 2; }
  blend "$(cd "$E" && mkdir -p "$5" && cd "$5" && pwd -W)" $3 ${6:-50} ${7:-16} shots:$4 "$E/logS_$3.txt" ;;
build)
  cd "$E" && "$PY" -X utf8 build.py $3 $4 ${5:-} < /dev/null 2>&1 | tail -4 ;;
*) usage ;;
esac
exit 0
