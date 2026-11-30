#!/usr/bin/env python3
"""
Test script for AI Event Extractor
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from ai.simple_ai_extractor import SimpleAIExtractor

def test_extractor():
    """Test the AI extractor with a few events."""
    print("Testing AI Event Extractor...")
    
    # Initialize extractor
    extractor = SimpleAIExtractor(model="mock")
    
    # Process first 3 events
    results = extractor.process_all_images(1, 3)
    
    # Save results
    output_path = extractor.save_results(results, "generated_event_data")
    
    print(f"\nTest complete!")
    print(f"Processed {len(results)} events")
    print(f"Results saved to: {output_path}")
    
    # Print summary
    if results:
        summary = extractor.create_summary(results)
        print(f"\nSummary:")
        print(f"Overall Accuracy: {summary['overall_accuracy']:.2%}")
        print(f"Events with comparison: {summary['events_with_comparison']}")
        
        if summary['field_accuracy']:
            print(f"\nField Accuracy:")
            for field, stats in summary['field_accuracy'].items():
                print(f"  {field}: {stats['accuracy']:.2%} ({stats['correct']}/{stats['total']})")

if __name__ == "__main__":
    test_extractor()

