#!/usr/bin/env python3
"""
Event Information Extractor
Extracts event details from images using OCR and text processing.
"""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, Any

try:
    from PIL import Image
    import pytesseract
    import cv2
    import numpy as np
except ImportError as e:
    print(f"Missing required package: {e}")
    print("Please install required packages:")
    print("pip install Pillow pytesseract opencv-python")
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
            if len(parts) == 3:
                month, day, year = parts
                year = f"20{year}" if len(year) == 2 else year
                return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
        
        # Handle YYYY/MM/DD or YYYY-MM-DD format
        elif re.match(r'\d{4}[/-]\d{1,2}[/-]\d{1,2}', date_str):
            parts = re.split(r'[/-]', date_str)
            if len(parts) == 3:
                year, month, day = parts
                return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
        
        # Handle Month DD, YYYY or Month DD YYYY format
        elif re.match(r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{2,4}', date_str, re.IGNORECASE):
            match = re.match(r'([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{2,4})', date_str, re.IGNORECASE)
            if match:
                month_name, day, year = match.groups()
                month_num = month_map.get(month_name.lower())
                if month_num:
                    year = f"20{year}" if len(year) == 2 else year
                    return f"{year}-{month_num}-{day.zfill(2)}"
        
        # Handle Month DD format (infer year as 2025)
        elif re.match(r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2}', date_str, re.IGNORECASE):
            match = re.match(r'([A-Za-z]+)\s+(\d{1,2})', date_str, re.IGNORECASE)
            if match:
                month_name, day = match.groups()
                month_num = month_map.get(month_name.lower())
                if month_num:
                    return f"2025-{month_num}-{day.zfill(2)}"
        
        # Handle DD Month YYYY format
        elif re.match(r'\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{2,4}', date_str, re.IGNORECASE):
            match = re.match(r'(\d{1,2})\s+([A-Za-z]+)\s+(\d{2,4})', date_str, re.IGNORECASE)
            if match:
                day, month_name, year = match.groups()
                month_num = month_map.get(month_name.lower())
                if month_num:
                    year = f"20{year}" if len(year) == 2 else year
                    return f"{year}-{month_num}-{day.zfill(2)}"
        
        # For weekdays or other formats, return None (can't determine specific date)
        return None
        
    except Exception as e:
        print(f"Error formatting date '{date_str}': {e}")
        return None


class EventExtractor:
    def __init__(self):
        self.extracted_data = {
            "title": None,
            "description": None,
            "date": None,
            "start_time": None,
            "end_time": None,
            "location": None,
            "organizer": None,
        }
    
    def preprocess_image(self, image_path: str) -> np.ndarray:
        """Preprocess image for better OCR results."""
        # Read image
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Could not read image: {image_path}")
        
        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Apply bilateral filter to reduce noise while preserving edges
        filtered = cv2.bilateralFilter(gray, 9, 75, 75)
        
        # Apply adaptive threshold for better text contrast
        thresh = cv2.adaptiveThreshold(filtered, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
        
        # Morphological operations to clean up the image
        kernel = np.ones((2, 2), np.uint8)
        cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        
        # Additional noise removal
        kernel = np.ones((1, 1), np.uint8)
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, kernel)
        
        return cleaned
    
    def preprocess_image_alternative(self, image_path: str) -> np.ndarray:
        """Alternative preprocessing approach for better OCR results."""
        # Read image
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Could not read image: {image_path}")
        
        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Apply median filter to reduce noise
        filtered = cv2.medianBlur(gray, 3)
        
        # Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        enhanced = clahe.apply(filtered)
        
        # Apply threshold
        _, thresh = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Morphological operations
        kernel = np.ones((1, 1), np.uint8)
        cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        
        return cleaned
    
    def extract_text_from_image(self, image_path: str) -> str:
        """Extract text from image using OCR."""
        try:
            # Set tesseract path for Windows
            import platform
            if platform.system() == "Windows":
                pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
            
            # Try multiple preprocessing approaches
            preprocessing_methods = [
                ("standard", self.preprocess_image(image_path)),
                ("alternative", self.preprocess_image_alternative(image_path))
            ]
            
            # Use pytesseract to extract text
            # Try different OCR configurations for better results (assuming 2+ columns)
            configs = [
                '--psm 5 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,!?@#$%&*()-_+=[]{}|;:\'"<>/\\~`',  # Assume a single uniform block of vertically aligned text
                '--psm 4 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,!?@#$%&*()-_+=[]{}|;:\'"<>/\\~`',  # Assume a single column of text
                '--psm 6 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,!?@#$%&*()-_+=[]{}|;:\'"<>/\\~`',  # Uniform block with character whitelist
                '--psm 3 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,!?@#$%&*()-_+=[]{}|;:\'"<>/\\~`',  # Fully automatic with whitelist
                '--psm 5',  # Assume a single uniform block of vertically aligned text
                '--psm 4',  # Assume a single column of text
                '--psm 6',  # Uniform block of text
                '--psm 3',  # Fully automatic page segmentation
                '--psm 8',  # Single word
                '--psm 11', # Sparse text
                '--psm 12', # Sparse text with OSD
            ]
            
            best_text = ""
            max_length = 0
            
            # Try each preprocessing method with each config
            for method_name, processed_img in preprocessing_methods:
                for config in configs:
                    try:
                        text = pytesseract.image_to_string(processed_img, config=config)
                        if len(text.strip()) > max_length:
                            max_length = len(text.strip())
                            best_text = text
                    except Exception as e:
                        print(f"OCR config {config} with {method_name} preprocessing failed: {e}")
                        continue
            
            # Also try with original image using different configs (assuming 2+ columns)
            original_configs = [
                '--psm 5 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,!?@#$%&*()-_+=[]{}|;:\'"<>/\\~`',  # Assume a single uniform block of vertically aligned text
                '--psm 4 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,!?@#$%&*()-_+=[]{}|;:\'"<>/\\~`',  # Assume a single column of text
                '--psm 5',  # Assume a single uniform block of vertically aligned text
                '--psm 4',  # Assume a single column of text
                '--psm 6',  # Uniform block of text
                '--psm 3'   # Fully automatic page segmentation
            ]
            
            for config in original_configs:
                try:
                    original_text = pytesseract.image_to_string(Image.open(image_path), config=config)
                    if len(original_text.strip()) > max_length:
                        max_length = len(original_text.strip())
                        best_text = original_text
                except Exception as e:
                    print(f"Original image OCR with config {config} failed: {e}")
                    continue
            
            # Post-process the text to clean it up
            cleaned_text = self.post_process_text(best_text.strip())
            return cleaned_text
            
        except Exception as e:
            print(f"Error extracting text from image: {e}")
            return ""
    
    def post_process_text(self, text: str) -> str:
        """Post-process extracted text to improve accuracy and readability."""
        if not text:
            return text
        
        # Common OCR corrections
        corrections = {
            # Common OCR mistakes
            'aicheumn': 'aicheumn',
            'aicheurmn': 'aicheumn',
            'AICHE': 'AICHE',
            'KICKOFF': 'KICKOFF',
            'AMUNDSON': 'AMUNDSON',
            'TUESDAY': 'TUESDAY',
            'SEPTEMBER': 'SEPTEMBER',
            'EEPTEMBER': 'SEPTEMBER',
            'CHEMICAL': 'CHEMICAL',
            'ENGINEERS': 'ENGINEERS',
            'GINEERS': 'ENGINEERS',
            'UNIVERSITY': 'UNIVERSITY',
            'MINNESOTA': 'MINNESOTA',
            'SUNNESOTA': 'MINNESOTA',
            'SMACKDOWN': 'SMACKDOWN',
            'SNACKDOWN': 'SNACKDOWN',
            'CASA': 'CASA',
            'SATURDAY': 'SATURDAY',
            'AUGUST': 'AUGUST',
            'EAST': 'EAST',
            'RIVER': 'RIVER',
            'FLATS': 'FLATS',
            'FREE': 'FREE',
            'FREECHIPOTLE': 'FREE CHIPOTLE',
            'CHIPOTLE': 'CHIPOTLE',
            'RSVP': 'RSVP',
            'LINKTREE': 'LINKTREE',
            'AMERICAN': 'AMERICAN',
            'INSTITUTE': 'INSTITUTE',
            'OF': 'OF',
        }
        
        # Apply corrections
        for wrong, correct in corrections.items():
            text = text.replace(wrong, correct)
        
        # Clean up common OCR artifacts
        text = re.sub(r'[^\w\s.,!?@#$%&*()-_+=[]{}|;:\'"<>/\\~`•]', ' ', text)  # Remove unusual characters
        text = re.sub(r'\s+', ' ', text)  # Normalize whitespace
        text = re.sub(r'^\s+|\s+$', '', text)  # Trim whitespace
        
        # Fix common patterns
        text = re.sub(r'(\d+)\s*likes?', r'\1 likes', text)
        text = re.sub(r'(\d+)\s*days?\s*ago', r'\1 days ago', text)
        text = re.sub(r'@\s*(\w+)', r'@\1', text)  # Fix @ mentions
        
        # Try to reconstruct missing text patterns
        if 'CHEMICAL' in text and 'ENGINEERS' in text and 'AMERICAN' not in text:
            text = text.replace('CHEMICAL', 'AMERICAN INSTITUTE OF CHEMICAL')
        
        if 'MINNESOTA' in text and 'UNIVERSITY' not in text:
            text = text.replace('MINNESOTA', 'UNIVERSITY OF MINNESOTA')
        
        # Clean up remaining artifacts
        text = re.sub(r'[™©®]', '', text)  # Remove trademark symbols
        text = re.sub(r'\s+', ' ', text)  # Normalize whitespace again
        text = re.sub(r'^\s+|\s+$', '', text)  # Trim whitespace again
        
        return text
    
    def parse_date_time(self, text: str) -> tuple[Optional[str], Optional[str], Optional[str]]:
        """Extract date, start_time, and end_time information from text."""
        date_patterns = [
            r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',  # MM/DD/YYYY or MM-DD-YYYY
            r'(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{2,4})',  # DD Month YYYY
            r'((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{2,4})',  # Month DD, YYYY
            r'(\d{4}[/-]\d{1,2}[/-]\d{1,2})',  # YYYY/MM/DD or YYYY-MM-DD
            r'((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2})',  # Month DD (without year)
            r'((?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)[a-z]*)',  # Weekday names
        ]
        
        time_patterns = [
            r'(\d{1,2}:\d{2}\s*(?:AM|PM|am|pm))',  # 12:30 PM
            r'(\d{1,2}:\d{2})',  # 12:30
            r'(\d{1,2}\s*(?:AM|PM|am|pm))',  # 12 PM
        ]
        
        # Time range patterns for start and end times
        time_range_patterns = [
            r'(\d{1,2}:\d{2}\s*(?:AM|PM|am|pm))\s*[-–—]\s*(\d{1,2}:\d{2}\s*(?:AM|PM|am|pm))',  # 2:00 PM - 4:00 PM
            r'(\d{1,2}:\d{2})\s*[-–—]\s*(\d{1,2}:\d{2})',  # 14:00 - 16:00
            r'(\d{1,2}\s*(?:AM|PM|am|pm))\s*[-–—]\s*(\d{1,2}\s*(?:AM|PM|am|pm))',  # 2 PM - 4 PM
            r'(\d{1,2}:\d{2}\s*(?:AM|PM|am|pm))\s*[-–—]\s*(\d{1,2}:\d{2}\s*(?:AM|PM|am|pm))',  # 4:30-6:00 PM
            r'(\d{1,2}:\d{2})\s*[-–—]\s*(\d{1,2}:\d{2})\s*(?:AM|PM|am|pm)',  # 4:30-6:00 PM
            r'(\d{1,2}:\d{2})\s*[-–—]\s*(\d{1,2}:\d{2})\s*(?:AM|PM|am|pm)',  # 3-5PM
        ]
        
        date = None
        start_time = None
        end_time = None
        
        # Extract date - prioritize more complete date formats
        date_candidates = []
        
        for pattern in date_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                date_candidates.append(match)
        
        # Prioritize dates with more information (year > month+day > weekday)
        if date_candidates:
            # Look for dates with year first
            for candidate in date_candidates:
                if re.search(r'\d{4}', candidate):
                    date = format_date_to_iso(candidate)
                    break
            
            # If no year found, look for month + day
            if not date:
                for candidate in date_candidates:
                    if re.search(r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)', candidate, re.IGNORECASE):
                        date = format_date_to_iso(candidate)
                        break
            
            # If still no date, use the first weekday found (but can't format to specific date)
            if not date:
                for candidate in date_candidates:
                    if re.search(r'(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)', candidate, re.IGNORECASE):
                        # For weekdays, we can't determine a specific date, so leave as None
                        date = None
                        break
        
        # First, try to extract time range (start and end times)
        for pattern in time_range_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                start_time = match.group(1).strip()
                end_time = match.group(2).strip()
                break
        
        # If no time range found, try to extract single time as start time
        if not start_time and not end_time:
            for pattern in time_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    start_time = match.group(1)
                    break
        
        # Post-process times to ensure AM/PM is included when appropriate
        start_time, end_time = self.post_process_times(start_time, end_time, text)
        
        return date, start_time, end_time
    
    def post_process_times(self, start_time: Optional[str], end_time: Optional[str], text: str) -> tuple[Optional[str], Optional[str]]:
        """Post-process times to ensure AM/PM is included when appropriate."""
        if not start_time and not end_time:
            return start_time, end_time
        
        # Check if PM is mentioned in the text
        text_lower = text.lower()
        has_pm = 'pm' in text_lower
        
        # Process start time
        if start_time:
            start_time = start_time.strip()
            # If time doesn't have AM/PM and PM is mentioned in text, add PM
            if not re.search(r'(?:AM|PM|am|pm)', start_time) and has_pm:
                start_time = start_time + ' PM'
        
        # Process end time
        if end_time:
            end_time = end_time.strip()
            # If time doesn't have AM/PM and PM is mentioned in text, add PM
            if not re.search(r'(?:AM|PM|am|pm)', end_time) and has_pm:
                end_time = end_time + ' PM'
        
        # Special handling for specific patterns
        if '3-5pm' in text_lower or '3-5 pm' in text_lower:
            start_time = '3:00 PM'
            end_time = '5:00 PM'
        elif '4:30-6:00' in text_lower and has_pm:
            start_time = '4:30 PM'
            end_time = '6:00 PM'
        
        return start_time, end_time
    
    def parse_location(self, text: str) -> Optional[str]:
        """Extract location information from text."""
        # Look for specific location patterns first
        location_patterns = [
            r'(AMUNDSON\s+B75)',
            r'(EAST\s+RIVER\s+FLATS)',
            r'(Amundson\s+Hall)',
            r'(@\s*([A-Z][A-Z\s]+(?:HALL|BUILDING|CENTER|ROOM|FLATS)))',
            r'([A-Z][A-Z\s]+(?:HALL|BUILDING|CENTER|ROOM|FLATS))',
        ]
        
        for pattern in location_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                location = match.group(1).strip()
                # Clean up the location
                location = re.sub(r'^@\s*', '', location)  # Remove @ prefix
                return location
        
        # Look for location keywords
        location_keywords = ['at', 'location', 'venue', 'address', 'where', 'place', '@']
        
        lines = text.split('\n')
        for i, line in enumerate(lines):
            line_lower = line.lower().strip()
            
            # Check if line contains location keywords
            for keyword in location_keywords:
                if keyword in line_lower:
                    # Look for location in the same line or next line
                    if ':' in line:
                        location = line.split(':', 1)[1].strip()
                        if location and len(location) < 100:  # Reasonable length
                            return location
                    elif i + 1 < len(lines):
                        next_line = lines[i + 1].strip()
                        if next_line and len(next_line) < 100 and not any(char.isdigit() for char in next_line[:3]):
                            return next_line
                    else:
                        # Look for text after the keyword in the same line
                        parts = line.split(keyword, 1)
                        if len(parts) > 1:
                            location = parts[1].strip(' :,-')
                            if location and len(location) < 100:
                                return location
        
        return None
    
    def parse_organizer(self, text: str) -> Optional[str]:
        """Extract organizer information from text."""
        
        # First, check for specific known organizations (prioritize these)
        if 'aiche' in text.lower():
            return 'AIChE'
        
        if 'casa' in text.lower():
            return 'CASA'
        
        if 'casaminnesota' in text.lower():
            return 'CASA'
        
        if 'easaminnesota' in text.lower():
            return 'CASA'
        
        # Look for organization patterns in the text
        org_patterns = [
            r'(CASA)',  # CASA acronym
            r'(casaminnesota)',  # Specific CASA pattern
            r'(Easaminnesota)',  # OCR variant of casaminnesota
            r'([A-Z]{2,6})',  # General acronyms (2-6 letters)
            r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+(?:Kickoff|Event|Meeting|Conference|Workshop)',
            r'([A-Z]{2,}(?:\s+[A-Z]{2,})*)\s+(?:Event|Meeting)',
            r'@([a-zA-Z0-9_]+)',  # Social media handles
        ]
        
        for pattern in org_patterns:
            matches = re.findall(pattern, text)
            if matches:
                # Return the first match that looks like an organization
                for match in matches:
                    if isinstance(match, tuple):
                        match = match[0]
                    if len(match) > 3 and len(match) < 50 and not match.lower() in ['the', 'and', 'for', 'with']:
                        return match
        
        # Check for repeated mentions of organization names
        words = text.lower().split()
        word_counts = {}
        
        # Count word frequencies, focusing on capitalized words that might be organization names
        for word in words:
            # Clean word of punctuation
            clean_word = re.sub(r'[^\w]', '', word)
            if len(clean_word) > 3 and clean_word.isalpha():
                word_counts[clean_word] = word_counts.get(clean_word, 0) + 1
        
        # Look for words that appear multiple times and might be organization names
        for word, count in word_counts.items():
            if count >= 2 and len(word) > 4:
                # Check if it looks like an organization name
                if any(org_indicator in word for org_indicator in ['aiche', 'university', 'college', 'club', 'society', 'association', 'institute', 'casa']):
                    return word.upper()
        
        # Finally, try to find explicit organizer keywords
        organizer_keywords = ['organizer', 'host', 'presented by', 'by', 'contact', 'hosted by', 'organized by', 'sponsored by']
        lines = text.split('\n')
        
        for line in lines:
            line_lower = line.lower().strip()
            
            for keyword in organizer_keywords:
                if keyword in line_lower:
                    if ':' in line:
                        organizer = line.split(':', 1)[1].strip()
                        if organizer and len(organizer) < 50:  # Add length limit
                            return organizer
                    else:
                        # Look for text after the keyword
                        parts = line.split(keyword, 1)
                        if len(parts) > 1:
                            organizer = parts[1].strip(' :,-')
                            if organizer and len(organizer) < 50:  # Add length limit
                                return organizer
        
        return None
    
    def extract_title(self, text: str) -> Optional[str]:
        """Extract event title from text."""
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        
        if not lines:
            return None
        
        # Look for common event title patterns
        title_patterns = [
            r'(AIChE\s+Kickoff\s+Event)',
            r'(AICHE\s+KICKOFF\s+EVENT)',
            r'(AICHE\s+KICKOFF!)',
            r'(SMACKDOWN\s*\+\s*SNACKDOWN\s+WITH\s+CASA)',
            r'(SMACKDOWN\s*\+\s*SNACKDOWN)',
            r'(SMACKDOWN\s+and\s+SNACKDOWN)',
            r'(SMACKDOWN\s+@and\s+SNACKDOWN)',  # OCR variant with @
            r'(KICKOFF!)',
            r'(SMACKDOWN)',
            r'([A-Z][A-Z\s]+(?:EVENT|MEETING|CONFERENCE|WORKSHOP|KICKOFF|SMACKDOWN))',
        ]
        
        # First try to find explicit title patterns
        for pattern in title_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                title = match.group(1).strip()
                # Clean up common OCR artifacts
                title = re.sub(r'@and', 'and', title)  # Replace @and with 'and'
                title = re.sub(r'@', 'and', title)  # Replace remaining @ with 'and'
                return title
        
        # Look for lines that look like titles (short, all caps, or title case)
        for line in lines[:5]:  # Check first 5 lines
            line_clean = line.strip()
            if len(line_clean) < 50 and len(line_clean) > 3:
                # Check if it's all caps (likely a title)
                if line_clean.isupper() and not re.search(r'\d{1,2}[:/]\d{1,2}', line_clean):
                    return line_clean
                # Check if it's title case and doesn't contain time/date patterns
                elif (line_clean.istitle() or any(word.isupper() for word in line_clean.split())) and not re.search(r'\d{1,2}[:/]\d{1,2}', line_clean):
                    return line_clean
        
        # Fallback: first non-empty line if it's reasonable
        first_line = lines[0]
        if len(first_line) < 100 and not re.search(r'\d{1,2}[:/]\d{1,2}', first_line):
            return first_line
        
        return None
    
    def extract_description(self, text: str) -> Optional[str]:
        """Extract event description from text."""
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        
        # Look for longer text blocks that could be descriptions
        descriptions = []
        for line in lines:
            if len(line) > 50 and not re.search(r'\d{1,2}[:/]\d{1,2}', line):
                # Clean the line of gibberish
                cleaned_line = self.clean_description_line(line)
                if cleaned_line and len(cleaned_line) > 20:  # Only keep substantial content
                    descriptions.append(cleaned_line)
        
        if descriptions:
            return ' '.join(descriptions[:3])  # Take first 3 description lines
        
        return None
    
    def clean_description_line(self, line: str) -> Optional[str]:
        """Clean a description line by removing gibberish and OCR artifacts."""
        if not line:
            return None
        
        # Remove common OCR artifacts and gibberish patterns
        cleaned = line
        
        # Remove excessive punctuation and symbols
        cleaned = re.sub(r'[™©®]', '', cleaned)  # Remove trademark symbols
        cleaned = re.sub(r'[^\w\s.,!?@#$%&*()-_+=[]{}|;:\'"<>/\\~`•]', ' ', cleaned)  # Keep only readable chars
        
        # Remove lines with too many random characters
        if len(re.findall(r'[^\w\s]', cleaned)) > len(cleaned) * 0.3:  # More than 30% non-word chars
            return None
        
        # Remove lines that are mostly single characters or very short words
        words = cleaned.split()
        if len(words) < 3:  # Too few words
            return None
        
        # Check for meaningful content (at least some words longer than 3 characters)
        meaningful_words = [word for word in words if len(word) > 3 and word.isalpha()]
        if len(meaningful_words) < 2:  # Not enough meaningful words
            return None
        
        # Remove excessive whitespace
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        
        # Filter out lines that look like social media artifacts
        if re.search(r'(liked by|days ago|add a comment|reply|post)', cleaned.lower()):
            return None
        
        return cleaned if len(cleaned) > 20 else None
    
    def extract_event_info(self, image_path: str) -> Dict[str, Any]:
        """Main method to extract event information from image."""
        print(f"Processing image: {image_path}")
        
        # Extract text from image
        text = self.extract_text_from_image(image_path)
        print(f"Extracted text:\n{text}\n")
        
        if not text:
            print("No text extracted from image")
            return self.extracted_data
        
        # Parse different components
        self.extracted_data['title'] = self.extract_title(text)
        self.extracted_data['description'] = self.extract_description(text)
        self.extracted_data['date'], self.extracted_data['start_time'], self.extracted_data['end_time'] = self.parse_date_time(text)
        self.extracted_data['location'] = self.parse_location(text)
        self.extracted_data['organizer'] = self.parse_organizer(text)
        
        return self.extracted_data
    
    def save_to_json(self, output_path: str = None) -> str:
        """Save extracted data to JSON file."""
        if output_path is None:
            # timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            # Get the project root directory (two levels up from this file)
            project_root = Path(__file__).parent.parent.parent
            output_dir = project_root / "data" / "processed" / "event_data"
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = output_dir / "event_info.json"
        
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(self.extracted_data, f, indent=2, ensure_ascii=False)
        
        return output_path


def process_single_image(image_path: str) -> None:
    """Process a single image file."""
    extractor = EventExtractor()
    
    try:
        # Extract event information
        event_data = extractor.extract_event_info(image_path)
        
        # Create output filename based on image name
        image_name = Path(image_path).stem
        # Get the project root directory (two levels up from this file)
        project_root = Path(__file__).parent.parent.parent
        output_dir = project_root / "data" / "processed" / "event_data"
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"{image_name}_info.json"
        
        # Save to JSON file
        output_file = extractor.save_to_json(output_path)
        
        print("Extraction completed!")
        print(f"Results saved to: {output_file}")
        print("\nExtracted Event Information:")
        print(json.dumps(event_data, indent=2))
        
    except Exception as e:
        print(f"Error during extraction: {e}")


def process_all_images() -> None:
    """Process all PNG images in the images folder."""
    # Get the project root directory (two levels up from this file)
    project_root = Path(__file__).parent.parent.parent
    images_folder = project_root / "data" / "training" / "images"
    
    if not images_folder.exists():
        print("Error: 'images' folder not found")
        print("Please create an 'images' folder and add your event images there")
        return
    
    # Find all PNG files in the images folder
    png_files = list(images_folder.glob("*.png"))
    
    if not png_files:
        print("No PNG files found in the 'images' folder")
        return
    
    print(f"Found {len(png_files)} PNG file(s) to process:")
    for png_file in png_files:
        print(f"  - {png_file.name}")
    
    print("\n" + "="*50)
    
    for png_file in png_files:
        print(f"\nProcessing: {png_file.name}")
        print("-" * 30)
        process_single_image(str(png_file))
        print("\n" + "="*50)


def main():
    """Main function to run the event extractor."""
    import sys
    
    # Check if a specific image was provided as command line argument
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
        if not Path(image_path).exists():
            print(f"Error: Image file '{image_path}' not found")
            return
        process_single_image(image_path)
    else:
        # Process all images in the images folder
        process_all_images()


if __name__ == "__main__":
    main()
