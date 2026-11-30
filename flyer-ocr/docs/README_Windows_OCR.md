# Windows OCR Image Reader

This program uses Windows built-in OCR capabilities to extract text from images and parse event information. It leverages the same OCR engine that powers the Windows Photos app and other Microsoft applications.

## Features

- **Windows OCR Integration**: Uses Windows.Media.Ocr API for high-quality text recognition
- **Photos App Engine**: Leverages the same OCR engine as Windows Photos app
- **Event Parsing**: Automatically extracts event details (title, date, time, location, description)
- **Date/Time Formatting**: Converts various date and time formats to standardized formats
- **Batch Processing**: Can process multiple images at once
- **Fallback Support**: Falls back to Tesseract OCR if Windows OCR is unavailable
- **JSON Output**: Saves results in structured JSON format

## Requirements

- **Windows 10 version 1903 or later** (or Windows 11)
- **Python 3.13**: As specified in project requirements
- **PowerShell**: For accessing Windows OCR APIs
- **Optional**: Tesseract OCR for fallback support

## Installation

### Basic Installation

```bash
# Install minimal dependencies
pip install Pillow
```

### With Optional Dependencies

```bash
# Install all dependencies
pip install -r requirements_windows.txt
```

### Optional: Install Tesseract for Fallback

```bash
# Using Chocolatey
choco install tesseract

# Or download from: https://github.com/UB-Mannheim/tesseract/wiki
```

## Usage

### Windows Photos OCR (Recommended)

```bash
# Process all images in data/training/images/
python src/vision/windows_photos_ocr.py
```



## How It Works

### Tesseract OCR Engine

The program uses Tesseract OCR as the primary method:

1. **Tesseract OCR**: High-quality open-source OCR engine
2. **Automatic Path Detection**: Finds Tesseract installation in common locations
3. **Image Processing**: Direct image processing with Tesseract
4. **Text Extraction**: Extracts text with good accuracy using Tesseract

### Installation and Setup

The program automatically detects Tesseract in these locations:
- System PATH
- `C:\Program Files\Tesseract-OCR\tesseract.exe`
- `C:\Program Files (x86)\Tesseract-OCR\tesseract.exe`

### Error Handling

The program provides:
1. **Graceful Fallback**: Multiple Tesseract path detection
2. **Clear Error Messages**: Informative messages for troubleshooting
3. **Installation Guidance**: Clear instructions for installing Tesseract

## Output

The program generates a JSON file (`windows_photos_ocr_events.json`) with structured event information:

```json
[
  {
    "title": "Team Meeting",
    "date": "2025-01-15",
    "time": "14:30",
    "location": "Conference Room A",
    "description": "Weekly team sync meeting",
    "image_path": "data/training/images/event.png",
    "raw_text": "Team Meeting\nJanuary 15, 2025\n2:30 PM\nConference Room A"
  }
]
```

## Supported Image Formats

- PNG
- JPEG/JPG
- BMP
- TIFF
- GIF

## Date/Time Format Support

### Dates
- MM/DD/YYYY or MM-DD-YYYY
- Month DD, YYYY (e.g., "January 15, 2025")
- DD Month YYYY (e.g., "15 January 2025")
- Month DD (defaults to 2025)
- DD Month (defaults to 2025)

### Times
- 12-hour format: "2:30 PM", "12:00 AM"
- 24-hour format: "14:30", "00:00"

## Comparison with Other OCR Methods

| Feature | Windows OCR | Tesseract OCR | Apple Vision |
|---------|-------------|---------------|--------------|
| Accuracy | High | Medium | High |
| Speed | Fast | Medium | Fast |
| Platform | Windows 10/11 | Cross-platform | macOS |
| Setup | Built-in | Requires install | Built-in |
| Text Recognition | Excellent | Good | Excellent |

## Troubleshooting

### Common Issues

1. **Windows OCR not available**: Ensure you're running Windows 10 version 1903 or later
2. **PowerShell execution policy**: The program uses `-ExecutionPolicy Bypass` to run PowerShell scripts
3. **No text extracted**: Check image quality and ensure text is clearly visible
4. **Date/Time parsing issues**: The program tries multiple formats, but very unusual formats may not be recognized

### Debug Mode

To see more detailed output, the program prints extracted text and processing steps to the console.

### PowerShell Execution Policy

If you encounter PowerShell execution policy issues, you can:

1. **Temporary bypass** (recommended): The program automatically uses `-ExecutionPolicy Bypass`
2. **Set policy for current user**: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`
3. **Run as administrator**: Execute PowerShell as administrator and set the policy

## Files

- `src/vision/windows_photos_ocr.py`: Main Windows OCR program
- `requirements_windows.txt`: Windows-specific dependencies
- `docs/README_Windows_OCR.md`: This documentation

## Integration

This Windows OCR reader can be used alongside the existing OCR-based approach (`src/ocr/extract_event_info.py`) to compare results or as a Windows-specific alternative with potentially higher accuracy using the same engine as the Windows Photos app.

## Performance Notes

- **First run**: May be slower as Windows OCR initializes
- **Subsequent runs**: Faster as the OCR engine is already loaded
- **Large images**: May take longer to process
- **Batch processing**: More efficient than processing images individually
