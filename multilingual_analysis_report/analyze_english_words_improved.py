#!/usr/bin/env python3
"""
LCLMA English Word Count Analysis - Improved Version

This script performs precise English word counting by accessing the original fulltext content
from LCLMA metadata and cross-referencing with multilingual analysis data.
This approach preserves proper word boundaries and provides accurate word counts.
"""

import json
import re
import argparse
from collections import Counter
from pathlib import Path

def load_multilingual_records(multilingual_file):
    """
    Load multilingual analysis data to identify records with English content.
    
    Args:
        multilingual_file: Path to multilingual_detailed_analysis.json
    
    Returns:
        Dictionary mapping rec_id to record data for records with Latin characters
    """
    with open(multilingual_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    multilingual_records = data.get('multilingual_records', {})
    english_records = {}
    
    for rec_id, record in multilingual_records.items():
        # Check if record has Latin characters
        meaningful_chars = record.get('meaningful_non_chinese_chars', [])
        has_latin = any(char_obj.get('script_type') == 'Latin' for char_obj in meaningful_chars)
        
        if has_latin:
            english_records[rec_id] = {
                'rec_id': rec_id,
                'json_file': record.get('json_file', ''),
                'chinese_ratio': record.get('chinese_ratio', 0),
                'script_distribution': record.get('script_distribution', {}),
                'latin_char_count': record.get('script_distribution', {}).get('Latin', 0)
            }
    
    return english_records

def extract_fulltext_from_lclma(json_file_path):
    """
    Extract fulltext content from LCLMA metadata JSON file.
    
    Args:
        json_file_path: Path to individual LCLMA JSON file (e.g., rec_10.json)
    
    Returns:
        Fulltext string or None if not found
    """
    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            lclma_data = json.load(f)
        
        # Extract fulltext from the correct field in LCLMA data
        fulltext = None
        if isinstance(lclma_data, dict):
            # Try different possible fulltext field names
            metadata = lclma_data.get('object_detail_metadata', {})
            fulltext = (metadata.get('文存定稿全文') or 
                       metadata.get('fulltext') or 
                       metadata.get('full_text') or
                       lclma_data.get('fulltext') or 
                       lclma_data.get('full_text'))
        elif isinstance(lclma_data, list) and len(lclma_data) > 0:
            metadata = lclma_data[0].get('object_detail_metadata', {})
            fulltext = (metadata.get('文存定稿全文') or 
                       metadata.get('fulltext') or 
                       metadata.get('full_text') or
                       lclma_data[0].get('fulltext') or 
                       lclma_data[0].get('full_text'))
        
        return fulltext if fulltext else None
    except (FileNotFoundError, json.JSONDecodeError, KeyError) as e:
        print(f"Warning: Could not extract fulltext from {json_file_path}: {e}")
        return None

def extract_english_words_from_text(text):
    """
    Extract English words from mixed Chinese-English text using intelligent patterns.
    
    Args:
        text: Full text containing mixed languages
    
    Returns:
        Dictionary with word analysis results
    """
    if not text or not text.strip():
        return {
            'total_words': 0,
            'unique_words': 0,
            'word_list': [],
            'word_frequencies': {},
            'english_segments': []
        }
    
    # Method 1: Extract continuous Latin sequences (books, names, etc.)
    # This captures things like "London School of Economics", "Shakespeare", etc.
    latin_sequences = re.findall(r'[A-Za-z][A-Za-z\s\-\'\.]*[A-Za-z]', text)
    
    # Method 2: Extract individual English words (2+ characters)
    individual_words = re.findall(r'\b[A-Za-z]{2,}\b', text)
    
    # Method 3: Extract title-like patterns (capitalized sequences)
    title_patterns = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)
    
    # Combine and clean all extracted words
    all_extracted = []
    
    # Process Latin sequences
    for sequence in latin_sequences:
        # Clean and split sequence into words
        cleaned = re.sub(r'[^\w\s]', ' ', sequence)  # Replace punctuation with space
        words = [word.lower() for word in cleaned.split() if len(word) >= 2 and word.isalpha()]
        all_extracted.extend(words)
    
    # Add individual words
    for word in individual_words:
        if word.isalpha() and len(word) >= 2:
            all_extracted.append(word.lower())
    
    # Add title pattern words
    for title in title_patterns:
        words = [word.lower() for word in title.split() if len(word) >= 2 and word.isalpha()]
        all_extracted.extend(words)
    
    # Remove duplicates while preserving order and filter common false positives
    seen = set()
    filtered_words = []
    
    # Common false positives to exclude (Chinese romanization, technical terms, etc.)
    exclude_words = {
        'th', 'nd', 'rd', 'st',  # ordinal suffixes
        'of', 'and', 'the', 'in', 'on', 'at', 'to', 'for', 'with', 'by',  # common prepositions (if isolated)
    }
    
    for word in all_extracted:
        if word not in seen and word not in exclude_words and len(word) >= 2:
            seen.add(word)
            filtered_words.append(word)
    
    # Calculate statistics
    word_frequencies = Counter(filtered_words)
    
    return {
        'total_words': len(filtered_words),
        'unique_words': len(set(filtered_words)),
        'word_list': filtered_words,
        'word_frequencies': dict(word_frequencies),
        'english_segments': {
            'latin_sequences': latin_sequences[:10],  # Sample for verification
            'individual_words': individual_words[:20],  # Sample for verification
            'title_patterns': title_patterns[:10]  # Sample for verification
        }
    }

def analyze_english_words_improved(multilingual_file, lclma_json_dir):
    """
    Perform improved English word analysis using original LCLMA fulltext.
    
    Args:
        multilingual_file: Path to multilingual_detailed_analysis.json
        lclma_json_dir: Directory containing LCLMA JSON files
    
    Returns:
        Comprehensive analysis results
    """
    print(f"Loading multilingual analysis from: {multilingual_file}")
    english_records = load_multilingual_records(multilingual_file)
    print(f"Found {len(english_records)} records with Latin characters")
    
    lclma_dir = Path(lclma_json_dir)
    
    # Analysis results
    record_analyses = {}
    total_english_words = 0
    total_unique_words = set()
    all_word_frequencies = Counter()
    records_processed = 0
    records_with_fulltext = 0
    records_with_english_words = 0
    
    # Process each record with Latin characters
    for rec_id, record_info in english_records.items():
        json_file = record_info['json_file']
        json_path = lclma_dir / json_file
        
        if not json_path.exists():
            print(f"Warning: JSON file not found: {json_path}")
            continue
        
        records_processed += 1
        
        # Extract fulltext from original LCLMA data
        fulltext = extract_fulltext_from_lclma(json_path)
        
        if not fulltext:
            print(f"Warning: No fulltext found in {json_file}")
            continue
        
        records_with_fulltext += 1
        
        # Extract English words from fulltext
        word_analysis = extract_english_words_from_text(fulltext)
        
        if word_analysis['total_words'] > 0:
            records_with_english_words += 1
            total_english_words += word_analysis['total_words']
            total_unique_words.update(word_analysis['word_list'])
            all_word_frequencies.update(word_analysis['word_frequencies'])
            
            record_analyses[rec_id] = {
                'rec_id': rec_id,
                'json_file': json_file,
                'chinese_ratio': record_info['chinese_ratio'],
                'latin_char_count': record_info['latin_char_count'],
                'fulltext_length': len(fulltext),
                'fulltext_sample': fulltext[:200] + '...' if len(fulltext) > 200 else fulltext,
                'word_analysis': word_analysis
            }
    
    # Compile final results
    results = {
        'processing_summary': {
            'total_records_with_latin': len(english_records),
            'records_processed': records_processed,
            'records_with_fulltext': records_with_fulltext,
            'records_with_english_words': records_with_english_words,
            'processing_success_rate': records_with_fulltext / records_processed * 100 if records_processed > 0 else 0
        },
        'word_statistics': {
            'total_english_words': total_english_words,
            'total_unique_english_words': len(total_unique_words),
            'average_words_per_record': total_english_words / records_with_english_words if records_with_english_words > 0 else 0,
            'most_common_words': dict(all_word_frequencies.most_common(30)),
            'all_word_frequencies': dict(all_word_frequencies)
        },
        'record_analyses': record_analyses
    }
    
    # Calculate word length distribution
    word_lengths = [len(word) for word in total_unique_words]
    length_counter = Counter(word_lengths)
    results['word_statistics']['word_length_distribution'] = dict(sorted(length_counter.items()))
    
    return results

def generate_improved_report(results, output_dir):
    """
    Generate comprehensive analysis report files for improved analysis.
    
    Args:
        results: Analysis results dictionary
        output_dir: Output directory path
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)
    
    # 1. Executive Summary Report
    summary_file = output_dir / 'english_word_count_final_report.txt'
    with open(summary_file, 'w', encoding='utf-8') as f:
        f.write("LCLMA ENGLISH WORD COUNT ANALYSIS - FINAL REPORT\n")
        f.write("=" * 60 + "\n\n")
        
        proc_summary = results['processing_summary']
        word_stats = results['word_statistics']
        
        f.write("PROCESSING SUMMARY:\n")
        f.write("-" * 20 + "\n")
        f.write(f"Records with Latin characters: {proc_summary['total_records_with_latin']}\n")
        f.write(f"Records successfully processed: {proc_summary['records_processed']}\n")
        f.write(f"Records with fulltext extracted: {proc_summary['records_with_fulltext']}\n")
        f.write(f"Records with English words found: {proc_summary['records_with_english_words']}\n")
        f.write(f"Processing success rate: {proc_summary['processing_success_rate']:.1f}%\n\n")
        
        f.write("🎯 FINAL ENGLISH WORD COUNT RESULTS:\n")
        f.write("-" * 40 + "\n")
        f.write(f"TOTAL ENGLISH WORDS: {word_stats['total_english_words']}\n")
        f.write(f"Total unique English words: {word_stats['total_unique_english_words']}\n")
        f.write(f"Average words per record: {word_stats['average_words_per_record']:.1f}\n\n")
        
        f.write("MOST COMMON ENGLISH WORDS:\n")
        f.write("-" * 30 + "\n")
        for i, (word, count) in enumerate(list(word_stats['most_common_words'].items())[:20], 1):
            f.write(f"{i:2d}. {word:<20} : {count:3d} occurrences\n")
        
        f.write(f"\nWORD LENGTH DISTRIBUTION:\n")
        f.write("-" * 25 + "\n")
        for length, count in word_stats['word_length_distribution'].items():
            f.write(f"{length:2d} letters: {count:4d} unique words\n")
    
    # 2. Detailed Record Analysis
    detailed_file = output_dir / 'english_word_detailed_records.txt'
    with open(detailed_file, 'w', encoding='utf-8') as f:
        f.write("LCLMA ENGLISH WORD DETAILED RECORD ANALYSIS\n")
        f.write("=" * 60 + "\n\n")
        
        # Sort by word count descending
        sorted_records = sorted(results['record_analyses'].items(), 
                              key=lambda x: x[1]['word_analysis']['total_words'], reverse=True)
        
        for rec_id, analysis in sorted_records:
            f.write(f"Record {rec_id} ({analysis['json_file']}):\n")
            f.write(f"  Chinese ratio: {analysis['chinese_ratio']:.3f}\n")
            f.write(f"  Latin character count: {analysis['latin_char_count']}\n")
            f.write(f"  Fulltext length: {analysis['fulltext_length']:,} characters\n")
            f.write(f"  English words found: {analysis['word_analysis']['total_words']}\n")
            f.write(f"  Unique words: {analysis['word_analysis']['unique_words']}\n")
            f.write(f"  Fulltext sample: {analysis['fulltext_sample']}\n")
            
            # Show extracted words
            words = analysis['word_analysis']['word_list']
            if words:
                f.write(f"  English words: {', '.join(words)}\n")
            
            # Show extraction samples
            eng_segments = analysis['word_analysis'].get('english_segments', {})
            if eng_segments.get('latin_sequences'):
                f.write(f"  Latin sequences found: {', '.join(eng_segments['latin_sequences'][:3])}\n")
            
            f.write("\n")
    
    # 3. Complete Word Lists
    all_words_file = output_dir / 'complete_english_word_list.txt'
    with open(all_words_file, 'w', encoding='utf-8') as f:
        f.write("COMPLETE ENGLISH WORD LIST (All Occurrences)\n")
        f.write("=" * 50 + "\n\n")
        
        all_words = []
        for analysis in results['record_analyses'].values():
            all_words.extend(analysis['word_analysis']['word_list'])
        
        for i, word in enumerate(all_words, 1):
            f.write(f"{i:4d}. {word}\n")
    
    # 4. Unique Words with Frequencies
    unique_file = output_dir / 'unique_english_words_frequencies.txt'
    with open(unique_file, 'w', encoding='utf-8') as f:
        f.write("UNIQUE ENGLISH WORDS WITH FREQUENCIES\n")
        f.write("=" * 50 + "\n\n")
        
        word_stats = results['word_statistics']
        sorted_words = sorted(word_stats['all_word_frequencies'].items(), 
                            key=lambda x: (-x[1], x[0]))
        
        f.write(f"Total unique words: {len(sorted_words)}\n")
        f.write(f"Total word occurrences: {sum(word_stats['all_word_frequencies'].values())}\n\n")
        
        for i, (word, freq) in enumerate(sorted_words, 1):
            f.write(f"{i:4d}. {word:<25} : {freq:3d}\n")
    
    # 5. Machine-readable JSON
    json_file = output_dir / 'english_word_analysis_complete.json'
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    return summary_file, detailed_file, all_words_file, unique_file, json_file

def main():
    parser = argparse.ArgumentParser(description='Improved English word count analysis for LCLMA data')
    parser.add_argument('--multilingual', 
                       default='/home/jason/MyCrawler/multilingual_analysis_report/multilingual_detailed_analysis.json',
                       help='Path to multilingual_detailed_analysis.json file')
    parser.add_argument('--lclma-json', 
                       default='/home/jason/MyCrawler/lclma_metadata/json',
                       help='Directory containing LCLMA JSON files')
    parser.add_argument('--output', 
                       default='/home/jason/MyCrawler/multilingual_analysis_report/english_word_analysis_improved',
                       help='Output directory for analysis results')
    
    args = parser.parse_args()
    
    # Perform improved analysis
    print("Starting LCLMA English Word Count Analysis (Improved Version)...")
    print("=" * 70)
    
    results = analyze_english_words_improved(args.multilingual, args.lclma_json)
    
    # Generate reports
    print(f"\nGenerating comprehensive reports in: {args.output}")
    report_files = generate_improved_report(results, args.output)
    
    # Print executive summary to console
    print("\n" + "=" * 70)
    print("🎯 LCLMA ENGLISH WORD COUNT ANALYSIS - FINAL RESULTS")
    print("=" * 70)
    
    proc_summary = results['processing_summary']
    word_stats = results['word_statistics']
    
    print(f"Records with Latin characters: {proc_summary['total_records_with_latin']}")
    print(f"Records successfully processed: {proc_summary['records_processed']}")
    print(f"Records with English words: {proc_summary['records_with_english_words']}")
    print(f"Processing success rate: {proc_summary['processing_success_rate']:.1f}%")
    print()
    print(f"🎯 TOTAL ENGLISH WORDS: {word_stats['total_english_words']}")
    print(f"Total unique English words: {word_stats['total_unique_english_words']}")
    print(f"Average words per record: {word_stats['average_words_per_record']:.1f}")
    print()
    print("Top 15 most common English words:")
    for i, (word, count) in enumerate(list(word_stats['most_common_words'].items())[:15], 1):
        print(f"{i:2d}. {word:<20} : {count:3d}")
    print()
    print("Generated analysis files:")
    for file_path in report_files:
        print(f"  📄 {file_path.name}")
    print()
    print("✅ Analysis complete! Use the TOTAL ENGLISH WORDS figure for your chart.")

if __name__ == '__main__':
    main()