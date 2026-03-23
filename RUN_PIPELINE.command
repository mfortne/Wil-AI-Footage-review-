#!/bin/bash
# ─────────────────────────────────────────────────────────────
#  FOOTAGE PIPELINE — Double-click to run on Mac
#  Saves a log file next to this script when finished.
# ─────────────────────────────────────────────────────────────

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
LOG_FILE="$SCRIPT_DIR/pipeline_log_$(date +%Y%m%d_%H%M%S).txt"

echo "============================================"
echo "  Footage Pipeline Starting..."
echo "  Log: $LOG_FILE"
echo "============================================"

# Check for Python 3
if ! command -v python3 &>/dev/null; then
    echo "❌ Python 3 not found. Install from https://www.python.org"
    read -p "Press Enter to exit..."
    exit 1
fi

# Check for ffmpeg
if ! command -v ffmpeg &>/dev/null; then
    echo "❌ FFmpeg not found."
    echo "   Install with: brew install ffmpeg"
    echo "   (Requires Homebrew: https://brew.sh)"
    read -p "Press Enter to exit..."
    exit 1
fi

# Install Python dependency if needed
echo "Checking Python dependencies..."
python3 -c "import google.generativeai" 2>/dev/null || {
    echo "Installing google-generativeai..."
    pip3 install google-generativeai
}

echo ""
echo "Starting pipeline... (this may run overnight)"
echo "Output will be saved to: $LOG_FILE"
echo ""

python3 "$SCRIPT_DIR/footage_pipeline.py" 2>&1 | tee "$LOG_FILE"

EXIT_CODE=${PIPESTATUS[0]}

echo ""
if [ $EXIT_CODE -eq 0 ]; then
    echo "✅ Pipeline finished successfully!"
    echo "   Check master_tags.csv, then run organize_from_csv.py"
else
    echo "❌ Pipeline exited with errors. Check the log file."
fi

echo ""
read -p "Press Enter to close..."
