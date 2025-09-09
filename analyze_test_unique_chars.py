#!/usr/bin/env python3
"""
分析測試集獨有字符的分布情況：
統計每個測試集獨有字符出現在哪些rec中
"""

import json
import argparse
from pathlib import Path
from collections import defaultdict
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


def load_lclma_fulltext_with_rec(json_dir: Path) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """按檔名順序讀取LCLMA全文數據，返回訓練集和測試集"""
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
    
    # 分割：最後350筆做訓練集，前面做測試集
    train_data = fulltext_data[-350:]  # 最後350筆
    test_data = fulltext_data[:-350]   # 前面的全部做測試集
    
    print(f"訓練集：{len(train_data)} 筆（rec {train_data[0][0]} 到 rec {train_data[-1][0]}）")
    print(f"測試集：{len(test_data)} 筆（rec {test_data[0][0]} 到 rec {test_data[-1][0]}）")
    
    return train_data, test_data


def analyze_test_unique_chars(lclma_json_dir: Path, output_dir: Path):
    """分析測試集獨有字符的分布"""
    
    output_dir.mkdir(exist_ok=True)
    
    print("=== 第一步：讀取並分割數據 ===")
    train_data, test_data = load_lclma_fulltext_with_rec(lclma_json_dir)
    
    print("\n=== 第二步：提取字符集 ===")
    
    # 提取訓練集和測試集字符
    train_texts = [clean_fulltext_for_ocr(text) for _, text in train_data]
    test_texts = [clean_fulltext_for_ocr(text) for _, text in test_data]
    
    train_chars = extract_characters_from_texts(train_texts)
    test_chars = extract_characters_from_texts(test_texts)
    
    # 找出測試集獨有字符
    test_unique_chars = test_chars - train_chars
    
    print(f"訓練集字符：{len(train_chars)} 個")
    print(f"測試集字符：{len(test_chars)} 個")
    print(f"測試集獨有字符：{len(test_unique_chars)} 個")
    
    print("\n=== 第三步：分析每個獨有字符的分布 ===")
    
    # 統計每個獨有字符出現在哪些rec中
    char_to_recs = defaultdict(list)
    rec_to_chars = defaultdict(set)
    
    for rec_id, text in test_data:
        cleaned_text = clean_fulltext_for_ocr(text)
        text_chars = set(char for char in cleaned_text if ord(char) >= 32)
        
        # 找出這個rec包含哪些測試集獨有字符
        unique_chars_in_this_rec = text_chars & test_unique_chars
        
        for char in unique_chars_in_this_rec:
            char_to_recs[char].append(rec_id)
            rec_to_chars[rec_id].add(char)
    
    print(f"分析完成，{len(char_to_recs)} 個獨有字符分布在 {len(rec_to_chars)} 個rec中")
    
    print("\n=== 第四步：生成分析報告 ===")
    
    # 1. 按字符分組的報告
    char_distribution_file = output_dir / "test_unique_chars_by_char.txt"
    with char_distribution_file.open('w', encoding='utf-8') as f:
        f.write("# 測試集獨有字符分布報告（按字符分組）\n\n")
        f.write(f"## 總覽\n")
        f.write(f"- 測試集獨有字符總數：{len(test_unique_chars)} 個\n")
        f.write(f"- 實際出現的獨有字符：{len(char_to_recs)} 個\n")
        f.write(f"- 包含獨有字符的rec數：{len(rec_to_chars)} 個\n\n")
        
        f.write(f"## 字符分布詳情\n")
        f.write(f"格式：字符 (Unicode) → 出現在哪些rec中 [出現次數]\n\n")
        
        # 按字符Unicode排序
        for char in sorted(test_unique_chars):
            if char in char_to_recs:
                recs = char_to_recs[char]
                f.write(f"'{char}' (U+{ord(char):04X}) → rec {', '.join(recs)} [{len(recs)}次]\n")
            else:
                f.write(f"'{char}' (U+{ord(char):04X}) → [未在測試集中實際出現]\n")
    
    # 2. 按rec分組的報告
    rec_distribution_file = output_dir / "test_unique_chars_by_rec.txt"
    with rec_distribution_file.open('w', encoding='utf-8') as f:
        f.write("# 測試集獨有字符分布報告（按rec分組）\n\n")
        f.write(f"## 總覽\n")
        f.write(f"- 測試集總rec數：{len(test_data)} 個\n")
        f.write(f"- 包含獨有字符的rec數：{len(rec_to_chars)} 個\n")
        f.write(f"- 覆蓋率：{len(rec_to_chars)/len(test_data)*100:.1f}%\n\n")
        
        f.write(f"## rec分布詳情\n")
        f.write(f"格式：rec → 包含的獨有字符 [字符數]\n\n")
        
        # 按rec ID排序
        for rec_id in sorted(rec_to_chars.keys(), key=int):
            chars = rec_to_chars[rec_id]
            char_list = sorted(chars)
            f.write(f"rec {rec_id} → {', '.join(char_list)} [{len(chars)}個]\n")
    
    # 3. 統計摘要
    summary_file = output_dir / "test_unique_chars_summary.txt"
    with summary_file.open('w', encoding='utf-8') as f:
        f.write("# 測試集獨有字符統計摘要\n\n")
        
        # 字符出現頻率統計
        char_freq = {}
        for char, recs in char_to_recs.items():
            char_freq[char] = len(recs)
        
        f.write(f"## 基本統計\n")
        f.write(f"- 測試集獨有字符：{len(test_unique_chars)} 個\n")
        f.write(f"- 實際在測試集中出現：{len(char_to_recs)} 個\n")
        f.write(f"- 理論存在但未出現：{len(test_unique_chars) - len(char_to_recs)} 個\n")
        f.write(f"- 分布在rec中：{len(rec_to_chars)} 個rec\n")
        
        f.write(f"\n## 字符出現頻率分析\n")
        freq_distribution = defaultdict(int)
        for freq in char_freq.values():
            freq_distribution[freq] += 1
        
        for freq in sorted(freq_distribution.keys(), reverse=True)[:10]:
            f.write(f"- 出現在 {freq} 個rec中的字符：{freq_distribution[freq]} 個\n")
        
        f.write(f"\n## 最常出現的獨有字符 (Top 20)\n")
        for char, freq in sorted(char_freq.items(), key=lambda x: x[1], reverse=True)[:20]:
            f.write(f"- '{char}' (U+{ord(char):04X}): {freq} 個rec\n")
        
        f.write(f"\n## 包含最多獨有字符的rec (Top 20)\n")
        rec_char_counts = [(rec, len(chars)) for rec, chars in rec_to_chars.items()]
        for rec, count in sorted(rec_char_counts, key=lambda x: x[1], reverse=True)[:20]:
            f.write(f"- rec {rec}: {count} 個獨有字符\n")
    
    # 4. 詳細字符映射 (JSON格式，便於程序處理)
    detailed_mapping_file = output_dir / "test_unique_chars_mapping.json"
    mapping_data = {
        "metadata": {
            "total_test_unique_chars": len(test_unique_chars),
            "actually_appearing_chars": len(char_to_recs),
            "total_test_recs": len(test_data),
            "recs_with_unique_chars": len(rec_to_chars),
            "train_range": f"rec {train_data[0][0]} - {train_data[-1][0]}",
            "test_range": f"rec {test_data[0][0]} - {test_data[-1][0]}"
        },
        "char_to_recs": {char: recs for char, recs in char_to_recs.items()},
        "rec_to_chars": {rec: list(chars) for rec, chars in rec_to_chars.items()}
    }
    
    with detailed_mapping_file.open('w', encoding='utf-8') as f:
        json.dump(mapping_data, f, ensure_ascii=False, indent=2)
    
    print(f"\n📁 生成文件：")
    print(f"按字符分組：{char_distribution_file}")
    print(f"按rec分組：{rec_distribution_file}")
    print(f"統計摘要：{summary_file}")
    print(f"詳細映射：{detailed_mapping_file}")
    
    return {
        "total_unique_chars": len(test_unique_chars),
        "appearing_chars": len(char_to_recs),
        "affected_recs": len(rec_to_chars),
        "total_test_recs": len(test_data)
    }


def main():
    parser = argparse.ArgumentParser(description="分析測試集獨有字符的分布情況")
    parser.add_argument("--lclma-json", type=Path, default=Path("lclma_metadata/json"),
                       help="LCLMA JSON檔案目錄")
    parser.add_argument("--output", "-o", type=Path, default=Path("test_unique_chars_analysis"),
                       help="輸出目錄")
    
    args = parser.parse_args()
    
    # 檢查輸入檔案
    if not args.lclma_json.exists():
        print(f"錯誤：LCLMA JSON目錄不存在 {args.lclma_json}")
        return 1
    
    # 進行分析
    result = analyze_test_unique_chars(args.lclma_json, args.output)
    
    print(f"\n🎉 分析完成！")
    print(f"📊 測試集獨有字符：{result['total_unique_chars']} 個")
    print(f"🔍 實際出現的字符：{result['appearing_chars']} 個")
    print(f"📍 分布在：{result['affected_recs']} 個rec中")
    print(f"📚 測試集總rec數：{result['total_test_recs']} 個")
    print(f"📁 輸出目錄：{args.output}")
    
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main() or 0)