#!/usr/bin/env python3
"""
AI-Powered Event Data Extractor

This module uses AI models (Gemini or GPT) to extract structured event data
from event images and compare with true event data for training/validation.
"""

import os
import json
import base64
from pathlib import Path
from typing import Dict, List, Optional, Any
import requests
from dataclasses import dataclass
import time

@dataclass
class EventData:
    """Structured event data format."""
    title: str
    description: Optional[str] = None
    date: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    location: Optional[str] = None
    special_offers: Optional[str] = None
    RSVP_required: Optional[bool] = None
    organizer_acronym: Optional[str] = None
    organizer_name: Optional[str] = None
    instagram_username: Optional[str] = None

class AIEventExtractor:
    """AI-powered event data extractor using Gemini or GPT."""
    
    def __init__(self, api_key: str, model: str = "gemini"):
        """
        Initialize the AI extractor.
        
        Args:
            api_key: API key for the AI service
            model: Either 'gemini' or 'gpt'
        """
        self.api_key = api_key
        self.model = model.lower()
        self.project_root = Path(__file__).parent.parent.parent
        
        if self.model == "gemini":
            self.base_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"
        elif self.model == "gpt":
            self.base_url = "https://api.openai.com/v1/chat/completions"
        else:
            raise ValueError("Model must be 'gemini' or 'gpt'")
    
    def encode_image_to_base64(self, image_path: str) -> str:
        """Encode image to base64 for API transmission."""
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')
    
    def create_gemini_prompt(self, image_base64: str) -> Dict[str, Any]:
        """Create prompt for Gemini API."""
        return {
            "contents": [{
                "parts": [
                    {
                        "text": """Analyze this event image and extract structured event information. Return ONLY a valid JSON object with the following fields:
{
  "title": "Event title",
  "description": "Event description or null",
  "date": "YYYY-MM-DD format or null",
  "start_time": "HH:MM AM/PM format or null", 
  "end_time": "HH:MM AM/PM format or null",
  "location": "Event location or null",
  "special_offers": "Any special offers/free items or null",
  "RSVP_required": true/false or null,
  "organizer": "Organization name or null",
  "instagram_username": "Instagram handle or null"
}

Extract information carefully from the image text. If information is not clearly visible, use null. Be precise with dates and times."""
                    },
                    {
                        "inline_data": {
                            "mime_type": "image/png",
                            "data": image_base64
                        }
                    }
                ]
            }]
        }
    
    def create_gpt_prompt(self, image_base64: str) -> Dict[str, Any]:
        """Create prompt for GPT API."""
        return {
            "model": "gpt-4o",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": """Analyze this event image and extract structured event information. Return ONLY a valid JSON object with the following fields:
{
  "title": "Event title",
  "description": "Event description or null",
  "date": "YYYY-MM-DD format or null",
  "start_time": "HH:MM AM/PM format or null", 
  "end_time": "HH:MM AM/PM format or null",
  "location": "Event location or null",
  "special_offers": "Any special offers/free items or null",
  "RSVP_required": true/false or null,
  "organizer_acronym": "Organization acronym (e.g., AIChE, CASA) or null",
  "organizer_name": "Full organization name (e.g., American Institute of Chemical Engineers) or null",
  "instagram_username": "Instagram handle or null"
}

Extract information carefully from the image text. If information is not clearly visible, use null. Be precise with dates and times. For organizer fields, try to identify both the acronym and full name if available."""
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{image_base64}"
                            }
                        }
                    ]
                }
            ],
            "max_tokens": 1000,
            "temperature": 0.1
        }
    
    def call_ai_api(self, image_path: str) -> Optional[Dict[str, Any]]:
        """Call the AI API to extract event data from image."""
        try:
            # Encode image
            image_base64 = self.encode_image_to_base64(image_path)
            
            # Create appropriate prompt
            if self.model == "gemini":
                payload = self.create_gemini_prompt(image_base64)
                headers = {"Content-Type": "application/json"}
                url = f"{self.base_url}?key={self.api_key}"
            else:  # GPT
                payload = self.create_gpt_prompt(image_base64)
                headers = {
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}"
                }
                url = self.base_url
            
            # Make API call
            response = requests.post(url, headers=headers, json=payload, timeout=60)
            response.raise_for_status()
            
            # Parse response
            if self.model == "gemini":
                result = response.json()
                if "candidates" in result and len(result["candidates"]) > 0:
                    content = result["candidates"][0]["content"]["parts"][0]["text"]
                    # Extract JSON from response
                    json_start = content.find('{')
                    json_end = content.rfind('}') + 1
                    if json_start != -1 and json_end != -1:
                        json_str = content[json_start:json_end]
                        return json.loads(json_str)
            else:  # GPT
                result = response.json()
                if "choices" in result and len(result["choices"]) > 0:
                    content = result["choices"][0]["message"]["content"]
                    # Extract JSON from response
                    json_start = content.find('{')
                    json_end = content.rfind('}') + 1
                    if json_start != -1 and json_end != -1:
                        json_str = content[json_start:json_end]
                        return json.loads(json_str)
            
            print(f"Warning: Could not extract JSON from API response for {image_path}")
            return None
            
        except requests.exceptions.RequestException as e:
            print(f"API request failed for {image_path}: {e}")
            return None
        except json.JSONDecodeError as e:
            print(f"JSON decode error for {image_path}: {e}")
            return None
        except Exception as e:
            print(f"Unexpected error for {image_path}: {e}")
            return None
    
    def load_true_event_data(self, event_number: int) -> Optional[Dict[str, Any]]:
        """Load the true event data for comparison."""
        true_data_path = self.project_root / "data" / "training" / "true_event_data" / f"event_info{event_number}.json"
        
        if true_data_path.exists():
            with open(true_data_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return None
    
    def process_single_image(self, image_path: str, event_number: int) -> Dict[str, Any]:
        """Process a single image and return extracted data with comparison."""
        print(f"Processing {image_path}...")
        
        # Extract data using AI
        extracted_data = self.call_ai_api(image_path)
        
        # Load true data for comparison
        true_data = self.load_true_event_data(event_number)
        
        # Create result
        result = {
            "image_path": str(image_path),
            "event_number": event_number,
            "extracted_data": extracted_data,
            "true_data": true_data,
            "model_used": self.model,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        
        # Add comparison metrics if both datasets exist
        if extracted_data and true_data:
            result["comparison"] = self.compare_data(extracted_data, true_data)
        
        return result
    
    def compare_data(self, extracted: Dict[str, Any], true: Dict[str, Any]) -> Dict[str, Any]:
        """Compare extracted data with true data."""
        comparison = {
            "field_accuracy": {},
            "overall_accuracy": 0,
            "total_fields": 0,
            "correct_fields": 0
        }
        
        # Fields to compare
        fields_to_compare = [
            "title", "description", "date", "start_time", "end_time", 
            "location", "special_offers", "RSVP_required", "organizer_acronym", "organizer_name", "instagram_username"
        ]
        
        for field in fields_to_compare:
            comparison["total_fields"] += 1
            extracted_val = extracted.get(field)
            true_val = true.get(field)
            
            # Simple string comparison (case-insensitive for most fields)
            if field == "RSVP_required":
                is_correct = extracted_val == true_val
            else:
                is_correct = (
                    (extracted_val is None and true_val is None) or
                    (extracted_val is not None and true_val is not None and 
                     str(extracted_val).lower().strip() == str(true_val).lower().strip())
                )
            
            comparison["field_accuracy"][field] = {
                "correct": is_correct,
                "extracted": extracted_val,
                "true": true_val
            }
            
            if is_correct:
                comparison["correct_fields"] += 1
        
        # Calculate overall accuracy
        if comparison["total_fields"] > 0:
            comparison["overall_accuracy"] = comparison["correct_fields"] / comparison["total_fields"]
        
        return comparison
    
    def process_all_images(self, start_event: int = 1, end_event: int = 11) -> List[Dict[str, Any]]:
        """Process all event images from start_event to end_event."""
        results = []
        images_dir = self.project_root / "data" / "training" / "images"
        
        for event_num in range(start_event, end_event + 1):
            image_path = images_dir / f"event{event_num}.png"
            
            if image_path.exists():
                result = self.process_single_image(str(image_path), event_num)
                results.append(result)
                
                # Add delay to avoid rate limiting
                time.sleep(1)
            else:
                print(f"Warning: Image not found: {image_path}")
        
        return results
    
    def save_results(self, results: List[Dict[str, Any]], output_dir: str = "generated_event_data"):
        """Save results to the specified output directory."""
        output_path = self.project_root / "data" / "training" / output_dir
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Save individual results
        for result in results:
            event_num = result["event_number"]
            individual_file = output_path / f"ai_extracted_event{event_num}.json"
            
            with open(individual_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
        
        # Save combined results
        combined_file = output_path / "all_ai_extracted_events.json"
        with open(combined_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        # Save summary
        summary = self.create_summary(results)
        summary_file = output_path / "extraction_summary.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        
        print(f"Results saved to: {output_path}")
        return output_path
    
    def create_summary(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Create a summary of the extraction results."""
        summary = {
            "total_events_processed": len(results),
            "model_used": self.model,
            "overall_accuracy": 0,
            "field_accuracy": {},
            "events_with_comparison": 0,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        
        if not results:
            return summary
        
        # Calculate overall statistics
        total_accuracy = 0
        events_with_comparison = 0
        
        for result in results:
            if "comparison" in result:
                events_with_comparison += 1
                total_accuracy += result["comparison"]["overall_accuracy"]
        
        if events_with_comparison > 0:
            summary["overall_accuracy"] = total_accuracy / events_with_comparison
            summary["events_with_comparison"] = events_with_comparison
        
        # Calculate field-level accuracy
        field_totals = {}
        field_correct = {}
        
        for result in results:
            if "comparison" in result:
                for field, accuracy in result["comparison"]["field_accuracy"].items():
                    if field not in field_totals:
                        field_totals[field] = 0
                        field_correct[field] = 0
                    
                    field_totals[field] += 1
                    if accuracy["correct"]:
                        field_correct[field] += 1
        
        for field in field_totals:
            summary["field_accuracy"][field] = {
                "accuracy": field_correct[field] / field_totals[field] if field_totals[field] > 0 else 0,
                "correct": field_correct[field],
                "total": field_totals[field]
            }
        
        return summary


def main():
    """Main function to run the AI event extractor."""
    import argparse
    
    parser = argparse.ArgumentParser(description="AI-Powered Event Data Extractor")
    parser.add_argument("--api-key", required=True, help="API key for Gemini or OpenAI")
    parser.add_argument("--model", choices=["gemini", "gpt"], default="gemini", help="AI model to use")
    parser.add_argument("--start-event", type=int, default=1, help="Start event number")
    parser.add_argument("--end-event", type=int, default=11, help="End event number")
    parser.add_argument("--output-dir", default="generated_event_data", help="Output directory name")
    
    args = parser.parse_args()
    
    # Initialize extractor
    extractor = AIEventExtractor(api_key=args.api_key, model=args.model)
    
    print(f"Starting AI event extraction using {args.model.upper()}...")
    print(f"Processing events {args.start_event} to {args.end_event}")
    
    # Process images
    results = extractor.process_all_images(args.start_event, args.end_event)
    
    # Save results
    output_path = extractor.save_results(results, args.output_dir)
    
    print(f"\nExtraction complete!")
    print(f"Processed {len(results)} events")
    print(f"Results saved to: {output_path}")


if __name__ == "__main__":
    main()
