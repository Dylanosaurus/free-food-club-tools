#!/usr/bin/env python3
"""
Windows Photos OCR Reader
Uses Windows Photos app OCR capabilities to extract text from images.
This is a simpler approach that leverages the same OCR engine as the Photos app.
"""

import json
import re
import sys
import subprocess
import tempfile
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, Any, List

try:
    from PIL import Image
    import numpy as np
except ImportError as e:
    print(f"Missing required package: {e}")
    print("Please install required packages:")
    print("pip install Pillow")
    exit(1)


def format_date_to_iso(date_str: str) -> Optional[str]:
    """Convert various date formats to YYYY-MM-DD format, inferring 2025 as year if not specified."""
    if not date_str:
        return None
    
    date_str = date_str.strip()
    
    # Month name to number mapping
    month_map = {
        'january': '01', 'jan': '01',
        'february': '02', 'feb': '02', 
        'march': '03', 'mar': '03',
        'april': '04', 'apr': '04',
        'may': '05',
        'june': '06', 'jun': '06',
        'july': '07', 'jul': '07',
        'august': '08', 'aug': '08',
        'september': '09', 'sep': '09', 'sept': '09',
        'october': '10', 'oct': '10',
        'november': '11', 'nov': '11',
        'december': '12', 'dec': '12'
    }
    
    try:
        # Handle MM/DD/YYYY or MM-DD-YYYY format
        if re.match(r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}', date_str):
            parts = re.split(r'[/-]', date_str)
            month, day, year = parts[0], parts[1], parts[2]
            
            # Handle 2-digit years
            if len(year) == 2:
                year = f"20{year}"
            
            return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
        
        # Handle Month DD, YYYY or Month DD format
        month_day_year = re.match(r'([a-zA-Z]+)\s+(\d{1,2}),?\s*(\d{4})?', date_str, re.IGNORECASE)
        if month_day_year:
            month_name, day, year = month_day_year.groups()
            month_num = month_map.get(month_name.lower())
            if month_num:
                year = year or "2025"  # Default to 2025 if no year specified
                return f"{year}-{month_num}-{day.zfill(2)}"
        
        # Handle DD Month YYYY or DD Month format
        day_month_year = re.match(r'(\d{1,2})\s+([a-zA-Z]+)\s+(\d{4})?', date_str, re.IGNORECASE)
        if day_month_year:
            day, month_name, year = day_month_year.groups()
            month_num = month_map.get(month_name.lower())
            if month_num:
                year = year or "2025"  # Default to 2025 if no year specified
                return f"{year}-{month_num}-{day.zfill(2)}"
        
        # Handle YYYY-MM-DD format (already correct)
        if re.match(r'\d{4}-\d{2}-\d{2}', date_str):
            return date_str
            
    except Exception as e:
        print(f"Error parsing date '{date_str}': {e}")
        return None
    
    return None


def format_time_to_24h(time_str: str) -> Optional[str]:
    """Convert time to 24-hour format (HH:MM)."""
    if not time_str:
        return None
    
    time_str = time_str.strip().lower()
    
    try:
        # Handle 12-hour format with AM/PM
        am_pm_match = re.match(r'(\d{1,2}):?(\d{0,2})\s*(am|pm)', time_str)
        if am_pm_match:
            hour, minute, period = am_pm_match.groups()
            hour = int(hour)
            minute = int(minute) if minute else 0
            
            if period == 'pm' and hour != 12:
                hour += 12
            elif period == 'am' and hour == 12:
                hour = 0
            
            return f"{hour:02d}:{minute:02d}"
        
        # Handle 24-hour format
        if re.match(r'\d{1,2}:?\d{0,2}', time_str):
            parts = time_str.split(':')
            hour = int(parts[0])
            minute = int(parts[1]) if len(parts) > 1 and parts[1] else 0
            
            return f"{hour:02d}:{minute:02d}"
            
    except Exception as e:
        print(f"Error parsing time '{time_str}': {e}")
        return None
    
    return None


def extract_text_with_windows_photos_ocr(image_path: str) -> str:
    """Extract text from image using reliable OCR methods."""
    print("Using Tesseract OCR as the primary method...")
    
    # Skip Windows OCR attempts and go directly to Tesseract
    # This avoids the assembly loading issues
    return extract_text_with_tesseract_fallback(image_path)


def extract_text_with_uwp_ocr(image_path: str) -> str:
    """Extract text using UWP Windows OCR APIs."""
    try:
        # Create a C# script that uses UWP APIs
        csharp_script = f'''
using System;
using System.IO;
using System.Threading.Tasks;
using Windows.Media.Ocr;
using Windows.Graphics.Imaging;
using Windows.Storage.Streams;
using Windows.Storage;

class Program
{{
    static async Task Main(string[] args)
    {{
        try
        {{
            string imagePath = @"{image_path}";
            
            // Load the image file
            var file = await StorageFile.GetFileFromPathAsync(imagePath);
            var stream = await file.OpenAsync(FileAccessMode.Read);
            
            // Create decoder
            var decoder = await BitmapDecoder.CreateAsync(stream);
            var softwareBitmap = await decoder.GetSoftwareBitmapAsync();
            
            // Create OCR engine
            var ocrEngine = OcrEngine.TryCreateFromUserProfileLanguages();
            if (ocrEngine != null)
            {{
                // Perform OCR
                var ocrResult = await ocrEngine.RecognizeAsync(softwareBitmap);
                Console.WriteLine(ocrResult.Text);
            }}
            else
            {{
                Console.WriteLine("OCR engine not available");
            }}
        }}
        catch (Exception ex)
        {{
            Console.WriteLine($"Error: {{ex.Message}}");
        }}
    }}
}}
'''
        
        # Write C# script to temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.cs', delete=False, encoding='utf-8') as f:
            f.write(csharp_script)
            cs_file = f.name
        
        try:
            # Try to compile and run the C# script
            result = subprocess.run(
                ['csc', '/reference:System.Runtime.WindowsRuntime.dll', '/reference:Windows.winmd', cs_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                # Run the compiled executable
                exe_file = cs_file.replace('.cs', '.exe')
                if os.path.exists(exe_file):
                    run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
                    if run_result.returncode == 0 and run_result.stdout.strip():
                        return run_result.stdout.strip()
                    
        except FileNotFoundError:
            print("C# compiler not found, skipping UWP OCR")
        except Exception as e:
            print(f"UWP OCR error: {e}")
        finally:
            # Clean up temporary files
            try:
                os.unlink(cs_file)
                exe_file = cs_file.replace('.cs', '.exe')
                if os.path.exists(exe_file):
                    os.unlink(exe_file)
            except:
                pass
        
        # Method 3: Fallback to Tesseract if available
        print("UWP OCR failed, trying Tesseract fallback...")
        return extract_text_with_tesseract_fallback(image_path)
        
    except Exception as e:
        print(f"Error with UWP OCR: {e}")
        return extract_text_with_tesseract_fallback(image_path)


def extract_text_with_tesseract_fallback(image_path: str) -> str:
    """Fallback method using Tesseract OCR."""
    try:
        # Try different Tesseract paths
        tesseract_paths = [
            'tesseract',  # If in PATH
            r'C:\Program Files\Tesseract-OCR\tesseract.exe',
            r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe'
        ]
        
        for tesseract_path in tesseract_paths:
            try:
                result = subprocess.run(
                    [tesseract_path, image_path, 'stdout', '-l', 'eng'],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                
                if result.returncode == 0:
                    return result.stdout.strip()
                else:
                    print(f"Tesseract error with {tesseract_path}: {result.stderr}")
                    continue
                    
            except FileNotFoundError:
                continue
            except Exception as e:
                print(f"Error with Tesseract at {tesseract_path}: {e}")
                continue
        
        print("Tesseract not found in any expected location. Install with: winget install --id UB-Mannheim.TesseractOCR")
        return ""
        
    except Exception as e:
        print(f"Error with Tesseract fallback: {e}")
        return ""


def parse_event_info(text: str) -> Dict[str, Any]:
    """Parse event information from extracted text."""
    event_info = {
        'title': None,
        'date': None,
        'time': None,
        'location': None,
        'description': None,
        'raw_text': text
    }
    
    if not text:
        return event_info
    
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    # Look for title (usually the first substantial line or contains event keywords)
    for line in lines[:5]:  # Check first 5 lines for title
        if len(line) > 3 and not re.match(r'\d{1,2}[/-]\d{1,2}', line):  # Not a date
            if any(keyword in line.lower() for keyword in ['event', 'meeting', 'conference', 'workshop', 'seminar', 'party', 'celebration']):
                event_info['title'] = line
                break
            elif not event_info['title']:  # Use first substantial line as title
                event_info['title'] = line
    
    # Look for date patterns
    date_patterns = [
        r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b',  # MM/DD/YYYY or MM-DD-YYYY
        r'\b[a-zA-Z]+\s+\d{1,2},?\s*\d{4}\b',  # Month DD, YYYY
        r'\b\d{1,2}\s+[a-zA-Z]+\s+\d{4}\b',    # DD Month YYYY
        r'\b[a-zA-Z]+\s+\d{1,2}\b',            # Month DD (no year)
        r'\b\d{1,2}\s+[a-zA-Z]+\b'             # DD Month (no year)
    ]
    
    for line in lines:
        for pattern in date_patterns:
            match = re.search(pattern, line, re.IGNORECASE)
            if match:
                date_str = match.group()
                formatted_date = format_date_to_iso(date_str)
                if formatted_date:
                    event_info['date'] = formatted_date
                    break
        if event_info['date']:
            break
    
    # Look for time patterns
    time_patterns = [
        r'\b\d{1,2}:\d{2}\s*(am|pm)\b',        # 12:30 PM
        r'\b\d{1,2}\s*(am|pm)\b',              # 12 PM
        r'\b\d{1,2}:\d{2}\b'                   # 14:30 (24-hour)
    ]
    
    for line in lines:
        for pattern in time_patterns:
            match = re.search(pattern, line, re.IGNORECASE)
            if match:
                time_str = match.group()
                formatted_time = format_time_to_24h(time_str)
                if formatted_time:
                    event_info['time'] = formatted_time
                    break
        if event_info['time']:
            break
    
    # Look for location (keywords like "at", "location", "venue", "address")
    location_keywords = ['at', 'location', 'venue', 'address', 'where', 'place']
    for line in lines:
        for keyword in location_keywords:
            if keyword in line.lower():
                # Extract text after the keyword
                parts = line.lower().split(keyword, 1)
                if len(parts) > 1:
                    location = parts[1].strip()
                    if location and len(location) > 2:
                        event_info['location'] = location
                        break
        if event_info['location']:
            break
    
    # Use remaining text as description
    description_lines = []
    for line in lines:
        if (line != event_info['title'] and 
            not re.search(r'\b\d{1,2}[/-]\d{1,2}', line) and  # Not a date
            not re.search(r'\b\d{1,2}:\d{2}', line) and        # Not a time
            line != event_info['location']):
            description_lines.append(line)
    
    if description_lines:
        event_info['description'] = ' '.join(description_lines)
    
    return event_info


def process_image_with_windows_photos_ocr(image_path: str) -> Dict[str, Any]:
    """Process a single image using Windows Photos OCR and extract event information."""
    print(f"Processing image: {image_path}")
    
    # Extract text using Windows Photos OCR
    extracted_text = extract_text_with_windows_photos_ocr(image_path)
    
    if not extracted_text:
        print(f"No text extracted from {image_path}")
        return {'error': 'No text extracted', 'image_path': image_path}
    
    print(f"Extracted text:\n{extracted_text}\n")
    
    # Parse event information
    event_info = parse_event_info(extracted_text)
    event_info['image_path'] = image_path
    
    return event_info


def main():
    """Main function to process images using Windows Photos OCR."""
    # Get the project root directory (two levels up from this file)
    project_root = Path(__file__).parent.parent.parent
    images_dir = project_root / "data" / "training" / "images"
    
    if not images_dir.exists():
        print("Images directory not found!")
        return
    
    # Find all image files
    image_extensions = {'.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.gif'}
    image_files = [f for f in images_dir.iterdir() 
                   if f.suffix.lower() in image_extensions]
    
    if not image_files:
        print("No image files found in images directory!")
        return
    
    print(f"Found {len(image_files)} image(s) to process")
    print("=" * 50)
    
    all_events = []
    
    for image_file in image_files:
        try:
            event_info = process_image_with_windows_photos_ocr(str(image_file))
            all_events.append(event_info)
            print("-" * 30)
        except Exception as e:
            print(f"Error processing {image_file}: {e}")
            all_events.append({'error': str(e), 'image_path': str(image_file)})
    
    # Save results
    output_dir = project_root / "data" / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "windows_photos_ocr_events.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(all_events, f, indent=2, ensure_ascii=False)
    
    print(f"\nResults saved to {output_file}")
    
    # Print summary
    print("\nSummary:")
    for i, event in enumerate(all_events, 1):
        if 'error' in event:
            print(f"Event {i}: Error - {event['error']}")
        else:
            print(f"Event {i}: {event.get('title', 'No title')} - {event.get('date', 'No date')} {event.get('time', '')}")


if __name__ == "__main__":
    main()
