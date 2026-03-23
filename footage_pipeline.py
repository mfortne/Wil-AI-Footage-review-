#!/usr/bin/env python3
"""
Footage Pipeline: ARRI/MXF → Proxies → Gemini AI Tagging → Organized CSV
Automatically creates proxies, tags content with Gemini, outputs master CSV.
"""

import os
import sys
import csv
import json
import time
import subprocess
import mimetypes
from pathlib import Path
from datetime import datetime

try:
    import google.generativeai as genai
except ImportError:
    print("ERROR: google-generativeai not installed.")
    print("Run: pip install google-generativeai")
    sys.exit(1)

# ─────────────────────────────────────────────
# CONFIGURATION — Edit these before running
# ─────────────────────────────────────────────

RAW_FOOTAGE_DIR = "/path/to/your/raw/footage"   # Folder with MXF files
PROXY_OUTPUT_DIR = "/path/to/proxies"            # Where proxies will be saved
CSV_OUTPUT_PATH = "/path/to/master_tags.csv"     # Final output CSV
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY_HERE"      # Get from aistudio.google.com

# Proxy settings (adjust quality/size as needed)
PROXY_RESOLUTION = "1280:720"   # 720p proxies
PROXY_CRF = "23"                # Quality: lower = better, higher = smaller file
PROXY_CODEC = "libx264"
PROXY_PRESET = "fast"

# Custom folder categories — Gemini will assign clips to one of these
CUSTOM_CATEGORIES = [
    "Interview",
    "B-Roll",
    "Action",
    "Wide Shot",
    "Close Up",
    "Establishing Shot",
    "Documentary",
    "Behind the Scenes",
    "Landscape",
    "Indoor",
    "Outdoor",
    "Night",
    "Day",
    "Other"
]

# ─────────────────────────────────────────────
# STEP 1: FIND ALL MXF FILES
# ─────────────────────────────────────────────

def find_mxf_files(directory):
    raw_dir = Path(directory)
    mxf_files = list(raw_dir.rglob("*.mxf")) + list(raw_dir.rglob("*.MXF"))
    print(f"\n📁 Found {len(mxf_files)} MXF file(s) in {directory}")
    return mxf_files

# ─────────────────────────────────────────────
# STEP 2: CREATE PROXIES WITH FFMPEG
# ─────────────────────────────────────────────

def create_proxy(mxf_path, proxy_dir):
    proxy_dir = Path(proxy_dir)
    proxy_dir.mkdir(parents=True, exist_ok=True)

    proxy_filename = mxf_path.stem + "_proxy.mp4"
    proxy_path = proxy_dir / proxy_filename

    if proxy_path.exists():
        print(f"  ⏭️  Proxy exists, skipping: {proxy_filename}")
        return proxy_path

    print(f"  🎬 Creating proxy: {proxy_filename}")

    cmd = [
        "ffmpeg", "-y",
        "-i", str(mxf_path),
        "-vf", f"scale={PROXY_RESOLUTION}",
        "-c:v", PROXY_CODEC,
        "-preset", PROXY_PRESET,
        "-crf", PROXY_CRF,
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        str(proxy_path)
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"  ❌ FFmpeg error for {mxf_path.name}:\n{result.stderr[-500:]}")
        return None

    print(f"  ✅ Proxy created: {proxy_filename}")
    return proxy_path

# ─────────────────────────────────────────────
# STEP 3: GET FILE METADATA
# ─────────────────────────────────────────────

def get_file_metadata(mxf_path):
    stat = mxf_path.stat()
    mod_time = datetime.fromtimestamp(stat.st_mtime)

    # Try to get duration via ffprobe
    duration = "Unknown"
    try:
        cmd = [
            "ffprobe", "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            str(mxf_path)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            info = json.loads(result.stdout)
            secs = float(info.get("format", {}).get("duration", 0))
            duration = f"{int(secs // 60)}m {int(secs % 60)}s"
    except Exception:
        pass

    return {
        "filename": mxf_path.name,
        "shoot_date": mod_time.strftime("%Y-%m-%d"),
        "shoot_time": mod_time.strftime("%H:%M:%S"),
        "file_size_mb": round(stat.st_size / (1024 * 1024), 1),
        "duration": duration,
        "original_path": str(mxf_path)
    }

# ─────────────────────────────────────────────
# STEP 4: TAG WITH GEMINI
# ─────────────────────────────────────────────

def tag_with_gemini(proxy_path, filename, categories):
    print(f"  🤖 Sending to Gemini: {proxy_path.name}")

    try:
        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-1.5-pro")

        # Upload the proxy video
        video_file = genai.upload_file(path=str(proxy_path), mime_type="video/mp4")

        # Wait for processing
        while video_file.state.name == "PROCESSING":
            time.sleep(5)
            video_file = genai.get_file(video_file.name)

        if video_file.state.name != "ACTIVE":
            print(f"  ❌ Gemini failed to process: {proxy_path.name}")
            return None

        categories_list = "\n".join(f"- {c}" for c in categories)

        prompt = f"""Analyze this video clip and respond ONLY with a JSON object. No markdown, no explanation.

The JSON must have exactly these fields:
{{
  "scene_description": "1-2 sentence description of what is happening in the clip",
  "primary_category": "choose ONE from the list below that best fits",
  "secondary_tags": ["tag1", "tag2", "tag3"],
  "location_type": "indoor or outdoor",
  "time_of_day": "day, night, golden hour, or unknown",
  "subject_matter": "brief description of main subjects",
  "suggested_folder": "a short folder name slug like 'interview-studio' or 'broll-outdoor-day'"
}}

Available categories:
{categories_list}

Filename for context: {filename}"""

        response = model.generate_content([video_file, prompt])
        raw = response.text.strip().replace("```json", "").replace("```", "").strip()
        data = json.loads(raw)
        print(f"  ✅ Tagged: {data.get('primary_category', 'Unknown')} — {data.get('scene_description', '')[:60]}...")

        # Clean up uploaded file from Gemini
        genai.delete_file(video_file.name)

        return data

    except json.JSONDecodeError as e:
        print(f"  ⚠️  JSON parse error for {proxy_path.name}: {e}")
        return None
    except Exception as e:
        print(f"  ❌ Gemini error for {proxy_path.name}: {e}")
        return None

# ─────────────────────────────────────────────
# STEP 5: WRITE MASTER CSV
# ─────────────────────────────────────────────

def write_csv(records, output_path):
    if not records:
        print("\n⚠️  No records to write.")
        return

    fieldnames = [
        "filename", "shoot_date", "shoot_time", "duration", "file_size_mb",
        "primary_category", "secondary_tags", "scene_description",
        "subject_matter", "location_type", "time_of_day",
        "suggested_folder", "original_path", "proxy_path"
    ]

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)

    print(f"\n📊 Master CSV saved: {output_path}")
    print(f"   {len(records)} clips tagged and ready for organizing.")

# ─────────────────────────────────────────────
# MAIN PIPELINE
# ─────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  FOOTAGE PIPELINE — Proxy + AI Tagging")
    print(f"  Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    # Validate config
    if GEMINI_API_KEY == "YOUR_GEMINI_API_KEY_HERE":
        print("\n❌ ERROR: Set your GEMINI_API_KEY in the script config section.")
        sys.exit(1)

    if not Path(RAW_FOOTAGE_DIR).exists():
        print(f"\n❌ ERROR: Raw footage directory not found:\n   {RAW_FOOTAGE_DIR}")
        sys.exit(1)

    # Find files
    mxf_files = find_mxf_files(RAW_FOOTAGE_DIR)
    if not mxf_files:
        print("No MXF files found. Exiting.")
        sys.exit(0)

    records = []
    total = len(mxf_files)

    for i, mxf_path in enumerate(mxf_files, 1):
        print(f"\n[{i}/{total}] Processing: {mxf_path.name}")
        print("-" * 40)

        # Get metadata
        meta = get_file_metadata(mxf_path)

        # Create proxy
        proxy_path = create_proxy(mxf_path, PROXY_OUTPUT_DIR)

        record = {**meta, "proxy_path": str(proxy_path) if proxy_path else "FAILED"}

        # Tag with Gemini (only if proxy succeeded)
        if proxy_path and proxy_path.exists():
            tags = tag_with_gemini(proxy_path, mxf_path.name, CUSTOM_CATEGORIES)
            if tags:
                record.update(tags)
                if isinstance(record.get("secondary_tags"), list):
                    record["secondary_tags"] = ", ".join(record["secondary_tags"])
            else:
                record["primary_category"] = "Untagged"
                record["scene_description"] = "Gemini tagging failed"
        else:
            record["primary_category"] = "Proxy Failed"

        records.append(record)

        # Small delay to respect Gemini rate limits
        time.sleep(2)

    # Write final CSV
    write_csv(records, CSV_OUTPUT_PATH)

    print("\n" + "=" * 60)
    print("  ✅ PIPELINE COMPLETE")
    print(f"  Finished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

if __name__ == "__main__":
    main()
