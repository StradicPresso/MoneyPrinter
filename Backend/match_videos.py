"""
Fallback Video Configuration
This module ensures a default fallback video is used when no videos are found for a section.
"""

def get_fallback_video(section_id: str) -> str:
    """
    Returns a fallback video URL for the given section ID.

    Args:
        section_id (str): The ID of the section.

    Returns:
        str: URL of the fallback video.
    """
    fallback_videos = {
        "section_1": "https://example.com/fallback_video_section_1.mp4",
        "section_2": "https://example.com/fallback_video_section_2.mp4",
        "section_3": "https://example.com/fallback_video_section_3.mp4",
    }

    return fallback_videos.get(section_id, "https://example.com/default_fallback_video.mp4")