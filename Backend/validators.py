"""
Validators Module - Input validation and security
Ensures all user inputs are safe and within acceptable ranges
"""

import re
import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)


def colored(text, color):
    return text


def validate_video_subject(subject: str) -> Optional[str]:
    """
    Validate and sanitize video subject.
    
    Args:
        subject (str): Video subject from user input
        
    Returns:
        Optional[str]: Cleaned subject or None if invalid
    """
    if not subject or not isinstance(subject, str):
        logger.warning("Invalid video subject: not a string")
        return None
    
    subject = subject.strip()
    
    # Maximum length
    if len(subject) > 500:
        logger.warning(f"Video subject too long ({len(subject)} chars), truncating")
        subject = subject[:500]
    
    # Minimum length
    if len(subject) < 3:
        logger.warning("Video subject too short (< 3 chars)")
        return None
    
    # Remove dangerous characters
    dangerous_chars = ['$', '`', '\x00', '\n', '\r']
    for char in dangerous_chars:
        if char in subject:
            logger.warning(f"Dangerous character detected: {repr(char)}")
            subject = subject.replace(char, '')
    
    return subject if len(subject) >= 3 else None


def validate_hex_color(color: str) -> str:
    """
    Validate and sanitize hex color code.
    Accepts both 3-char (#FFF) and 6-char (#FFFFFF) formats.
    
    Args:
        color (str): Color code (e.g., "#FFFF00" or "#FFF")
        
    Returns:
        str: Valid hex color or default "#FFFF00"
    """
    if not color or not isinstance(color, str):
        return "#FFFF00"
    
    color = color.strip().upper()
    
    # Check hex format (3 or 6 chars)
    if re.match(r'^#[0-9A-F]{3}$', color):
        # Convert 3-char to 6-char: #FFF -> #FFFFFF
        return '#' + ''.join([c*2 for c in color[1:]])
    elif re.match(r'^#[0-9A-F]{6}$', color):
        return color
    else:
        logger.warning(f"Invalid hex color: {color}, using default")
        return "#FFFF00"


def validate_ai_model(model: str) -> str:
    """
    Validate AI model selection.
    
    Args:
        model (str): Selected model from frontend
        
    Returns:
        str: Valid model name or default
    """
    valid_models = ["gemini", "openai-gpt4o"]
    
    if not model or not isinstance(model, str):
        return "gemini"
    
    model_normalized = model.lower().strip()
    
    if model_normalized in valid_models:
        return model_normalized
    
    logger.warning(f"Invalid AI model: {model}, defaulting to gemini")
    return "gemini"


def validate_threads(threads) -> int:
    """
    Validate and limit thread count.
    
    Args:
        threads: Thread count from user
        
    Returns:
        int: Valid thread count (1 to CPU count)
    """
    try:
        t = int(threads) if threads else 2
        cpu_count = os.cpu_count() or 4
        
        # Min 1, Max CPU count
        valid_threads = max(1, min(t, cpu_count))
        
        if valid_threads != t:
            logger.warning(f"Threads adjusted from {t} to {valid_threads}")
        
        return valid_threads
    except (ValueError, TypeError):
        logger.warning(f"Invalid threads value: {threads}, defaulting to 2")
        return 2


def validate_paragraph_number(num) -> int:
    """
    Validate paragraph number.
    
    Args:
        num: Number of paragraphs
        
    Returns:
        int: Valid paragraph count (1-20)
    """
    try:
        n = int(num) if num else 1
        
        # Min 1, Max 20
        valid_num = max(1, min(n, 20))
        
        if valid_num != n:
            logger.warning(f"Paragraph number adjusted from {n} to {valid_num}")
        
        return valid_num
    except (ValueError, TypeError):
        logger.warning(f"Invalid paragraph number: {num}, defaulting to 1")
        return 1


def validate_video_duration(duration) -> int:
    """
    Validate video duration in seconds.
    
    Args:
        duration: Target video duration in seconds
        
    Returns:
        int: Valid duration (15-120 seconds)
    """
    try:
        d = int(duration) if duration else 60
        
        # Min 15 seconds, Max 120 seconds (2 minutes)
        valid_duration = max(15, min(d, 120))
        
        if valid_duration != d:
            logger.warning(f"Video duration adjusted from {d} to {valid_duration} seconds")
        
        return valid_duration
    except (ValueError, TypeError):
        logger.warning(f"Invalid video duration: {duration}, defaulting to 60 seconds")
        return 60


def validate_script_language(language) -> str:
    """
    Validate script language.
    
    Args:
        language: Language code (auto, en, fr, de, es, pt, ja, ko, id)
        
    Returns:
        str: Valid language code
    """
    valid_languages = ['auto', 'en', 'fr', 'de', 'es', 'pt', 'ja', 'ko', 'id']
    
    if not language:
        return 'auto'
        
    language = str(language).lower().strip()
    
    if language in valid_languages:
        return language
    
    logger.warning(f"Invalid script language: {language}, defaulting to 'auto'")
    return 'auto'


def validate_voice(voice: str) -> str:
    """
    Validate voice selection.
    
    Args:
        voice (str): Voice ID from frontend
        
    Returns:
        str: Valid voice or default
    """
    valid_voices = [
        # DISNEY
        "en_us_ghostface", "en_us_chewbacca", "en_us_c3po", "en_us_stitch",
        "en_us_stormtrooper", "en_us_rocket",
        # ENGLISH
        "en_au_001", "en_au_002", "en_uk_001", "en_uk_003",
        "en_us_001", "en_us_002", "en_us_006", "en_us_007", "en_us_009", "en_us_010",
        # EUROPE
        "fr_001", "fr_002", "de_001", "de_002", "es_002",
        # AMERICA
        "es_mx_002", "br_001", "br_003", "br_004", "br_005",
        # ASIA
        "id_001", "jp_001", "jp_003", "jp_005", "jp_006",
        "kr_002", "kr_003", "kr_004",
        # SINGING
        "en_female_f08_salut_damour", "en_male_m03_lobby",
        "en_female_f08_warmy_breeze", "en_male_m03_sunshine_soon",
        # OTHER
        "en_male_narration", "en_male_funny", "en_female_emotional"
    ]
    
    if not voice or voice not in valid_voices:
        logger.warning(f"Invalid voice: {voice}, defaulting to en_us_001")
        return "en_us_001"
    
    return voice


def validate_subtitles_position(position: str) -> str:
    """
    Validate subtitles position.
    
    Args:
        position (str): Position format "horizontal,vertical"
        
    Returns:
        str: Valid position or default
    """
    valid_positions = [
        "center,top", "center,bottom", "center,center",
        "left,center", "left,bottom",
        "right,center", "right,bottom"
    ]
    
    if not position or position not in valid_positions:
        logger.warning(f"Invalid subtitles position: {position}, defaulting to center,bottom")
        return "center,bottom"
    
    return position


def validate_custom_prompt(prompt: str) -> Optional[str]:
    """
    Validate custom prompt (optional field).
    Maximum 3000 characters to allow detailed instructions.
    
    Args:
        prompt (str): Custom prompt text
        
    Returns:
        Optional[str]: Cleaned prompt or None
    """
    if not prompt or not isinstance(prompt, str):
        return None
    
    prompt = prompt.strip()
    
    # If empty after stripping, return None
    if len(prompt) == 0:
        return None
    
    # Max 3000 characters
    if len(prompt) > 3000:
        logger.warning(f"Custom prompt too long ({len(prompt)} chars), truncating to 3000")
        prompt = prompt[:3000]
    
    # Remove dangerous characters
    prompt = re.sub(r'[\x00\r\n]', ' ', prompt)
    
    return prompt


def validate_zip_url(url: str) -> Optional[str]:
    """
    Validate ZIP file URL (optional).
    
    Args:
        url (str): ZIP file URL
        
    Returns:
        Optional[str]: Valid URL or None
    """
    if not url or not isinstance(url, str):
        return None
    
    url = url.strip()
    
    if len(url) == 0:
        return None
    
    # Basic URL validation
    if not url.startswith(('http://', 'https://')):
        logger.warning(f"Invalid ZIP URL: doesn't start with http(s)")
        return None
    
    # Must end with .zip
    if not url.lower().endswith('.zip'):
        logger.warning(f"Invalid ZIP URL: doesn't end with .zip")
        return None
    
    # Max URL length
    if len(url) > 500:
        logger.warning(f"ZIP URL too long ({len(url)} chars)")
        return None
    
    return url


def validate_all_inputs(data: dict) -> tuple[bool, Optional[dict], str]:
    """
    Validate all user inputs at once.
    
    Args:
        data (dict): All request data
        
    Returns:
        Tuple[bool, dict, str]: (is_valid, cleaned_data, error_message)
    """
    cleaned_data = {}
    errors = []
    
    # Video Subject (REQUIRED)
    video_subject = validate_video_subject(data.get('videoSubject', ''))
    if not video_subject:
        errors.append("Invalid video subject")
    cleaned_data['videoSubject'] = video_subject
    
    # AI Model
    cleaned_data['aiModel'] = validate_ai_model(data.get('aiModel', 'gemini'))
    
    # Voice
    cleaned_data['voice'] = validate_voice(data.get('voice', 'en_us_001'))
    
    # Script Language
    cleaned_data['scriptLanguage'] = validate_script_language(data.get('scriptLanguage', 'auto'))
    
    # Script Language
    cleaned_data['scriptLanguage'] = validate_script_language(data.get('scriptLanguage', 'auto'))
    
    # Paragraph Number
    cleaned_data['paragraphNumber'] = validate_paragraph_number(data.get('paragraphNumber', 1))
    
    # Video Duration
    cleaned_data['videoDuration'] = validate_video_duration(data.get('videoDuration', 60))
    
    # Threads
    cleaned_data['threads'] = validate_threads(data.get('threads', 2))
    
    # Subtitles Color
    cleaned_data['color'] = validate_hex_color(data.get('color', '#FFFF00'))
    
    # Subtitles Position
    cleaned_data['subtitlesPosition'] = validate_subtitles_position(data.get('subtitlesPosition', 'center,bottom'))
    
    # Booleans
    cleaned_data['useMusic'] = bool(data.get('useMusic', False))
    cleaned_data['automateYoutubeUpload'] = bool(data.get('automateYoutubeUpload', False))
    cleaned_data['useGoogleVision'] = bool(data.get('useGoogleVision', False))
    
    # Optional Custom Prompt
    custom_prompt = validate_custom_prompt(data.get('customPrompt', ''))
    cleaned_data['customPrompt'] = custom_prompt or ''
    
    # Optional ZIP URL
    zip_url = validate_zip_url(data.get('zipUrl', ''))
    cleaned_data['zipUrl'] = zip_url or None
    
    is_valid = len(errors) == 0
    error_message = ' | '.join(errors) if errors else ''
    
    if not is_valid:
        logger.error(f"Input validation failed: {error_message}")
    
    return is_valid, cleaned_data, error_message


# Utility function for logging security issues
def log_security_event(event_type: str, details: str):
    """
    Log security-related events.
    
    Args:
        event_type (str): Type of security event
        details (str): Event details
    """
    logger.warning(f"SECURITY EVENT [{event_type}]: {details}")
