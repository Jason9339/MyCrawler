#!/usr/bin/env python3
import json
from collections import Counter
from pathlib import Path
import argparse
import sys

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="lclma_metadata/json", help="JSON 目錄（預設: lclma_metadata/json）")
    args = ap.parse_args()

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    files = sorted(Path(args.dir).glob("*.json"))

    attr = Counter()           # 作品屬性（全部）
    media = Counter()          # 媒體類型（全部）
    lang = Counter()           # 作品語文（全部）

    total = 0
    bad = 0

    for f in files:
        try:
            data = json.load(open(f, "r", encoding="utf-8"))
        except Exception:
            bad += 1
            continue

        total += 1
        md = data.get("object_detail_metadata") or {}
        a = md.get("作品屬性")
        m = md.get("媒體類型")
        l = md.get("作品語文")

        if a: attr[a] += 1
        if m: media[m] += 1
        if l: lang[l] += 1


    def print_counter(title, c: Counter):
        print(title)
        for k, n in c.most_common():
            print(f"  {k}\t{n}")

    print(f"files_total\t{len(files)}")
    print(f"files_parsed\t{total}")
    print(f"files_bad\t{bad}")
    print_counter("作品屬性 全部", attr)
    print_counter("媒體類型 全部", media)
    print_counter("作品語文 全部", lang)
    # 僅輸出整體分布，不輸出「僅 媒體類型=文章」分布

if __name__ == "__main__":
    main()
