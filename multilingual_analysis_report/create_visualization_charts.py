#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LCLMA 多語言分析可視化圖表生成器
生成多種圖表來展示多語言內容分析結果
"""

import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import json
import numpy as np
from pathlib import Path

# 設置中文字體
plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

def load_analysis_data():
    """載入分析數據"""
    # 基礎統計數據
    total_records = 727
    valid_records = 726
    total_pages = 2149
    multilingual_records = 188
    
    # 中文比例分布數據
    chinese_ratio_distribution = {
        "≥95%": {"count": 152, "percentage": 80.85},
        "90-95%": {"count": 31, "percentage": 16.49},  
        "85-90%": {"count": 10, "percentage": 5.32},
        "<85%": {"count": 5, "percentage": 2.66}
    }
    
    # 字符類型分布
    character_distribution = {
        "中文字符": 1464894,
        "中文標點符號": 239262,
        "英文字符": 34145,
        "其他字符": 15350
    }
    
    # 問題記錄詳細信息
    problem_records = {
        "rec_324": {"ratio": 62.81, "pages": 5},
        "rec_323": {"ratio": 71.61, "pages": 7},
        "rec_95": {"ratio": 71.61, "pages": 6},
        "rec_17": {"ratio": 78.54, "pages": 3},
        "rec_396": {"ratio": 79.28, "pages": 4}
    }
    
    return {
        "basic_stats": {
            "total_records": total_records,
            "valid_records": valid_records,
            "total_pages": total_pages,
            "multilingual_records": multilingual_records
        },
        "chinese_ratio_distribution": chinese_ratio_distribution,
        "character_distribution": character_distribution,
        "problem_records": problem_records
    }

def create_multilingual_distribution_chart(data, output_dir):
    """創建多語言記錄分布圓餅圖"""
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # 數據準備
    pure_chinese = data["basic_stats"]["valid_records"] - data["basic_stats"]["multilingual_records"]
    multilingual = data["basic_stats"]["multilingual_records"]
    
    labels = ['Pure Chinese Records', 'Multilingual Records']
    sizes = [pure_chinese, multilingual]
    colors = ['#2E8B57', '#FF6347']  # 深綠色和番茄色
    explode = (0.05, 0)  # 突出顯示純中文記錄
    
    # 繪製圓餅圖
    wedges, texts, autotexts = ax.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%',
                                      explode=explode, shadow=True, startangle=90,
                                      textprops={'fontsize': 12})
    
    # 添加數量標籤
    for i, (label, size) in enumerate(zip(labels, sizes)):
        percentage = size / sum(sizes) * 100
        texts[i].set_text(f'{label}\n({size} records)')
    
    ax.set_title('LCLMA Language Distribution\n(Total: 726 Valid Records)', fontsize=16, fontweight='bold', pad=20)
    
    # 添加統計信息
    info_text = f"Pure Chinese Records: {pure_chinese} ({pure_chinese/data['basic_stats']['valid_records']*100:.1f}%)\n"
    info_text += f"Multilingual Records: {multilingual} ({multilingual/data['basic_stats']['valid_records']*100:.1f}%)"
    
    plt.figtext(0.02, 0.02, info_text, fontsize=10, ha='left', va='bottom',
                bbox=dict(boxstyle='round', facecolor='lightgray', alpha=0.8))
    
    plt.tight_layout()
    plt.savefig(output_dir / 'multilingual_distribution_chart.png', dpi=300, bbox_inches='tight')
    plt.close()

def create_chinese_ratio_histogram(data, output_dir):
    """創建中文比例分布直方圖"""
    fig, ax = plt.subplots(figsize=(12, 8))
    
    # 數據準備
    ratio_data = data["chinese_ratio_distribution"]
    categories = list(ratio_data.keys())
    counts = [ratio_data[cat]["count"] for cat in categories]
    percentages = [ratio_data[cat]["percentage"] for cat in categories]
    
    # 顏色設置 - 從紅色到綠色的漸變
    colors = ['#8B0000', '#FF4500', '#FFA500', '#32CD32']  # 深紅到綠色
    
    # 繪製條形圖
    bars = ax.bar(categories, counts, color=colors, alpha=0.8, edgecolor='black', linewidth=1)
    
    # 添加數值標籤
    for i, (bar, count, pct) in enumerate(zip(bars, counts, percentages)):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + 2,
                f'{count}\n({pct:.1f}%)', ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    ax.set_xlabel('Chinese Character Ratio Range', fontsize=14, fontweight='bold')
    ax.set_ylabel('Number of Records', fontsize=14, fontweight='bold')
    ax.set_title('Chinese Character Ratio Distribution in Multilingual Records\n(Total: 188 Multilingual Records)', fontsize=16, fontweight='bold', pad=20)
    
    # 設置Y軸範圍
    ax.set_ylim(0, max(counts) * 1.2)
    
    # 添加網格
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    
    # 添加統計信息
    total_multilingual = sum(counts)
    good_quality = counts[0] + counts[1]  # ≥90%的記錄
    info_text = f"High Quality Records (≥90%): {good_quality} ({good_quality/total_multilingual*100:.1f}%)\n"
    info_text += f"Problem Records (<85%): {counts[3]} ({counts[3]/total_multilingual*100:.1f}%)"
    
    ax.text(0.02, 0.98, info_text, transform=ax.transAxes, fontsize=11,
            verticalalignment='top', bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.8))
    
    plt.tight_layout()
    plt.savefig(output_dir / 'chinese_ratio_histogram.png', dpi=300, bbox_inches='tight')
    plt.close()

def create_character_distribution_chart(data, output_dir):
    """創建字符類型分布圖"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))
    
    char_data = data["character_distribution"]
    labels = list(char_data.keys())
    sizes = list(char_data.values())
    total_chars = sum(sizes)
    
    # 左側：圓餅圖
    colors = ['#4CAF50', '#2196F3', '#FF5722', '#9C27B0']
    explode = (0.05, 0, 0.1, 0)  # 突出顯示中文字符和英文字符
    
    wedges1, texts1, autotexts1 = ax1.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%',
                                          explode=explode, shadow=True, startangle=90,
                                          textprops={'fontsize': 10})
    
    ax1.set_title('字符類型分布', fontsize=14, fontweight='bold')
    
    # 右側：條形圖（對數尺度）
    bars = ax2.bar(range(len(labels)), sizes, color=colors, alpha=0.8, edgecolor='black')
    ax2.set_yscale('log')
    ax2.set_xlabel('字符類型', fontsize=12)
    ax2.set_ylabel('數量（對數尺度）', fontsize=12)
    ax2.set_title('字符數量分布（對數尺度）', fontsize=14, fontweight='bold')
    ax2.set_xticks(range(len(labels)))
    ax2.set_xticklabels(labels, rotation=45, ha='right')
    
    # 添加數值標籤
    for bar, size in zip(bars, sizes):
        height = bar.get_height()
        percentage = size / total_chars * 100
        ax2.text(bar.get_x() + bar.get_width()/2., height,
                f'{size:,}\n({percentage:.1f}%)', ha='center', va='bottom', fontsize=9)
    
    # 添加網格
    ax2.grid(axis='y', alpha=0.3)
    
    # 總體標題
    fig.suptitle(f'LCLMA 字符分析\n(總計 {total_chars:,} 個字符)', fontsize=16, fontweight='bold')
    
    plt.tight_layout()
    plt.savefig(output_dir / 'character_distribution_chart.png', dpi=300, bbox_inches='tight')
    plt.close()

def create_page_analysis_chart(data, output_dir):
    """創建頁數分析圖表"""
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
    
    # 圖1: 整體品質分析
    categories = ['優質記錄\n(≥80%)', '問題記錄\n(<80%)']
    good_records = 722
    problem_records = 5
    good_pages = 2124
    problem_pages = 25
    
    # 記錄數量對比
    bars1 = ax1.bar(categories, [good_records, problem_records], 
                   color=['#4CAF50', '#F44336'], alpha=0.8)
    ax1.set_ylabel('記錄數量')
    ax1.set_title('記錄品質分析', fontweight='bold')
    
    for bar, count in zip(bars1, [good_records, problem_records]):
        height = bar.get_height()
        percentage = count / (good_records + problem_records) * 100
        ax1.text(bar.get_x() + bar.get_width()/2., height + 5,
                f'{count}\n({percentage:.1f}%)', ha='center', va='bottom', fontweight='bold')
    
    # 圖2: 頁數對比
    bars2 = ax2.bar(categories, [good_pages, problem_pages], 
                   color=['#4CAF50', '#F44336'], alpha=0.8)
    ax2.set_ylabel('頁數')
    ax2.set_title('頁數品質分析', fontweight='bold')
    
    for bar, pages in zip(bars2, [good_pages, problem_pages]):
        height = bar.get_height()
        percentage = pages / (good_pages + problem_pages) * 100
        ax2.text(bar.get_x() + bar.get_width()/2., height + 20,
                f'{pages}\n({percentage:.1f}%)', ha='center', va='bottom', fontweight='bold')
    
    # 圖3: 問題記錄詳細分析
    problem_data = data["problem_records"]
    rec_names = list(problem_data.keys())
    ratios = [problem_data[rec]["ratio"] for rec in rec_names]
    page_counts = [problem_data[rec]["pages"] for rec in rec_names]
    
    bars3 = ax3.bar(rec_names, ratios, color='#FF5722', alpha=0.7)
    ax3.set_ylabel('中文比例 (%)')
    ax3.set_xlabel('記錄ID')
    ax3.set_title('問題記錄中文比例', fontweight='bold')
    ax3.set_ylim(0, 100)
    ax3.axhline(y=80, color='red', linestyle='--', alpha=0.7, label='80%基準線')
    ax3.legend()
    
    for bar, ratio in zip(bars3, ratios):
        height = bar.get_height()
        ax3.text(bar.get_x() + bar.get_width()/2., height + 1,
                f'{ratio:.1f}%', ha='center', va='bottom', fontweight='bold')
    
    # 圖4: 問題記錄頁數分布
    bars4 = ax4.bar(rec_names, page_counts, color='#9C27B0', alpha=0.7)
    ax4.set_ylabel('頁數')
    ax4.set_xlabel('記錄ID')
    ax4.set_title('問題記錄頁數分布', fontweight='bold')
    
    for bar, pages in zip(bars4, page_counts):
        height = bar.get_height()
        ax4.text(bar.get_x() + bar.get_width()/2., height + 0.1,
                f'{pages}頁', ha='center', va='bottom', fontweight='bold')
    
    plt.tight_layout()
    plt.savefig(output_dir / 'page_analysis_chart.png', dpi=300, bbox_inches='tight')
    plt.close()

def create_summary_dashboard(data, output_dir):
    """創建總覽儀表板"""
    fig = plt.figure(figsize=(20, 12))
    gs = fig.add_gridspec(3, 4, height_ratios=[1, 1.5, 1], width_ratios=[1, 1, 1, 1])
    
    # 標題區域
    title_ax = fig.add_subplot(gs[0, :])
    title_ax.text(0.5, 0.5, 'LCLMA 多語言內容分析總覽', 
                 ha='center', va='center', fontsize=24, fontweight='bold',
                 transform=title_ax.transAxes)
    title_ax.axis('off')
    
    # 關鍵統計數字
    stats_text = f"""
    總記錄數: {data['basic_stats']['total_records']}筆
    有效記錄: {data['basic_stats']['valid_records']}筆  
    總頁數: {data['basic_stats']['total_pages']:,}頁
    多語言記錄: {data['basic_stats']['multilingual_records']}筆 (25.90%)
    
    高品質記錄: 722筆 (99.31%)
    高品質頁面: 2,124頁 (98.84%)
    英文字符比例: 1.95%
    """
    
    # 主要圖表區域
    # 1. 多語言分布
    ax1 = fig.add_subplot(gs[1, 0])
    pure_chinese = data["basic_stats"]["valid_records"] - data["basic_stats"]["multilingual_records"]
    multilingual = data["basic_stats"]["multilingual_records"]
    
    wedges, texts, autotexts = ax1.pie([pure_chinese, multilingual], 
                                      labels=['純中文', '多語言'],
                                      colors=['#4CAF50', '#FF5722'],
                                      autopct='%1.1f%%', startangle=90)
    ax1.set_title('記錄語言分布', fontweight='bold')
    
    # 2. 中文比例分布
    ax2 = fig.add_subplot(gs[1, 1])
    ratio_data = data["chinese_ratio_distribution"]
    categories = list(ratio_data.keys())
    counts = [ratio_data[cat]["count"] for cat in categories]
    colors = ['#32CD32', '#FFA500', '#FF4500', '#8B0000']
    
    bars = ax2.bar(categories, counts, color=colors, alpha=0.8)
    ax2.set_title('多語言記錄中文比例', fontweight='bold')
    ax2.set_ylabel('記錄數')
    
    # 3. 字符分布
    ax3 = fig.add_subplot(gs[1, 2])
    char_data = data["character_distribution"]
    char_labels = ['中文', '中文標點', '英文', '其他']
    char_sizes = list(char_data.values())
    char_colors = ['#4CAF50', '#2196F3', '#FF5722', '#9C27B0']
    
    wedges3, texts3, autotexts3 = ax3.pie(char_sizes, labels=char_labels,
                                         colors=char_colors, autopct='%1.1f%%',
                                         startangle=90)
    ax3.set_title('字符類型分布', fontweight='bold')
    
    # 4. 品質評估
    ax4 = fig.add_subplot(gs[1, 3])
    quality_labels = ['優質\n(722筆)', '問題\n(5筆)']
    quality_sizes = [722, 5]
    quality_colors = ['#4CAF50', '#F44336']
    
    bars4 = ax4.bar(quality_labels, quality_sizes, color=quality_colors, alpha=0.8)
    ax4.set_title('記錄品質分析', fontweight='bold')
    ax4.set_ylabel('記錄數')
    ax4.set_yscale('log')
    
    # 底部統計信息
    stats_ax = fig.add_subplot(gs[2, :])
    stats_ax.text(0.02, 0.8, stats_text, ha='left', va='top', fontsize=12,
                 transform=stats_ax.transAxes, 
                 bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.3))
    
    # 結論文本
    conclusion_text = """
    關鍵結論：
    • 99.31%的記錄(2,124頁)為高品質中文內容
    • 英文字符僅佔1.95%，影響微乎其微
    • 只有5筆記錄(25頁)需考慮排除
    • 資料集完全適合中文OCR訓練
    """
    
    stats_ax.text(0.6, 0.8, conclusion_text, ha='left', va='top', fontsize=12,
                 transform=stats_ax.transAxes,
                 bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.3))
    
    stats_ax.axis('off')
    
    plt.tight_layout()
    plt.savefig(output_dir / 'summary_dashboard.png', dpi=300, bbox_inches='tight')
    plt.close()

def main():
    """主程序"""
    # 設定輸出目錄
    output_dir = Path('/home/jason/MyCrawler/multilingual_analysis_report')
    output_dir.mkdir(exist_ok=True)
    
    print("載入分析數據...")
    data = load_analysis_data()
    
    print("生成圖表...")
    
    # 生成各種圖表
    print("1. 創建多語言分布圓餅圖...")
    create_multilingual_distribution_chart(data, output_dir)
    
    print("2. 創建中文比例分布直方圖...")
    create_chinese_ratio_histogram(data, output_dir)
    
    print("3. 創建字符類型分布圖...")
    create_character_distribution_chart(data, output_dir)
    
    print("4. 創建頁數分析圖...")
    create_page_analysis_chart(data, output_dir)
    
    print("5. 創建總覽儀表板...")
    create_summary_dashboard(data, output_dir)
    
    print(f"\n所有圖表已生成完成！")
    print(f"輸出位置: {output_dir}")
    print("\n生成的圖表文件:")
    chart_files = [
        "multilingual_distribution_chart.png - 多語言記錄分布圓餅圖",
        "chinese_ratio_histogram.png - 中文比例分布直方圖", 
        "character_distribution_chart.png - 字符類型分布圖",
        "page_analysis_chart.png - 頁數分析圖",
        "summary_dashboard.png - 總覽儀表板"
    ]
    
    for chart_file in chart_files:
        print(f"  • {chart_file}")

if __name__ == "__main__":
    main()