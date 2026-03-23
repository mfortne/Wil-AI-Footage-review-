# Footage Pipeline — Setup & Usage Guide

Automatically converts ARRI/MXF footage to proxies, tags each clip with
Google Gemini AI, and organizes your originals into folders by scene type.

---

## What It Does

1. Scans your raw MXF folder
2. Creates 720p H.264 proxy files overnight via FFmpeg
3. Sends each proxy to Gemini AI for content tagging
4. Outputs a master CSV with scene descriptions, categories, and folder suggestions
5. A second script moves/copies originals into organized folders

---

## Requirements

### Software to Install First

| Tool | How to Install |
|------|----------------|
| Python 3 | https://www.python.org/downloads/ |
| Homebrew | Paste in Terminal: `/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"` |
| FFmpeg | After Homebrew: `brew install ffmpeg` |
| Python library | In Terminal: `pip3 install google-generativeai` |

### Get a Gemini API Key (Free)
1. Go to https://aistudio.google.com
2. Sign in with a Google account
3. Click "Get API Key" → Create Key
4. Copy the key — you'll paste it into the script

---

## Setup (One Time)

Open `footage_pipeline.py` in any text editor and fill in these 4 lines near the top:

```python
RAW_FOOTAGE_DIR = "/path/to/your/raw/footage"   # Your MXF folder
PROXY_OUTPUT_DIR = "/path/to/proxies"            # Where proxies go
CSV_OUTPUT_PATH  = "/path/to/master_tags.csv"    # Final CSV location
GEMINI_API_KEY   = "YOUR_GEMINI_API_KEY_HERE"    # From aistudio.google.com
```

**Tip:** In Finder, right-click any folder → "Get Info" to see its full path.

Also edit `CUSTOM_CATEGORIES` to match your project's folder names if needed.

---

## Running the Pipeline

### Option A — Double-click (Easy)
1. Right-click `RUN_PIPELINE.command` → Open
2. If Mac asks permission: System Settings → Privacy & Security → Allow
3. Leave it running overnight

### Option B — Terminal
```bash
cd /path/to/this/folder
python3 footage_pipeline.py
```

---

## After the Pipeline Finishes

You'll have a `master_tags.csv` — open it in Excel or Numbers to review tags.

Then run the organizer to move your original files:

1. Open `organize_from_csv.py` and set:
```python
CSV_INPUT_PATH      = "/path/to/master_tags.csv"
ORGANIZED_OUTPUT_DIR = "/path/to/organized"
COPY_FILES = True   # True = safe copy, False = move originals
```

2. Run it:
```bash
python3 organize_from_csv.py
```

Your footage will be sorted into folders like:
```
organized/
  2024-03-15/
    interview-studio/
      A001C001.mxf
    broll-outdoor-day/
      A001C002.mxf
  2024-03-16/
    ...
```

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| "ffmpeg not found" | Run `brew install ffmpeg` in Terminal |
| "No module named google" | Run `pip3 install google-generativeai` |
| Gemini tagging fails | Check API key; free tier has rate limits — add `time.sleep(5)` in the script |
| MXF won't convert | Some ARRI files need the original camera codec — try opening in DaVinci Resolve first to transcode |

---

## Cost Estimate (Gemini API)

Gemini charges by tokens. Video is ~300 tokens/second sampled at 1fps.
- 1 minute of proxy video ≈ ~18,000 tokens
- At current rates, 100 clips × 2min avg ≈ a few dollars or less
- Gemini has a generous free tier — likely free for moderate-sized projects

Check current pricing: https://ai.google.dev/pricing
