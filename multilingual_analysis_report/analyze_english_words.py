#!/usr/bin/env python3
"""
LCLMA English Word Count Analysis

This script analyzes the multilingual analysis data to provide precise English word counts.
It extracts Latin characters from each record, reconstructs text, and performs accurate word counting.
"""

import json
import re
import argparse
from collections import Counter
from pathlib import Path

def extract_latin_chars(meaningful_chars):
    """
    Extract Latin characters from the meaningful_non_chinese_chars array.
    
    Args:
        meaningful_chars: List of character objects with char, unicode, script_type
    
    Returns:
        List of Latin characters in order
    """
    latin_chars = []
    for char_obj in meaningful_chars:
        if char_obj.get('script_type') == 'Latin':
            latin_chars.append(char_obj['char'])
    return latin_chars

def reconstruct_text(latin_chars):
    """
    Reconstruct text from Latin characters.
    
    Args:
        latin_chars: List of Latin characters
    
    Returns:
        Reconstructed text string
    """
    return ''.join(latin_chars)

def count_english_words(text):
    """
    Count English words in the given text using multiple approaches for accuracy.
    
    Args:
        text: Input text string
    
    Returns:
        Dictionary with different counting methods and results
    """
    if not text or not text.strip():
        return {
            'total_words': 0,
            'unique_words': 0,
            'word_list': [],
            'word_frequencies': {},
            'methods': {}
        }
    
    # Method 1: Simple whitespace split (most basic)
    words_whitespace = text.split()
    
    # Method 2: Regex word extraction (letters only, case insensitive)
    words_regex = re.findall(r'[a-zA-Z]+', text)
    
    # Method 3: Regex with minimum length (2+ characters to filter noise)
    words_regex_min2 = re.findall(r'[a-zA-Z]{2,}', text)
    
    # Method 4: More sophisticated - alphanumeric but starting with letter
    words_sophisticated = re.findall(r'[a-zA-Z][a-zA-Z0-9]*', text)
    
    # Choose the most appropriate method (regex with min 2 chars for English words)
    final_words = [word.lower() for word in words_regex_min2 if word.isalpha()]
    
    # Calculate statistics
    word_frequencies = Counter(final_words)
    
    return {
        'total_words': len(final_words),
        'unique_words': len(word_frequencies),
        'word_list': final_words,
        'word_frequencies': dict(word_frequencies),
        'methods': {
            'whitespace_split': len(words_whitespace),
            'regex_all_letters': len(words_regex),
            'regex_min2_chars': len(words_regex_min2),
            'sophisticated': len(words_sophisticated),
            'final_method': len(final_words)
        },
        'raw_text': text[:200] + '...' if len(text) > 200 else text  # Sample for verification
    }

def analyze_multilingual_data(json_file_path):
    """
    Analyze the multilingual detailed analysis JSON file for English word counts.
    
    Args:
        json_file_path: Path to the multilingual_detailed_analysis.json file
    
    Returns:
        Dictionary with comprehensive analysis results
    """
    print(f"Loading multilingual analysis data from: {json_file_path}")
    
    with open(json_file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    multilingual_records = data.get('multilingual_records', {})
    print(f"Found {len(multilingual_records)} multilingual records")
    
    # Analysis results
    record_analyses = {}
    total_english_words = 0
    total_unique_words = set()
    all_word_frequencies = Counter()
    records_with_english = 0
    
    # Process each record
    for rec_id, record in multilingual_records.items():
        meaningful_chars = record.get('meaningful_non_chinese_chars', [])
        
        # Extract Latin characters
        latin_chars = extract_latin_chars(meaningful_chars)
        
        if latin_chars:
            # Reconstruct text and count words
            text = reconstruct_text(latin_chars)
            word_analysis = count_english_words(text)
            
            if word_analysis['total_words'] > 0:
                records_with_english += 1
                total_english_words += word_analysis['total_words']
                total_unique_words.update(word_analysis['word_list'])
                all_word_frequencies.update(word_analysis['word_frequencies'])
                
                record_analyses[rec_id] = {
                    'rec_id': rec_id,
                    'json_file': record.get('json_file', ''),
                    'chinese_ratio': record.get('chinese_ratio', 0),
                    'latin_char_count': len(latin_chars),
                    'reconstructed_text': text,
                    'word_analysis': word_analysis
                }
    
    # Compile final results
    results = {
        'summary': {
            'total_multilingual_records': len(multilingual_records),
            'records_with_english_words': records_with_english,
            'total_english_words': total_english_words,
            'total_unique_english_words': len(total_unique_words),
            'average_words_per_record': total_english_words / records_with_english if records_with_english > 0 else 0
        },
        'word_statistics': {
            'most_common_words': dict(all_word_frequencies.most_common(20)),
            'word_length_distribution': {},
            'all_word_frequencies': dict(all_word_frequencies)
        },
        'record_analyses': record_analyses
    }
    
    # Calculate word length distribution
    word_lengths = [len(word) for word in total_unique_words]
    length_counter = Counter(word_lengths)
    results['word_statistics']['word_length_distribution'] = dict(sorted(length_counter.items()))
    
    return results

def generate_report(results, output_dir):
    """
    Generate comprehensive analysis report files.
    
    Args:
        results: Analysis results dictionary
        output_dir: Output directory path
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)
    
    # 1. Summary report
    summary_file = output_dir / 'english_word_count_summary.txt'
    with open(summary_file, 'w', encoding='utf-8') as f:
        f.write("LCLMA English Word Count Analysis Summary\n")
        f.write("=" * 50 + "\n\n")
        
        summary = results['summary']
        f.write(f"Total multilingual records analyzed: {summary['total_multilingual_records']}\n")
        f.write(f"Records containing English words: {summary['records_with_english_words']}\n")
        f.write(f"Percentage with English: {summary['records_with_english_words']/summary['total_multilingual_records']*100:.1f}%\n\n")
        
        f.write(f"TOTAL ENGLISH WORDS: {summary['total_english_words']}\n")
        f.write(f"Total unique English words: {summary['total_unique_english_words']}\n")
        f.write(f"Average words per record: {summary['average_words_per_record']:.1f}\n\n")
        
        f.write("Most common English words:\n")
        for word, count in results['word_statistics']['most_common_words'].items():
            f.write(f"  {word}: {count}\n")
        
        f.write("\nWord length distribution:\n")
        for length, count in results['word_statistics']['word_length_distribution'].items():
            f.write(f"  {length} letters: {count} unique words\n")
    
    # 2. Detailed record analysis
    detailed_file = output_dir / 'english_word_detailed_analysis.txt'
    with open(detailed_file, 'w', encoding='utf-8') as f:
        f.write("LCLMA English Word Detailed Analysis\n")
        f.write("=" * 50 + "\n\n")
        
        for rec_id, analysis in sorted(results['record_analyses'].items(), 
                                     key=lambda x: x[1]['word_analysis']['total_words'], reverse=True):
            f.write(f"Record {rec_id} ({analysis['json_file']}):\n")
            f.write(f"  Chinese ratio: {analysis['chinese_ratio']:.3f}\n")
            f.write(f"  Latin characters: {analysis['latin_char_count']}\n")
            f.write(f"  English words: {analysis['word_analysis']['total_words']}\n")
            f.write(f"  Unique words: {analysis['word_analysis']['unique_words']}\n")
            f.write(f"  Reconstructed text: {analysis['reconstructed_text'][:100]}{'...' if len(analysis['reconstructed_text']) > 100 else ''}\n")
            f.write(f"  Word list: {', '.join(analysis['word_analysis']['word_list'])}\n")
            f.write("\n")
    
    # 3. Complete word list
    wordlist_file = output_dir / 'all_english_words.txt'
    all_words = []
    for analysis in results['record_analyses'].values():
        all_words.extend(analysis['word_analysis']['word_list'])
    
    with open(wordlist_file, 'w', encoding='utf-8') as f:
        f.write("Complete English Word List (All Occurrences)\n")
        f.write("=" * 50 + "\n\n")
        for word in all_words:
            f.write(f"{word}\n")
    
    # 4. Unique word list with frequencies
    unique_wordlist_file = output_dir / 'unique_english_words_with_frequencies.txt'
    with open(unique_wordlist_file, 'w', encoding='utf-8') as f:
        f.write("Unique English Words with Frequencies\n")
        f.write("=" * 50 + "\n\n")
        for word, freq in sorted(results['word_statistics']['all_word_frequencies'].items(), 
                               key=lambda x: (-x[1], x[0])):
            f.write(f"{word}: {freq}\n")
    
    # 5. JSON output for further processing
    json_file = output_dir / 'english_word_analysis_complete.json'
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    return summary_file, detailed_file, wordlist_file, unique_wordlist_file, json_file

def main():
    parser = argparse.ArgumentParser(description='Analyze English word counts in LCLMA multilingual data')
    parser.add_argument('--input', default='/home/jason/MyCrawler/multilingual_analysis_report/multilingual_detailed_analysis.json',
                       help='Path to multilingual_detailed_analysis.json file')
    parser.add_argument('--output', default='/home/jason/MyCrawler/multilingual_analysis_report/english_word_analysis',
                       help='Output directory for analysis results')
    
    args = parser.parse_args()
    
    # Perform analysis
    print("Starting LCLMA English Word Count Analysis...")
    results = analyze_multilingual_data(args.input)
    
    # Generate reports
    print(f"\nGenerating analysis reports in: {args.output}")
    report_files = generate_report(results, args.output)
    
    # Print summary to console
    print("\n" + "=" * 60)
    print("LCLMA ENGLISH WORD COUNT ANALYSIS RESULTS")
    print("=" * 60)
    summary = results['summary']
    print(f"Total multilingual records: {summary['total_multilingual_records']}")
    print(f"Records with English words: {summary['records_with_english_words']}")
    print(f"Percentage with English: {summary['records_with_english_words']/summary['total_multilingual_records']*100:.1f}%")
    print()
    print(f"🎯 TOTAL ENGLISH WORDS: {summary['total_english_words']}")
    print(f"Total unique English words: {summary['total_unique_english_words']}")
    print(f"Average words per record: {summary['average_words_per_record']:.1f}")
    print()
    print("Top 10 most common words:")
    for i, (word, count) in enumerate(list(results['word_statistics']['most_common_words'].items())[:10], 1):
        print(f"{i:2d}. {word}: {count}")
    print()
    print("Generated files:")
    for file_path in report_files:
        print(f"  - {file_path}")
    print()
    print("Analysis complete!")

if __name__ == '__main__':
    main()