#!/usr/bin/env python3
"""
LCLMA Pages Statistics Analysis Script

This script analyzes all JSON files in the lclma_metadata/json/ directory to provide
comprehensive statistics about records (recs) and pages distribution.

Statistics Generated:
1. Total number of rec records (JSON file count)
2. Total number of pages (sum of all pages arrays)
3. Distribution analysis of rec vs pages relationship
4. Records with the most pages

Author: Generated for MyCrawler project
Date: 2025-09-08
"""

import json
import os
import sys
from pathlib import Path
from collections import Counter, defaultdict


def load_json_safely(file_path):
    """Safely load JSON file with error handling."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, UnicodeDecodeError, FileNotFoundError) as e:
        print(f"Warning: Failed to load {file_path}: {e}")
        return None


def analyze_lclma_pages_statistics(json_dir):
    """
    Analyze LCLMA metadata JSON files for pages statistics.
    
    Args:
        json_dir (str): Directory containing JSON files
        
    Returns:
        dict: Statistical analysis results
    """
    json_dir = Path(json_dir)
    
    if not json_dir.exists():
        raise FileNotFoundError(f"Directory not found: {json_dir}")
    
    # Statistics containers
    total_recs = 0
    total_pages = 0
    pages_distribution = Counter()  # pages_count -> frequency
    rec_pages_mapping = {}  # rec_id -> pages_count
    compound_stats = Counter()  # compound_item_count -> frequency
    
    # Track records with most pages
    max_pages_records = []
    
    print("Analyzing LCLMA JSON files...")
    
    # Process all JSON files
    json_files = list(json_dir.glob("rec_*.json"))
    json_files.sort(key=lambda x: int(x.stem.split('_')[1]))  # Sort by rec number
    
    for json_file in json_files:
        data = load_json_safely(json_file)
        if data is None:
            continue
            
        total_recs += 1
        
        # Extract basic information
        rec_id = data.get('rec', 'unknown')
        compound_count = data.get('compound_item_count', 0)
        pages = data.get('pages', [])
        pages_count = len(pages)
        
        # Update statistics
        total_pages += pages_count
        pages_distribution[pages_count] += 1
        rec_pages_mapping[rec_id] = pages_count
        compound_stats[compound_count] += 1
        
        # Track records with high page counts
        max_pages_records.append((rec_id, pages_count, data.get('primary_title', 'No title')))
    
    # Sort records by page count (descending)
    max_pages_records.sort(key=lambda x: x[1], reverse=True)
    
    # Generate distribution analysis
    single_page_recs = pages_distribution[1]
    multi_page_recs = sum(count for pages, count in pages_distribution.items() if pages > 1)
    zero_page_recs = pages_distribution[0]
    
    # Calculate statistics
    avg_pages = total_pages / total_recs if total_recs > 0 else 0
    
    return {
        'total_recs': total_recs,
        'total_pages': total_pages,
        'average_pages': avg_pages,
        'single_page_recs': single_page_recs,
        'multi_page_recs': multi_page_recs,
        'zero_page_recs': zero_page_recs,
        'pages_distribution': dict(pages_distribution),
        'compound_stats': dict(compound_stats),
        'top_pages_records': max_pages_records[:20],  # Top 20 records with most pages
        'rec_pages_mapping': rec_pages_mapping
    }


def generate_detailed_report(stats, output_file=None):
    """Generate detailed statistical report."""
    
    report_lines = []
    
    # Header
    report_lines.append("="*80)
    report_lines.append("LCLMA METADATA PAGES STATISTICS ANALYSIS REPORT")
    report_lines.append("="*80)
    report_lines.append("")
    
    # Basic Statistics
    report_lines.append("📊 BASIC STATISTICS")
    report_lines.append("-" * 50)
    report_lines.append(f"Total Records (recs): {stats['total_recs']:,}")
    report_lines.append(f"Total Pages: {stats['total_pages']:,}")
    report_lines.append(f"Average Pages per Record: {stats['average_pages']:.2f}")
    report_lines.append("")
    
    # Distribution Analysis
    report_lines.append("📈 PAGES DISTRIBUTION ANALYSIS")
    report_lines.append("-" * 50)
    report_lines.append(f"Single-page Records (1 page): {stats['single_page_recs']:,} ({stats['single_page_recs']/stats['total_recs']*100:.1f}%)")
    report_lines.append(f"Multi-page Records (>1 page): {stats['multi_page_recs']:,} ({stats['multi_page_recs']/stats['total_recs']*100:.1f}%)")
    report_lines.append(f"Zero-page Records (0 pages): {stats['zero_page_recs']:,} ({stats['zero_page_recs']/stats['total_recs']*100:.1f}%)")
    report_lines.append("")
    
    # Detailed Pages Distribution
    report_lines.append("📋 DETAILED PAGES DISTRIBUTION")
    report_lines.append("-" * 50)
    pages_dist = stats['pages_distribution']
    sorted_pages = sorted(pages_dist.items())
    
    for pages_count, frequency in sorted_pages:
        percentage = frequency / stats['total_recs'] * 100
        report_lines.append(f"  {pages_count:3d} pages: {frequency:4d} records ({percentage:5.1f}%)")
    
    report_lines.append("")
    
    # Compound Item Statistics
    report_lines.append("🔗 COMPOUND ITEM COUNT DISTRIBUTION")
    report_lines.append("-" * 50)
    compound_dist = stats['compound_stats']
    sorted_compound = sorted(compound_dist.items())
    
    for compound_count, frequency in sorted_compound[:15]:  # Show top 15
        percentage = frequency / stats['total_recs'] * 100
        report_lines.append(f"  {compound_count:3d} compound items: {frequency:4d} records ({percentage:5.1f}%)")
    
    if len(sorted_compound) > 15:
        report_lines.append(f"  ... and {len(sorted_compound) - 15} more compound count categories")
    
    report_lines.append("")
    
    # Top Records with Most Pages
    report_lines.append("🏆 TOP 20 RECORDS WITH MOST PAGES")
    report_lines.append("-" * 50)
    for i, (rec_id, pages_count, title) in enumerate(stats['top_pages_records'], 1):
        # Truncate title if too long
        display_title = title[:60] + "..." if len(title) > 60 else title
        report_lines.append(f"{i:2d}. rec_{rec_id}: {pages_count:3d} pages - {display_title}")
    
    report_lines.append("")
    
    # Summary Statistics
    max_pages = max(stats['pages_distribution'].keys()) if stats['pages_distribution'] else 0
    median_pages_list = []
    for pages_count, frequency in stats['pages_distribution'].items():
        median_pages_list.extend([pages_count] * frequency)
    median_pages_list.sort()
    median_pages = median_pages_list[len(median_pages_list)//2] if median_pages_list else 0
    
    report_lines.append("📊 SUMMARY STATISTICS")
    report_lines.append("-" * 50)
    report_lines.append(f"Minimum pages per record: {min(stats['pages_distribution'].keys())}")
    report_lines.append(f"Maximum pages per record: {max_pages}")
    report_lines.append(f"Median pages per record: {median_pages}")
    report_lines.append(f"Most common pages count: {max(stats['pages_distribution'], key=stats['pages_distribution'].get)} pages")
    
    # Multi-page analysis
    multi_page_total = sum(pages * freq for pages, freq in stats['pages_distribution'].items() if pages > 1)
    if stats['multi_page_recs'] > 0:
        avg_multi_pages = multi_page_total / stats['multi_page_recs']
        report_lines.append(f"Average pages for multi-page records: {avg_multi_pages:.2f}")
    
    report_lines.append("")
    report_lines.append("="*80)
    report_lines.append("Analysis completed successfully!")
    report_lines.append("="*80)
    
    report_text = "\n".join(report_lines)
    
    # Print to console
    print(report_text)
    
    # Save to file if specified
    if output_file:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(report_text)
        print(f"\nDetailed report saved to: {output_file}")
    
    return report_text


def main():
    """Main execution function."""
    
    # Default paths
    json_dir = "/home/jason/MyCrawler/lclma_metadata/json"
    output_file = "/home/jason/MyCrawler/lclma_pages_statistics_report.txt"
    
    # Parse command line arguments
    if len(sys.argv) > 1:
        json_dir = sys.argv[1]
    if len(sys.argv) > 2:
        output_file = sys.argv[2]
    
    try:
        # Perform analysis
        print(f"Analyzing JSON files in: {json_dir}")
        stats = analyze_lclma_pages_statistics(json_dir)
        
        # Generate and save report
        generate_detailed_report(stats, output_file)
        
        # Save machine-readable data
        stats_file = output_file.replace('.txt', '_data.json')
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump(stats, f, ensure_ascii=False, indent=2)
        print(f"Machine-readable statistics saved to: {stats_file}")
        
    except Exception as e:
        print(f"Error during analysis: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()