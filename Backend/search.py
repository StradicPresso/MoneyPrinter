import requests
import logging

from typing import List
from video_quality_filter import select_best_videos_from_results
from video_cache import should_use_video, mark_video_used, get_video_cache

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def colored(text, color):
    return text


def search_for_stock_videos(
    query: str,
    api_key: str,
    it: int,
    min_dur: int,
    videos_per_term: int = 3
) -> List[str]:
    """
    Searches for stock videos based on a query using Pexels API.
    
    Returns top quality videos, excluding already-used videos from cache.

    Args:
        query (str): The query to search for.
        api_key (str): The API key to use.
        it (int): Number of results to fetch from Pexels API
        min_dur (int): Minimum duration filter
        videos_per_term (int): How many videos to return per term (default: 3)

    Returns:
        List[str]: A list of the best stock video URLs.
    """
    
    # Build headers
    headers = {
        "Authorization": api_key
    }

    # Build URL
    qurl = f"https://api.pexels.com/videos/search?query={query}&per_page={it}"

    try:
        # Send the request
        r = requests.get(qurl, headers=headers)
        r.raise_for_status()

        # Parse the response
        response = r.json()
        
        logger.info(
            colored(
                f"[Pexels] Found {response.get('total_results', 0)} results for '{query}'",
                "blue"
            )
        )

    except Exception as e:
        logger.error(colored(f"[-] Pexels API Error: {str(e)}", "red"))
        return []

    # Use intelligent video selection
    best_videos = select_best_videos_from_results(
        response,
        query,
        videos_per_term=videos_per_term,
        min_duration=min_dur,
        max_duration=120
    )
    
    # Filter out videos already used in cache
    cache = get_video_cache()
    filtered_videos = []
    
    for video_url in best_videos:
        if should_use_video(video_url):
            filtered_videos.append(video_url)
            logger.info(colored(f"[Cache] ✓ Video approved (new)", "green"))
        else:
            cached_info = cache.get_video_info(video_url)
            logger.warning(
                colored(
                    f"[Cache] ✗ Skipping (used in {cached_info.get('project_id', 'unknown')})",
                    "yellow"
                )
            )
    
    if not filtered_videos:
        logger.warning(colored(f"[-] No new videos available after cache filter", "yellow"))
    else:
        logger.info(
            colored(
                f"[Pexels] Returning {len(filtered_videos)} new videos for '{query}'",
                "green"
            )
        )

    return filtered_videos


def search_for_coverr_videos(
    query: str,
    api_key: str,
    it: int,
    min_dur: int,
    videos_per_term: int = 3
) -> List[str]:
    """
    Searches for stock videos based on a query using Coverr API.
    
    Args:
        query (str): The query to search for.
        api_key (str): The Coverr API key.
        it (int): Number of results to fetch
        min_dur (int): Minimum duration filter
        videos_per_term (int): How many videos to return per term

    Returns:
        List[str]: A list of stock video URLs.
    """
    
    headers = {
        "Authorization": f"Bearer {api_key}"
    }

    qurl = f"https://api.coverr.co/videos?query={query}&per_page={it}"

    try:
        r = requests.get(qurl, headers=headers)
        r.raise_for_status()
        response = r.json()
        
        logger.info(
            colored(
                f"[Coverr] Found {len(response.get('hits', []))} results for '{query}'",
                "blue"
            )
        )

        # Extract video URLs - Coverr uses Vimeo player
        videos = []
        for hit in response.get('hits', []):
            duration_str = hit.get('duration', '0')
            try:
                duration = float(duration_str)
            except ValueError:
                duration = 0
            if duration >= min_dur:
                video_id = hit.get('video_id')
                if video_id:
                    # Direct MP4 URL
                    url = f"https://storage.coverr.co/videos/{video_id}.mp4"
                    videos.append(url)

        # Return top videos
        filtered_videos = videos[:videos_per_term]
        
        logger.info(
            colored(
                f"[Coverr] Returning {len(filtered_videos)} videos for '{query}'",
                "green"
            )
        )
        
        return filtered_videos

    except Exception as e:
        logger.error(colored(f"[-] Coverr API Error: {str(e)}", "red"))
        return []


def search_for_freepik_videos(
    query: str,
    api_key: str,
    it: int,
    min_dur: int,
    videos_per_term: int = 3
) -> List[str]:
    """
    Searches for stock videos based on a query using Freepik API.
    
    Args:
        query (str): The query to search for.
        api_key (str): The Freepik API key.
        it (int): Number of results to fetch
        min_dur (int): Minimum duration filter
        videos_per_term (int): How many videos to return per term

    Returns:
        List[str]: A list of stock video URLs.
    """
    
    headers = {
        "x-freepik-api-key": api_key
    }

    qurl = f"https://api.freepik.com/v1/videos?term={query}&limit={it}"

    try:
        r = requests.get(qurl, headers=headers)
        r.raise_for_status()
        response = r.json()
        
        logger.info(
            colored(
                f"[Freepik] Found {response.get('meta', {}).get('total', 0)} results for '{query}'",
                "blue"
            )
        )

        # Extract video URLs from available_formats
        videos = []
        for item in response.get('data', []):
            meta = item.get('meta', {})
            if 'available_formats' in meta:
                formats = meta['available_formats']
                if 'mp4' in formats:
                    # Take the first mp4 item
                    mp4_items = formats['mp4'].get('items', [])
                    if mp4_items:
                        videos.append(mp4_items[0]['url'])

        # Filter by duration if available (Freepik may have duration)
        # For simplicity, return top videos
        filtered_videos = videos[:videos_per_term]
        
        logger.info(
            colored(
                f"[Freepik] Returning {len(filtered_videos)} videos for '{query}'",
                "green"
            )
        )
        
        return filtered_videos

    except Exception as e:
        logger.error(colored(f"[-] Freepik API Error: {str(e)}", "red"))
        return []

        # Parse the response
        response = r.json()
        
        logger.info(
            colored(
                f"[Pexels] Found {response.get('total_results', 0)} results for '{query}'",
                "blue"
            )
        )

    except Exception as e:
        logger.error(colored(f"[-] Pexels API Error: {str(e)}", "red"))
        return []

    # Use intelligent video selection
    best_videos = select_best_videos_from_results(
        response,
        query,
        videos_per_term=videos_per_term,
        min_duration=min_dur,
        max_duration=120
    )
    
    # Filter out videos already used in cache
    cache = get_video_cache()
    filtered_videos = []
    
    for video_url in best_videos:
        if should_use_video(video_url):
            filtered_videos.append(video_url)
            logger.info(colored(f"[Cache] ✓ Video approved (new)", "green"))
        else:
            cached_info = cache.get_video_info(video_url)
            logger.warning(
                colored(
                    f"[Cache] ✗ Skipping (used in {cached_info.get('project_id', 'unknown')})",
                    "yellow"
                )
            )
    
    if not filtered_videos:
        logger.warning(colored(f"[-] No new videos available after cache filter", "yellow"))
    else:
        logger.info(
            colored(
                f"[Pexels] Returning {len(filtered_videos)} new videos for '{query}'",
                "green"
            )
        )

    return filtered_videos


def search_for_pixabay_videos(
    query: str,
    api_key: str,
    it: int,
    min_dur: int,
    videos_per_term: int = 3
) -> List[str]:
    """
    Searches for stock videos on Pixabay based on a query.
    
    Returns top quality videos, excluding already-used videos from cache.

    Args:
        query (str): The query to search for.
        api_key (str): The Pixabay API key to use.
        it (int): Number of results to fetch from Pixabay API
        min_dur (int): Minimum duration filter
        videos_per_term (int): How many videos to return per term (default: 3)

    Returns:
        List[str]: A list of the best stock video URLs.
    """
    
    # Build URL
    qurl = f"https://pixabay.com/api/videos/?key={api_key}&q={query}&per_page={it}"

    try:
        # Send the request
        r = requests.get(qurl)
        r.raise_for_status()

        # Parse the response
        response = r.json()
        
        logger.info(
            colored(
                f"[Pixabay] Found {response.get('totalHits', 0)} results for '{query}'",
                "blue"
            )
        )

    except Exception as e:
        logger.error(colored(f"[-] Pixabay API Error: {str(e)}", "red"))
        return []

    # Transform Pixabay response to Pexels-like format for compatibility
    transformed_videos = []
    for hit in response.get('hits', []):
        # Convert Pixabay format to Pexels-like format
        video_files = []
        
        # Add available video sizes
        for size_name, size_data in hit.get('videos', {}).items():
            video_files.append({
                'width': size_data.get('width', 0),
                'height': size_data.get('height', 0),
                'link': size_data.get('url', ''),
                'quality': size_name
            })
        
        transformed_video = {
            'id': hit.get('id'),
            'duration': hit.get('duration', 0),
            'width': hit.get('videos', {}).get('large', {}).get('width', 0),
            'height': hit.get('videos', {}).get('large', {}).get('height', 0),
            'link': hit.get('videos', {}).get('large', {}).get('url', ''),
            'video_files': video_files,
            'url': hit.get('pageURL', ''),
            'user': hit.get('user', ''),
            'tags': hit.get('tags', '')
        }
        transformed_videos.append(transformed_video)

    # Create a Pexels-like response structure
    pexels_like_response = {
        'videos': transformed_videos
    }

    # Use intelligent video selection
    best_videos = select_best_videos_from_results(
        pexels_like_response,
        query,
        videos_per_term=videos_per_term,
        min_duration=min_dur,
        max_duration=120
    )
    
    # Filter out videos already used in cache
    cache = get_video_cache()
    filtered_videos = []
    
    for video_url in best_videos:
        if should_use_video(video_url):
            filtered_videos.append(video_url)
            logger.info(colored(f"[Cache] ✓ Video approved (new)", "green"))
        else:
            cached_info = cache.get_video_info(video_url)
            logger.warning(
                colored(
                    f"[Cache] ✗ Skipping (used in {cached_info.get('project_id', 'unknown')})",
                    "yellow"
                )
            )
    
    if not filtered_videos:
        logger.warning(colored(f"[-] No new videos available after cache filter", "yellow"))
    else:
        logger.info(
            colored(
                f"[Pixabay] Returning {len(filtered_videos)} new videos for '{query}'",
                "green"
            )
        )

    return filtered_videos
