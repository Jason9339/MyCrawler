#!/usr/bin/env python3
"""
正確的訓練/測試分割邏輯（按你的要求）：
1. 從LCLMA數據的最後幾筆記錄作為訓練集
2. 前面的記錄作為測試集
3. 訓練集要盡量覆蓋測試集中的字符
"""

import json
import argparse
from pathlib import Path
from collections import Counter
import re


def clean_fulltext_for_ocr(fulltext: str) -> str:
    """清理全文數據，適合作為OCR訓練labels"""
    # 移除異體字標記：異體字〔標準字〕 -> 標準字
    cleaned = re.sub(r'([^\s〔〕])〔([^〕]+)〕', r'\2', fulltext)
    
    # 移除多餘的空白和換行
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    
    return cleaned


def extract_characters_from_texts(texts: list[str]) -> set[str]:
    """從文本列表中提取所有字符"""
    all_chars = set()
    
    for text in texts:
        for char in text:
            if ord(char) >= 32:  # 排除控制字符
                all_chars.add(char)
    
    return all_chars


def load_lclma_fulltext_ordered(json_dir: Path) -> list[tuple[str, str]]:
    """按檔名順序讀取LCLMA全文數據，返回(rec_id, fulltext)列表"""
    fulltext_data = []
    
    # 按檔名排序
    json_files = sorted(json_dir.glob("*.json"), key=lambda x: int(x.stem.split('_')[1]))
    
    print(f"找到 {len(json_files)} 個JSON文件")
    
    for json_file in json_files:
        try:
            with json_file.open('r', encoding='utf-8') as f:
                data = json.load(f)
            
            rec_id = data.get("rec", "")
            object_metadata = data.get("object_detail_metadata", {})
            fulltext = object_metadata.get("文存定稿全文", "").strip()
            
            if fulltext:
                fulltext_data.append((rec_id, fulltext))
                
        except Exception as e:
            print(f"處理文件 {json_file} 時發生錯誤: {e}")
            continue
    
    print(f"成功讀取 {len(fulltext_data)} 筆有全文的記錄")
    return fulltext_data


def load_character_set(file_path: Path) -> set[str]:
    """讀取字符文件，返回字符集合"""
    characters = set()
    
    if not file_path.exists():
        return characters
        
    with file_path.open('r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                characters.add(line)
    
    return characters


def create_simple_correct_train_test_split(lclma_json_dir: Path, train_size: int, tcsynth_unique_file: Path, output_dir: Path):
    """創建正確的訓練/測試分割：最後幾筆做訓練集，前面做測試集"""
    
    output_dir.mkdir(exist_ok=True)
    
    print("=== 第一步：讀取LCLMA全文數據 ===")
    fulltext_data = load_lclma_fulltext_ordered(lclma_json_dir)
    
    if len(fulltext_data) <= train_size:
        print(f"錯誤：數據總數 {len(fulltext_data)} 小於或等於訓練集大小 {train_size}")
        return None
    
    # 正確的分割：最後幾筆做訓練集
    train_data = fulltext_data[-train_size:]  # 最後train_size筆
    test_data = fulltext_data[:-train_size]   # 前面的全部做測試集
    
    print(f"訓練集：{len(train_data)} 筆（最後{train_size}筆記錄，rec {train_data[0][0]} 到 rec {train_data[-1][0]}）")
    print(f"測試集：{len(test_data)} 筆（前面的記錄，rec {test_data[0][0]} 到 rec {test_data[-1][0]}）")
    
    print("\n=== 第二步：分析字符覆蓋率 ===")
    
    # 提取字符
    train_texts = [text for _, text in train_data]
    test_texts = [text for _, text in test_data]
    
    train_chars = extract_characters_from_texts(train_texts)
    test_chars = extract_characters_from_texts(test_texts)
    
    # 計算覆蓋率
    common_chars = train_chars & test_chars
    test_unique_chars = test_chars - train_chars
    train_unique_chars = train_chars - test_chars
    
    coverage_rate = len(common_chars) / len(test_chars) * 100 if len(test_chars) > 0 else 100
    
    print(f"字符統計：")
    print(f"  - 訓練集字符：{len(train_chars)} 個")
    print(f"  - 測試集字符：{len(test_chars)} 個")  
    print(f"  - 共同字符：{len(common_chars)} 個")
    print(f"  - 測試集獨有字符：{len(test_unique_chars)} 個")
    print(f"  - 訓練集獨有字符：{len(train_unique_chars)} 個")
    print(f"  - 訓練集對測試集的覆蓋率：{coverage_rate:.2f}%")
    
    if test_unique_chars:
        print(f"\n測試集獨有字符（前10個）：{sorted(list(test_unique_chars)[:10])}")
        if len(test_unique_chars) > 10:
            print(f"... 還有 {len(test_unique_chars)-10} 個")
    
    print("\n=== 第三步：加入TCSynth獨有字符 ===")
    
    # 加入TCSynth獨有字符
    tcsynth_unique_chars = load_character_set(tcsynth_unique_file)
    complete_train_chars = train_chars | tcsynth_unique_chars
    
    # 重新計算覆蓋率
    final_coverage = len((test_chars & complete_train_chars)) / len(test_chars) * 100 if len(test_chars) > 0 else 100
    final_test_unique = test_chars - complete_train_chars
    
    print(f"完整訓練字符集：{len(complete_train_chars)} 個")
    print(f"  - 訓練文本字符：{len(train_chars)} 個")
    print(f"  - TCSynth獨有：{len(tcsynth_unique_chars)} 個")
    print(f"最終測試集覆蓋率：{final_coverage:.2f}%")
    print(f"最終測試集獨有字符：{len(final_test_unique)} 個")
    
    print("\n=== 第四步：生成輸出文件 ===")
    
    # 1. 完整訓練字符集
    charset_file = output_dir / "simple_correct_train_charset.txt"
    with charset_file.open('w', encoding='utf-8') as f:
        f.write("# 正確的訓練字符集（簡單版）\n")
        f.write(f"# 總計 {len(complete_train_chars)} 個字符\n")
        f.write(f"# 訓練文本字符：{len(train_chars)} 個\n")
        f.write(f"# TCSynth獨有：{len(tcsynth_unique_chars)} 個\n")
        f.write(f"# 測試集覆蓋率：{final_coverage:.2f}%\n")
        f.write(f"# 訓練集來源：最後 {train_size} 筆記錄 (rec {train_data[0][0]} - {train_data[-1][0]})\n\n")
        
        for char in sorted(complete_train_chars, key=lambda x: ord(x)):
            f.write(f"{char}\n")
    
    # 2. 訓練文本labels
    train_labels_file = output_dir / "simple_correct_train_labels.txt"
    with train_labels_file.open('w', encoding='utf-8') as f:
        f.write(f"# 正確的訓練文本labels（簡單版）\n")
        f.write(f"# 總計 {len(train_data)} 筆文本資料（最後{train_size}筆記錄）\n")
        f.write(f"# 測試集覆蓋率：{final_coverage:.2f}%\n")
        f.write(f"# 訓練範圍：rec {train_data[0][0]} 到 rec {train_data[-1][0]}\n\n")
        
        valid_count = 0
        for rec_id, text in train_data:
            cleaned_text = clean_fulltext_for_ocr(text)
            if len(cleaned_text) > 10:
                valid_count += 1
                f.write(f"# Train Label {valid_count} (rec {rec_id})\n")
                f.write(f"{cleaned_text}\n\n")
        
        print(f"有效訓練文本：{valid_count} 筆")
    
    # 3. 測試文本labels
    test_labels_file = output_dir / "simple_correct_test_labels.txt"
    with test_labels_file.open('w', encoding='utf-8') as f:
        f.write(f"# 正確的測試文本labels（簡單版）\n")
        f.write(f"# 總計 {len(test_data)} 筆文本資料（前面的記錄）\n")
        f.write(f"# 訓練集覆蓋率：{final_coverage:.2f}%\n")
        f.write(f"# 測試範圍：rec {test_data[0][0]} 到 rec {test_data[-1][0]}\n\n")
        
        valid_count = 0
        for rec_id, text in test_data:
            cleaned_text = clean_fulltext_for_ocr(text)
            if len(cleaned_text) > 10:
                valid_count += 1
                f.write(f"# Test Label {valid_count} (rec {rec_id})\n")
                f.write(f"{cleaned_text}\n\n")
        
        print(f"有效測試文本：{valid_count} 筆")
    
    # 4. 字符分析文件
    char_analysis_file = output_dir / "simple_character_analysis.txt"
    with char_analysis_file.open('w', encoding='utf-8') as f:
        f.write("# 字符分析報告（簡單版）\n\n")
        f.write(f"## 基本統計\n")
        f.write(f"- 數據分割：最後{train_size}筆做訓練集，前面做測試集\n")
        f.write(f"- 訓練集字符：{len(train_chars)} 個\n")
        f.write(f"- 測試集字符：{len(test_chars)} 個\n")
        f.write(f"- 共同字符：{len(common_chars)} 個\n")
        f.write(f"- 原始覆蓋率：{coverage_rate:.2f}%\n")
        f.write(f"- 最終覆蓋率（含TCSynth）：{final_coverage:.2f}%\n")
        
        if final_test_unique:
            f.write(f"\n## 最終測試集獨有字符 ({len(final_test_unique)} 個)\n")
            for char in sorted(final_test_unique):
                f.write(f"'{char}' (U+{ord(char):04X})\n")
        else:
            f.write(f"\n## 完美覆蓋\n")
            f.write(f"訓練集完全覆蓋了測試集的所有字符！\n")
    
    # 5. 統計報告
    report_file = output_dir / "simple_correct_split_report.txt"
    with report_file.open('w', encoding='utf-8') as f:
        f.write("# 正確的訓練/測試分割報告（簡單版）\n\n")
        f.write(f"## 分割策略\n")
        f.write(f"按照你的要求：從LCLMA最後{train_size}筆記錄做訓練集，前面做測試集\n\n")
        
        f.write(f"## 數據分配\n")
        f.write(f"- 總數據量：{len(fulltext_data)} 筆\n")
        f.write(f"- 訓練集：{len(train_data)} 筆（rec {train_data[0][0]} - {train_data[-1][0]}）\n")
        f.write(f"- 測試集：{len(test_data)} 筆（rec {test_data[0][0]} - {test_data[-1][0]}）\n")
        
        f.write(f"\n## 字符覆蓋分析\n")
        f.write(f"- 訓練集字符：{len(train_chars)} 個\n")
        f.write(f"- 測試集字符：{len(test_chars)} 個\n")
        f.write(f"- 共同字符：{len(common_chars)} 個\n")
        f.write(f"- 原始覆蓋率：{coverage_rate:.2f}%\n")
        f.write(f"- 測試集獨有字符：{len(test_unique_chars)} 個\n")
        
        f.write(f"\n## 完整字符集\n")
        f.write(f"- 訓練文本字符：{len(train_chars)} 個\n")
        f.write(f"- TCSynth獨有字符：{len(tcsynth_unique_chars)} 個\n")
        f.write(f"- 完整訓練字符集：{len(complete_train_chars)} 個\n")
        f.write(f"- 最終覆蓋率：{final_coverage:.2f}%\n")
        f.write(f"- 最終測試集獨有：{len(final_test_unique)} 個\n")
        
        # 分析字符使用頻率
        char_counter = Counter()
        for text in train_texts:
            char_counter.update(text)
        
        f.write(f"\n## 訓練集字符使用統計\n")
        f.write(f"- 實際使用的字符數：{len(char_counter)}\n")
        f.write(f"- 最常用10個字符：\n")
        for char, count in char_counter.most_common(10):
            f.write(f"  '{char}': {count} 次\n")
    
    print(f"\n📁 生成文件：")
    print(f"字符集：{charset_file}")
    print(f"訓練labels：{train_labels_file}")
    print(f"測試labels：{test_labels_file}")
    print(f"字符分析：{char_analysis_file}")
    print(f"統計報告：{report_file}")
    
    return {
        'train_size': len(train_data),
        'test_size': len(test_data),
        'charset_size': len(complete_train_chars),
        'coverage': final_coverage,
        'test_unique_chars': len(final_test_unique)
    }


def main():
    parser = argparse.ArgumentParser(description="創建正確的OCR訓練/測試分割（簡單版）")
    parser.add_argument("--lclma-json", type=Path, default=Path("lclma_metadata/json"),
                       help="LCLMA JSON檔案目錄")
    parser.add_argument("--train-size", type=int, default=50,
                       help="訓練集大小（從最後幾筆記錄選取）")
    parser.add_argument("--tcsynth-unique", type=Path, 
                       default=Path("character_comparison/only_in_TCSynth.txt"),
                       help="TCSynth獨有字符檔案")
    parser.add_argument("--output", "-o", type=Path, default=Path("simple_correct_train_test_split"),
                       help="輸出目錄")
    
    args = parser.parse_args()
    
    # 檢查輸入檔案
    if not args.lclma_json.exists():
        print(f"錯誤：LCLMA JSON目錄不存在 {args.lclma_json}")
        return 1
    
    if not args.tcsynth_unique.exists():
        print(f"錯誤：TCSynth獨有字符檔案不存在 {args.tcsynth_unique}")
        return 1
    
    # 創建正確的分割
    result = create_simple_correct_train_test_split(args.lclma_json, args.train_size, args.tcsynth_unique, args.output)
    
    if result:
        print(f"\n🎉 正確的訓練/測試分割完成！")
        print(f"📊 訓練集：{result['train_size']} 筆（最後{args.train_size}筆記錄）")
        print(f"🧪 測試集：{result['test_size']} 筆（前面的記錄）")
        print(f"🔤 字符集：{result['charset_size']} 個字符")
        print(f"📈 覆蓋率：{result['coverage']:.1f}%")
        if result['test_unique_chars'] > 0:
            print(f"⚠️  測試集獨有字符：{result['test_unique_chars']} 個")
        else:
            print(f"✅ 完美覆蓋：訓練集涵蓋測試集所有字符！")
        print(f"📁 輸出目錄：{args.output}")
    
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main() or 0)