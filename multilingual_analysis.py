#!/usr/bin/env python3
"""
多語言分析：識別使用中文以外語言的記錄
"""

import argparse
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path


def is_chinese_char(char: str) -> bool:
    """判斷字符是否為中文字符"""
    code = ord(char)
    # CJK統一表意文字範圍
    if 0x4E00 <= code <= 0x9FFF:  # CJK Unified Ideographs
        return True
    if 0x3400 <= code <= 0x4DBF:  # CJK Extension A
        return True
    if 0x20000 <= code <= 0x2A6DF:  # CJK Extension B
        return True
    if 0x2A700 <= code <= 0x2B73F:  # CJK Extension C
        return True
    if 0x2B740 <= code <= 0x2B81F:  # CJK Extension D
        return True
    if 0x2B820 <= code <= 0x2CEAF:  # CJK Extension E
        return True
    if 0x2CEB0 <= code <= 0x2EBEF:  # CJK Extension F
        return True
    if 0x30000 <= code <= 0x3134F:  # CJK Extension G
        return True
    return False


def is_chinese_punctuation(char: str) -> bool:
    """判斷字符是否為中文標點符號"""
    chinese_punctuation = {
        '，', '。', '；', '：', '！', '？', '「', '」', '『', '』',
        '《', '》', '〈', '〉', '［', '］', '【', '】', '（', '）',
        '、', '〔', '〕', '·', '…', '"', '"', ''', '''
    }
    return char in chinese_punctuation


def detect_script_type(char: str) -> str:
    """識別字符的文字系統類型"""
    code = ord(char)
    
    # 中文字符
    if is_chinese_char(char):
        return "Chinese"
    
    # 中文標點
    if is_chinese_punctuation(char):
        return "Chinese_Punctuation"
    
    # ASCII英文字母
    if 0x0041 <= code <= 0x005A or 0x0061 <= code <= 0x007A:
        return "Latin"
    
    # 數字
    if 0x0030 <= code <= 0x0039:
        return "Digit"
    
    # ASCII標點和符號
    if 0x0020 <= code <= 0x002F or 0x003A <= code <= 0x0040 or \
       0x005B <= code <= 0x0060 or 0x007B <= code <= 0x007E:
        return "ASCII_Punctuation"
    
    # 日文平假名
    if 0x3040 <= code <= 0x309F:
        return "Hiragana"
    
    # 日文片假名
    if 0x30A0 <= code <= 0x30FF:
        return "Katakana"
    
    # 韓文韓字
    if 0xAC00 <= code <= 0xD7AF:
        return "Hangul"
    
    # 拉丁文擴展
    if 0x0100 <= code <= 0x017F or 0x1E00 <= code <= 0x1EFF:
        return "Latin_Extended"
    
    # 希臘文
    if 0x0370 <= code <= 0x03FF:
        return "Greek"
    
    # 西里爾文（俄文等）
    if 0x0400 <= code <= 0x04FF:
        return "Cyrillic"
    
    # 阿拉伯文
    if 0x0600 <= code <= 0x06FF:
        return "Arabic"
    
    # 其他Unicode範圍
    try:
        category = unicodedata.category(char)
        name = unicodedata.name(char, "UNKNOWN")
        return f"Other_{category}"
    except:
        return "Unknown"


def is_meaningful_non_chinese(char: str) -> bool:
    """判斷是否為有意義的非中文字符（排除空格、換行等控制字符）"""
    code = ord(char)
    
    # 排除各種空格和控制字符
    if code <= 0x0020:  # ASCII控制字符和空格
        return False
    if code == 0x3000:  # 全形空格
        return False
    if 0x2000 <= code <= 0x200F:  # 各種Unicode空格
        return False
    if 0x2028 <= code <= 0x2029:  # 行分隔符、段落分隔符
        return False
    if unicodedata.category(char).startswith('C'):  # 所有控制字符
        return False
    if unicodedata.category(char) == 'Zs':  # 所有空格字符
        return False
    
    # 包含有意義的拉丁字母
    if 0x0041 <= code <= 0x005A or 0x0061 <= code <= 0x007A:  # A-Z, a-z
        return True
    
    # 包含其他語言文字
    if 0x3040 <= code <= 0x309F:  # 日文平假名
        return True
    if 0x30A0 <= code <= 0x30FF:  # 日文片假名
        return True
    if 0xAC00 <= code <= 0xD7AF:  # 韓文韓字
        return True
    if 0x0100 <= code <= 0x017F or 0x1E00 <= code <= 0x1EFF:  # 拉丁擴展
        return True
    if 0x0370 <= code <= 0x03FF:  # 希臘文
        return True
    if 0x0400 <= code <= 0x04FF:  # 西里爾文
        return True
    if 0x0600 <= code <= 0x06FF:  # 阿拉伯文
        return True
    
    return False


def analyze_multilingual_content(text: str) -> dict:
    """分析文本中的多語言內容"""
    script_counter = Counter()
    non_chinese_chars = []
    meaningful_non_chinese_chars = []
    
    for char in text:
        script_type = detect_script_type(char)
        script_counter[script_type] += 1
        
        # 記錄所有非中文字符
        if not (is_chinese_char(char) or is_chinese_punctuation(char)):
            non_chinese_chars.append({
                "char": char,
                "unicode": f"U+{ord(char):04X}",
                "script_type": script_type
            })
        
        # 只記錄有意義的非中文字符（排除空格、換行等）
        if not (is_chinese_char(char) or is_chinese_punctuation(char)) and is_meaningful_non_chinese(char):
            meaningful_non_chinese_chars.append({
                "char": char,
                "unicode": f"U+{ord(char):04X}",
                "script_type": script_type
            })
    
    return {
        "script_distribution": dict(script_counter),
        "non_chinese_chars": non_chinese_chars,  # 所有非中文字符（包含空格等）
        "meaningful_non_chinese_chars": meaningful_non_chinese_chars,  # 有意義的非中文字符
        "has_meaningful_non_chinese": len(meaningful_non_chinese_chars) > 0,
        "total_chars": len(text),
        "chinese_ratio": (script_counter.get("Chinese", 0) + script_counter.get("Chinese_Punctuation", 0)) / len(text) if text else 0
    }


def analyze_records(json_dir: Path) -> dict:
    """分析所有記錄的多語言情況"""
    multilingual_records = {}
    script_stats = Counter()
    non_chinese_char_stats = Counter()
    
    processed_files = 0
    files_with_fulltext = 0
    multilingual_count = 0
    
    print(f"開始分析 {json_dir} 中的多語言內容...")
    
    for json_file in sorted(json_dir.glob("*.json")):
        processed_files += 1
        try:
            with json_file.open('r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 取得記錄資訊
            rec_number = data.get("rec")
            item_id = data.get("id")
            
            # 取得「文存定稿全文」
            obj_meta = data.get("object_detail_metadata", {})
            if not isinstance(obj_meta, dict):
                continue
                
            fulltext_key = "文存定稿全文"
            if fulltext_key not in obj_meta or not isinstance(obj_meta[fulltext_key], str):
                continue
                
            fulltext = obj_meta[fulltext_key]
            files_with_fulltext += 1
            
            # 分析多語言內容
            analysis = analyze_multilingual_content(fulltext)
            
            # 統計文字系統分布
            for script_type, count in analysis["script_distribution"].items():
                script_stats[script_type] += count
            
            # 統計有意義的非中文字符
            for char_info in analysis["meaningful_non_chinese_chars"]:
                key = f"{char_info['char']} ({char_info['unicode']}, {char_info['script_type']})"
                non_chinese_char_stats[key] += 1
            
            # 如果包含有意義的非中文字符，記錄這個記錄
            if analysis["has_meaningful_non_chinese"]:
                multilingual_count += 1
                multilingual_records[rec_number] = {
                    "rec": rec_number,
                    "id": item_id,
                    "json_file": json_file.name,
                    "chinese_ratio": analysis["chinese_ratio"],
                    "script_distribution": analysis["script_distribution"],
                    "meaningful_non_chinese_chars": analysis["meaningful_non_chinese_chars"],
                    "fulltext_length": len(fulltext)
                }
                
                if processed_files % 50 == 0:
                    print(f"已處理 {processed_files} 檔案，發現 {multilingual_count} 個多語言記錄...")
                    
        except Exception as e:
            print(f"處理檔案 {json_file} 時發生錯誤: {e}")
            continue
    
    print(f"分析完成：共處理 {processed_files} 檔案，其中 {files_with_fulltext} 個包含全文")
    print(f"發現 {multilingual_count} 個包含非中文字符的記錄")
    
    return {
        "multilingual_records": multilingual_records,
        "statistics": {
            "total_files": processed_files,
            "files_with_fulltext": files_with_fulltext,
            "multilingual_record_count": multilingual_count,
            "script_distribution": dict(script_stats),
            "non_chinese_char_frequency": dict(non_chinese_char_stats.most_common())
        }
    }


def save_analysis_results(analysis_results: dict, output_dir: Path):
    """儲存分析結果"""
    multilingual_records = analysis_results["multilingual_records"]
    statistics = analysis_results["statistics"]
    
    # 1. 儲存多語言記錄ID列表
    ids_path = output_dir / "multilingual_record_ids.txt"
    with ids_path.open('w', encoding='utf-8') as f:
        f.write("# 包含其他語言文字的記錄ID列表\n")
        f.write("# 註：排除空格、換行符等控制字符，只統計有意義的其他語言文字\n")
        f.write(f"# 總計：{len(multilingual_records)} 個記錄\n\n")
        for rec_num, record_info in sorted(multilingual_records.items(), key=lambda x: int(x[0]) if x[0].isdigit() else 999999):
            f.write(f"rec_{rec_num} (id: {record_info['id']}, 中文比例: {record_info['chinese_ratio']:.2%})\n")
    
    print(f"多語言記錄ID列表已儲存至：{ids_path}")
    
    # 2. 儲存詳細分析報告
    detailed_path = output_dir / "multilingual_detailed_analysis.json"
    with detailed_path.open('w', encoding='utf-8') as f:
        json.dump(analysis_results, f, ensure_ascii=False, indent=2)
    
    print(f"詳細分析報告已儲存至：{detailed_path}")
    
    # 3. 儲存統計摘要
    summary_path = output_dir / "multilingual_summary.txt"
    with summary_path.open('w', encoding='utf-8') as f:
        f.write("# 多語言內容分析摘要\n")
        f.write("# 註：排除空格、換行符等控制字符，只統計有意義的其他語言文字\n\n")
        f.write(f"總處理檔案數：{statistics['total_files']}\n")
        f.write(f"包含全文檔案數：{statistics['files_with_fulltext']}\n")
        f.write(f"包含其他語言文字的記錄數：{statistics['multilingual_record_count']}\n")
        f.write(f"多語言比例：{statistics['multilingual_record_count']/statistics['files_with_fulltext']:.2%}\n\n")
        
        f.write("## 所有字符系統分布統計（包含空格等）\n")
        for script_type, count in sorted(statistics['script_distribution'].items(), key=lambda x: x[1], reverse=True):
            f.write(f"{script_type}: {count:,} 個字符\n")
        
        f.write("\n## 最常見的有意義非中文字符（前50）\n")
        f.write("# 排除空格、換行符等控制字符\n")
        for char_info, count in list(statistics['non_chinese_char_frequency'].items())[:50]:
            f.write(f"{char_info}: {count} 次\n")
    
    print(f"統計摘要已儲存至：{summary_path}")
    
    # 4. 按中文比例排序的記錄列表
    ratio_sorted_path = output_dir / "records_by_chinese_ratio.txt"
    sorted_records = sorted(multilingual_records.items(), key=lambda x: x[1]['chinese_ratio'])
    
    with ratio_sorted_path.open('w', encoding='utf-8') as f:
        f.write("# 包含其他語言文字的記錄按中文比例排序（由低到高）\n")
        f.write("# 註：排除空格、換行符等控制字符，只統計有意義的其他語言文字\n")
        f.write("# 格式：記錄ID (中文比例, 全文長度, 主要非中文文字系統)\n\n")
        
        for rec_num, record_info in sorted_records:
            # 找出主要的非中文文字系統
            non_chinese_scripts = {k: v for k, v in record_info['script_distribution'].items() 
                                 if k not in ['Chinese', 'Chinese_Punctuation']}
            main_script = max(non_chinese_scripts.items(), key=lambda x: x[1])[0] if non_chinese_scripts else "None"
            
            f.write(f"rec_{rec_num} ({record_info['chinese_ratio']:.2%}, {record_info['fulltext_length']} 字符, 主要: {main_script})\n")
    
    print(f"按中文比例排序的記錄列表已儲存至：{ratio_sorted_path}")


def main():
    parser = argparse.ArgumentParser(description="分析LCLMA文存定稿全文中的多語言內容")
    parser.add_argument("--input", "-i", type=Path, default=Path("lclma_metadata/json"), 
                       help="輸入JSON目錄（預設：lclma_metadata/json）")
    parser.add_argument("--output", "-o", type=Path, default=Path("multilingual_analysis"), 
                       help="輸出目錄（預設：multilingual_analysis）")
    
    args = parser.parse_args()
    
    input_dir = args.input
    output_dir = args.output
    
    if not input_dir.exists():
        print(f"錯誤：輸入目錄不存在 {input_dir}")
        return 1
    
    # 建立輸出目錄
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 分析多語言內容
    analysis_results = analyze_records(input_dir)
    
    if not analysis_results["multilingual_records"]:
        print("沒有找到包含非中文字符的記錄")
        return 1
    
    # 儲存結果
    print("\n開始儲存分析結果...")
    save_analysis_results(analysis_results, output_dir)
    
    print(f"\n所有分析結果已儲存至：{output_dir}")
    print("檔案列表：")
    for file in sorted(output_dir.glob("*")):
        print(f"  {file.name}")


if __name__ == "__main__":
    import sys
    sys.exit(main() or 0)