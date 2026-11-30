# AI Event Data Extractor

This module provides AI-powered event data extraction from images, with comparison against true event data for training and validation purposes.

## Features

- **Multiple AI Model Support**: Framework for Gemini, GPT, and other AI models
- **Structured Data Extraction**: Extracts event information in a consistent JSON format
- **Accuracy Comparison**: Compares extracted data with true event data
- **Batch Processing**: Processes multiple event images at once
- **Detailed Reporting**: Generates individual and summary reports

## Installation

### Dependencies

```bash
# Install AI-specific dependencies
pip install -r requirements-ai.txt

# Or install individually
pip install requests google-generativeai openai Pillow python-dotenv
```

### API Keys Setup

1. **For Gemini API**:
   - Get your API key from [Google AI Studio](https://makersuite.google.com/app/apikey)
   - Set environment variable: `GEMINI_API_KEY=your_key_here`

2. **For OpenAI API**:
   - Get your API key from [OpenAI Platform](https://platform.openai.com/api-keys)
   - Set environment variable: `OPENAI_API_KEY=your_key_here`

3. **Create .env file** (optional):
   ```bash
   GEMINI_API_KEY=your_gemini_api_key_here
   OPENAI_API_KEY=your_openai_api_key_here
   ```

## Usage

### Simple Mock Extractor (No API Keys Required)

```bash
# Test with mock data
python src/ai/simple_ai_extractor.py --model mock --start-event 1 --end-event 3

# Or use the test script
python test_ai_extractor.py
```

### Full AI Extractor (Requires API Keys)

```bash
# Using Gemini
python src/ai/ai_event_extractor.py --api-key YOUR_GEMINI_KEY --model gemini --start-event 1 --end-event 11

# Using GPT
python src/ai/ai_event_extractor.py --api-key YOUR_OPENAI_KEY --model gpt --start-event 1 --end-event 11
```

### Command Line Options

- `--api-key`: API key for the AI service (required for full extractor)
- `--model`: AI model to use (`mock`, `gemini`, `gpt`)
- `--start-event`: First event number to process (default: 1)
- `--end-event`: Last event number to process (default: 11)
- `--output-dir`: Output directory name (default: `generated_event_data`)

## Output Structure

The extractor generates the following files in `data/training/generated_event_data/`:

### Individual Event Files
- `ai_extracted_event1.json` - `ai_extracted_event11.json`
- Each contains extracted data, true data, and comparison metrics

### Summary Files
- `all_ai_extracted_events.json` - Combined results for all events
- `extraction_summary.json` - Overall accuracy and field-level statistics

### Example Output Structure

```json
{
  "image_path": "data/training/images/event1.png",
  "event_number": 1,
  "extracted_data": {
    "title": "AIChE Kickoff Event",
    "description": "Meet the board and learn about leadership opportunities...",
    "date": "2025-09-09",
    "start_time": "4:30 PM",
    "end_time": "6:00 PM",
    "location": "Amundson Hall B75",
    "special_offers": "Free Chipotle",
    "RSVP_required": true,
    "organizer_acronym": "AIChE",
  "organizer_name": "American Institute of Chemical Engineers",
    "instagram_username": "aicheumn"
  },
  "true_data": { ... },
  "comparison": {
    "field_accuracy": {
      "title": {
        "correct": true,
        "extracted": "AIChE Kickoff Event",
        "true": "AIChE Kickoff!"
      }
    },
    "overall_accuracy": 0.8,
    "total_fields": 10,
    "correct_fields": 8
  },
  "model_used": "gemini",
  "timestamp": "2025-01-15 14:30:00"
}
```

## Data Fields

The extractor attempts to extract the following fields from each event image:

- **title**: Event title/name
- **description**: Event description
- **date**: Event date (YYYY-MM-DD format)
- **start_time**: Start time (HH:MM AM/PM format)
- **end_time**: End time (HH:MM AM/PM format)
- **location**: Event location
- **special_offers**: Any special offers or free items
- **RSVP_required**: Whether RSVP is required (boolean)
- **organizer_acronym**: Organization acronym (e.g., AIChE, CASA)
- **organizer_name**: Full organization name (e.g., American Institute of Chemical Engineers)
- **instagram_username**: Instagram handle

## Accuracy Metrics

The system calculates accuracy at multiple levels:

### Overall Accuracy
- Percentage of correctly extracted fields across all events
- Formula: `correct_fields / total_fields`

### Field-Level Accuracy
- Accuracy for each individual field (title, date, location, etc.)
- Helps identify which fields are most/least accurate

### Event-Level Accuracy
- Accuracy for each individual event
- Useful for identifying problematic images

## Extending the System

### Adding New AI Models

1. Create a new model class in `ai_event_extractor.py`
2. Implement the `call_ai_api` method for your model
3. Add model-specific prompt creation
4. Update the configuration

### Customizing Prompts

Modify the prompt templates in the `create_gemini_prompt` or `create_gpt_prompt` methods to:
- Change the output format
- Add specific instructions
- Include examples
- Modify field requirements

### Adding New Fields

1. Update the `EventData` dataclass
2. Add the field to `fields_to_compare` in `compare_data`
3. Update the prompt templates
4. Modify the comparison logic if needed

## Troubleshooting

### Common Issues

1. **API Key Errors**: Ensure your API keys are correctly set
2. **Rate Limiting**: The system includes delays between requests
3. **Image Format**: Currently supports PNG images
4. **JSON Parsing**: The system attempts to extract JSON from AI responses

### Debug Mode

Add debug prints to see raw AI responses:

```python
# In ai_event_extractor.py, add after API call:
print(f"Raw response: {response.text}")
```

## Performance Considerations

- **Rate Limiting**: Built-in delays prevent API rate limit issues
- **Timeout Handling**: 60-second timeout for API requests
- **Error Recovery**: Continues processing even if individual images fail
- **Memory Usage**: Processes images one at a time to minimize memory usage

## Future Enhancements

- [ ] Support for additional image formats (JPG, WebP)
- [ ] Batch API calls for better performance
- [ ] Confidence scores for extracted data
- [ ] Custom model fine-tuning
- [ ] Web interface for easier usage
- [ ] Integration with existing OCR pipeline
