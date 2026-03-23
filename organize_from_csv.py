#!/usr/bin/env python3
"""
Organizer: Reads master_tags.csv and moves/copies original MXF files
into folders based on Gemini's suggested_folder tags.
Run AFTER footage_pipeline.py has completed.
"""

import csv
import shutil
import sys
from pathlib import Path

# ─────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────

CSV_INPUT_PATH = "/path/to/master_tags.csv"       # Output from pipeline
ORGANIZED_OUTPUT_DIR = "/path/to/organized"        # Where to put sorted files
COPY_FILES = True   # True = copy (safe), False = move (faster, frees space)

# ─────────────────────────────────────────────

def organize_from_csv(csv_path, output_dir, copy=True):
    output_dir = Path(output_dir)
    action = "Copying" if copy else "Moving"

    print("=" * 60)
    print(f"  FOOTAGE ORGANIZER")
    print(f"  Mode: {action} files")
    print("=" * 60)

    if not Path(csv_path).exists():
        print(f"\n❌ CSV not found: {csv_path}")
        sys.exit(1)

    moved = 0
    skipped = 0
    errors = 0

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            original = Path(row.get("original_path", ""))
            folder_name = row.get("suggested_folder", "unsorted").strip()
            shoot_date = row.get("shoot_date", "unknown-date")

            if not original.exists():
                print(f"  ⚠️  File not found, skipping: {original.name}")
                skipped += 1
                continue

            # Build destination: organized/YYYY-MM-DD/suggested-folder/
            dest_dir = output_dir / shoot_date / folder_name
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest_file = dest_dir / original.name

            # Avoid overwrite
            if dest_file.exists():
                print(f"  ⏭️  Already exists: {original.name}")
                skipped += 1
                continue

            try:
                if copy:
                    shutil.copy2(str(original), str(dest_file))
                else:
                    shutil.move(str(original), str(dest_file))
                print(f"  ✅ {action}: {original.name} → {shoot_date}/{folder_name}/")
                moved += 1
            except Exception as e:
                print(f"  ❌ Error with {original.name}: {e}")
                errors += 1

    print("\n" + "=" * 60)
    print(f"  Done. {moved} files organized, {skipped} skipped, {errors} errors.")
    print(f"  Output: {output_dir}")
    print("=" * 60)

if __name__ == "__main__":
    organize_from_csv(CSV_INPUT_PATH, ORGANIZED_OUTPUT_DIR, copy=COPY_FILES)
