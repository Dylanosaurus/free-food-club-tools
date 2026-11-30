#!/usr/bin/env python3
"""
Setup script for Auto Calendar Adder
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="auto-calendar-adder",
    version="1.0.0",
    author="Dylan",
    description="Extract event information from images and add to calendar",
    long_description=long_description,
    long_description_content_type="text/markdown",
    py_modules=["src.ocr.extract_event_info", "src.utils.filter_ical", "src.vision.windows_photos_ocr"],
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.13",
    ],
    python_requires=">=3.13",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "extract-events=ocr.extract_event_info:main",
            "filter-ical=utils.filter_ical:main",
            "windows-ocr=vision.windows_photos_ocr:main",
        ],
    },
)
