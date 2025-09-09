#!/usr/bin/env python3
"""
為OCR圖片資料集創建labels：
1. 從LCLMA全文數據中提取所有文本作為主要label來源
2. 測試LCLMA字符集在TCSynth中的覆蓋率
3. 補充TCSynth獨有的字符
4. 生成最終OCR訓練用的字符集和文本labels
"""

import json
import argparse
from pathlib import Path
from collections import Counter
import re


def load_lclma_fulltext_data(json_dir: Path) -> list[str]:
    """從LCLMA JSON文件中提取所有全文內容"""
    fulltext_data = []
    
    json_files = list(json_dir.glob("*.json"))
    print(f"找到 {len(json_files)} 個JSON文件")
    
    for json_file in json_files:
        try:
            with json_file.open('r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 提取"文存定稿全文"欄位（位於object_detail_metadata中）
            object_metadata = data.get("object_detail_metadata", {})
            fulltext = object_metadata.get("文存定稿全文", "").strip()
            if fulltext:
                fulltext_data.append(fulltext)
                
        except Exception as e:
            print(f"處理文件 {json_file} 時發生錯誤: {e}")
            continue
    
    print(f"成功提取 {len(fulltext_data)} 筆全文資料")
    return fulltext_data


def extract_characters_from_fulltext(fulltext_data: list[str]) -> set[str]:
    """從全文數據中提取所有字符"""
    all_chars = set()
    
    for text in fulltext_data:
        # 只保留非控制字符
        for char in text:
            if ord(char) >= 32:  # 排除控制字符
                all_chars.add(char)
    
    return all_chars


def load_character_set(file_path: Path) -> set[str]:
    """讀取字符文件，返回字符集合"""
    characters = set()
    
    with file_path.open('r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            # 跳過註釋行和空行
            if line and not line.startswith('#'):
                characters.add(line)
    
    return characters


def clean_fulltext_for_ocr(fulltext_data: list[str]) -> list[str]:
    """清理全文數據，適合作為OCR訓練labels"""
    cleaned_texts = []
    
    for text in fulltext_data:
        # 移除異體字標記：異體字〔標準字〕 -> 標準字
        cleaned = re.sub(r'([^\s〔〕])〔([^〕]+)〕', r'\2', text)
        
        # 移除多餘的空白和換行
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        
        # 只保留有內容的文本
        if len(cleaned) > 10:  # 至少10個字符
            cleaned_texts.append(cleaned)
    
    return cleaned_texts


def generate_ocr_dataset(lclma_json_dir: Path, tcsynth_unique_file: Path, output_dir: Path):
    """生成OCR訓練用的字符集和文本labels"""
    
    output_dir.mkdir(exist_ok=True)
    
    print("=== 第一步：從LCLMA提取全文數據 ===")
    fulltext_data = load_lclma_fulltext_data(lclma_json_dir)
    
    print("\n=== 第二步：提取LCLMA字符集 ===")
    lclma_chars = extract_characters_from_fulltext(fulltext_data)
    print(f"LCLMA全文包含 {len(lclma_chars)} 個不同字符")
    
    print("\n=== 第三步：讀取TCSynth獨有字符 ===")
    tcsynth_unique_chars = load_character_set(tcsynth_unique_file)
    print(f"TCSynth獨有字符：{len(tcsynth_unique_chars)} 個")
    
    print("\n=== 第四步：計算覆蓋率 ===")
    # 讀取TCSynth完整字符集進行覆蓋率計算
    tcsynth_all_file = Path("TCSynth/characters_unicode_only.txt")
    if tcsynth_all_file.exists():
        tcsynth_all_chars = load_character_set(tcsynth_all_file)
        
        # 計算LCLMA在TCSynth中的覆蓋率
        common_chars = lclma_chars & tcsynth_all_chars
        coverage_rate = len(common_chars) / len(tcsynth_all_chars) * 100
        
        print(f"LCLMA字符在TCSynth完整集中的覆蓋率：{coverage_rate:.2f}%")
        print(f"共同字符數：{len(common_chars)}")
        print(f"LCLMA獨有字符：{len(lclma_chars - tcsynth_all_chars)}")
        print(f"TCSynth完整集大小：{len(tcsynth_all_chars)}")
    
    print("\n=== 第五步：生成OCR字符集 ===")
    # 合併LCLMA字符和TCSynth獨有字符
    ocr_charset = lclma_chars | tcsynth_unique_chars
    
    print(f"最終OCR字符集大小：{len(ocr_charset)}")
    print(f"  - LCLMA貢獻：{len(lclma_chars)}")
    print(f"  - TCSynth獨有貢獻：{len(tcsynth_unique_chars)}")
    print(f"  - 總覆蓋：{len(ocr_charset)}")
    
    # 輸出字符集（按Unicode排序）
    charset_file = output_dir / "ocr_charset.txt"
    with charset_file.open('w', encoding='utf-8') as f:
        f.write("# OCR訓練用字符集\n")
        f.write(f"# 總計 {len(ocr_charset)} 個字符\n")
        f.write(f"# LCLMA貢獻：{len(lclma_chars)} 個\n")
        f.write(f"# TCSynth獨有：{len(tcsynth_unique_chars)} 個\n\n")
        
        for char in sorted(ocr_charset, key=lambda x: ord(x)):
            f.write(f"{char}\n")
    
    print(f"\n字符集已儲存至：{charset_file}")
    
    print("\n=== 第六步：生成文本labels ===")
    cleaned_texts = clean_fulltext_for_ocr(fulltext_data)
    
    # 輸出清理後的文本作為OCR labels
    labels_file = output_dir / "ocr_text_labels.txt"
    with labels_file.open('w', encoding='utf-8') as f:
        f.write(f"# OCR訓練用文本labels\n")
        f.write(f"# 總計 {len(cleaned_texts)} 筆文本資料\n")
        f.write(f"# 來源：LCLMA全文數據\n\n")
        
        for i, text in enumerate(cleaned_texts, 1):
            f.write(f"# Label {i}\n")
            f.write(f"{text}\n\n")
    
    print(f"文本labels已儲存至：{labels_file}")
    print(f"共 {len(cleaned_texts)} 筆清理後的文本資料")
    
    # 生成統計報告
    report_file = output_dir / "ocr_dataset_report.txt"
    with report_file.open('w', encoding='utf-8') as f:
        f.write("# OCR資料集生成報告\n\n")
        f.write(f"## 字符集統計\n")
        f.write(f"- 最終字符集大小：{len(ocr_charset)}\n")
        f.write(f"- LCLMA字符貢獻：{len(lclma_chars)}\n")
        f.write(f"- TCSynth獨有字符：{len(tcsynth_unique_chars)}\n")
        
        if tcsynth_all_file.exists():
            f.write(f"\n## 覆蓋率分析\n")
            f.write(f"- LCLMA在TCSynth中的覆蓋率：{coverage_rate:.2f}%\n")
            f.write(f"- 共同字符數：{len(common_chars)}\n")
        
        f.write(f"\n## 文本資料\n")
        f.write(f"- 原始LCLMA全文：{len(fulltext_data)} 筆\n")
        f.write(f"- 清理後可用文本：{len(cleaned_texts)} 筆\n")
        if len(cleaned_texts) > 0:
            avg_length = sum(len(text) for text in cleaned_texts) / len(cleaned_texts)
            f.write(f"- 平均文本長度：{avg_length:.1f} 字符\n")
        else:
            f.write(f"- 平均文本長度：0 字符\n")
        
        # 分析字符使用頻率
        char_counter = Counter()
        for text in cleaned_texts:
            char_counter.update(text)
        
        f.write(f"\n## 字符使用統計\n")
        f.write(f"- 文本中實際使用的字符數：{len(char_counter)}\n")
        f.write(f"- 最常用10個字符：\n")
        for char, count in char_counter.most_common(10):
            f.write(f"  {char}: {count} 次\n")
    
    print(f"統計報告已儲存至：{report_file}")
    
    return {
        'charset_size': len(ocr_charset),
        'lclma_contrib': len(lclma_chars),
        'tcsynth_contrib': len(tcsynth_unique_chars),
        'text_labels': len(cleaned_texts)
    }


def main():
    parser = argparse.ArgumentParser(description="為OCR圖片資料集生成字符集和文本labels")
    parser.add_argument("--lclma-json", type=Path, default=Path("lclma_metadata/json"),
                       help="LCLMA JSON檔案目錄")
    parser.add_argument("--tcsynth-unique", type=Path, 
                       default=Path("character_comparison/only_in_TCSynth.txt"),
                       help="TCSynth獨有字符檔案")
    parser.add_argument("--output", "-o", type=Path, default=Path("ocr_dataset"),
                       help="輸出目錄")
    
    args = parser.parse_args()
    
    # 檢查輸入檔案
    if not args.lclma_json.exists():
        print(f"錯誤：LCLMA JSON目錄不存在 {args.lclma_json}")
        return 1
    
    if not args.tcsynth_unique.exists():
        print(f"錯誤：TCSynth獨有字符檔案不存在 {args.tcsynth_unique}")
        return 1
    
    # 生成OCR資料集
    result = generate_ocr_dataset(args.lclma_json, args.tcsynth_unique, args.output)
    
    print(f"\n🎉 OCR資料集生成完成！")
    print(f"📊 字符集：{result['charset_size']} 個字符")
    print(f"📝 文本labels：{result['text_labels']} 筆")
    print(f"📁 輸出目錄：{args.output}")
    
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main() or 0)