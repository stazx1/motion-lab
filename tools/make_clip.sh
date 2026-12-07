#!/data/data/com.opencode.android/files/usr/bin/bash
# يصنع مقطعًا من ملف قصة — محليًا وبلا GitHub.
#   tools/make_clip.sh stories/fight.json preview
#   tools/make_clip.sh stories/fight.json fast voice     ← يولّد الحوار ويزامنه
#   tools/make_clip.sh stories/fight.json final audio.wav
set -e
STORY="${1:?usage: make_clip.sh story.json [preview|fast|final] [voice|audio.wav]}"
PRESET="${2:-preview}"
AUDIO="${3:-}"
cd "$(dirname "$0")/.."
export PYTHONPATH=tools

NAME=$(basename "$STORY" .json)
FLAG="--$PRESET"
VF=""
if [ "$AUDIO" = "voice" ]; then
  mkdir -p renders audio/voice
  PLAN=$(mktemp)
  python3 -m anim voice "$STORY" "audio/voice/$NAME.wav" > "$PLAN"
  MIX=$(tail -1 "$PLAN")
  if [ "${MIX:0:6}" = "ffmpeg" ]; then
    eval "$MIX"
    AUDIO="audio/voice/$NAME.wav"
  else
    AUDIO=""
  fi
  VF="--voice"
  rm -f "$PLAN"
fi

META=$(python3 -m anim meta "$STORY" "$FLAG" $VF)
W=$(echo "$META" | cut -d' ' -f1)
H=$(echo "$META" | cut -d' ' -f2)
FPS=$(echo "$META" | cut -d' ' -f3)
OUT=$(echo "$META" | cut -d' ' -f5)
mkdir -p "$(dirname "$OUT")"

if [ -n "$AUDIO" ]; then
  python3 -m anim frames "$STORY" "$FLAG" $VF | ffmpeg -y -loglevel error \
    -f rawvideo -pix_fmt rgb24 -s "${W}x${H}" -r "$FPS" -i - -i "$AUDIO" \
    -c:v libx264 -preset veryfast -crf 22 -pix_fmt yuv420p -shortest \
    -c:a aac -b:a 160k -movflags +faststart "$OUT"
else
  python3 -m anim frames "$STORY" "$FLAG" $VF | ffmpeg -y -loglevel error \
    -f rawvideo -pix_fmt rgb24 -s "${W}x${H}" -r "$FPS" -i - \
    -c:v libx264 -preset veryfast -crf 22 -pix_fmt yuv420p \
    -movflags +faststart "$OUT"
fi
echo "  ✔ $OUT"
