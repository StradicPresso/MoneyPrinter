"""
Video Cache Module
Prevents duplicate video usage and maintains video history
"""

import os
import json
import hashlib
import logging
from datetime import datetime
from typing import Dict, Optional, List

logger = logging.getLogger(__name__)


def colored(text, color):
    return text


class VideoCache:
    """
    Persistent cache for video usage tracking.
    Prevents using the same video in multiple projects.
    """
    
    def __init__(self, cache_file: str = "../temp/video_cache.json"):
        """
        Initialize video cache.
        
        Args:
            cache_file (str): Path to cache JSON file
        """
        self.cache_file = cache_file
        self.cache: Dict = {}
        self._ensure_directory()
        self._load_cache()
    
    def _ensure_directory(self):
        """Ensure cache directory exists."""
        cache_dir = os.path.dirname(self.cache_file)
        if cache_dir and not os.path.exists(cache_dir):
            os.makedirs(cache_dir, exist_ok=True)
    
    def _load_cache(self):
        """Load cache from file."""
        try:
            if os.path.exists(self.cache_file):
                with open(self.cache_file, 'r') as f:
                    self.cache = json.load(f)
                logger.info(
                    colored(
                        f"[Cache] Loaded {len(self.cache)} cached videos",
                        "cyan"
                    )
                )
            else:
                self.cache = {}
                logger.info(colored("[Cache] Initialized new cache", "cyan"))
        except Exception as e:
            logger.error(f"Error loading cache: {str(e)}")
            self.cache = {}
    
    def _save_cache(self):
        """Save cache to file."""
        try:
            with open(self.cache_file, 'w') as f:
                json.dump(self.cache, f, indent=2)
            logger.debug(colored("[Cache] Saved to disk", "cyan"))
        except Exception as e:
            logger.error(f"Error saving cache: {str(e)}")
    
    def get_cache_key(self, url: str) -> str:
        """
        Generate unique cache key for video URL.
        
        Args:
            url (str): Video URL
            
        Returns:
            str: Cache key
        """
        return hashlib.md5(url.encode()).hexdigest()
    
    def is_video_cached(self, url: str) -> bool:
        """
        Check if video is already in cache.
        
        Args:
            url (str): Video URL
            
        Returns:
            bool: True if video is cached (already used)
        """
        cache_key = self.get_cache_key(url)
        return cache_key in self.cache
    
    def add_video(
        self,
        url: str,
        search_term: str,
        duration: float,
        project_id: str = "unknown",
        metadata: Optional[Dict] = None
    ):
        """
        Add video to cache (mark as used).
        
        Args:
            url (str): Video URL
            search_term (str): Search term that found this video
            duration (float): Video duration
            project_id (str): Project ID
            metadata (dict): Additional metadata
        """
        cache_key = self.get_cache_key(url)
        
        self.cache[cache_key] = {
            "url": url,
            "search_term": search_term,
            "duration": duration,
            "project_id": project_id,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        
        self._save_cache()
        
        logger.info(
            colored(
                f"[Cache] Added: {search_term} ({duration}s)",
                "green"
            )
        )
    
    def get_video_info(self, url: str) -> Optional[Dict]:
        """
        Get cached information about a video.
        
        Args:
            url (str): Video URL
            
        Returns:
            Optional[Dict]: Video info if cached, None otherwise
        """
        cache_key = self.get_cache_key(url)
        return self.cache.get(cache_key)
    
    def get_videos_by_search_term(self, search_term: str) -> List[Dict]:
        """
        Get all cached videos for a search term.
        
        Args:
            search_term (str): Search term to look up
            
        Returns:
            List[Dict]: List of cached videos for this term
        """
        videos = []
        for video_info in self.cache.values():
            if video_info.get("search_term", "").lower() == search_term.lower():
                videos.append(video_info)
        
        return videos
    
    def get_used_videos_count(self) -> int:
        """
        Get total number of cached (used) videos.
        
        Returns:
            int: Number of videos in cache
        """
        return len(self.cache)
    
    def clear_old_cache(self, days: int = 30):
        """
        Remove cache entries older than specified days.
        
        Args:
            days (int): Remove entries older than this many days
        """
        cutoff_date = datetime.fromisoformat(
            (datetime.now() - timedelta(days=days)).isoformat()
        )
        
        keys_to_remove = []
        for key, value in self.cache.items():
            timestamp_str = value.get("timestamp", "")
            try:
                timestamp = datetime.fromisoformat(timestamp_str)
                if timestamp < cutoff_date:
                    keys_to_remove.append(key)
            except ValueError:
                pass
        
        for key in keys_to_remove:
            del self.cache[key]
        
        if keys_to_remove:
            self._save_cache()
            logger.info(
                colored(
                    f"[Cache] Removed {len(keys_to_remove)} old entries",
                    "cyan"
                )
            )
    
    def get_stats(self) -> Dict:
        """
        Get cache statistics.
        
        Returns:
            Dict: Cache stats including total videos, search terms, etc.
        """
        search_terms = {}
        total_duration = 0
        
        for video_info in self.cache.values():
            term = video_info.get("search_term", "unknown")
            duration = video_info.get("duration", 0)
            
            search_terms[term] = search_terms.get(term, 0) + 1
            total_duration += duration
        
        return {
            "total_videos": len(self.cache),
            "search_terms": len(search_terms),
            "total_duration_seconds": total_duration,
            "by_term": search_terms,
            "cache_file": self.cache_file,
            "cache_size_bytes": os.path.getsize(self.cache_file) if os.path.exists(self.cache_file) else 0
        }
    
    def export_report(self) -> str:
        """
        Generate detailed cache report.
        
        Returns:
            str: Human-readable cache report
        """
        stats = self.get_stats()
        
        report = f"""
        Video Cache Report
        ==================
        Total Videos: {stats['total_videos']}
        Search Terms: {stats['search_terms']}
        Total Duration: {stats['total_duration_seconds']}s ({stats['total_duration_seconds']/60:.1f}m)
        Cache Size: {stats['cache_size_bytes'] / 1024:.1f} KB
        
        By Search Term:
        """
        
        for term, count in sorted(stats['by_term'].items(), key=lambda x: x[1], reverse=True):
            report += f"\n        - {term}: {count} videos"
        
        return report


# Global cache instance
_cache_instance: Optional[VideoCache] = None


def get_video_cache() -> VideoCache:
    """
    Get or create global video cache instance.
    
    Returns:
        VideoCache: Global cache instance
    """
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = VideoCache()
    return _cache_instance


def should_use_video(url: str) -> bool:
    """
    Check if a video should be used (not already in cache).
    
    Args:
        url (str): Video URL
        
    Returns:
        bool: True if video is safe to use, False if already used
    """
    cache = get_video_cache()
    return not cache.is_video_cached(url)


def mark_video_used(
    url: str,
    search_term: str,
    duration: float,
    project_id: str = "unknown"
):
    """
    Mark a video as used in the cache.
    
    Args:
        url (str): Video URL
        search_term (str): Search term
        duration (float): Duration
        project_id (str): Project ID
    """
    cache = get_video_cache()
    cache.add_video(url, search_term, duration, project_id)


from datetime import timedelta
