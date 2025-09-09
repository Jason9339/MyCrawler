#!/usr/bin/env python3
"""
分析 lclma_metadata 中「文存定稿全文」的字符統計和異體字對照
"""

import argparse
import json
import re
import csv
from collections import Counter
from pathlib import Path


def extract_variant_pairs(text: str) -> list[tuple[str, str]]:
    """
    從文本中提取異體字對照對
    格式：異體字〔標準字〕
    返回：[(異體字, 標準字), ...]
    """
    pattern = r"([^\s〔〕])〔([^〕]+)〕"
    matches = re.findall(pattern, text)
    
    # 過濾掉標點符號的校訂標記
    punctuation_chars = {
        '，', '。', '；', '：', '！', '？', '「', '」', '『', '』', 
        '《', '》', '〈', '〉', '［', '］', '【', '】', '（', '）',
        '(', ')', '.', ',', ';', ':', '!', '?', '"', "'", '<', '>', 
        '[', ']', '{', '}', '"', '"', ''', ''', '·', '…'
    }
    
    valid_matches = []
    for variant, standard in matches:
        # 排除標點符號對標點符號的校訂
        if variant in punctuation_chars and standard in punctuation_chars:
            continue
        # 排除標點符號對中文字的明顯錯誤校訂
        if variant in punctuation_chars or standard in punctuation_chars:
            continue
        # 排除明顯不合理的對照（標準字超過3個字符的）
        if len(standard) > 3:
            continue
        # 排除數字對數字的校訂
        if variant.isdigit() and standard.isdigit():
            continue
        # 排除明顯的OCR錯誤或亂碼（如?、英文字母等對中文字的錯誤對照）
        if variant in '?Xx' or any(c.isascii() and c.isalpha() for c in variant):
            continue
        if standard in '?Xx' or any(c.isascii() and c.isalpha() for c in standard):
            continue
        # 排除特殊符號
        if variant in 'ＸX' or standard in 'ＸX':
            continue
        
        valid_matches.append((variant, standard))
    
    return valid_matches


def analyze_fulltext_from_json(json_dir: Path) -> tuple[Counter, list[tuple[str, str]]]:
    """
    分析所有JSON檔案中的「文存定稿全文」
    返回：(字符計數器, 異體字對照列表)
    """
    char_counter = Counter()
    variant_pairs = []
    
    processed_files = 0
    files_with_fulltext = 0
    
    print(f"開始分析 {json_dir} 中的JSON檔案...")
    
    for json_file in sorted(json_dir.glob("*.json")):
        processed_files += 1
        try:
            with json_file.open('r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 取得「物件的詳細資料」
            obj_meta = data.get("object_detail_metadata", {})
            if not isinstance(obj_meta, dict):
                continue
                
            # 取得「文存定稿全文」
            fulltext_key = "文存定稿全文"
            if fulltext_key not in obj_meta or not isinstance(obj_meta[fulltext_key], str):
                continue
                
            fulltext = obj_meta[fulltext_key]
            files_with_fulltext += 1
            
            # 統計每個字符（排除控制字符和空格）
            for char in fulltext:
                # 跳過控制字符（ASCII 0-31, 127）和各種空格字符
                if ord(char) <= 32 or ord(char) == 127:
                    continue
                # 跳過各種Unicode空格字符
                if char in ' \t\n\r\f\v\u00A0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200A\u202F\u205F\u3000':
                    continue
                char_counter[char] += 1
            
            # 提取異體字對照
            pairs = extract_variant_pairs(fulltext)
            variant_pairs.extend(pairs)
            
            if processed_files % 100 == 0:
                print(f"已處理 {processed_files} 檔案，其中 {files_with_fulltext} 個包含全文...")
                
        except Exception as e:
            print(f"讀取檔案 {json_file} 時發生錯誤: {e}")
            continue
    
    print(f"分析完成：共處理 {processed_files} 檔案，其中 {files_with_fulltext} 個包含全文")
    print(f"總字符數：{sum(char_counter.values())}")
    print(f"不重複字符數：{len(char_counter)}")
    print(f"異體字對照對數：{len(variant_pairs)}")
    
    return char_counter, variant_pairs


def save_character_frequency(char_counter: Counter, output_dir: Path):
    """儲存字符頻率統計"""
    # CSV 格式
    csv_path = output_dir / "character_frequency.csv"
    with csv_path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["字符", "出現次數", "Unicode編碼", "Unicode名稱"])
        
        for char, count in char_counter.most_common():
            unicode_code = f"U+{ord(char):04X}"
            try:
                import unicodedata
                unicode_name = unicodedata.name(char, "UNKNOWN")
            except:
                unicode_name = "UNKNOWN"
            writer.writerow([char, count, unicode_code, unicode_name])
    
    print(f"字符頻率統計已儲存至：{csv_path}")
    
    # JSON 格式
    json_path = output_dir / "character_frequency.json"
    frequency_data = {
        "total_characters": sum(char_counter.values()),
        "unique_characters": len(char_counter),
        "frequency": [
            {
                "character": char,
                "count": count,
                "unicode": f"U+{ord(char):04X}",
                "percentage": round(count / sum(char_counter.values()) * 100, 4)
            }
            for char, count in char_counter.most_common()
        ]
    }
    
    with json_path.open('w', encoding='utf-8') as f:
        json.dump(frequency_data, f, ensure_ascii=False, indent=2)
    
    print(f"字符頻率JSON已儲存至：{json_path}")


def save_all_characters(char_counter: Counter, output_dir: Path):
    """儲存所有字符列表（一行一個字符）"""
    chars_path = output_dir / "all_characters.txt"
    chars_by_unicode_path = output_dir / "all_characters_by_unicode.txt"
    
    # 按頻率排序（原版）
    with chars_path.open('w', encoding='utf-8') as f:
        for char, _ in char_counter.most_common():
            f.write(char + '\n')
    
    # 按Unicode編碼排序（新版）
    sorted_chars = sorted(char_counter.items(), key=lambda x: ord(x[0]))
    with chars_by_unicode_path.open('w', encoding='utf-8') as f:
        for char, count in sorted_chars:
            f.write(f"{char}\t(U+{ord(char):04X}, 出現{count}次)\n")
    
    print(f"所有字符列表（按頻率）已儲存至：{chars_path}")
    print(f"所有字符列表（按Unicode編碼）已儲存至：{chars_by_unicode_path}")


def save_variant_mappings(variant_pairs: list[tuple[str, str]], output_dir: Path):
    """儲存異體字對照關係"""
    # 去重並統計
    variant_counter = Counter(variant_pairs)
    
    # 對照關係檔案（按頻率排序）
    mapping_path = output_dir / "variant_character_mappings.txt"
    with mapping_path.open('w', encoding='utf-8') as f:
        f.write("# 異體字對照表（按出現頻率排序）\n")
        f.write("# 格式：異體字 -> 標準字 (出現次數)\n")
        f.write("\n")
        
        for (variant, standard), count in variant_counter.most_common():
            f.write(f"{variant} -> {standard} ({count})\n")
    
    print(f"異體字對照關係（按頻率）已儲存至：{mapping_path}")
    
    # 對照關係檔案（按Unicode編碼排序）
    mapping_unicode_path = output_dir / "variant_character_mappings_by_unicode.txt"
    sorted_variants = sorted(variant_counter.items(), key=lambda x: ord(x[0][0]))
    with mapping_unicode_path.open('w', encoding='utf-8') as f:
        f.write("# 異體字對照表（按異體字Unicode編碼排序）\n")
        f.write("# 格式：異體字 -> 標準字 (出現次數, Unicode編碼)\n")
        f.write("\n")
        
        for (variant, standard), count in sorted_variants:
            f.write(f"{variant} -> {standard} ({count}, U+{ord(variant):04X})\n")
    
    print(f"異體字對照關係（按Unicode編碼）已儲存至：{mapping_unicode_path}")
    
    # 純異體字列表（按Unicode排序）
    variant_chars_path = output_dir / "variant_characters.txt"
    unique_variants = sorted(set(variant for variant, _ in variant_pairs), key=ord)
    with variant_chars_path.open('w', encoding='utf-8') as f:
        for variant in unique_variants:
            f.write(f"{variant}\t(U+{ord(variant):04X})\n")
    
    print(f"異體字列表（按Unicode編碼）已儲存至：{variant_chars_path}")
    
    # 異體字統計 JSON
    variant_stats_path = output_dir / "variant_statistics.json"
    variant_stats = {
        "total_variant_occurrences": len(variant_pairs),
        "unique_variant_pairs": len(variant_counter),
        "unique_variant_characters": len(unique_variants),
        "mappings": [
            {
                "variant": variant,
                "standard": standard,
                "count": count
            }
            for (variant, standard), count in variant_counter.most_common()
        ]
    }
    
    with variant_stats_path.open('w', encoding='utf-8') as f:
        json.dump(variant_stats, f, ensure_ascii=False, indent=2)
    
    print(f"異體字統計JSON已儲存至：{variant_stats_path}")


def main():
    parser = argparse.ArgumentParser(description="分析LCLMA文存定稿全文中的字符統計和異體字對照")
    parser.add_argument("--input", "-i", type=Path, default=Path("lclma_metadata/json"), 
                       help="輸入JSON目錄（預設：lclma_metadata/json）")
    parser.add_argument("--output", "-o", type=Path, default=Path("fulltext_analysis"), 
                       help="輸出目錄（預設：fulltext_analysis）")
    
    args = parser.parse_args()
    
    input_dir = args.input
    output_dir = args.output
    
    if not input_dir.exists():
        print(f"錯誤：輸入目錄不存在 {input_dir}")
        return 1
    
    # 建立輸出目錄
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 分析資料
    char_counter, variant_pairs = analyze_fulltext_from_json(input_dir)
    
    if not char_counter:
        print("警告：沒有找到任何文存定稿全文資料")
        return 1
    
    # 儲存結果
    print("\n開始儲存分析結果...")
    save_character_frequency(char_counter, output_dir)
    save_all_characters(char_counter, output_dir)
    save_variant_mappings(variant_pairs, output_dir)
    
    print(f"\n所有分析結果已儲存至：{output_dir}")
    print("檔案列表：")
    for file in sorted(output_dir.glob("*")):
        print(f"  {file.name}")


if __name__ == "__main__":
    import sys
    sys.exit(main() or 0)