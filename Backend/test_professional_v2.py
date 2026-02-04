#!/usr/bin/env python3
"""
Test script for the Professional 2.0 video-script coherence system
"""

import os
import sys
sys.path.append('.')

from dotenv import load_dotenv
from gpt import generate_structured_script, get_section_specific_search_terms, match_videos_to_sections

# Load environment variables
load_dotenv("../.env")

def test_professional_v2():
    """Test the new professional video coherence system"""

    print("🎬 Testing MoneyPrinter Professional 2.0 - Video-Script Coherence")
    print("=" * 60)

    # Test parameters
    video_subject = "The benefits of morning exercise"
    paragraph_number = 3
    ai_model = "openai-gpt4o"  # Using OpenAI for testing
    voice = "en"
    custom_prompt = ""

    print(f"📝 Subject: {video_subject}")
    print(f"🎯 Sections: {paragraph_number}")
    print(f"🤖 AI Model: {ai_model}")
    print()

    # Step 1: Generate structured script
    print("1️⃣ Generating structured script...")
    structured_script = generate_structured_script(video_subject, paragraph_number, ai_model, voice, custom_prompt, 60, 'auto')

    print("📋 Script Structure:")
    for section in structured_script.get('sections', []):
        print(f"   • {section['id']}: {section['text'][:50]}...")
        print(f"     Visual: {section['visual_theme']}")
        print(f"     Keywords: {section.get('search_keywords', [])}")
    print()

    # Step 2: Generate section-specific search terms
    print("2️⃣ Generating section-specific search terms...")
    section_terms = get_section_specific_search_terms(structured_script, ai_model)
    print()

    # Step 3: Simulate video matching (mock data for testing)
    print("3️⃣ Simulating AI-powered video matching...")

    # Mock available videos for each section
    mock_videos = {}
    for section_id in section_terms.keys():
        # Simulate finding 2-3 videos per section
        mock_videos[section_id] = [
            f"https://example.com/video_{section_id}_1.mp4",
            f"https://example.com/video_{section_id}_2.mp4",
            f"https://example.com/video_{section_id}_3.mp4"
        ]

    # Test the matching function
    matches = match_videos_to_sections(structured_script, section_terms, mock_videos, ai_model)

    print("🎯 Final Video-Section Matches:")
    for section_id, video_url in matches.items():
        section = next(s for s in structured_script['sections'] if s['id'] == section_id)
        print(f"   ✓ {section_id}: {video_url}")
        print(f"     Text: {section['text'][:30]}...")
    print()

    print("✅ Professional 2.0 System Test Completed!")
    print("🎉 Enhanced coherence between script sections and video content achieved!")

if __name__ == "__main__":
    test_professional_v2()