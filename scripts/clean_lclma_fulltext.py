#!/usr/bin/env python3
import argparse
import json
import os
import re
from pathlib import Path


def normalize_text(text: str) -> str:
    """Normalize fulltext by replacing patterns like X〔Y〕 -> Y
    and removing spaces and line breaks between characters.

    - Pattern: a non-whitespace char immediately followed by '〔...〕'
      Example: '値〔值〕' -> '值'
    - Remove ASCII space, tab, NBSP, fullwidth space
    - Remove line separators: CR, LF, LS, PS
    """
    if not isinstance(text, str):
        return text

    # Replace patterns like X〔Y〕 with Y (keep inside the brackets)
    # Use a global substitution across the whole string
    replaced = re.sub(r"([^\s])〔([^〕]+)〕", r"\2", text)

    # Remove spaces between characters
    # ASCII space, tab, NBSP (\u00A0), fullwidth space (\u3000)
    cleaned = re.sub(r"[ \t\u00A0\u3000]", "", replaced)

    # Also remove line breaks (CR, LF) and Unicode LS/PS
    cleaned = re.sub(r"[\r\n\u2028\u2029]", "", cleaned)
    return cleaned


def process_file(in_path: Path, out_path: Path) -> bool:
    """Process a single JSON file, updating '文存定稿全文' if present.

    Returns True if processed and written, False if skipped.
    """
    try:
        with in_path.open('r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"[WARN] Failed to read {in_path}: {e}")
        return False

    obj_meta = data.get("object_detail_metadata")
    if not isinstance(obj_meta, dict):
        return False

    key = "文存定稿全文"
    if key not in obj_meta or not isinstance(obj_meta[key], str):
        return False

    original = obj_meta[key]
    cleaned = normalize_text(original)
    if cleaned != original:
        obj_meta[key] = cleaned
    else:
        # Nothing changed, but still write out for consistency
        pass

    # Ensure parent directory exists
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with out_path.open('w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"[WARN] Failed to write {out_path}: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Clean lclma JSON fulltext: X〔Y〕 -> Y and remove spaces.")
    parser.add_argument("--input", "-i", type=Path, default=Path("lclma_metadata/json"), help="Input directory containing JSON files")
    parser.add_argument("--output", "-o", type=Path, default=Path("lclma_metadata_clean/json"), help="Output directory for cleaned JSON files")
    parser.add_argument("--one", type=Path, default=None, help="Process only a single file (path under input dir)")
    args = parser.parse_args()

    in_dir: Path = args.input
    out_dir: Path = args.output

    if args.one:
        in_path = args.one if args.one.is_absolute() else in_dir / args.one
        if not in_path.exists():
            print(f"[ERROR] File not found: {in_path}")
            raise SystemExit(1)
        rel = in_path.relative_to(in_dir) if in_path.is_relative_to(in_dir) else in_path.name
        out_path = out_dir / rel
        ok = process_file(in_path, out_path)
        print(f"Processed 1 file -> {'OK' if ok else 'SKIPPED'}: {out_path}")
        return

    count_total = 0
    count_ok = 0
    for path in sorted(in_dir.glob("*.json")):
        count_total += 1
        out_path = out_dir / path.name
        if process_file(path, out_path):
            count_ok += 1

    print(f"Processed {count_total} files, wrote {count_ok} cleaned files to {out_dir}")


if __name__ == "__main__":
    main()
