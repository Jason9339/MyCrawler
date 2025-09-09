#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LCLMA Multilingual Analysis Visualization Charts Generator (English Version)
Generate various charts to display multilingual content analysis results
"""

import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import json
import numpy as np
from pathlib import Path

# Set font for Chinese characters (fallback to default for English)
plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False

def load_analysis_data():
    """Load analysis data"""
    # Basic statistics
    total_records = 727
    valid_records = 726
    total_pages = 2149
    multilingual_records = 188
    
    # Chinese ratio distribution
    chinese_ratio_distribution = {
        "≥95%": {"count": 152, "percentage": 80.85},
        "90-95%": {"count": 31, "percentage": 16.49},  
        "85-90%": {"count": 10, "percentage": 5.32},
        "<85%": {"count": 5, "percentage": 2.66}
    }
    
    # Character type distribution
    character_distribution = {
        "Chinese Characters": 1464894,
        "Chinese Punctuation": 239262,
        "English Characters": 34145,
        "Other Characters": 15350
    }
    
    # English words precise count from analysis
    english_chars = 34145
    precise_english_words = 4174  # Precise count from detailed text analysis
    
    # Problem records details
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
    """Create multilingual record distribution pie chart"""
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # Data preparation
    pure_chinese = data["basic_stats"]["valid_records"] - data["basic_stats"]["multilingual_records"]
    multilingual = data["basic_stats"]["multilingual_records"]
    
    labels = ['Pure Chinese Records', 'Multilingual Records']
    sizes = [pure_chinese, multilingual]
    colors = ['#2E8B57', '#FF6347']  # Dark green and tomato
    explode = (0.05, 0)  # Highlight pure Chinese records
    
    # Draw pie chart
    wedges, texts, autotexts = ax.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%',
                                      explode=explode, startangle=90,
                                      textprops={'fontsize': 12})
    
    # Add count labels
    for i, (label, size) in enumerate(zip(labels, sizes)):
        percentage = size / sum(sizes) * 100
        texts[i].set_text(f'{label}\n({size} records)')
    
    ax.set_title('LCLMA Language Distribution\n(Total: 726 Valid Records)', fontsize=16, fontweight='bold', pad=20)
    
    plt.tight_layout()
    plt.savefig(output_dir / 'multilingual_distribution_chart.png', dpi=300, bbox_inches='tight')
    plt.close()

def create_chinese_ratio_histogram(data, output_dir):
    """Create Chinese ratio distribution histogram"""
    fig, ax = plt.subplots(figsize=(12, 8))
    
    # Data preparation
    ratio_data = data["chinese_ratio_distribution"]
    categories = list(ratio_data.keys())
    counts = [ratio_data[cat]["count"] for cat in categories]
    percentages = [ratio_data[cat]["percentage"] for cat in categories]
    
    # Color setting - gradient from red to green
    colors = ['#8B0000', '#FF4500', '#FFA500', '#32CD32']  # Dark red to green
    
    # Draw bar chart
    bars = ax.bar(categories, counts, color=colors, alpha=0.8, edgecolor='black', linewidth=1)
    
    # Add value labels
    for i, (bar, count, pct) in enumerate(zip(bars, counts, percentages)):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + 2,
                f'{count}\n({pct:.1f}%)', ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    ax.set_xlabel('Chinese Character Ratio Range', fontsize=14, fontweight='bold')
    ax.set_ylabel('Number of Records', fontsize=14, fontweight='bold')
    ax.set_title('Chinese Character Ratio Distribution in Multilingual Records\n(Total: 188 Multilingual Records)', fontsize=16, fontweight='bold', pad=20)
    
    # Set Y axis range
    ax.set_ylim(0, max(counts) * 1.2)
    
    # Add grid
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    
    # Add statistics info
    total_multilingual = sum(counts)
    good_quality = counts[0] + counts[1]  # ≥90% records
    info_text = f"High Quality Records (≥90%): {good_quality} ({good_quality/total_multilingual*100:.1f}%)\n"
    info_text += f"Problem Records (<85%): {counts[3]} ({counts[3]/total_multilingual*100:.1f}%)"
    
    ax.text(0.02, 0.98, info_text, transform=ax.transAxes, fontsize=11,
            verticalalignment='top', bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.8))
    
    plt.tight_layout()
    plt.savefig(output_dir / 'chinese_ratio_histogram.png', dpi=300, bbox_inches='tight')
    plt.close()

def create_character_distribution_chart(data, output_dir):
    """Create character type distribution chart"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))
    
    char_data = data["character_distribution"]
    labels = list(char_data.keys())
    sizes = list(char_data.values())
    total_chars = sum(sizes)
    
    # Left: Pie chart
    colors = ['#4CAF50', '#2196F3', '#FF5722', '#9C27B0']
    explode = (0.05, 0, 0.1, 0)  # Highlight Chinese characters and English characters
    
    wedges1, texts1, autotexts1 = ax1.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%',
                                          explode=explode, startangle=90,
                                          textprops={'fontsize': 10})
    
    ax1.set_title('Character Type Distribution', fontsize=14, fontweight='bold')
    
    # Right: Bar chart (log scale)
    bars = ax2.bar(range(len(labels)), sizes, color=colors, alpha=0.8, edgecolor='black')
    ax2.set_yscale('log')
    ax2.set_xlabel('Character Type', fontsize=12)
    ax2.set_ylabel('Count (Log Scale)', fontsize=12)
    ax2.set_title('Character Count Distribution (Log Scale)', fontsize=14, fontweight='bold')
    ax2.set_xticks(range(len(labels)))
    ax2.set_xticklabels(labels, rotation=45, ha='right')
    
    # Add value labels with precise English words count
    precise_english_words = 4174  # From detailed text analysis
    
    for i, (bar, size) in enumerate(zip(bars, sizes)):
        height = bar.get_height()
        percentage = size / total_chars * 100
        
        # Add English words info for English Characters bar
        if labels[i] == "English Characters":
            label_text = f'{size:,}\n({percentage:.1f}%)\n{precise_english_words:,} words'
        else:
            label_text = f'{size:,}\n({percentage:.1f}%)'
            
        ax2.text(bar.get_x() + bar.get_width()/2., height,
                label_text, ha='center', va='bottom', fontsize=9)
    
    # Add grid
    ax2.grid(axis='y', alpha=0.3)
    
    # Overall title
    fig.suptitle(f'LCLMA Character Analysis\n(Total: {total_chars:,} Characters)', fontsize=16, fontweight='bold')
    
    plt.tight_layout()
    plt.savefig(output_dir / 'character_distribution_chart.png', dpi=300, bbox_inches='tight')
    plt.close()

def create_page_analysis_chart(data, output_dir):
    """Create page analysis chart"""
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
    
    # Chart 1: Overall quality analysis
    categories = ['Quality Records\n(≥80%)', 'Problem Records\n(<80%)']
    good_records = 722
    problem_records = 5
    good_pages = 2124
    problem_pages = 25
    
    # Record count comparison
    bars1 = ax1.bar(categories, [good_records, problem_records], 
                   color=['#4CAF50', '#F44336'], alpha=0.8)
    ax1.set_ylabel('Number of Records')
    ax1.set_title('Record Quality Analysis', fontweight='bold')
    
    for bar, count in zip(bars1, [good_records, problem_records]):
        height = bar.get_height()
        percentage = count / (good_records + problem_records) * 100
        ax1.text(bar.get_x() + bar.get_width()/2., height + 5,
                f'{count}\n({percentage:.1f}%)', ha='center', va='bottom', fontweight='bold')
    
    # Chart 2: Page count comparison
    bars2 = ax2.bar(categories, [good_pages, problem_pages], 
                   color=['#4CAF50', '#F44336'], alpha=0.8)
    ax2.set_ylabel('Number of Pages')
    ax2.set_title('Page Quality Analysis', fontweight='bold')
    
    for bar, pages in zip(bars2, [good_pages, problem_pages]):
        height = bar.get_height()
        percentage = pages / (good_pages + problem_pages) * 100
        ax2.text(bar.get_x() + bar.get_width()/2., height + 20,
                f'{pages}\n({percentage:.1f}%)', ha='center', va='bottom', fontweight='bold')
    
    # Chart 3: Problem records detailed analysis
    problem_data = data["problem_records"]
    rec_names = list(problem_data.keys())
    ratios = [problem_data[rec]["ratio"] for rec in rec_names]
    page_counts = [problem_data[rec]["pages"] for rec in rec_names]
    
    bars3 = ax3.bar(rec_names, ratios, color='#FF5722', alpha=0.7)
    ax3.set_ylabel('Chinese Ratio (%)')
    ax3.set_xlabel('Record ID')
    ax3.set_title('Problem Records Chinese Ratio', fontweight='bold')
    ax3.set_ylim(0, 100)
    ax3.axhline(y=80, color='red', linestyle='--', alpha=0.7, label='80% Baseline')
    ax3.legend()
    
    for bar, ratio in zip(bars3, ratios):
        height = bar.get_height()
        ax3.text(bar.get_x() + bar.get_width()/2., height + 1,
                f'{ratio:.1f}%', ha='center', va='bottom', fontweight='bold')
    
    # Chart 4: Problem records page distribution
    bars4 = ax4.bar(rec_names, page_counts, color='#9C27B0', alpha=0.7)
    ax4.set_ylabel('Number of Pages')
    ax4.set_xlabel('Record ID')
    ax4.set_title('Problem Records Page Distribution', fontweight='bold')
    
    for bar, pages in zip(bars4, page_counts):
        height = bar.get_height()
        ax4.text(bar.get_x() + bar.get_width()/2., height + 0.1,
                f'{pages}', ha='center', va='bottom', fontweight='bold')
    
    plt.tight_layout()
    plt.savefig(output_dir / 'page_analysis_chart.png', dpi=300, bbox_inches='tight')
    plt.close()

def create_summary_dashboard(data, output_dir):
    """Create summary dashboard"""
    fig = plt.figure(figsize=(20, 12))
    gs = fig.add_gridspec(3, 4, height_ratios=[1, 1.5, 1], width_ratios=[1, 1, 1, 1])
    
    # Title area
    title_ax = fig.add_subplot(gs[0, :])
    title_ax.text(0.5, 0.5, 'LCLMA Multilingual Content Analysis Overview', 
                 ha='center', va='center', fontsize=24, fontweight='bold',
                 transform=title_ax.transAxes)
    title_ax.axis('off')
    
    # Key statistics
    stats_text = f"""
    Total Records: {data['basic_stats']['total_records']}
    Valid Records: {data['basic_stats']['valid_records']}
    Total Pages: {data['basic_stats']['total_pages']:,}
    Multilingual Records: {data['basic_stats']['multilingual_records']} (25.90%)
    
    High Quality Records: 722 (99.31%)
    High Quality Pages: 2,124 (98.84%)
    English Character Ratio: 1.95%
    """
    
    # Main chart area
    # 1. Multilingual distribution
    ax1 = fig.add_subplot(gs[1, 0])
    pure_chinese = data["basic_stats"]["valid_records"] - data["basic_stats"]["multilingual_records"]
    multilingual = data["basic_stats"]["multilingual_records"]
    
    wedges, texts, autotexts = ax1.pie([pure_chinese, multilingual], 
                                      labels=['Pure Chinese', 'Multilingual'],
                                      colors=['#4CAF50', '#FF5722'],
                                      autopct='%1.1f%%', startangle=90)
    ax1.set_title('Record Language Distribution', fontweight='bold')
    
    # 2. Chinese ratio distribution
    ax2 = fig.add_subplot(gs[1, 1])
    ratio_data = data["chinese_ratio_distribution"]
    categories = list(ratio_data.keys())
    counts = [ratio_data[cat]["count"] for cat in categories]
    colors = ['#32CD32', '#FFA500', '#FF4500', '#8B0000']
    
    bars = ax2.bar(categories, counts, color=colors, alpha=0.8)
    ax2.set_title('Multilingual Records\nChinese Ratio', fontweight='bold')
    ax2.set_ylabel('Records')
    
    # 3. Character distribution
    ax3 = fig.add_subplot(gs[1, 2])
    char_data = data["character_distribution"]
    char_labels = ['Chinese', 'CN Punct', 'English', 'Other']
    char_sizes = list(char_data.values())
    char_colors = ['#4CAF50', '#2196F3', '#FF5722', '#9C27B0']
    
    wedges3, texts3, autotexts3 = ax3.pie(char_sizes, labels=char_labels,
                                         colors=char_colors, autopct='%1.1f%%',
                                         startangle=90)
    ax3.set_title('Character Type Distribution', fontweight='bold')
    
    # 4. Quality assessment
    ax4 = fig.add_subplot(gs[1, 3])
    quality_labels = ['Quality\n(722)', 'Problem\n(5)']
    quality_sizes = [722, 5]
    quality_colors = ['#4CAF50', '#F44336']
    
    bars4 = ax4.bar(quality_labels, quality_sizes, color=quality_colors, alpha=0.8)
    ax4.set_title('Record Quality Analysis', fontweight='bold')
    ax4.set_ylabel('Records')
    ax4.set_yscale('log')
    
    # Bottom statistics info
    stats_ax = fig.add_subplot(gs[2, :])
    stats_ax.text(0.02, 0.8, stats_text, ha='left', va='top', fontsize=12,
                 transform=stats_ax.transAxes, 
                 bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.3))
    
    # Conclusion text
    conclusion_text = """
    Key Conclusions:
    • 99.31% of records (2,124 pages) are high-quality Chinese content
    • English characters account for only 1.95%, negligible impact
    • Only 5 records (25 pages) need to be considered for exclusion
    • Dataset is perfectly suitable for Chinese OCR training
    """
    
    stats_ax.text(0.6, 0.8, conclusion_text, ha='left', va='top', fontsize=12,
                 transform=stats_ax.transAxes,
                 bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.3))
    
    stats_ax.axis('off')
    
    plt.tight_layout()
    plt.savefig(output_dir / 'summary_dashboard.png', dpi=300, bbox_inches='tight')
    plt.close()

def main():
    """Main program"""
    # Set output directory
    output_dir = Path('/home/jason/MyCrawler/multilingual_analysis_report')
    output_dir.mkdir(exist_ok=True)
    
    print("Loading analysis data...")
    data = load_analysis_data()
    
    print("Generating charts...")
    
    # Generate various charts
    print("1. Creating multilingual distribution pie chart...")
    create_multilingual_distribution_chart(data, output_dir)
    
    print("2. Creating Chinese ratio distribution histogram...")
    create_chinese_ratio_histogram(data, output_dir)
    
    print("3. Creating character type distribution chart...")
    create_character_distribution_chart(data, output_dir)
    
    print("4. Creating page analysis chart...")
    create_page_analysis_chart(data, output_dir)
    
    print("5. Creating summary dashboard...")
    create_summary_dashboard(data, output_dir)
    
    print(f"\nAll charts generated successfully!")
    print(f"Output location: {output_dir}")
    print("\nGenerated chart files:")
    chart_files = [
        "multilingual_distribution_chart.png - Multilingual record distribution pie chart",
        "chinese_ratio_histogram.png - Chinese ratio distribution histogram", 
        "character_distribution_chart.png - Character type distribution chart",
        "page_analysis_chart.png - Page analysis chart",
        "summary_dashboard.png - Summary dashboard"
    ]
    
    for chart_file in chart_files:
        print(f"  • {chart_file}")

if __name__ == "__main__":
    main()