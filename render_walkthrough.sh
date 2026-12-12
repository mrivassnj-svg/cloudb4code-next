#!/usr/bin/env bash
# render_walkthrough.sh
# ---------------------
# One-command runner for the 5-minute CloudB4Code walkthrough video.
#
# Usage:
#   ./render_walkthrough.sh                      # render with default output dir
#   ./render_walkthrough.sh /path/to/output      # custom output directory
#   OUT=/path/to/output ./render_walkthrough.sh  # same, via env var
#
# Prerequisites:
#   • Blender 5.x (or 4.2+) installed.  The script checks PATH and
#     a few common install locations, then gives up with a clear error.
#   • Run from the cloudb4code-next project root (the directory that
#     contains make_walkthrough_video.py and assets/).
#   • For scene overlays: run  python -m lunchrush render-scenes  first
#     so that assets/scenes/pedal-wrench/ exists.
#
# Output:
#   walkthrough_video/output.mp4  (or the directory you specify)

set -euo pipefail

# ---------------------------------------------------------------------------
# 0. Output dir
# ---------------------------------------------------------------------------
OUT_DIR="${1:-${OUT:-walkthrough_video}}"

# ---------------------------------------------------------------------------
# 1. Find Blender
# ---------------------------------------------------------------------------
BLENDER=""
CANDIDATES=(
    "${BLENDER_PATH:-}"
    "$(command -v blender 2>/dev/null || true)"
    "/usr/bin/blender"
    "/usr/local/bin/blender"
    "$HOME/.local/bin/blender"
    "/opt/blender/blender"
    "/Applications/Blender.app/Contents/MacOS/Blender"
)

for b in "${CANDIDATES[@]}"; do
    if [[ -n "$b" && -x "$b" ]]; then
        BLENDER="$b"
        break
    fi
done

# Also look for a workspace-bundled Blender (the project's own 5.2.2)
WORKSPACE_DIR="$(cd "$(dirname "$0")/.." && pwd)"
for b in \
    "$WORKSPACE_DIR/blender-5.2.2-linux-x64/blender" \
    "$WORKSPACE_DIR/blender/blender" \
    "$(find "$WORKSPACE_DIR" -maxdepth 3 -name blender -type f 2>/dev/null | head -1)"
do
    if [[ -n "$b" && -x "$b" ]]; then
        BLENDER="$b"
        break
    fi
done

if [[ -z "$BLENDER" ]]; then
    echo "ERROR: Blender not found."
    echo ""
    echo "Tried:"
    for b in "${CANDIDATES[@]}"; do
        echo "  ${b:-(empty)}"
    done
    echo "  workspace: $WORKSPACE_DIR/blender*/blender"
    echo ""
    echo "Fix: install Blender 5.x, or set BLENDER_PATH=/path/to/blender"
    exit 1
fi

echo "Using Blender: $BLENDER"
echo "Output dir:   $OUT_DIR"

# ---------------------------------------------------------------------------
# 2. Make sure we are in the project root
# ---------------------------------------------------------------------------
SCRIPT="$(cd "$(dirname "$0")" && pwd)/make_walkthrough_video.py"
if [[ ! -f "$SCRIPT" ]]; then
    echo "ERROR: make_walkthrough_video.py not found next to this script."
    echo "       Run from the cloudb4code-next project root."
    exit 1
fi

# ---------------------------------------------------------------------------
# 3. Warn if scene PNGs are missing
# ---------------------------------------------------------------------------
SCENES_DIR="$(cd "$(dirname "$0")" && pwd)/assets/scenes"
GENERIC_COUNT=$(find "$SCENES_DIR" -maxdepth 1 -name '*.png' 2>/dev/null | wc -l)
if [[ "$GENERIC_COUNT" -lt 10 ]]; then
    echo ""
    echo "NOTE: Only $GENERIC_COUNT generic scene PNG(s) found in assets/scenes/."
    echo "      Scene overlays in the video will be missing or sparse."
    echo "      To fix:  python -m lunchrush render-scenes"
    echo ""
fi

# ---------------------------------------------------------------------------
# 4. Detect headless environment and wrap with xvfb-run if needed
# ---------------------------------------------------------------------------
RUNNER=""
if [[ -z "${DISPLAY:-}" ]] && command -v xvfb-run &>/dev/null; then
    RUNNER="xvfb-run --auto-servernum --server-args='-screen 0 1280x720x24'"
    echo "No DISPLAY set — using xvfb-run"
fi

# ---------------------------------------------------------------------------
# 5. Check for ffmpeg (needed for final assembly — Blender renders PNG frames)
# ---------------------------------------------------------------------------
if ! command -v ffmpeg &>/dev/null; then
    echo "ERROR: ffmpeg not found. Install it with: sudo apt install ffmpeg"
    exit 1
fi

# ---------------------------------------------------------------------------
# 6. Run Blender — renders PNG frame sequence to $OUT_DIR/frames/
# ---------------------------------------------------------------------------
mkdir -p "$OUT_DIR"
echo ""
echo "Starting render... (1280x720, ~7200 PNG frames, expect 2-10 minutes)"
echo ""

START=$(date +%s)

# Frames go to /tmp to avoid filling the project drive (each 640x360 PNG ~300 KB,
# ~2900 frames total ≈ ~870 MB — fits comfortably in /tmp).
FRAMES_DIR="/tmp/cloudb4code_frames"
mkdir -p "$FRAMES_DIR"

$RUNNER "$BLENDER" -b --factory-startup \
    -P "$SCRIPT" \
    -- --out "$OUT_DIR" --frames "$FRAMES_DIR" \
    2>&1 | grep -E '^\[walkthrough\]|^Error|^Traceback|^  File .*make_walkthrough|TypeError|KeyError|AttributeError'

BLENDER_EXIT=${PIPESTATUS[0]}

END=$(date +%s)
ELAPSED=$(( END - START ))

FRAME_COUNT=$(find "$FRAMES_DIR" -name 'frame_*.png' 2>/dev/null | wc -l)

echo ""
echo "Blender finished in ${ELAPSED}s — ${FRAME_COUNT} frames rendered"

if [[ "$FRAME_COUNT" -lt 10 ]]; then
    echo "=============================="
    echo "  ERROR: Too few frames rendered ($FRAME_COUNT)."
    echo "  Run Blender manually to see the full error:"
    echo "    blender -b --factory-startup -P $SCRIPT -- --out $OUT_DIR"
    echo "=============================="
    exit 1
fi

# ---------------------------------------------------------------------------
# 7. Assemble PNG frames → 1280×720 MP4 with ffmpeg
#    (Blender rendered at 640×360; ffmpeg upscales on encode)
# ---------------------------------------------------------------------------
MP4="$OUT_DIR/output.mp4"
echo ""
echo "Assembling ${FRAME_COUNT} frames → $MP4 (1280×720 H.264)..."

ffmpeg -y -loglevel warning \
    -framerate 24 \
    -i "$FRAMES_DIR/frame_%04d.png" \
    -c:v libx264 -preset fast -crf 18 \
    -pix_fmt yuv420p \
    -movflags +faststart \
    "$MP4"

echo ""
if [[ -f "$MP4" ]]; then
    SIZE=$(du -sh "$MP4" | cut -f1)
    echo "=============================="
    echo "  DONE in ${ELAPSED}s total"
    echo "  → $MP4  ($SIZE)"
    echo "=============================="
    # Clean up /tmp frames to free space
    rm -rf "$FRAMES_DIR"
    echo "  (Temporary frames cleaned from $FRAMES_DIR)"
else
    echo "=============================="
    echo "  ffmpeg failed to produce $MP4"
    echo "  Frames still in: $FRAMES_DIR"
    echo "=============================="
    exit 1
fi

# ---------------------------------------------------------------------------
# 8. Optional: add narration if walkthrough_video/narration.wav exists
# ---------------------------------------------------------------------------
WAV="$OUT_DIR/narration.wav"
if [[ -f "$WAV" ]]; then
    echo ""
    echo "Found $WAV — muxing audio..."
    MIXED="$OUT_DIR/output_with_audio.mp4"
    ffmpeg -y -loglevel warning \
        -i "$MP4" \
        -i "$WAV" \
        -c:v copy -c:a aac -shortest \
        "$MIXED"
    echo "  → $MIXED (with narration)"
fi
