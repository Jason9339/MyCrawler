#!/usr/bin/env python3
"""
比較兩個字符集，分析互相缺少的字符
"""

import argparse
from pathlib import Path


def read_character_set(file_path: Path) -> set[str]:
    """讀取字符文件，返回字符集合"""
    characters = set()
    
    with file_path.open('r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            # 跳過註釋行和空行
            if line and not line.startswith('#'):
                characters.add(line)
    
    return characters


def compare_character_sets(set1_path: Path, set2_path: Path, output_dir: Path):
    """比較兩個字符集並生成分析報告"""
    
    # 讀取兩個字符集
    print(f"讀取 {set1_path.name}...")
    set1 = read_character_set(set1_path)
    print(f"找到 {len(set1)} 個字符")
    
    print(f"讀取 {set2_path.name}...")
    set2 = read_character_set(set2_path)
    print(f"找到 {len(set2)} 個字符")
    
    # 計算差集
    only_in_set1 = set1 - set2  # set1 有但 set2 沒有
    only_in_set2 = set2 - set1  # set2 有但 set1 沒有
    common_chars = set1 & set2  # 共同字符
    
    # 確保輸出目錄存在
    output_dir.mkdir(exist_ok=True)
    
    # 生成詳細比較報告
    report_file = output_dir / "character_comparison_report.txt"
    with report_file.open('w', encoding='utf-8') as f:
        f.write("# 字符集比較分析報告\n\n")
        f.write(f"數據集1：{set1_path}\n")
        f.write(f"數據集2：{set2_path}\n\n")
        f.write("## 統計摘要\n")
        f.write(f"數據集1總字符數：{len(set1)}\n")
        f.write(f"數據集2總字符數：{len(set2)}\n")
        f.write(f"共同字符數：{len(common_chars)}\n")
        f.write(f"僅在數據集1中的字符數：{len(only_in_set1)}\n")
        f.write(f"僅在數據集2中的字符數：{len(only_in_set2)}\n")
        f.write(f"總覆蓋字符數（聯集）：{len(set1 | set2)}\n\n")
        
        # 計算覆蓋率
        if len(set1) > 0:
            coverage1 = len(common_chars) / len(set1) * 100
            f.write(f"數據集1在數據集2中的覆蓋率：{coverage1:.2f}%\n")
        
        if len(set2) > 0:
            coverage2 = len(common_chars) / len(set2) * 100
            f.write(f"數據集2在數據集1中的覆蓋率：{coverage2:.2f}%\n\n")
    
    # 生成僅在數據集1中的字符列表
    dataset1_name = set1_path.parent.name if set1_path.parent.name in ['fulltext_analysis', 'TCSynth'] else 'dataset1'
    only1_file = output_dir / f"only_in_{dataset1_name}.txt"
    with only1_file.open('w', encoding='utf-8') as f:
        f.write(f"# 僅在 {set1_path.name} 中出現的字符\n")
        f.write(f"# 總計 {len(only_in_set1)} 個字符\n\n")
        
        # 按Unicode排序
        for char in sorted(only_in_set1, key=lambda x: ord(x)):
            f.write(f"{char}\n")
    
    # 生成僅在數據集2中的字符列表
    dataset2_name = set2_path.parent.name if set2_path.parent.name in ['fulltext_analysis', 'TCSynth'] else 'dataset2'
    only2_file = output_dir / f"only_in_{dataset2_name}.txt"
    with only2_file.open('w', encoding='utf-8') as f:
        f.write(f"# 僅在 {set2_path.name} 中出現的字符\n")
        f.write(f"# 總計 {len(only_in_set2)} 個字符\n\n")
        
        # 按Unicode排序
        for char in sorted(only_in_set2, key=lambda x: ord(x)):
            f.write(f"{char}\n")
    
    # 生成共同字符列表
    common_file = output_dir / "common_characters.txt"
    with common_file.open('w', encoding='utf-8') as f:
        f.write(f"# 兩個數據集共同的字符\n")
        f.write(f"# 總計 {len(common_chars)} 個字符\n\n")
        
        # 按Unicode排序
        for char in sorted(common_chars, key=lambda x: ord(x)):
            f.write(f"{char}\n")
    
    print(f"\n比較分析完成！")
    print(f"報告已儲存至：{output_dir}")
    print(f"  - 詳細報告：{report_file}")
    print(f"  - 僅在數據集1：{only1_file} ({len(only_in_set1)} 個字符)")
    print(f"  - 僅在數據集2：{only2_file} ({len(only_in_set2)} 個字符)")
    print(f"  - 共同字符：{common_file} ({len(common_chars)} 個字符)")


def main():
    parser = argparse.ArgumentParser(description="比較兩個字符集並分析差異")
    parser.add_argument("--set1", type=Path, required=True, help="第一個字符集文件")
    parser.add_argument("--set2", type=Path, required=True, help="第二個字符集文件")
    parser.add_argument("--output", "-o", type=Path, default=Path("character_comparison"), 
                       help="輸出目錄（預設：character_comparison）")
    
    args = parser.parse_args()
    
    # 檢查輸入文件是否存在
    if not args.set1.exists():
        print(f"錯誤：文件不存在 {args.set1}")
        return 1
    
    if not args.set2.exists():
        print(f"錯誤：文件不存在 {args.set2}")
        return 1
    
    # 執行比較分析
    compare_character_sets(args.set1, args.set2, args.output)
    
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main() or 0)