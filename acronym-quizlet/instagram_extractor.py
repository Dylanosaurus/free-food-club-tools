#!/usr/bin/env python3
"""
Instagram Username and Name Extractor

This program extracts Instagram usernames and names from HTML content
and generates a CSV file with the extracted data.

Usage: python instagram_extractor.py [input_file] [output_file]
"""

import re
import csv
import sys
import argparse
from typing import List, Tuple, Optional


def extract_instagram_data(html_content: str) -> List[Tuple[str, str]]:
    """
    Extract Instagram usernames and names from HTML content.
    
    Args:
        html_content: The HTML content as a string
        
    Returns:
        List of tuples containing (username, name) pairs
    """
    # Pattern for usernames: between specific span class and "<"
    username_pattern = r'<span class="_ap3a _aaco _aacw _aacx _aad7 _aade" dir="auto">([^<]+)<'
    
    # Pattern for names: between specific span class and "<"
    name_pattern = r'<span class="x1lliihq x1plvlek xryxfnj x1n2onr6 xyejjpt x15dsfln x193iq5w xeuugli x1fj9vlw x13faqbe x1vvkbs x1s928wv xhkezso x1gmr53x x1cpjm7i x1fgarty x1943h6x x1i0vuye xvs91rp xo1l8bm x1roi4f4 x10wh9bi xpm28yp x8viiok x1o7cslx" dir="auto"[^>]*><span class="x1lliihq x193iq5w x6ikm8r x10wlt62 xlyipyv xuxw1ft">([^<]+)<'
    
    # Find all usernames
    usernames = re.findall(username_pattern, html_content)
    
    # Find all names
    names = re.findall(name_pattern, html_content)
    
    print(f"Found {len(usernames)} usernames and {len(names)} names")
    
    # Create pairs - some usernames might not have corresponding names
    data_pairs = []
    
    # If we have the same number of usernames and names, pair them directly
    if len(usernames) == len(names):
        for username, name in zip(usernames, names):
            data_pairs.append((username.strip(), name.strip()))
    else:
        # If counts don't match, we need to be more careful
        # Try to find usernames and their corresponding names by proximity
        username_matches = list(re.finditer(username_pattern, html_content))
        name_matches = list(re.finditer(name_pattern, html_content))
        
        # Create a mapping based on position in the HTML
        for username_match in username_matches:
            username = username_match.group(1).strip()
            username_pos = username_match.end()
            
            # Find the closest name after this username
            closest_name = None
            min_distance = float('inf')
            
            for name_match in name_matches:
                name_pos = name_match.start()
                if name_pos > username_pos:  # Name should come after username
                    distance = name_pos - username_pos
                    if distance < min_distance:
                        min_distance = distance
                        closest_name = name_match.group(1).strip()
            
            # Only pair if the name is reasonably close (within 1000 characters)
            if closest_name and min_distance < 1000:
                data_pairs.append((username, closest_name))
            else:
                data_pairs.append((username, ""))  # Username without name
    
    return data_pairs


def save_to_csv(data_pairs: List[Tuple[str, str]], output_file: str) -> None:
    """
    Save the extracted data to a CSV file.
    
    Args:
        data_pairs: List of (username, name) tuples
        output_file: Path to the output CSV file
    """
    with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        
        # Write header
        writer.writerow(['username', 'name'])
        
        # Write data
        for username, name in data_pairs:
            writer.writerow([username, name])
    
    print(f"Data saved to {output_file}")


def main():
    """Main function to run the Instagram data extractor."""
    parser = argparse.ArgumentParser(description='Extract Instagram usernames and names from HTML')
    parser.add_argument('input_file', nargs='?', default='Studentgroups.html',
                       help='Input HTML file (default: Studentgroups.html)')
    parser.add_argument('output_file', nargs='?', default='instagram_data_extracted.csv',
                       help='Output CSV file (default: instagram_data_extracted.csv)')
    
    args = parser.parse_args()
    
    try:
        # Read the HTML file
        print(f"Reading HTML file: {args.input_file}")
        with open(args.input_file, 'r', encoding='utf-8') as file:
            html_content = file.read()
        
        # Extract data
        print("Extracting Instagram data...")
        data_pairs = extract_instagram_data(html_content)
        
        if not data_pairs:
            print("No Instagram data found in the HTML file.")
            return
        
        # Save to CSV
        save_to_csv(data_pairs, args.output_file)
        
        print(f"Successfully extracted {len(data_pairs)} Instagram accounts")
        
        # Show a few examples
        print("\nFirst 5 extracted entries:")
        for i, (username, name) in enumerate(data_pairs[:5]):
            print(f"{i+1}. {username}, {name}")
        
    except FileNotFoundError:
        print(f"Error: File '{args.input_file}' not found.")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()

