#!/usr/bin/env python3
"""
CSV to PDF Converter

This script converts a CSV file to a PDF document with proper formatting.
"""

import csv
import sys
import argparse
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch


def csv_to_pdf(csv_file: str, pdf_file: str = None) -> None:
    """
    Convert CSV file to PDF.
    
    Args:
        csv_file: Path to the input CSV file
        pdf_file: Path to the output PDF file (optional, defaults to csv_file with .pdf extension)
    """
    if pdf_file is None:
        pdf_file = csv_file.replace('.csv', '.pdf')
    
    # Read the CSV file
    rows = []
    with open(csv_file, 'r', newline='', encoding='utf-8') as file:
        reader = csv.reader(file)
        rows = list(reader)
    
    if not rows:
        print("Error: CSV file is empty")
        return
    
    # Create PDF document
    doc = SimpleDocTemplate(pdf_file, pagesize=letter)
    elements = []
    
    # Get styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        spaceAfter=30,
        alignment=1  # Center alignment
    )
    
    # Add title
    title = Paragraph("Instagram Organizations List", title_style)
    elements.append(title)
    elements.append(Spacer(1, 12))
    
    # Prepare table data
    table_data = []
    
    # Add header row with styling
    if rows:
        header_row = rows[0]
        table_data.append([Paragraph(cell, styles['Heading2']) for cell in header_row])
        
        # Add data rows
        for row in rows[1:]:
            # Ensure row has the same number of columns as header
            while len(row) < len(header_row):
                row.append('')
            table_data.append(row)
    
    # Create table
    table = Table(table_data, colWidths=[1.5*inch, 4*inch])
    
    # Style the table
    table_style = TableStyle([
        # Header row styling
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        
        # Data rows styling
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        
        # Alternating row colors
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
        
        # Padding
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ])
    
    table.setStyle(table_style)
    elements.append(table)
    
    # Build PDF
    doc.build(elements)
    print(f"PDF created successfully: {pdf_file}")
    print(f"Total entries: {len(rows) - 1}")


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description='Convert CSV file to PDF')
    parser.add_argument('csv_file', help='Input CSV file to convert')
    parser.add_argument('-o', '--output', help='Output PDF file (default: same name as CSV with .pdf extension)')
    
    args = parser.parse_args()
    
    try:
        csv_to_pdf(args.csv_file, args.output)
    except FileNotFoundError:
        print(f"Error: File '{args.csv_file}' not found.")
    except ImportError:
        print("Error: reportlab library not found. Please install it with: pip install reportlab")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
