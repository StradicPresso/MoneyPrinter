#!/usr/bin/env python3
"""
Test script for Pixabay API integration
"""

import os
import sys
sys.path.append('.')

from dotenv import load_dotenv

# Load environment variables
load_dotenv("../.env")

from search import search_for_pixabay_videos

def test_pixabay():
    # Test with a sample API key (user should replace with their own)
    api_key = os.getenv("PIXABAY_API_KEY")
    if not api_key:
        print("PIXABAY_API_KEY not set. Please add your Pixabay API key to the .env file.")
        print("Get your API key from: https://pixabay.com/api/docs/")
        return

    print("Testing Pixabay API integration...")

    # Test search
    results = search_for_pixabay_videos(
        query="nature",
        api_key=api_key,
        it=5,
        min_dur=5,
        videos_per_term=2
    )

    print(f"Found {len(results)} videos for query 'nature'")
    for i, url in enumerate(results, 1):
        print(f"{i}. {url}")

if __name__ == "__main__":
    test_pixabay()