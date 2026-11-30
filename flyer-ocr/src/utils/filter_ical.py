#!/usr/bin/env python3
"""
Enhanced iCal Filter and Converter
Filters iCal events by date range, removes redundant info, and converts to clean JSON format.
"""

import json
import re
from datetime import datetime, timezone
from typing import List, Tuple, Dict, Any, Optional
import pytz


class EnhancedICalProcessor:
    def __init__(self, start_date: str, end_date: str):
        """
        Initialize the processor with date range.
        
        Args:
            start_date: Start date in format 'YYYY-MM-DD'
            end_date: End date in format 'YYYY-MM-DD'
        """
        self.start_date = self._parse_date(start_date)
        self.end_date = self._parse_date(end_date)
        
        # Fields to remove from iCal (redundant info)
        self.fields_to_remove = {
            'DTSTAMP', 'CREATED', 'LAST-MODIFIED', 'SEQUENCE', 
            'STATUS', 'TRANSP', 'X-WR-CALDESC', 'UID', 'URL'
        }
        
    def _parse_date(self, date_str: str) -> datetime:
        """Parse date string to datetime object."""
        return datetime.fromisoformat(date_str).replace(tzinfo=timezone.utc)
    
    def _parse_ical_datetime(self, dt_str: str) -> Optional[datetime]:
        """Parse iCal datetime string to datetime object."""
        try:
            if dt_str.endswith('Z'):
                dt_str = dt_str[:-1]
            
            if 'T' in dt_str:
                date_part, time_part = dt_str.split('T')
                year = int(date_part[:4])
                month = int(date_part[4:6])
                day = int(date_part[6:8])
                hour = int(time_part[:2])
                minute = int(time_part[2:4])
                second = int(time_part[4:6]) if len(time_part) >= 6 else 0
                return datetime(year, month, day, hour, minute, second, tzinfo=timezone.utc)
            else:
                year = int(dt_str[:4])
                month = int(dt_str[4:6])
                day = int(dt_str[6:8])
                return datetime(year, month, day, tzinfo=timezone.utc)
        except (ValueError, IndexError):
            return None
    
    def _is_event_in_range(self, event_lines: List[str]) -> bool:
        """Check if an event falls within the specified date range."""
        for line in event_lines:
            if line.startswith('DTSTART:'):
                dtstart_str = line[8:].strip()
                event_start = self._parse_ical_datetime(dtstart_str)
                if event_start:
                    return self.start_date <= event_start <= self.end_date
        return False
    
    def _clean_description(self, description: str) -> str:
        """Clean up description text by handling line breaks and spaces."""
        if not description:
            return ""
        
        # Replace escaped characters
        cleaned = description.replace('\\,', ',')
        cleaned = cleaned.replace('\\n', '\n')
        cleaned = cleaned.replace('\\;', ';')
        cleaned = cleaned.replace('\\"', '"')
        cleaned = cleaned.replace('\\\\', '\\')
        
        # Split into lines and remove leading spaces from each line
        lines = cleaned.split('\n')
        cleaned_lines = []
        
        for line in lines:
            # Remove leading whitespace from each line
            cleaned_line = line.lstrip()
            if cleaned_line:  # Only add non-empty lines
                cleaned_lines.append(cleaned_line)
        
        # Join all lines into one string with spaces
        full_text = ' '.join(cleaned_lines)
        
        # Fix common word breaks that occur in iCal files
        fixes = [
            (r'\bF ebruary\b', 'February'),
            (r'\bw ith\b', 'with'),
            (r'\bT ec\b', 'Tech'),
            (r'\bM ino\b', 'Minorities'),
            (r'\bK e\b', 'Kernel'),
            (r'\bA l\b', 'AI'),
            (r'\bE xplo\b', 'Explore'),
            (r'\bH-\b', 'H-'),
            (r'\bC S&\b', 'CS&'),
        ]
        
        for pattern, replacement in fixes:
            full_text = re.sub(pattern, replacement, full_text)
        
        # Clean up multiple spaces
        full_text = re.sub(r'\s+', ' ', full_text)
        
        return full_text.strip()
    
    def _convert_24h_to_12h(self, time_str: str) -> Optional[str]:
        """Convert 24-hour time format to 12-hour AM/PM format."""
        if not time_str:
            return None
        
        try:
            if len(time_str.split(':')) == 3:
                time_obj = datetime.strptime(time_str, '%H:%M:%S').time()
            elif len(time_str.split(':')) == 2:
                time_obj = datetime.strptime(time_str, '%H:%M').time()
            else:
                return time_str
            
            hour = time_obj.hour
            minute = time_obj.minute
            
            if hour == 0:
                hour_12 = 12
                period = "AM"
            elif hour == 12:
                hour_12 = 12
                period = "PM"
            elif hour < 12:
                hour_12 = hour
                period = "AM"
            else:
                hour_12 = hour - 12
                period = "PM"
            
            if minute == 0:
                return f"{hour_12} {period}"
            else:
                return f"{hour_12}:{minute:02d} {period}"
                
        except (ValueError, AttributeError):
            return time_str
    
    def _split_datetime(self, datetime_str: str) -> Tuple[Optional[str], Optional[str]]:
        """Split ISO datetime string into date and time components, converted to Central Time."""
        if not datetime_str:
            return None, None
        
        try:
            # Parse the datetime string
            if datetime_str.endswith('Z'):
                dt = datetime.fromisoformat(datetime_str[:-1]).replace(tzinfo=timezone.utc)
            else:
                dt = datetime.fromisoformat(datetime_str.replace('Z', '+00:00'))
            
            # Convert to Central Time
            central_tz = pytz.timezone('America/Chicago')
            dt_central = dt.astimezone(central_tz)
            
            # Extract date and time components
            date = dt_central.strftime('%Y-%m-%d')
            time = dt_central.strftime('%H:%M:%S')
            time_12h = self._convert_24h_to_12h(time)
            return date, time_12h
        except (ValueError, AttributeError):
            return None, None
    
    def _parse_event_to_json(self, event_lines: List[str]) -> Dict[str, Any]:
        """Parse a single VEVENT into a clean JSON dictionary."""
        event = {
            "title": None,
            "description": None,
            "start_date": None,
            "start_time": None,
            "end_date": None,
            "end_time": None,
            "location": None
        }
        
        # Parse multi-line fields properly
        current_field = None
        current_value = []
        
        for line in event_lines:
            line = line.rstrip('\n\r')  # Remove line endings but keep content
            
            # Check if this is a new field (starts with field name and colon)
            if ':' in line and not line.startswith(' '):
                # Save previous field if exists
                if current_field and current_value:
                    field_value = ''.join(current_value)
                    self._set_event_field(event, current_field, field_value)
                
                # Start new field
                field_name = line.split(':', 1)[0]
                field_value = line.split(':', 1)[1] if ':' in line else ''
                current_field = field_name
                current_value = [field_value]
            elif line.startswith(' ') and current_field:
                # This is a continuation line - remove leading space and add to current value
                current_value.append(line[1:])  # Remove first character (the space)
            else:
                # This might be an empty line or other content
                if current_field and current_value:
                    current_value.append('')
        
        # Don't forget the last field
        if current_field and current_value:
            field_value = ''.join(current_value)
            self._set_event_field(event, current_field, field_value)
        
        return event
    
    def _set_event_field(self, event: Dict[str, Any], field_name: str, field_value: str):
        """Set event field with proper processing."""
        if field_name == 'SUMMARY':
            event['title'] = field_value.strip()
        elif field_name == 'DESCRIPTION':
            event['description'] = self._clean_description(field_value)
        elif field_name == 'DTSTART':
            date, time = self._split_datetime(field_value)
            event['start_date'] = date
            event['start_time'] = time
        elif field_name == 'DTEND':
            date, time = self._split_datetime(field_value)
            event['end_date'] = date
            event['end_time'] = time
        elif field_name == 'LOCATION':
            # Clean up location by removing escaped characters
            location = field_value.strip()
            location = location.replace('\\,', ',')
            location = location.replace('\\;', ';')
            location = location.replace('\\"', '"')
            location = location.replace('\\\\', '\\')
            event['location'] = location
    
    def _extract_calendar_info(self, lines: List[str]) -> Dict[str, Any]:
        """Extract calendar metadata."""
        info = {"name": None, "timezone": None, "version": None}
        
        for line in lines:
            line = line.strip()
            if line.startswith('X-WR-CALNAME:'):
                info['name'] = line[13:]
            elif line.startswith('X-WR-TIMEZONE:'):
                info['timezone'] = line[14:]
            elif line.startswith('VERSION:'):
                info['version'] = line[8:]
        
        return info
    
    def process_ical_file(self, input_file: str, output_file: str) -> Dict[str, Any]:
        """
        Process iCal file: filter by date, remove redundant info, convert to JSON.
        
        Args:
            input_file: Path to input iCal file
            output_file: Path to output JSON file
            
        Returns:
            Dictionary with processing statistics
        """
        with open(input_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        # Extract calendar info from header
        header_lines = []
        for line in lines:
            if line.strip() == 'BEGIN:VEVENT':
                break
            header_lines.append(line.strip())
        
        calendar_info = self._extract_calendar_info(header_lines)
        
        # Process events
        current_event = []
        in_vevent = False
        filtered_events = []
        stats = {
            'total_events': 0,
            'filtered_events': 0,
            'events_with_titles': 0,
            'events_with_descriptions': 0,
            'events_with_locations': 0
        }
        
        for line in lines:
            line_stripped = line.strip()
            
            if line_stripped == 'BEGIN:VEVENT':
                in_vevent = True
                current_event = [line]
            elif line_stripped == 'END:VEVENT':
                current_event.append(line)
                
                stats['total_events'] += 1
                
                # Check if event is in date range
                if self._is_event_in_range(current_event):
                    # Parse event to JSON format
                    event_json = self._parse_event_to_json(current_event)
                    if event_json.get('title'):  # Only add events with titles
                        filtered_events.append(event_json)
                        stats['filtered_events'] += 1
                        
                        # Count event properties
                        if event_json.get('title'):
                            stats['events_with_titles'] += 1
                        if event_json.get('description'):
                            stats['events_with_descriptions'] += 1
                        if event_json.get('location'):
                            stats['events_with_locations'] += 1
                
                in_vevent = False
                current_event = []
            elif in_vevent:
                current_event.append(line)
        
        # Create the JSON structure
        json_data = {
            "calendar": calendar_info,
            "events": filtered_events,
            "metadata": {
                "processing_date": datetime.now().isoformat(),
                "date_range": f"{self.start_date.strftime('%Y-%m-%d')} to {self.end_date.strftime('%Y-%m-%d')}",
                "total_events": len(filtered_events),
                "statistics": stats
            }
        }
        
        # Write JSON file
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2, ensure_ascii=False)
        
        return stats


def main():
    """Main function to process the iCal file."""
    input_file = "cal.ics"
    output_file = "events.json"
    
    # Filter dates: February 1, 2025 to September 30, 2025
    start_date = "2025-02-01"
    end_date = "2025-09-30"
    
    print(f"Processing iCal file: {input_file}")
    print(f"Date range: {start_date} to {end_date}")
    print(f"Output file: {output_file}")
    
    try:
        processor = EnhancedICalProcessor(start_date, end_date)
        stats = processor.process_ical_file(input_file, output_file)
        
        print(f"\nProcessing completed!")
        print(f"Total events in original file: {stats['total_events']}")
        print(f"Events in date range: {stats['filtered_events']}")
        print(f"Events with titles: {stats['events_with_titles']}")
        print(f"Events with descriptions: {stats['events_with_descriptions']}")
        print(f"Events with locations: {stats['events_with_locations']}")
        print(f"JSON file saved to: {output_file}")
        
        # Show first few events as examples
        with open(output_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if data.get('events'):
            print(f"\nFirst 3 events:")
            for i, event in enumerate(data['events'][:3]):
                print(f"{i+1}. {event['title']} - {event['start_date']} at {event['start_time']}")
        
    except FileNotFoundError:
        print(f"Error: Input file '{input_file}' not found")
    except Exception as e:
        print(f"Error during processing: {e}")


if __name__ == "__main__":
    main()
