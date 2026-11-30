# Auto Calendar Adder

Extract event information from images and add to calendar using multiple OCR approaches.

## Features

- **Multiple OCR Methods**: Tesseract OCR and Windows OCR support
- **Event Parsing**: Automatically extracts event details (title, date, time, location, description)
- **Date/Time Formatting**: Converts various date and time formats to standardized formats
- **Batch Processing**: Can process multiple images at once
- **Structured Output**: Saves results in JSON format for easy integration
- **Platform-Specific Optimization**: Uses native OCR engines for best performance

## Project Structure

```
Auto Calendar Adder/
├── src/                          # Source code
│   ├── ai/                       # AI-powered extraction
│   │   ├── ai_event_extractor.py    # Full AI extractor (Gemini/GPT)
│   │   ├── simple_ai_extractor.py   # Simple AI extractor (mock)
│   │   └── config.py                # AI configuration
│   ├── ocr/                      # OCR-based extraction
│   │   └── extract_event_info.py # Main OCR script
│   ├── vision/                   # Platform-specific OCR extraction
│   │   └── windows_photos_ocr.py     # Windows OCR
│   └── utils/                    # Utility functions
│       └── filter_ical.py        # iCal filtering
├── data/                         # Data files
│   ├── training/                 # Training data
│   │   ├── images/               # Event images
│   │   └── compare_data/         # Individual event data
│   ├── output/                   # Generated outputs
│   └── processed/                # Processed data
│       └── event_data/           # Extracted event data
├── docs/                         # Documentation
│   └── README_AI_Extractor.md    # AI extractor documentation
├── requirements.txt              # Main dependencies
├── requirements-ai.txt           # AI-specific dependencies
├── requirements-dev.txt          # Development dependencies
├── test_ai_extractor.py          # AI extractor test script
└── setup.py                      # Package setup
```

## Installation

### Basic Installation (OCR Method)

```bash
# Install main dependencies
pip install -r requirements.txt

# Install Tesseract OCR
# On macOS:
brew install tesseract

# On Windows:
# Download from: https://github.com/UB-Mannheim/tesseract/wiki
```

### Windows OCR Installation (Windows 10/11)

```bash
# Install minimal dependencies
pip install Pillow

# Windows OCR is built-in (Windows 10 version 1903+)
# Optional: Install Tesseract for fallback
choco install tesseract
```


## Usage

### OCR Method (Cross-platform)

```bash
# Process all images in data/training/images/
python src/ocr/extract_event_info.py

# Process a specific image
python src/ocr/extract_event_info.py path/to/image.png
```

### Windows OCR Method (Windows 10/11)

```bash
# Windows OCR
python src/vision/windows_photos_ocr.py
```

### AI-Powered Extraction (Advanced)

```bash
# Test with mock AI (no API keys required)
python src/ai/simple_ai_extractor.py --model mock --start-event 1 --end-event 3

# Full AI extraction with Gemini (requires API key)
python src/ai/ai_event_extractor.py --api-key YOUR_KEY --model gemini --start-event 1 --end-event 11

# Full AI extraction with GPT (requires API key)
python src/ai/ai_event_extractor.py --api-key YOUR_KEY --model gpt --start-event 1 --end-event 11
```



## Output

The programs generate structured JSON files with event information:

```json
{
  "title": "Team Meeting",
  "date": "2025-01-15",
  "time": "14:30",
  "location": "Conference Room A",
  "description": "Weekly team sync meeting",
  "image_path": "data/input/images/event.png",
  "raw_text": "Team Meeting\nJanuary 15, 2025\n2:30 PM\nConference Room A"
}
```

## Supported Formats

### Image Formats
- PNG, JPEG/JPG, BMP, TIFF, GIF

### Date Formats
- MM/DD/YYYY or MM-DD-YYYY
- Month DD, YYYY (e.g., "January 15, 2025")
- DD Month YYYY (e.g., "15 January 2025")
- Month DD (defaults to 2025)
- DD Month (defaults to 2025)

### Time Formats
- 12-hour format: "2:30 PM", "12:00 AM"
- 24-hour format: "14:30", "00:00"

## Development

### Setup Development Environment

```bash
# Install development dependencies
pip install -r requirements-dev.txt

# Install package in development mode
pip install -e .
```

### Running Tests

```bash
# Run tests
pytest tests/

# Run with coverage
pytest --cov=src tests/
```

## Requirements

- **Python 3.13+** (as specified in project requirements)
- **Tesseract OCR** (for cross-platform OCR method)
- **Windows 10 version 1903+** (for Windows OCR method)

## Troubleshooting

### Common Issues

1. **Tesseract not found**: Install Tesseract OCR for your platform
2. **Apple Vision errors**: Ensure you're on macOS with Xcode tools installed
3. **No text extracted**: Check image quality and ensure text is clearly visible
4. **Date/Time parsing issues**: The program tries multiple formats, but very unusual formats may not be recognized

### Getting Help

- Check the `docs/` directory for detailed documentation
- Review error messages in the console output
- Ensure all dependencies are properly installed

## License

MIT License - see LICENSE file for details.
