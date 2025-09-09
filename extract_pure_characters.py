#!/usr/bin/env python3
"""
提取純字符列表：生成只包含字符本身的文件（無Unicode代碼和頻率）
"""

import argparse
from pathlib import Path
from collections import Counter
import json


def extract_pure_characters_from_analysis(analysis_dir: Path):
    """從現有分析結果中提取純字符列表"""
    
    # 嘗試讀取詳細分析JSON檔案
    json_file = analysis_dir / "detailed_character_analysis.json"
    char_frequency = {}
    
    # 如果沒有JSON檔案，嘗試讀取其他格式
    if json_file.exists():
        with json_file.open('r', encoding='utf-8') as f:
            data = json.load(f)
        char_frequency = data.get("char_frequency_top_100", {})
    else:
        # 嘗試讀取character_frequency.json (LCLMA格式)
        alt_json_file = analysis_dir / "character_frequency.json"
        if alt_json_file.exists():
            with alt_json_file.open('r', encoding='utf-8') as f:
                data = json.load(f)
            # LCLMA格式：frequency是一個列表，每個項目有character和count
            frequency_list = data.get("frequency", [])
            char_frequency = {item["character"]: item["count"] for item in frequency_list}
    
    # 如果還是沒有足夠數據，從all_characters.txt讀取
    
    # 嘗試讀取完整的字符頻率檔案（總是執行以獲取所有字符）
    if len(char_frequency) < 1000 or analysis_dir.name == "TCSynth":
        # 嘗試從all_characters.txt讀取所有字符
        all_chars_file = analysis_dir / "all_characters.txt"
        if all_chars_file.exists():
            char_frequency = {}
            with all_chars_file.open('r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        # 解析格式: "字符 (U+XXXX): 頻率 次"
                        if ' (' in line and '): ' in line:
                            char_part = line.split(' (')[0]
                            freq_part = line.split('): ')[1].split(' 次')[0]
                            try:
                                freq = int(freq_part)
                                # 處理控制字符顯示
                                if char_part.startswith('\\'):
                                    if char_part == '\\n':
                                        char = '\n'
                                    elif char_part == '\\r':
                                        char = '\r'
                                    elif char_part == '\\t':
                                        char = '\t'
                                    else:
                                        continue  # 跳過其他控制字符
                                else:
                                    char = char_part
                                char_frequency[char] = freq
                            except ValueError:
                                continue
    
    if not char_frequency:
        print("錯誤：無法讀取字符頻率資料")
        return False
    
    # 按頻率排序
    char_counter = Counter(char_frequency)
    
    # 生成按頻率排序的純字符列表
    freq_output = analysis_dir / "characters_frequency_only.txt"
    with freq_output.open('w', encoding='utf-8') as f:
        f.write("# 純字符列表（按出現頻率排序）\n")
        f.write(f"# 總計 {len(char_counter)} 個不同字符\n\n")
        
        for char, count in char_counter.most_common():
            # 跳過控制字符（換行、回車、製表符）
            if ord(char) < 32:
                continue
            f.write(f"{char}\n")
    
    print(f"按頻率排序的純字符列表已儲存至：{freq_output}")
    
    # 生成按Unicode排序的純字符列表
    unicode_output = analysis_dir / "characters_unicode_only.txt"
    # 過濾掉控制字符並按Unicode排序
    filtered_chars = {char: count for char, count in char_frequency.items() if ord(char) >= 32}
    sorted_chars = sorted(filtered_chars.items(), key=lambda x: ord(x[0]))
    
    with unicode_output.open('w', encoding='utf-8') as f:
        f.write("# 純字符列表（按Unicode編碼排序）\n")
        f.write(f"# 總計 {len(sorted_chars)} 個不同字符\n\n")
        
        for char, count in sorted_chars:
            f.write(f"{char}\n")
    
    print(f"按Unicode排序的純字符列表已儲存至：{unicode_output}")
    
    return True


def main():
    parser = argparse.ArgumentParser(description="從字符分析結果生成純字符列表")
    parser.add_argument("--analysis-dir", "-d", type=Path, 
                       help="分析結果目錄（如：fulltext_analysis 或 TCSynth）")
    
    args = parser.parse_args()
    
    if not args.analysis_dir:
        # 處理兩個已知的分析目錄
        analysis_dirs = [
            Path("fulltext_analysis"),
            Path("TCSynth")
        ]
        
        for analysis_dir in analysis_dirs:
            if analysis_dir.exists():
                print(f"\n處理 {analysis_dir} 目錄...")
                success = extract_pure_characters_from_analysis(analysis_dir)
                if success:
                    print(f"{analysis_dir} 目錄處理完成")
                else:
                    print(f"{analysis_dir} 目錄處理失敗")
        
        print("\n所有目錄處理完成")
    else:
        analysis_dir = args.analysis_dir
        if not analysis_dir.exists():
            print(f"錯誤：目錄不存在 {analysis_dir}")
            return 1
        
        success = extract_pure_characters_from_analysis(analysis_dir)
        if success:
            print("處理完成")
        else:
            print("處理失敗")
            return 1
    
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main() or 0)