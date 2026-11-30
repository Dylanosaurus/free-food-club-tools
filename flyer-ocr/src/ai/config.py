"""
Configuration for AI Event Extractor
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class AIConfig:
    """Configuration class for AI services."""
    
    # API Keys (set these in your .env file)
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    
    # Model settings
    DEFAULT_MODEL = "gemini"  # or "gpt"
    
    # API endpoints
    GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"
    OPENAI_BASE_URL = "https://api.openai.com/v1/chat/completions"
    
    # Rate limiting
    REQUEST_DELAY = 1  # seconds between requests
    
    # Timeout settings
    REQUEST_TIMEOUT = 60  # seconds
    
    @classmethod
    def get_api_key(cls, model: str) -> str:
        """Get API key for specified model."""
        if model.lower() == "gemini":
            return cls.GEMINI_API_KEY
        elif model.lower() == "gpt":
            return cls.OPENAI_API_KEY
        else:
            raise ValueError(f"Unknown model: {model}")
    
    @classmethod
    def validate_config(cls) -> bool:
        """Validate that required API keys are set."""
        if not cls.GEMINI_API_KEY and not cls.OPENAI_API_KEY:
            print("Error: No API keys found. Please set GEMINI_API_KEY or OPENAI_API_KEY in your .env file")
            return False
        return True

