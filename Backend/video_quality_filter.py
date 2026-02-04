"""
Video Quality Filter Module
Intelligently selects best quality stock videos based on multiple criteria
"""

import logging
from typing import List, Dict, Tuple

logger = logging.getLogger(__name__)


def colored(text, color):
    return text


class VideoScorer:
    """
    Scores videos based on quality metrics:
    - Duration (optimal: 20-50 seconds)
    - Resolution (prefer 1080p > 720p > 480p)
    - Format (prefer MP4)
    """
    
    # Scoring weights
    WEIGHT_DURATION = 40
    WEIGHT_RESOLUTION = 35
    WEIGHT_FORMAT = 25
    
    # Optimal ranges
    MIN_DURATION = 10
    MAX_DURATION = 90
    OPTIMAL_MIN = 15
    OPTIMAL_MAX = 60
    
    # Resolution scores
    RESOLUTION_4K = 100  # 2160p+
    RESOLUTION_1080P = 85  # 1080p
    RESOLUTION_720P = 70   # 720p
    RESOLUTION_480P = 40   # 480p
    RESOLUTION_LOW = 10    # < 480p
    
    @staticmethod
    def score_duration(duration: float) -> float:
        """
        Score based on duration. Optimal: 25-45 seconds
        
        Args:
            duration (float): Video duration in seconds
            
        Returns:
            float: Duration score (0-100)
        """
        if duration < VideoScorer.MIN_DURATION:
            return 0
        
        if VideoScorer.OPTIMAL_MIN <= duration <= VideoScorer.OPTIMAL_MAX:
            return 100
        
        if duration < VideoScorer.OPTIMAL_MIN:
            # Linear score between MIN_DURATION and OPTIMAL_MIN
            progress = (duration - VideoScorer.MIN_DURATION) / (VideoScorer.OPTIMAL_MIN - VideoScorer.MIN_DURATION)
            return progress * 100
        
        if duration <= VideoScorer.MAX_DURATION:
            # Linear score between OPTIMAL_MAX and MAX_DURATION
            progress = (VideoScorer.MAX_DURATION - duration) / (VideoScorer.MAX_DURATION - VideoScorer.OPTIMAL_MAX)
            return progress * 100
        
        # Too long
        return 0
    
    @staticmethod
    def score_resolution(width: int, height: int) -> float:
        """
        Score based on resolution.
        
        Args:
            width (int): Video width in pixels
            height (int): Video height in pixels
            
        Returns:
            float: Resolution score (0-100)
        """
        if width == 0 or height == 0:
            return 0
        
        pixels = width * height
        
        # 4K (2160p): 3840x2160 = 8,294,400 pixels
        if pixels >= 8000000:
            return VideoScorer.RESOLUTION_4K
        
        # 1080p: 1920x1080 = 2,073,600 pixels
        elif pixels >= 1920 * 1080:
            return VideoScorer.RESOLUTION_1080P
        
        # 720p: 1280x720 = 921,600 pixels
        elif pixels >= 1280 * 720:
            return VideoScorer.RESOLUTION_720P
        
        # 480p: 854x480 = 409,920 pixels
        elif pixels >= 854 * 480:
            return VideoScorer.RESOLUTION_480P
        
        # Lower than 480p
        else:
            return VideoScorer.RESOLUTION_LOW
    
    @staticmethod
    def score_format(url: str) -> float:
        """
        Score based on video format.
        
        Args:
            url (str): Video URL
            
        Returns:
            float: Format score (0-100)
        """
        if not url:
            return 0
        
        url_lower = url.lower()
        
        if url_lower.endswith('.mp4'):
            return 100  # MP4 is universal
        elif url_lower.endswith('.webm'):
            return 70   # WebM is good but less universal
        elif url_lower.endswith('.mov'):
            return 60   # MOV is Mac-oriented
        else:
            return 30   # Unknown format
    
    @staticmethod
    def calculate_total_score(video_info: Dict) -> float:
        """
        Calculate total quality score for a video.
        
        Args:
            video_info (dict): Video information
                - duration (float): Duration in seconds
                - width (int): Width in pixels
                - height (int): Height in pixels
                - link (str): Video URL
                
        Returns:
            float: Total score (0-100)
        """
        duration = video_info.get('duration', 0)
        width = video_info.get('width', 0)
        height = video_info.get('height', 0)
        url = video_info.get('link', '')
        
        # Score each component
        duration_score = VideoScorer.score_duration(duration)
        resolution_score = VideoScorer.score_resolution(width, height)
        format_score = VideoScorer.score_format(url)
        
        # Weighted average
        total_score = (
            (duration_score * VideoScorer.WEIGHT_DURATION +
             resolution_score * VideoScorer.WEIGHT_RESOLUTION +
             format_score * VideoScorer.WEIGHT_FORMAT) / 100
        )
        
        return total_score


def filter_videos_by_quality(
    videos: List[Dict],
    min_duration: float = 15,
    max_duration: float = 60,
    top_n: int = 3
) -> List[Dict]:
    """
    Filter and sort videos by quality score.
    
    Args:
        videos (List[Dict]): List of video info dicts
        min_duration (float): Minimum acceptable duration
        max_duration (float): Maximum acceptable duration
        top_n (int): Return top N videos
        
    Returns:
        List[Dict]: Top N videos sorted by quality score
    """
    scored_videos = []
    
    for video in videos:
        duration = video.get('duration', 0)
        
        # Pre-filter by duration
        if duration < min_duration or duration > max_duration:
            continue
        
        # Calculate quality score
        score = VideoScorer.calculate_total_score(video)
        
        if score > 0:
            scored_videos.append({
                'video': video,
                'score': score,
                'duration': duration,
                'resolution': f"{video.get('width')}x{video.get('height')}"
            })
    
    # Sort by score descending
    scored_videos.sort(key=lambda x: x['score'], reverse=True)
    
    # Return top N
    result = [item['video'] for item in scored_videos[:top_n]]
    
    # Log results
    for i, item in enumerate(scored_videos[:top_n], 1):
        logger.info(
            colored(
                f"[Video {i}] Score: {item['score']:.1f} | "
                f"Duration: {item['duration']}s | "
                f"Resolution: {item['resolution']}",
                "cyan"
            )
        )
    
    return result


def select_best_videos_from_results(
    search_results: Dict,
    search_term: str,
    videos_per_term: int = 3,
    min_duration: float = 15,
    max_duration: float = 60
) -> List[str]:
    """
    Select best videos from Pexels search results.
    
    Args:
        search_results (Dict): Pexels API response
        search_term (str): Search query term
        videos_per_term (int): How many videos to return
        min_duration (float): Minimum duration filter
        max_duration (float): Maximum duration filter
        
    Returns:
        List[str]: List of selected video URLs
    """
    try:
        videos = search_results.get('videos', [])
        
        if not videos:
            logger.warning(f"No videos found for '{search_term}'")
            return []
        
        # Filter by quality
        best_videos = filter_videos_by_quality(
            videos,
            min_duration=min_duration,
            max_duration=max_duration,
            top_n=videos_per_term
        )
        
        # Extract URLs, preferring highest quality video file
        urls = []
        for video in best_videos:
            url = get_best_video_file(video)
            if url:
                urls.append(url)
        
        logger.info(
            colored(
                f"Selected {len(urls)}/{videos_per_term} videos for '{search_term}'",
                "green"
            )
        )
        
        return urls
        
    except Exception as e:
        logger.error(f"Error selecting videos: {str(e)}")
        return []


def get_best_video_file(video_info: Dict) -> str:
    """
    Extract the best video file URL from a video object.
    Prioritizes: 1080p > 720p > 480p > others
    
    Args:
        video_info (Dict): Video info from Pexels
        
    Returns:
        str: Best video file URL or empty string
    """
    video_files = video_info.get('video_files', [])
    
    if not video_files:
        return ''
    
    best_file = None
    best_score = -1
    
    for file in video_files:
        # Only accept valid links (Pexels or Pixabay)
        link = file.get('link', '')
        if not link or ('.com/video-files' not in link and 'vimeo.com' not in link and 'pixabay.com' not in link):
            continue
        
        width = file.get('width', 0)
        height = file.get('height', 0)
        
        # Calculate quality score for this file
        file_score = width * height  # Prefer higher resolution
        
        if file_score > best_score:
            best_file = file.get('link')
            best_score = file_score
    
    return best_file or ''


def compare_video_quality(video1: Dict, video2: Dict) -> int:
    """
    Compare quality of two videos.
    
    Args:
        video1 (Dict): First video info
        video2 (Dict): Second video info
        
    Returns:
        int: -1 if video1 < video2, 0 if equal, 1 if video1 > video2
    """
    score1 = VideoScorer.calculate_total_score(video1)
    score2 = VideoScorer.calculate_total_score(video2)
    
    if score1 < score2:
        return -1
    elif score1 > score2:
        return 1
    else:
        return 0


def get_quality_report(video: Dict) -> str:
    """
    Generate a detailed quality report for a video.
    
    Args:
        video (Dict): Video info
        
    Returns:
        str: Human-readable quality report
    """
    duration = video.get('duration', 0)
    width = video.get('width', 0)
    height = video.get('height', 0)
    url = video.get('link', '')
    
    duration_score = VideoScorer.score_duration(duration)
    resolution_score = VideoScorer.score_resolution(width, height)
    format_score = VideoScorer.score_format(url)
    total_score = VideoScorer.calculate_total_score(video)
    
    report = f"""
    Video Quality Report:
    =====================
    Duration: {duration}s (Score: {duration_score:.1f}/100)
    Resolution: {width}x{height} (Score: {resolution_score:.1f}/100)
    Format: {url.split('.')[-1].upper()} (Score: {format_score:.1f}/100)
    Total Score: {total_score:.1f}/100
    URL: {url[:50]}...
    """
    
    return report
