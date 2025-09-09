#!/usr/bin/env python3
"""
Pages vs Compound Item Count Relationship Analysis

This script analyzes the relationship between the number of pages and compound_item_count
in LCLMA metadata to understand any discrepancies and their implications.

Author: Generated for MyCrawler project
Date: 2025-09-08
"""

import json
import os
from pathlib import Path
from collections import defaultdict


def analyze_pages_compound_relationship(json_dir):
    """Analyze the relationship between pages count and compound_item_count."""
    
    json_dir = Path(json_dir)
    mismatched_records = []
    perfect_matches = 0
    discrepancy_analysis = defaultdict(list)
    
    print("Analyzing pages vs compound_item_count relationship...")
    print()
    
    # Process all JSON files
    json_files = list(json_dir.glob("rec_*.json"))
    json_files.sort(key=lambda x: int(x.stem.split('_')[1]))
    
    for json_file in json_files:
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except:
            continue
        
        rec_id = data.get('rec', 'unknown')
        compound_count = data.get('compound_item_count', 0)
        pages = data.get('pages', [])
        pages_count = len(pages)
        title = data.get('primary_title', 'No title')
        
        if pages_count == compound_count:
            perfect_matches += 1
        else:
            discrepancy = pages_count - compound_count
            mismatched_records.append({
                'rec_id': rec_id,
                'pages_count': pages_count,
                'compound_count': compound_count,
                'discrepancy': discrepancy,
                'title': title[:80] + "..." if len(title) > 80 else title
            })
            discrepancy_analysis[discrepancy].append(rec_id)
    
    # Sort mismatched records by absolute discrepancy (largest first)
    mismatched_records.sort(key=lambda x: abs(x['discrepancy']), reverse=True)
    
    return {
        'total_records': len(json_files),
        'perfect_matches': perfect_matches,
        'mismatched_count': len(mismatched_records),
        'mismatched_records': mismatched_records,
        'discrepancy_analysis': dict(discrepancy_analysis)
    }


def generate_relationship_report(analysis):
    """Generate detailed relationship analysis report."""
    
    print("="*80)
    print("PAGES vs COMPOUND_ITEM_COUNT RELATIONSHIP ANALYSIS")
    print("="*80)
    print()
    
    # Summary Statistics
    print("📊 SUMMARY STATISTICS")
    print("-" * 50)
    print(f"Total Records Analyzed: {analysis['total_records']}")
    print(f"Perfect Matches (pages = compound_count): {analysis['perfect_matches']} ({analysis['perfect_matches']/analysis['total_records']*100:.1f}%)")
    print(f"Mismatched Records: {analysis['mismatched_count']} ({analysis['mismatched_count']/analysis['total_records']*100:.1f}%)")
    print()
    
    # Discrepancy Analysis
    print("📈 DISCREPANCY ANALYSIS")
    print("-" * 50)
    discrepancy_analysis = analysis['discrepancy_analysis']
    
    print("Discrepancy Distribution (pages_count - compound_count):")
    for discrepancy in sorted(discrepancy_analysis.keys()):
        count = len(discrepancy_analysis[discrepancy])
        print(f"  {discrepancy:+3d}: {count:3d} records")
    print()
    
    # Top Mismatched Records
    print("🔍 TOP MISMATCHED RECORDS (by absolute discrepancy)")
    print("-" * 50)
    print(f"{'Rec':<6} {'Pages':<6} {'Compound':<9} {'Diff':<5} Title")
    print("-" * 80)
    
    for i, record in enumerate(analysis['mismatched_records'][:20], 1):
        print(f"{record['rec_id']:<6} {record['pages_count']:<6} {record['compound_count']:<9} {record['discrepancy']:+5d} {record['title']}")
    
    if len(analysis['mismatched_records']) > 20:
        print(f"... and {len(analysis['mismatched_records']) - 20} more mismatched records")
    
    print()
    
    # Pattern Analysis
    print("🔍 PATTERN ANALYSIS")
    print("-" * 50)
    
    positive_discrepancies = [r for r in analysis['mismatched_records'] if r['discrepancy'] > 0]
    negative_discrepancies = [r for r in analysis['mismatched_records'] if r['discrepancy'] < 0]
    
    print(f"Records with MORE pages than compound_count: {len(positive_discrepancies)}")
    print(f"Records with FEWER pages than compound_count: {len(negative_discrepancies)}")
    
    if positive_discrepancies:
        avg_pos_disc = sum(r['discrepancy'] for r in positive_discrepancies) / len(positive_discrepancies)
        print(f"Average positive discrepancy: +{avg_pos_disc:.2f}")
    
    if negative_discrepancies:
        avg_neg_disc = sum(r['discrepancy'] for r in negative_discrepancies) / len(negative_discrepancies)
        print(f"Average negative discrepancy: {avg_neg_disc:.2f}")
    
    print()
    
    # Data Quality Insights
    print("💡 DATA QUALITY INSIGHTS")
    print("-" * 50)
    print("Key findings:")
    if analysis['perfect_matches'] / analysis['total_records'] > 0.8:
        print("• High data consistency: Most records have matching pages and compound counts")
    elif analysis['perfect_matches'] / analysis['total_records'] > 0.5:
        print("• Moderate data consistency: About half of records have matching counts")
    else:
        print("• Low data consistency: Significant discrepancies between pages and compound counts")
    
    if positive_discrepancies and negative_discrepancies:
        print("• Bidirectional discrepancies: Both over- and under-counting present")
    elif positive_discrepancies:
        print("• Unidirectional discrepancies: Pages consistently higher than compound count")
    elif negative_discrepancies:
        print("• Unidirectional discrepancies: Compound count consistently higher than pages")
    
    # Most common discrepancies
    most_common_discrepancy = max(discrepancy_analysis.items(), key=lambda x: len(x[1]))
    print(f"• Most common discrepancy: {most_common_discrepancy[0]:+d} (appears in {len(most_common_discrepancy[1])} records)")
    
    print()
    print("="*80)
    
    # Implications for multilingual analysis
    print("🔧 IMPLICATIONS FOR MULTILINGUAL ANALYSIS")
    print("-" * 50)
    print("This analysis is crucial for understanding the actual scope of content:")
    print()
    print("1. Page-based Analysis:")
    print("   • More granular: Each page may have different content/language")
    print("   • Better for character-level analysis")
    print("   • Total content volume: 2,149 pages")
    print()
    print("2. Record-based Analysis:")
    print("   • Document-level: Treats entire record as single unit")
    print("   • Better for document classification")
    print("   • Total documents: 727 records")
    print()
    print("3. Recommendation:")
    print("   • Use page-based analysis for detailed linguistic studies")
    print("   • Use record-based analysis for document categorization")
    print("   • Consider discrepancies when interpreting results")
    print()
    print("="*80)


def main():
    """Main execution function."""
    json_dir = "/home/jason/MyCrawler/lclma_metadata/json"
    
    # Perform analysis
    analysis = analyze_pages_compound_relationship(json_dir)
    
    # Generate report
    generate_relationship_report(analysis)
    
    # Save detailed data
    output_file = "/home/jason/MyCrawler/pages_compound_relationship_analysis.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(analysis, f, ensure_ascii=False, indent=2)
    
    print(f"Detailed analysis data saved to: {output_file}")


if __name__ == "__main__":
    main()