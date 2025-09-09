#!/usr/bin/env python3
"""
TCSynth字符分析：統計unique_labels.txt中的所有字符和符號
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


def extract_variant_pairs(text: str) -> list[tuple[str, str]]:
    """提取異體字對 異體字〔標準字〕"""
    pattern = r"([^\s〔〕])〔([^〕]+)〕"
    matches = re.findall(pattern, text)
    
    # 過濾掉標點符號映射和疑似OCR錯誤
    punctuation_chars = {
        '，', '。', '；', '：', '！', '？', '「', '」', '『', '』',
        '《', '》', '〈', '〉', '［', '］', '【', '】', '（', '）',
        '、', '〔', '〕', '·', '…', '"', '"', ''', ''', '．',
        '.', ',', '!', '?', ';', ':', "'", '"', '(', ')', '[', ']',
        '{', '}', '-', '_', '+', '=', '|', '\\', '/', '<', '>',
        '~', '`', '@', '#', '$', '%', '^', '&', '*'
    }
    
    valid_matches = []
    for variant, standard in matches:
        # 跳過標點符號對標點符號的映射
        if variant in punctuation_chars or standard in punctuation_chars:
            continue
        
        # 跳過明顯的OCR錯誤或格式問題
        if len(standard) > 5 or not standard.strip():
            continue
        
        valid_matches.append((variant, standard))
    
    return valid_matches


def analyze_tcsynth_characters(file_path: Path) -> dict:
    """分析TCSynth字符頻率"""
    char_counter = Counter()
    script_counter = Counter()
    control_chars = Counter()
    variant_pairs = []
    
    total_lines = 0
    total_chars = 0
    
    print(f"開始分析 {file_path}...")
    
    with file_path.open('r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            total_lines += 1
            # 保留原始行內容分析
            original_line = line.rstrip('\n\r')
            
            # 提取異體字對
            variants = extract_variant_pairs(original_line)
            variant_pairs.extend(variants)
            
            # 字符頻率統計
            for char in original_line:
                total_chars += 1
                char_counter[char] += 1
                
                # 文字系統統計
                script_type = detect_script_type(char)
                script_counter[script_type] += 1
                
                # 記錄控制字符
                if ord(char) < 32 or char in '\n\r\t':
                    readable_char = {
                        '\n': '\\n',
                        '\r': '\\r', 
                        '\t': '\\t'
                    }.get(char, f'\\x{ord(char):02x}')
                    control_chars[readable_char] += 1
            
            if line_num % 1000 == 0:
                print(f"已處理 {line_num} 行...")
    
    print(f"分析完成：共處理 {total_lines} 行，{total_chars} 個字符")
    print(f"發現 {len(char_counter)} 種不同字符")
    print(f"發現 {len(variant_pairs)} 個異體字對")
    
    return {
        "char_frequency": dict(char_counter),
        "script_distribution": dict(script_counter),
        "control_chars": dict(control_chars),
        "variant_pairs": variant_pairs,
        "total_lines": total_lines,
        "total_chars": total_chars,
        "unique_chars": len(char_counter)
    }


def save_analysis_results(analysis_data: dict, output_dir: Path):
    """儲存分析結果"""
    char_frequency = analysis_data["char_frequency"]
    script_distribution = analysis_data["script_distribution"]
    control_chars = analysis_data["control_chars"]
    variant_pairs = analysis_data["variant_pairs"]
    
    # 1. 按頻率排序的所有字符列表
    freq_sorted_path = output_dir / "all_characters.txt"
    char_counter_obj = Counter(char_frequency)
    
    with freq_sorted_path.open('w', encoding='utf-8') as f:
        f.write("# TCSynth字符頻率統計（按出現頻率排序）\n")
        f.write(f"# 總字符數：{analysis_data['total_chars']}\n")
        f.write(f"# 不同字符數：{analysis_data['unique_chars']}\n")
        f.write(f"# 總行數：{analysis_data['total_lines']}\n\n")
        
        for char, count in char_counter_obj.most_common():
            # 轉換控制字符為可讀形式
            if ord(char) < 32 or char in '\n\r\t':
                display_char = {
                    '\n': '\\n',
                    '\r': '\\r',
                    '\t': '\\t'
                }.get(char, f'\\x{ord(char):02x}')
            else:
                display_char = char
            
            unicode_code = f"U+{ord(char):04X}"
            f.write(f"{display_char} ({unicode_code}): {count} 次\n")
    
    print(f"按頻率排序的字符列表已儲存至：{freq_sorted_path}")
    
    # 2. 按Unicode編碼排序的字符列表
    unicode_sorted_path = output_dir / "all_characters_by_unicode.txt"
    with unicode_sorted_path.open('w', encoding='utf-8') as f:
        f.write("# TCSynth字符頻率統計（按Unicode編碼排序）\n")
        f.write(f"# 總字符數：{analysis_data['total_chars']}\n")
        f.write(f"# 不同字符數：{analysis_data['unique_chars']}\n")
        f.write(f"# 總行數：{analysis_data['total_lines']}\n\n")
        
        # 按Unicode編碼排序
        sorted_chars = sorted(char_frequency.items(), key=lambda x: ord(x[0]))
        
        for char, count in sorted_chars:
            # 轉換控制字符為可讀形式
            if ord(char) < 32 or char in '\n\r\t':
                display_char = {
                    '\n': '\\n',
                    '\r': '\\r',
                    '\t': '\\t'
                }.get(char, f'\\x{ord(char):02x}')
            else:
                display_char = char
            
            unicode_code = f"U+{ord(char):04X}"
            f.write(f"{display_char} ({unicode_code}): {count} 次\n")
    
    print(f"按Unicode排序的字符列表已儲存至：{unicode_sorted_path}")
    
    # 3. 異體字對統計
    variant_path = output_dir / "variant_characters.txt"
    variant_counter = Counter(variant_pairs)
    
    with variant_path.open('w', encoding='utf-8') as f:
        f.write("# TCSynth異體字統計\n")
        f.write(f"# 異體字對總數：{len(variant_pairs)}\n")
        f.write(f"# 不同異體字對：{len(variant_counter)}\n\n")
        
        for (variant, standard), count in variant_counter.most_common():
            f.write(f"{variant} → {standard}: {count} 次\n")
    
    print(f"異體字對統計已儲存至：{variant_path}")
    
    # 4. 詳細分析報告（JSON格式）
    detailed_path = output_dir / "detailed_character_analysis.json"
    
    # 準備JSON數據（處理不可序列化的Counter對象）
    json_data = {
        "total_chars": analysis_data["total_chars"],
        "unique_chars": analysis_data["unique_chars"],
        "total_lines": analysis_data["total_lines"],
        "script_distribution": script_distribution,
        "control_chars": control_chars,
        "variant_pairs_count": len(variant_pairs),
        "unique_variant_pairs": len(variant_counter),
        "char_frequency_top_100": dict(char_counter_obj.most_common(100)),
        "variant_pairs_top_50": [{"variant": v, "standard": s, "count": c} 
                                for (v, s), c in variant_counter.most_common(50)]
    }
    
    with detailed_path.open('w', encoding='utf-8') as f:
        json.dump(json_data, f, ensure_ascii=False, indent=2)
    
    print(f"詳細分析報告已儲存至：{detailed_path}")
    
    # 5. 統計摘要
    summary_path = output_dir / "character_analysis_summary.txt"
    with summary_path.open('w', encoding='utf-8') as f:
        f.write("# TCSynth字符分析摘要\n\n")
        f.write(f"總行數：{analysis_data['total_lines']}\n")
        f.write(f"總字符數：{analysis_data['total_chars']:,}\n")
        f.write(f"不同字符數：{analysis_data['unique_chars']:,}\n")
        f.write(f"異體字對總數：{len(variant_pairs)}\n")
        f.write(f"不同異體字對：{len(variant_counter)}\n\n")
        
        f.write("## 文字系統分布\n")
        for script_type, count in sorted(script_distribution.items(), key=lambda x: x[1], reverse=True):
            percentage = count / analysis_data['total_chars'] * 100
            f.write(f"{script_type}: {count:,} ({percentage:.2f}%)\n")
        
        if control_chars:
            f.write("\n## 控制字符統計\n")
            for char, count in sorted(control_chars.items(), key=lambda x: x[1], reverse=True):
                f.write(f"{char}: {count} 次\n")
        
        f.write("\n## 最常見字符（前20）\n")
        for char, count in char_counter_obj.most_common(20):
            if ord(char) < 32 or char in '\n\r\t':
                display_char = {
                    '\n': '\\n',
                    '\r': '\\r',
                    '\t': '\\t'
                }.get(char, f'\\x{ord(char):02x}')
            else:
                display_char = char
            f.write(f"{display_char}: {count} 次\n")
    
    print(f"分析摘要已儲存至：{summary_path}")


def main():
    parser = argparse.ArgumentParser(description="分析TCSynth unique_labels.txt中的字符頻率")
    parser.add_argument("--input", "-i", type=Path, default=Path("TCSynth/unique_labels.txt"), 
                       help="輸入文件（預設：TCSynth/unique_labels.txt）")
    parser.add_argument("--output", "-o", type=Path, default=Path("TCSynth"), 
                       help="輸出目錄（預設：TCSynth）")
    
    args = parser.parse_args()
    
    input_file = args.input
    output_dir = args.output
    
    if not input_file.exists():
        print(f"錯誤：輸入文件不存在 {input_file}")
        return 1
    
    # 建立輸出目錄（如果不存在）
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 分析字符頻率
    analysis_results = analyze_tcsynth_characters(input_file)
    
    # 儲存結果
    print("\n開始儲存分析結果...")
    save_analysis_results(analysis_results, output_dir)
    
    print(f"\n所有分析結果已儲存至：{output_dir}")
    print("檔案列表：")
    for file in sorted(output_dir.glob("*.txt")) + sorted(output_dir.glob("*.json")):
        if file.name not in ["unique_labels.txt"]:  # 排除輸入文件
            print(f"  {file.name}")


if __name__ == "__main__":
    import sys
    sys.exit(main() or 0)