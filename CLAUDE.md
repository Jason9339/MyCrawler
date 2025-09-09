# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

MyCrawler is a collection of web scraping tools focused on crawling and downloading digital content from various sources. The main components handle:

1. **Texture/Image Crawling** - Web scraping for old book textures and background images
2. **Digital Library Scraping** - Automated extraction of metadata and images from NCCU's digital library (ContentDM)
3. **Data Processing** - Text normalization and metadata analysis utilities

## Key Commands

### Running the Main Crawlers

```bash
# Texture crawler for background images (respects robots.txt)
python3 texture_crawler.py --seeds "https://commons.wikimedia.org/wiki/Category:Paper_textures" --out downloads/background --max-count 120

# NCCU digital library crawler (full metadata extraction)
python3 crawler_metadata.py

# NCCU single item crawler (for specific URLs)
python3 single_crawler.py <URL>

# Basic NCCU crawler (image downloading)
python3 crawler.py

# Text processing for LCLMA metadata
python3 scripts/clean_lclma_fulltext.py --input lclma_metadata/json --output lclma_metadata_clean/json

# Statistics analysis
python3 stats_lclma.py --dir lclma_metadata/json

# Character frequency analysis (fulltext content)
python3 analyze_fulltext_characters.py --input lclma_metadata/json --output fulltext_analysis

# Multilingual content detection
python3 multilingual_analysis.py --input lclma_metadata/json --output multilingual_analysis

# TCSynth dataset character analysis
python3 analyze_tcsynth_characters.py --input TCSynth/unique_labels.txt --output TCSynth

# Generate pure character lists (without Unicode codes and frequencies)
python3 extract_pure_characters.py --analysis-dir fulltext_analysis
python3 extract_pure_characters.py --analysis-dir TCSynth

# Compare character sets between datasets
python3 compare_character_sets.py --set1 fulltext_analysis/characters_unicode_only.txt --set2 TCSynth/characters_unicode_only.txt --output character_comparison

# OCR training data preparation (optimal configuration - recommended)
python3 simple_correct_train_test_split.py --train-size 350 --output optimal_train_test_split

# Test set unique character distribution analysis
python3 analyze_test_unique_chars.py --output test_unique_chars_analysis

# Other OCR split configurations
python3 simple_correct_train_test_split.py --train-size 300 --output balanced_train_test_split  # Balanced option
python3 simple_correct_train_test_split.py --train-size 400 --output high_coverage_train_test_split  # High coverage option

# Legacy OCR preparation (incorrect split logic)
python3 create_ocr_labels.py --lclma-dir lclma_metadata/json --tcsynth-file TCSynth/unique_labels.txt --output ocr_dataset

# LCLMA Statistics and Relationship Analysis (NEW)
python3 analyze_lclma_pages_statistics.py  # Comprehensive pages/records statistics
python3 analyze_pages_compound_relationship.py  # Pages vs compound_item_count analysis
python3 calculate_page_counts.py  # Problematic records page count calculation

# Multilingual Analysis Visualization and Reports (NEW)
python3 multilingual_analysis_report/create_visualization_charts.py  # Generate visualization charts
python3 multilingual_analysis_report/create_visualization_charts_english.py  # English-focused charts
python3 multilingual_analysis_report/analyze_english_words.py  # Basic English word analysis
python3 multilingual_analysis_report/analyze_english_words_improved.py  # Enhanced English word analysis
```

### Dependencies

This project requires:
- `selenium` (with Chrome WebDriver)
- `requests`
- `beautifulsoup4`
- `urllib` (robotparser)

Install with: `pip install selenium requests beautifulsoup4`

## Architecture

### Core Crawler Components

- **texture_crawler.py** - General-purpose web image crawler with robots.txt compliance
- **crawler_metadata.py** - Comprehensive ContentDM scraper that extracts both metadata and handles compound objects  
- **single_crawler.py** - Single-URL processor for ContentDM items
- **crawler.py** - Basic ContentDM image downloader

### ContentDM Scraping Logic

The ContentDM crawlers implement a three-pass approach for compound objects:

1. **First Pass** - Count total images and collect URL IDs
2. **Second Pass** - Navigate back to first image
3. **Third Pass** - Process each image (download or extract metadata)

Critical ID calculation: `first_info_id = current_image_id - compound_item_count`

### Data Processing

- **scripts/clean_lclma_fulltext.py** - Text normalization (removes formatting brackets, spaces)
- **stats_lclma.py** - Metadata analysis and statistics generation

### Text Analysis Tools

- **analyze_fulltext_characters.py** - Character frequency analysis with variant character extraction
  - Extracts variant character pairs from "異體字〔標準字〕" patterns
  - Generates frequency-sorted and Unicode-sorted character lists
  - Filters out punctuation mappings and OCR errors
  - Output: 5,210 unique characters, 269 variant pairs from 726 records

- **multilingual_analysis.py** - Multilingual content detection
  - Identifies records containing meaningful non-Chinese language characters
  - Excludes control characters, spaces, and technical symbols
  - Supports Latin, Japanese (Hiragana/Katakana), Korean, Greek, Cyrillic, Arabic scripts
  - Results: 188 records (25.90%) contain multilingual content, primarily Latin characters

- **analyze_tcsynth_characters.py** - TCSynth dataset character analysis
  - Analyzes character frequency from TCSynth unique_labels.txt (1,076,782 lines)
  - Processes 4,708,189 total characters, 12,109 unique characters
  - Generates frequency-sorted and Unicode-sorted character lists
  - Output includes pure character lists for comparison analysis

- **extract_pure_characters.py** - Pure character list generator
  - Extracts clean character lists from existing analysis results
  - Supports both LCLMA and TCSynth data formats
  - Generates frequency-sorted and Unicode-sorted pure character files
  - Filters out control characters and metadata

- **compare_character_sets.py** - Character set comparison tool
  - Compares two character datasets and identifies unique/shared characters
  - Generates detailed statistical analysis and coverage reports
  - Creates separate files for characters unique to each dataset
  - Analysis results: LCLMA (5,210 chars), TCSynth (12,109 chars), Common (4,897 chars)

### LCLMA Statistics and Relationship Analysis Tools (NEW - 2025-09-08)

- **analyze_lclma_pages_statistics.py** - Comprehensive LCLMA pages and records statistics
  - Analyzes all JSON files to provide complete statistics about records and pages distribution
  - Calculates total records (727), total pages (2,149), and average pages per record (2.95)
  - Provides distribution analysis: single-page vs multi-page records breakdown
  - Identifies top records with most pages and generates detailed statistical reports
  - Outputs: lclma_pages_statistics_report.txt and lclma_pages_statistics_report_data.json

- **analyze_pages_compound_relationship.py** - Pages vs compound_item_count relationship analysis
  - Analyzes discrepancies between page count and compound_item_count fields
  - Identifies mismatched records and categorizes discrepancy patterns
  - Results: 627 perfect matches (86.2%), 100 mismatched records (13.8%)
  - Provides insights for multilingual analysis methodology (page-based vs record-based)
  - Output: pages_compound_relationship_analysis.json

- **calculate_page_counts.py** - Problematic records page count calculator
  - Analyzes the 5 problematic records with Chinese ratio < 80%
  - Calculates page counts for both problematic and good records
  - Results: 5 problematic records (25 pages, 1.16%), 722 good records (2,124 pages, 98.84%)
  - Demonstrates high data quality with 99.31% of records having ≥80% Chinese content
  - Output documented in page_count_summary.md

### Multilingual Analysis Visualization Tools (NEW - 2025-09-08)

- **create_visualization_charts.py** - Comprehensive multilingual analysis visualization
  - Generates statistical charts for multilingual content distribution
  - Creates Chinese ratio histograms, character distribution charts, and summary dashboards
  - Produces publication-ready PNG visualizations for research presentation
  - Charts: chinese_ratio_histogram.png, character_distribution_chart.png, summary_dashboard.png

- **create_visualization_charts_english.py** - English-focused visualization charts
  - Specialized visualization for English/Latin content analysis
  - Generates multilingual distribution charts and page analysis visualizations
  - Output: multilingual_distribution_chart.png, page_analysis_chart.png

- **analyze_english_words.py** - Basic English word counting analysis
  - Performs English word extraction and counting from multilingual records
  - Uses basic regex patterns to identify English words in Latin character records
  - Provides word frequency analysis for English content detection

- **analyze_english_words_improved.py** - Enhanced English word analysis
  - Advanced English word counting with improved accuracy
  - Accesses original fulltext content for precise word boundary detection
  - Cross-references with multilingual analysis data for comprehensive word counting
  - Generates detailed English word statistics and frequency distributions

### OCR Training Data Tools

- **simple_correct_train_test_split.py** - Optimized OCR training dataset preparation
  - Implements correct split logic: last N records for training, earlier records for testing
  - **Optimal configuration (train-size 350)**: 80.5% coverage with balanced 350:376 train/test split
  - Coverage test results (see `coverage_test_results.md` for full analysis):
    - 50 records: 34.1% coverage (insufficient)
    - 150 records: 66.2% coverage (acceptable)
    - 300 records: 74.2% coverage (good)
    - **350 records: 80.5% coverage (optimal balance)** 🎯
    - 400 records: 84.6% coverage (high but imbalanced)
  - Combines training text characters with TCSynth unique characters (7,212) for complete charset
  - Generates clean text labels, character analysis, and comprehensive split reports

- **analyze_test_unique_chars.py** - Test set unique character distribution analysis
  - Analyzes which characters appear only in test set but not in training set
  - Maps each unique character to specific rec IDs where they appear
  - Identifies problematic records that contain many unique characters
  - Current analysis results: 944 unique characters distributed across 194 recs (51.6% of test set)
  - Key findings: rec 3 (131 unique chars), rec 184 (115 unique chars), rec 157 (81 unique chars)
  - Generates comprehensive reports for character coverage optimization

- **create_ocr_labels.py** - Legacy OCR dataset preparation (incorrect split logic)
  - Extracts all fulltext content from LCLMA metadata for OCR training labels
  - Uses flawed approach that doesn't follow the correct train/test split requirements
  - Kept for reference but not recommended for actual use

### Output Structure

```
downloads/            # Downloaded images (texture_crawler.py)
lclma_metadata/       # Raw scraped metadata
├── json/            # Individual record JSON files
└── metadata.csv     # Consolidated CSV export
lclma_metadata_clean/ # Processed/cleaned metadata
fulltext_analysis/    # LCLMA character frequency analysis results
├── all_characters.txt                  # Frequency-sorted character list
├── all_characters_by_unicode.txt       # Unicode-sorted character list  
├── variant_characters.txt              # Extracted variant character pairs
├── detailed_character_analysis.json    # Complete analysis with stats
├── characters_frequency_only.txt       # Pure characters (frequency-sorted)
└── characters_unicode_only.txt         # Pure characters (Unicode-sorted)
TCSynth/              # TCSynth dataset analysis results
├── unique_labels.txt                   # Original dataset (1,076,782 lines)
├── all_characters.txt                  # Frequency-sorted character list
├── all_characters_by_unicode.txt       # Unicode-sorted character list
├── detailed_character_analysis.json    # Complete analysis with stats
├── characters_frequency_only.txt       # Pure characters (frequency-sorted)
└── characters_unicode_only.txt         # Pure characters (Unicode-sorted)
multilingual_analysis/  # Multilingual content detection results
├── multilingual_record_ids.txt         # Records with non-Chinese content
├── records_by_chinese_ratio.txt        # Sorted by Chinese text percentage
├── multilingual_summary.txt            # Analysis statistics
└── multilingual_detailed_analysis.json # Complete multilingual analysis
character_comparison/    # Character set comparison results
├── character_comparison_report.txt     # Statistical comparison report
├── only_in_fulltext_analysis.txt       # Characters unique to LCLMA (313 chars)
├── only_in_TCSynth.txt                 # Characters unique to TCSynth (7,212 chars)
└── common_characters.txt               # Shared characters (4,897 chars)
optimal_train_test_split/    # Optimal OCR training dataset (train-size 350, 80.5% coverage)
├── simple_correct_train_charset.txt    # Complete training character set (11,467 chars)
├── simple_correct_train_labels.txt     # Training text labels (349 valid records from rec 418-767)
├── simple_correct_test_labels.txt      # Test text labels (376 records from rec 1-417)
├── simple_character_analysis.txt       # Character coverage analysis and unique character lists
└── simple_correct_split_report.txt     # Complete split statistics and methodology
test_unique_chars_analysis/      # Test set unique character distribution analysis
├── test_unique_chars_by_char.txt       # Each unique character → which recs contain it
├── test_unique_chars_by_rec.txt        # Each rec → which unique characters it contains
├── test_unique_chars_summary.txt       # Statistical summary and top problematic recs
└── test_unique_chars_mapping.json      # Detailed mapping data (machine-readable)
multilingual_analysis_report/    # Multilingual analysis visualizations and reports (NEW)
├── chinese_ratio_histogram.png         # Chinese text ratio distribution chart
├── character_distribution_chart.png    # Character distribution visualization
├── multilingual_distribution_chart.png # Multilingual content distribution
├── page_analysis_chart.png            # Page-based analysis visualization
├── summary_dashboard.png              # Comprehensive analysis dashboard
├── create_visualization_charts.py     # Chart generation script
├── create_visualization_charts_english.py # English-focused charts
├── analyze_english_words.py           # Basic English word analysis
├── analyze_english_words_improved.py  # Enhanced English word analysis
├── english_word_analysis/             # Basic English analysis results
├── english_word_analysis_improved/    # Enhanced English analysis results
├── lclma_pages_statistics_report.txt  # Comprehensive statistics report
├── lclma_pages_statistics_report_data.json # Machine-readable statistics
├── multilingual_detailed_analysis.json # Complete multilingual analysis data
├── multilingual_record_ids.txt        # Records with non-Chinese content
├── multilingual_summary.txt           # Analysis summary
├── page_count_summary.md              # Page count analysis summary
├── records_by_chinese_ratio.txt       # Records sorted by Chinese ratio
└── 完整多語言分析報告.md               # Chinese language analysis report
coverage_test_results.md         # Coverage rate analysis table (50-450 train sizes tested)
page_count_summary.md           # Problematic records page count analysis (NEW)
pages_compound_relationship_analysis.json # Pages vs compound relationship data (NEW)
lclma_pages_statistics_report.txt # Comprehensive LCLMA statistics report (NEW)
lclma_pages_statistics_report_data.json # Machine-readable statistics data (NEW)
analyze_test_unique_chars.py     # Script for analyzing test set unique character distribution
```

## OCR Training Data Optimization

### Coverage Rate Testing (2025-09-07)

Comprehensive testing was conducted to find the optimal train/test split that balances:
- High character coverage rate (training set covering test set characters)
- Reasonable train/test data balance
- Sufficient test data for reliable evaluation

**Key findings:**
- **Train-size 350 identified as optimal configuration**
- Achieves 80.5% coverage with balanced 350:376 train/test split
- Covers 957 unique test characters, leaving only 957 uncovered
- Performance plateau observed beyond 400 train records (diminishing returns)

**Testing methodology:**
- Tested train sizes: 50, 100, 150, 200, 250, 300, 350, 400, 450
- Split strategy: Last N records for training, earlier records for testing
- Coverage calculation: (train_chars ∩ test_chars) / test_chars × 100%
- Full results documented in `coverage_test_results.md`

**Implementation impact:**
- Original 50-record split: 34.1% coverage (inadequate)
- Optimized 350-record split: 80.5% coverage (excellent)
- **2.36x improvement in character coverage**

### Test Set Unique Character Analysis (2025-09-07)

**Character distribution analysis conducted to identify coverage gaps:**
- **944 unique characters** found only in test set (not in training set)
- Distributed across **194 out of 376 test records** (51.6% of test set affected)
- **Top problematic records requiring attention:**
  - rec 3: 131 unique characters (highest concentration)
  - rec 184: 115 unique characters
  - rec 157: 81 unique characters
  - rec 156: 62 unique characters
  - rec 30: 54 unique characters

**Most frequently occurring unique characters:**
- '黻' (U+9EFB): appears in 12 different recs
- '膀' (U+8180): appears in 12 different recs  
- '冤' (U+51A4): appears in 11 different recs

**Coverage optimization insights:**
- Adding rec 3 and rec 184 to training set would significantly improve coverage
- Alternative: increase train-size to 400+ to include more early records
- Current 80.5% coverage represents good balance but room for targeted improvement exists

## LCLMA Statistical Analysis Updates (2025-09-08)

### Comprehensive Dataset Statistics

Recent analysis has provided detailed insights into the LCLMA dataset structure:

**Record and Page Distribution:**
- **Total records**: 727 (individual documents)
- **Total pages**: 2,149 (individual page images)
- **Average pages per record**: 2.95
- **Single-page records**: 482 (66.3%)
- **Multi-page records**: 245 (33.7%)

**Data Quality Assessment:**
- **Perfect page/compound matches**: 627 records (86.2%)
- **Mismatched records**: 100 records (13.8%) - discrepancies between page count and compound_item_count
- **Problematic records** (Chinese ratio < 80%): 5 records (0.69%), 25 pages (1.16%)
- **Good records** (Chinese ratio ≥ 80%): 722 records (99.31%), 2,124 pages (98.84%)

**Key Insights:**
1. **High Data Quality**: 99.31% of records contain high-quality Chinese text (≥80% ratio)
2. **Page-based vs Record-based Analysis**: The 2,149 pages provide more granular analysis opportunities than 727 records
3. **Compound Object Consistency**: Most records have consistent page counts, with only 13.8% showing discrepancies
4. **Multilingual Content**: 188 records (25.90%) contain meaningful non-Chinese characters, primarily Latin

### Visualization and Reporting Enhancements

New visualization tools provide comprehensive charts and reports:
- **Statistical dashboards** for publication-ready research presentation
- **Chinese ratio distribution** histograms showing content quality
- **Multilingual content analysis** with script-type breakdowns
- **English word frequency** analysis for Latin character content
- **Page distribution** charts for structural analysis

## Development Notes

- All crawlers use Selenium with Chrome WebDriver
- Rate limiting and polite crawling practices are implemented
- ContentDM crawlers handle complex navigation patterns and fullscreen modes
- Text processing handles Chinese characters and Unicode normalization
- Large datasets: lclma_metadata contains 727 JSON records (726 with fulltext)
- TCSynth dataset contains 1,076,782 lines with 4,708,189 total characters
- Text analysis tools process Unicode character ranges and Chinese historical text variants
- Analysis excludes technical characters (control chars, spaces) focusing on meaningful content
- Character comparison reveals LCLMA (93.99% coverage in TCSynth) vs TCSynth (40.44% coverage in LCLMA)
- LCLMA unique characters (313) primarily include Latin letters, numbers, punctuation
- TCSynth unique characters (7,212) contain rare Chinese characters and historical variants

## Browser Setup

Crawlers require Chrome WebDriver. The scripts initialize Chrome with:
- Disabled GPU acceleration
- Custom user agent
- 1920x1080 window size
- Insecure certificate acceptance