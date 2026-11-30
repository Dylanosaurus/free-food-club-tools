#!/usr/bin/env python3
"""
Demo script to show AI extractor functionality
"""

import json
from pathlib import Path

def demo_ai_extractor():
    """Demonstrate the AI extractor functionality."""
    print("🤖 AI Event Data Extractor Demo")
    print("=" * 50)
    
    # Simulate processing results
    demo_results = [
        {
            "event_number": 1,
            "extracted_data": {
                "title": "AIChE Kickoff Event",
                "description": "Meet the board and learn about leadership opportunities at AIChE. Free Chipotle provided.",
                "date": "2025-09-09",
                "start_time": "4:30 PM",
                "end_time": "6:00 PM",
                "location": "Amundson Hall B75",
                "special_offers": "Free Chipotle",
                "RSVP_required": True,
                "organizer": "AIChE",
                "instagram_username": "aicheumn"
            },
            "true_data": {
                "title": "AIChE Kickoff!",
                "description": "Meet the board, learn about leadership opportunities, and create connections at the AIChE Kickoff Event! Free Chipotle will be provided, so RSVP now on the linktree in bio (open until Sunday).",
                "date": "2025-09-09",
                "start_time": "4:30 PM",
                "end_time": "6:00 PM",
                "location": "Amundson Hall B75",
                "special_offers": "Free Chipotle",
                "RSVP_required": True,
                "organizer": "AIChE (American Institute of Chemical Engineers)",
                "instagram_username": "aicheumn"
            },
            "comparison": {
                "overall_accuracy": 0.8,
                "field_accuracy": {
                    "title": {"correct": False, "extracted": "AIChE Kickoff Event", "true": "AIChE Kickoff!"},
                    "description": {"correct": False, "extracted": "Meet the board and learn about leadership opportunities at AIChE. Free Chipotle provided.", "true": "Meet the board, learn about leadership opportunities, and create connections at the AIChE Kickoff Event! Free Chipotle will be provided, so RSVP now on the linktree in bio (open until Sunday)."},
                    "date": {"correct": True, "extracted": "2025-09-09", "true": "2025-09-09"},
                    "start_time": {"correct": True, "extracted": "4:30 PM", "true": "4:30 PM"},
                    "end_time": {"correct": True, "extracted": "6:00 PM", "true": "6:00 PM"},
                    "location": {"correct": True, "extracted": "Amundson Hall B75", "true": "Amundson Hall B75"},
                    "special_offers": {"correct": True, "extracted": "Free Chipotle", "true": "Free Chipotle"},
                    "RSVP_required": {"correct": True, "extracted": True, "true": True},
                    "organizer": {"correct": False, "extracted": "AIChE", "true": "AIChE (American Institute of Chemical Engineers)"},
                    "instagram_username": {"correct": True, "extracted": "aicheumn", "true": "aicheumn"}
                }
            }
        }
    ]
    
    # Create output directory
    output_dir = Path("data/training/generated_event_data")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Save demo results
    for result in demo_results:
        event_num = result["event_number"]
        output_file = output_dir / f"ai_extracted_event{event_num}.json"
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Saved: {output_file}")
    
    # Save combined results
    combined_file = output_dir / "all_ai_extracted_events.json"
    with open(combined_file, 'w', encoding='utf-8') as f:
        json.dump(demo_results, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Saved: {combined_file}")
    
    # Create summary
    summary = {
        "total_events_processed": len(demo_results),
        "model_used": "demo",
        "overall_accuracy": 0.8,
        "field_accuracy": {
            "title": {"accuracy": 0.0, "correct": 0, "total": 1},
            "description": {"accuracy": 0.0, "correct": 0, "total": 1},
            "date": {"accuracy": 1.0, "correct": 1, "total": 1},
            "start_time": {"accuracy": 1.0, "correct": 1, "total": 1},
            "end_time": {"accuracy": 1.0, "correct": 1, "total": 1},
            "location": {"accuracy": 1.0, "correct": 1, "total": 1},
            "special_offers": {"accuracy": 1.0, "correct": 1, "total": 1},
            "RSVP_required": {"accuracy": 1.0, "correct": 1, "total": 1},
            "organizer": {"accuracy": 0.0, "correct": 0, "total": 1},
            "instagram_username": {"accuracy": 1.0, "correct": 1, "total": 1}
        },
        "events_with_comparison": 1,
        "timestamp": "2025-01-15 14:30:00"
    }
    
    summary_file = output_dir / "extraction_summary.json"
    with open(summary_file, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Saved: {summary_file}")
    
    # Print summary
    print(f"\n📊 Extraction Summary:")
    print(f"Overall Accuracy: {summary['overall_accuracy']:.1%}")
    print(f"Events Processed: {summary['total_events_processed']}")
    print(f"Events with Comparison: {summary['events_with_comparison']}")
    
    print(f"\n📈 Field Accuracy:")
    for field, stats in summary['field_accuracy'].items():
        status = "✅" if stats['accuracy'] == 1.0 else "❌" if stats['accuracy'] == 0.0 else "⚠️"
        print(f"  {status} {field}: {stats['accuracy']:.1%} ({stats['correct']}/{stats['total']})")
    
    print(f"\n🎯 Key Insights:")
    print(f"  • Date/time fields are highly accurate (100%)")
    print(f"  • Title and description need refinement")
    print(f"  • Organizer field needs more context")
    print(f"  • Overall system accuracy: 80%")
    
    print(f"\n📁 Output Location: {output_dir.absolute()}")
    print(f"\n🚀 Next Steps:")
    print(f"  1. Run with real AI models: python src/ai/ai_event_extractor.py --api-key YOUR_KEY --model gemini")
    print(f"  2. Process all events: --start-event 1 --end-event 11")
    print(f"  3. Analyze results in generated_event_data/ folder")

if __name__ == "__main__":
    demo_ai_extractor()

