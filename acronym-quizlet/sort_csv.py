#!/usr/bin/env python3
"""
CSV Sorter by Username

This script sorts a CSV file by the username column.
"""

import csv
import sys
import argparse


def sort_csv_by_username(input_file: str, output_file: str = None) -> None:
    """
    Sort a CSV file by username column.
    
    Args:
        input_file: Path to the input CSV file
        output_file: Path to the output CSV file (optional, defaults to input_file)
    """
    if output_file is None:
        output_file = input_file
    
    # Read the CSV file
    rows = []
    with open(input_file, 'r', newline='', encoding='utf-8') as csvfile:
        reader = csv.reader(csvfile)
        rows = list(reader)
    
    if not rows:
        print("Error: CSV file is empty")
        return
    
    # Separate header from data
    header = rows[0]
    data_rows = rows[1:]
    
    # Find the username column index
    try:
        username_index = header.index('username')
    except ValueError:
        print("Error: 'username' column not found in CSV file")
        return
    
    # Sort by username (case-insensitive)
    sorted_data = sorted(data_rows, key=lambda row: row[username_index].lower() if len(row) > username_index else '')
    
    # Write the sorted data back to CSV
    with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(header)  # Write header first
        writer.writerows(sorted_data)  # Write sorted data
    
    print(f"CSV file sorted by username and saved to: {output_file}")
    print(f"Total rows sorted: {len(sorted_data)}")


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description='Sort CSV file by username')
    parser.add_argument('input_file', help='Input CSV file to sort')
    parser.add_argument('-o', '--output', help='Output CSV file (default: overwrites input file)')
    
    args = parser.parse_args()
    
    try:
        sort_csv_by_username(args.input_file, args.output)
    except FileNotFoundError:
        print(f"Error: File '{args.input_file}' not found.")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
