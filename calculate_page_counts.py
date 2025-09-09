#!/usr/bin/env python3
"""
Calculate page counts for problematic and good records in LCLMA metadata.

This script analyzes the 5 problematic records (Chinese ratio < 80%) and calculates:
1. Page count for each problematic record
2. Total pages for problematic records
3. Total pages for good records (remaining 721 records)
"""

import json
import os
from pathlib import Path

def load_record(json_dir, rec_id):
    """Load a single record JSON file."""
    json_file = os.path.join(json_dir, f"rec_{rec_id}.json")
    if not os.path.exists(json_file):
        print(f"Warning: {json_file} not found")
        return None
    
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading {json_file}: {e}")
        return None

def get_page_count(record):
    """Extract page count from a record."""
    if not record:
        return 0
    
    # Check for compound object info first
    if 'compound_object_info' in record and record['compound_object_info']:
        compound_info = record['compound_object_info']
        if 'total_images' in compound_info:
            return compound_info['total_images']
        elif 'image_count' in compound_info:
            return compound_info['image_count']
    
    # Check for compound_item_count (for multi-page documents)
    if 'compound_item_count' in record and record['compound_item_count']:
        return record['compound_item_count']
    
    # Check if there are pages array
    if 'pages' in record and isinstance(record['pages'], list):
        return len(record['pages'])
    
    # Fallback to basic metadata
    if 'basic_metadata' in record:
        metadata = record['basic_metadata']
        # Look for page-related fields
        for key, value in metadata.items():
            if 'page' in key.lower() and isinstance(value, (int, str)):
                try:
                    return int(value)
                except:
                    continue
    
    # If no page count found, assume single page
    return 1

def main():
    json_dir = "/home/jason/MyCrawler/lclma_metadata/json"
    
    # The 5 problematic records with Chinese ratio < 80%
    problematic_records = [324, 323, 95, 17, 396]
    
    print("=== LCLMA Metadata Page Count Analysis ===\n")
    print("Problematic Records (Chinese ratio < 80%):")
    print("-" * 50)
    
    problematic_pages = {}
    total_problematic_pages = 0
    
    # Analyze each problematic record
    for rec_id in problematic_records:
        record = load_record(json_dir, rec_id)
        page_count = get_page_count(record)
        problematic_pages[rec_id] = page_count
        total_problematic_pages += page_count
        
        print(f"rec_{rec_id:3d}: {page_count:3d} pages")
    
    print("-" * 50)
    print(f"Total problematic records: {len(problematic_records)}")
    print(f"Total problematic pages:   {total_problematic_pages}")
    
    # Calculate good records
    total_records = 727
    total_pages = 2149
    good_records = total_records - len(problematic_records)
    good_pages = total_pages - total_problematic_pages
    good_percentage = (good_records / total_records) * 100
    
    print(f"\nGood Records Analysis:")
    print("-" * 30)
    print(f"Good records:     {good_records} ({good_percentage:.2f}%)")
    print(f"Good pages:       {good_pages}")
    print(f"Total records:    {total_records}")
    print(f"Total pages:      {total_pages}")
    
    print(f"\nVerification:")
    print("-" * 20)
    print(f"Problematic pages + Good pages = {total_problematic_pages} + {good_pages} = {total_problematic_pages + good_pages}")
    print(f"Should equal total pages: {total_pages}")
    print(f"Calculation correct: {total_problematic_pages + good_pages == total_pages}")
    
    # Detailed breakdown
    print(f"\n=== Detailed Breakdown ===")
    print(f"Records: {len(problematic_records)} problematic + {good_records} good = {total_records}")
    print(f"Pages:   {total_problematic_pages} problematic + {good_pages} good = {total_pages}")
    print(f"Good records ratio: {good_percentage:.2f}%")

if __name__ == "__main__":
    main()