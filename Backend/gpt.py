import re
import os
import json
from typing import Tuple, List
from dotenv import load_dotenv

# Import the AI Orchestrator for unified API management
from ai_orchestrator import get_orchestrator, colored

# Load environment variables
load_dotenv("../.env")

# Initialize the AI Orchestrator with reduced OpenAI quota to preserve API limits
orchestrator = get_orchestrator(openai_quota=3)  # Reduced from 10 to 3 to save API calls


def generate_response(prompt: str, ai_model: str) -> str:
    """
    Generate a response using the AI Orchestrator.

    Args:
        prompt (str): The prompt to generate a response for.
        ai_model (str): The AI model to use for generation.

    Returns:
        str: The response from the AI model.

    """
    # Map frontend model names to orchestrator model names
    # Prioritize free models: G4F -> Gemini -> OpenAI
    model_mapping = {
        "g4f": "g4f",                    # Free G4F (multiple providers)
        "gemini": "gemini",              # Free Gemini (limited quota)
        "gemini-pro": "gemini",
        "gemini pro": "gemini",
        "gemmini": "gemini",             # Fix typo in original code
        "openai-gpt4o": "openai-gpt4o",  # Paid OpenAI (quota limited)
        "openai": "openai-gpt4o",
        "gpt-4o": "openai-gpt4o",
        "gpt4o": "openai-gpt4o",
        "gpt4": "openai-gpt4o",
    }

    # Normalize the model name - default to G4F (free)
    normalized_model = model_mapping.get(ai_model.lower(), "g4f")

    # Use orchestrator to generate response
    response = orchestrator.generate_response(prompt, normalized_model)

    if not response:
        print(colored(f"⚠️ Failed to generate response using {normalized_model}, using fallback response", "yellow"))
        return "Unable to generate response at this time. Please try again."

    return response

def generate_script(video_subject: str, paragraph_number: int, ai_model: str, voice: str, customPrompt: str) -> str:

    """
    Generate a script for a video, depending on the subject of the video, the number of paragraphs, and the AI model.



    Args:

        video_subject (str): The subject of the video.

        paragraph_number (int): The number of paragraphs to generate.

        ai_model (str): The AI model to use for generation.



    Returns:

        str: The script for the video.

    """

    # Build prompt
    
    if customPrompt:
        prompt = customPrompt
    else:
        prompt = """
            Generate a script for a video, depending on the subject of the video.

            The script is to be returned as a string with the specified number of paragraphs.

            Here is an example of a string:
            "This is an example string."

            Do not under any circumstance reference this prompt in your response.

            Get straight to the point, don't start with unnecessary things like, "welcome to this video".

            Obviously, the script should be related to the subject of the video.

            YOU MUST NOT INCLUDE ANY TYPE OF MARKDOWN OR FORMATTING IN THE SCRIPT, NEVER USE A TITLE.
            YOU MUST WRITE THE SCRIPT IN THE LANGUAGE SPECIFIED IN [LANGUAGE].
            ONLY RETURN THE RAW CONTENT OF THE SCRIPT. DO NOT INCLUDE "VOICEOVER", "NARRATOR" OR SIMILAR INDICATORS OF WHAT SHOULD BE SPOKEN AT THE BEGINNING OF EACH PARAGRAPH OR LINE. YOU MUST NOT MENTION THE PROMPT, OR ANYTHING ABOUT THE SCRIPT ITSELF. ALSO, NEVER TALK ABOUT THE AMOUNT OF PARAGRAPHS OR LINES. JUST WRITE THE SCRIPT.

        """

    prompt += f"""
    
    Subject: {video_subject}
    Number of paragraphs: {paragraph_number}
    Language: {voice}

    """

    # Generate script
    response = generate_response(prompt, ai_model)

    print(colored(response, "cyan"))

    # Return the generated script
    if response:
        # Clean the script
        # Remove asterisks, hashes
        response = response.replace("*", "")
        response = response.replace("#", "")

        # Remove markdown syntax
        response = re.sub(r"\[.*\]", "", response)
        response = re.sub(r"\(.*\)", "", response)

        # Split the script into paragraphs
        paragraphs = response.split("\n\n")

        # Select the specified number of paragraphs
        selected_paragraphs = paragraphs[:paragraph_number]

        # Join the selected paragraphs into a single string
        final_script = "\n\n".join(selected_paragraphs)

        # Print to console the number of paragraphs used
        print(colored(f"Number of paragraphs used: {len(selected_paragraphs)}", "green"))

        return final_script
    else:
        print(colored("[-] GPT returned an empty response.", "red"))
        return None


def get_search_terms(video_subject: str, amount: int, script: str, ai_model: str) -> List[str]:
    """
    Generate a JSON-Array of search terms for stock videos,
    depending on the subject of a video.

    Args:
        video_subject (str): The subject of the video.
        amount (int): The amount of search terms to generate.
        script (str): The script of the video.
        ai_model (str): The AI model to use for generation.

    Returns:
        List[str]: The search terms for the video subject.
    """

    # Build prompt
    prompt = f"""
    Generate {amount} search terms for stock videos,
    depending on the subject of a video.
    Subject: {video_subject}

    The search terms are to be returned as
    a JSON-Array of strings.

    Each search term should consist of 1-3 words,
    always add the main subject of the video.
    
    YOU MUST ONLY RETURN THE JSON-ARRAY OF STRINGS.
    YOU MUST NOT RETURN ANYTHING ELSE. 
    YOU MUST NOT RETURN THE SCRIPT.
    
    The search terms must be related to the subject of the video.
    Here is an example of a JSON-Array of strings:
    ["search term 1", "search term 2", "search term 3"]

    For context, here is the full text:
    {script}
    """

    # Generate search terms
    response = generate_response(prompt, ai_model)
    print(response)

    # Parse response into a list of search terms
    search_terms = []
    
    try:
        search_terms = json.loads(response)
        if not isinstance(search_terms, list) or not all(isinstance(term, str) for term in search_terms):
            raise ValueError("Response is not a list of strings.")

    except (json.JSONDecodeError, ValueError):
        # Get everything between the first and last square brackets
        response = response[response.find("[") : response.rfind("]") + 1]

        print(colored("[*] GPT returned an unformatted response. Attempting to clean...", "yellow"))

        # Attempt to extract list-like string and convert to list
        match = re.search(r'\[\s*"[^"]*"(?:\s*,\s*"[^"]*")*\s*\]', response)
        if match:
            try:
                search_terms = json.loads(match.group())
            except json.JSONDecodeError:
                print(colored("[-] Could not parse response.", "red"))
                return []


    # Let user know
    print(colored(f"\nGenerated {len(search_terms)} search terms: {', '.join(search_terms)}", "cyan"))

    return search_terms


def sanitize_script_for_prompt(script: str, max_length: int = 200) -> str:
    """
    Sanitize and truncate script content for use in AI prompts.
    Removes sensitive information and limits length to prevent API issues.

    Args:
        script (str): The original script
        max_length (int): Maximum length of the sanitized script

    Returns:
        str: Sanitized script safe for external API calls
    """
    if not script:
        return ""

    # Remove any potential sensitive patterns
    sanitized = re.sub(r'API_KEY\s*[:=]\s*["\']?[^"\']*["\']?', '[REDACTED]', script, flags=re.IGNORECASE)
    sanitized = re.sub(r'key\s*[:=]\s*["\']?[^"\']*["\']?', '[REDACTED]', sanitized, flags=re.IGNORECASE)
    sanitized = re.sub(r'token\s*[:=]\s*["\']?[^"\']*["\']?', '[REDACTED]', sanitized, flags=re.IGNORECASE)

    # Remove file paths
    sanitized = re.sub(r'[A-Za-z]:\\[^\s\'"]*', '[PATH]', sanitized)
    sanitized = re.sub(r'/[^\s\'"]*', '[PATH]', sanitized)

    # Truncate to max length
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length] + "..."

    return sanitized.strip()


def get_search_terms(video_subject: str, amount: int, script: str, ai_model: str) -> List[str]:
    """
    Generate a JSON-Array of search terms for stock videos,
    depending on the subject of a video.

    Args:
        video_subject (str): The subject of the video.
        amount (int): The amount of search terms to generate.
        script (str): The script of the video.
        ai_model (str): The AI model to use for generation.

    Returns:
        List[str]: The search terms for the video subject.
    """

    # Sanitize the script for the prompt
    sanitized_script = sanitize_script_for_prompt(script, max_length=150)

    # Build prompt
    prompt = f"""
    Generate {amount} search terms for stock videos,
    depending on the subject of a video.
    Subject: {video_subject}

    The search terms are to be returned as
    a JSON-Array of strings.

    Each search term should consist of 1-3 words,
    always add the main subject of the video.

    YOU MUST ONLY RETURN THE JSON-ARRAY OF STRINGS.
    YOU MUST NOT RETURN ANYTHING ELSE.
    YOU MUST NOT RETURN THE SCRIPT.

    The search terms must be related to the subject of the video.
    Here is an example of a JSON-Array of strings:
    ["search term 1", "search term 2", "search term 3"]

    For context, here is the script summary:
    {sanitized_script}
    """

    # Generate search terms
    response = generate_response(prompt, ai_model)
    print(colored(f"Search terms response: {response}", "cyan"))

    # Parse response into a list of search terms
    search_terms = []

    try:
        search_terms = json.loads(response)
        if not isinstance(search_terms, list) or not all(isinstance(term, str) for term in search_terms):
            raise ValueError("Response is not a list of strings.")

    except (json.JSONDecodeError, ValueError):
        # Get everything between the first and last square brackets
        response = response[response.find("[") : response.rfind("]") + 1]

        print(colored("[*] GPT returned an unformatted response. Attempting to clean...", "yellow"))

        # Attempt to extract list-like string and convert to list
        match = re.search(r'\[\s*"[^"]*"(?:\s*,\s*"[^"]*")*\s*\]', response)
        if match:
            try:
                search_terms = json.loads(match.group())
            except json.JSONDecodeError:
                print(colored("[-] Could not parse response.", "red"))
                return []


    # Let user know
    print(colored(f"\nGenerated {len(search_terms)} search terms: {', '.join(search_terms)}", "cyan"))

    return search_terms


def get_language_from_voice(voice: str) -> str:
    """
    Get the language name from voice code for AI prompts.
    
    Args:
        voice (str): Voice code (e.g., 'fr_001', 'en_us_001')
        
    Returns:
        str: Language name (e.g., 'French', 'English')
    """
    voice_to_language = {
        # French voices
        "fr_001": "French",
        "fr_002": "French",
        
        # German voices
        "de_001": "German", 
        "de_002": "German",
        
        # Spanish voices
        "es_002": "Spanish",
        "es_mx_002": "Spanish",
        
        # Portuguese voices
        "br_001": "Portuguese",
        "br_003": "Portuguese", 
        "br_004": "Portuguese",
        "br_005": "Portuguese",
        
        # English voices (default)
        "en_us_ghostface": "English",
        "en_us_chewbacca": "English",
        "en_us_c3po": "English",
        "en_us_stitch": "English",
        "en_us_stormtrooper": "English",
        "en_us_rocket": "English",
        "en_au_001": "English",
        "en_au_002": "English",
        "en_uk_001": "English",
        "en_uk_003": "English",
        "en_us_001": "English",
        "en_us_002": "English",
        "en_us_006": "English",
        "en_us_007": "English",
        "en_us_009": "English",
        "en_us_010": "English",
        "en_male_narration": "English",
        "en_male_funny": "English",
        "en_female_emotional": "English",
        
        # Asian voices
        "id_001": "Indonesian",
        "jp_001": "Japanese",
        "jp_003": "Japanese",
        "jp_005": "Japanese", 
        "jp_006": "Japanese",
        "kr_002": "Korean",
        "kr_003": "Korean",
        "kr_004": "Korean",
        
        # Singing voices (English)
        "en_female_f08_salut_damour": "English",
        "en_male_m03_lobby": "English",
        "en_female_f08_warmy_breeze": "English",
        "en_male_m03_sunshine_soon": "English",
    }
    
    # Extract base language from voice code
    base_voice = voice.split('_')[0] if '_' in voice else voice
    
    # Return mapped language or default to English
    return voice_to_language.get(voice, voice_to_language.get(base_voice, "English"))


def generate_structured_script(video_subject: str, paragraph_number: int, ai_model: str, voice: str, customPrompt: str, video_duration: int = 60, script_language: str = 'auto') -> dict:
    """
    Generate a structured script with sections and specific video requirements for each section.
    Version 2.0 Professional - Enhanced coherence between script sections and video content.

    Args:
        video_subject (str): The subject of the video.
        paragraph_number (int): The number of paragraphs to generate.
        ai_model (str): The AI model to use for generation.
        voice (str): The language/voice for the script.
        customPrompt (str): Custom prompt if provided.

    Returns:
        dict: Structured script with sections, each containing text and video requirements.
    """
    
    # Determine script language
    if script_language == 'auto':
        script_lang = get_language_from_voice(voice)
    else:
        # Map language codes to full names
        lang_map = {
            'en': 'English',
            'fr': 'French', 
            'de': 'German',
            'es': 'Spanish',
            'pt': 'Portuguese',
            'ja': 'Japanese',
            'ko': 'Korean',
            'id': 'Indonesian'
        }
        script_lang = lang_map.get(script_language, 'English')
    
    print(colored(f"🎭 Script language: {script_lang} (voice: {voice}, setting: {script_language})", "cyan"))

    if customPrompt:
        prompt = customPrompt
    else:
        prompt = """
        Generate a professional, structured script for a YouTube Short video.

        IMPORTANT: Return ONLY a valid JSON object with this exact structure:
        {
            "sections": [
                {
                    "id": "section_1",
                    "text": "The actual script text for this section",
                    "duration_estimate": "5-8 seconds",
                    "visual_theme": "Brief description of what should be shown visually",
                    "key_elements": ["element1", "element2"],
                    "mood": "energetic/calm/professional/etc",
                    "search_keywords": ["keyword1", "keyword2", "keyword3"]
                }
            ]
        }

        Requirements:
        - Divide the content into logical sections (typically 3-5 sections for a YouTube Short)
        - Each section should have a clear visual theme that can be matched with stock videos
        - Include specific search keywords that would find relevant stock footage
        - IMPORTANT: All search_keywords MUST be in {language} (not English) to find appropriate videos
        - For French content, use French keywords like "cuisine française", "chef cuisinier", etc.
        - For German content, use German keywords, etc.
        - Estimate realistic duration for voiceover (aim for sections totaling exactly {video_duration} seconds)
        - IMPORTANT: The sum of all section durations should equal {video_duration} seconds
        - For longer videos ({video_duration} > 60), create more detailed content with longer sections
        - For shorter videos ({video_duration} < 45), keep sections concise but complete
        - Focus on visual storytelling - what should the viewer SEE while hearing this text
        - Make sections flow naturally from one to another
        - Generate content in {language} only, including all keywords and descriptions

        Subject: {video_subject}
        Number of sections: {paragraph_number}
        Language: {language}
        Target duration: {video_duration} seconds

        Return ONLY the JSON object, no additional text, no markdown, no explanations.
        """.replace("{video_subject}", video_subject).replace("{paragraph_number}", str(paragraph_number)).replace("{language}", script_lang).replace("{video_duration}", str(video_duration))

    # Generate structured script
    response = generate_response(prompt, ai_model)

    # Clean the response - remove markdown code blocks
    response = response.strip()
    if response.startswith('```json'):
        response = response[7:]
    if response.startswith('```'):
        response = response[3:]
    if response.endswith('```'):
        response = response[:-3]
    response = response.strip()

    try:
        structured_script = json.loads(response)
        print(colored(f"✓ Generated structured script with {len(structured_script.get('sections', []))} sections", "green"))

        # Validate structure
        if 'sections' not in structured_script:
            raise ValueError("Missing 'sections' key in response")

        for i, section in enumerate(structured_script['sections']):
            if not all(key in section for key in ['text', 'visual_theme', 'search_keywords']):
                print(colored(f"⚠️ Section {i+1} missing required fields, attempting to fix...", "yellow"))
                # Try to fix incomplete sections
                if 'text' not in section:
                    section['text'] = f"Section {i+1} content"
                if 'visual_theme' not in section:
                    section['visual_theme'] = f"Visual content for section {i+1}"
                if 'search_keywords' not in section:
                    section['search_keywords'] = [video_subject.lower()]

        return structured_script

    except (json.JSONDecodeError, KeyError, ValueError) as e:
        print(colored(f"⚠️ Failed to parse structured script: {e}", "red"))
        print(colored("Using hardcoded fallback script generation...", "yellow"))

        # Create a hardcoded fallback script based on the subject
        fallback_sections = []
        subject_words = video_subject.lower().split()
        main_keyword = subject_words[0] if subject_words else "topic"

        for i in range(min(paragraph_number, 3)):  # Max 3 sections for short videos
            section_text = ""
            if i == 0:
                section_text = f"Welcome to this fascinating video about {video_subject}. Discover amazing insights and valuable information."
            elif i == 1:
                section_text = f"Learn more about the key aspects of {video_subject} and why it matters in today's world."
            else:
                section_text = f"Explore practical applications and see how {video_subject} can benefit you in real life."

            fallback_sections.append({
                "id": f"section_{i+1}",
                "text": section_text,
                "duration_estimate": "8-12 seconds",
                "visual_theme": f"Visual content related to {video_subject}",
                "key_elements": [video_subject.lower()],
                "mood": "professional",
                "search_keywords": [video_subject.lower(), f"{main_keyword} video", f"{main_keyword} content"]
            })

        return {"sections": fallback_sections}


def get_section_specific_search_terms(structured_script: dict, ai_model: str) -> dict:
    """
    Generate highly specific search terms for each script section to ensure video coherence.
    Version 2.0 Professional - Semantic matching between script content and visual elements.

    Args:
        structured_script (dict): The structured script with sections.
        ai_model (str): The AI model to use.

    Returns:
        dict: Search terms organized by section ID.
    """

    section_terms = {}

    for section in structured_script.get('sections', []):
        section_id = section['id']
        text = section['text']
        visual_theme = section['visual_theme']
        key_elements = section.get('key_elements', [])
        mood = section.get('mood', 'professional')

        # Build highly specific prompt for this section
        prompt = f"""
        Generate 3-5 highly specific search terms for stock video footage that would perfectly match this script section.

        Script section: "{text}"

        Visual theme: {visual_theme}
        Key elements: {', '.join(key_elements)}
        Mood/Tone: {mood}

        Requirements for search terms:
        - Each term should be 2-4 words maximum
        - Focus on VISUAL elements that can be shown in video
        - Include specific actions, objects, or scenes mentioned or implied
        - Consider the emotional tone and atmosphere
        - Prefer concrete, visual keywords over abstract concepts
        - Think about what a videographer would search for

        Return ONLY a JSON array of strings: ["term1", "term2", "term3"]

        Examples of good search terms:
        - "person running forest" (action + location)
        - "sunset ocean waves" (natural elements)
        - "business people meeting" (specific activity)
        - "technology circuit board" (technical elements)

        Do not include any explanation or additional text - return only the JSON array.
        """

        response = generate_response(prompt, ai_model)

        # Clean the response - remove markdown code blocks
        response = response.strip()
        if response.startswith('```json'):
            response = response[7:]
        if response.startswith('```'):
            response = response[3:]
        if response.endswith('```'):
            response = response[:-3]
        response = response.strip()

        try:
            terms = json.loads(response)
            if isinstance(terms, list) and all(isinstance(term, str) for term in terms):
                section_terms[section_id] = terms
                print(colored(f"✓ Section {section_id}: {terms}", "cyan"))
            else:
                # Fallback to basic terms
                section_terms[section_id] = section.get('search_keywords', [visual_theme.lower()])
                print(colored(f"⚠️ Section {section_id}: Using fallback terms {section_terms[section_id]}", "yellow"))

        except json.JSONDecodeError:
            # Fallback
            section_terms[section_id] = section.get('search_keywords', [visual_theme.lower()])
            print(colored(f"⚠️ Section {section_id}: JSON parse failed, using fallback {section_terms[section_id]}", "yellow"))

    return section_terms


def match_videos_to_sections(structured_script: dict, section_terms: dict, available_videos: dict, ai_model: str) -> dict:
    """
    Use AI to intelligently match the best video for each script section based on semantic coherence.
    Version 2.0 Professional - AI-powered video-script matching.

    Args:
        structured_script (dict): The structured script with sections.
        section_terms (dict): Search terms for each section.
        available_videos (dict): Dictionary of section_id -> list of video URLs.
        ai_model (str): AI model to use for matching.

    Returns:
        dict: Best video URL for each section.
    """

    section_matches = {}

    for section in structured_script.get('sections', []):
        section_id = section['id']
        section_text = section['text']
        visual_theme = section['visual_theme']
        mood = section.get('mood', 'professional')

        videos = available_videos.get(section_id, [])
        if not videos:
            print(colored(f"⚠️ No videos available for section {section_id}", "yellow"))
            section_matches[section_id] = None
            continue

        # If only one video, use it
        if len(videos) == 1:
            section_matches[section_id] = videos[0]
            continue

        # Use AI to rank videos for this section
        prompt = f"""
        Analyze these stock video options and choose the BEST match for this script section.

        SCRIPT SECTION: "{section_text}"

        VISUAL THEME: {visual_theme}
        DESIRED MOOD: {mood}

        AVAILABLE VIDEOS (numbered 1 to {len(videos)}):
        {chr(10).join([f"{i+1}. Video showing relevant visual content" for i in range(len(videos))])}

        Consider:
        - Semantic relevance to the script content
        - Visual coherence with the described scene
        - Emotional tone matching the mood
        - How well it supports the narrative flow

        Return ONLY the number (1, 2, 3, etc.) of the best matching video.
        Do not include any explanation, just the number.
        """

        try:
            response = generate_response(prompt, ai_model)
            choice = int(response.strip()) - 1  # Convert to 0-based index

            if 0 <= choice < len(videos):
                section_matches[section_id] = videos[choice]
                print(colored(f"✓ Section {section_id}: Selected video #{choice+1}", "green"))
            else:
                section_matches[section_id] = videos[0]  # Fallback to first
                print(colored(f"⚠️ Section {section_id}: Invalid choice, using first video", "yellow"))

        except (ValueError, IndexError):
            section_matches[section_id] = videos[0]  # Fallback
            print(colored(f"⚠️ Section {section_id}: AI matching failed, using first video", "yellow"))

    return section_matches


def generate_metadata(video_subject: str, script: str, ai_model: str) -> Tuple[str, str, List[str]]:
    """
    Generate metadata for a YouTube video, including the title, description, and keywords.

    Args:
        video_subject (str): The subject of the video.
        script (str): The script of the video.
        ai_model (str): The AI model to use for generation.

    Returns:
        Tuple[str, str, List[str]]: The title, description, and keywords for the video.
    """

    try:
        # Sanitize script for prompts
        sanitized_script = sanitize_script_for_prompt(script, max_length=100)

        # Build prompt for title
        title_prompt = f"""
        Generate a catchy and SEO-friendly title for a YouTube shorts video about {video_subject}.
        """

        # Generate title
        title = generate_response(title_prompt, ai_model).strip()

        # Build prompt for description
        description_prompt = f"""
        Write a brief and engaging description for a YouTube shorts video about {video_subject}.
        The video is based on the following script summary:
        {sanitized_script}
        """

        # Generate description
        description = generate_response(description_prompt, ai_model).strip()

        # Generate keywords (this function already sanitizes internally)
        keywords = get_search_terms(video_subject, 6, script, ai_model)

        return title, description, keywords

    except Exception as e:
        print(colored(f"⚠️ Error generating metadata: {e}", "yellow"))
        print(colored("Using fallback metadata...", "yellow"))

        # Fallback metadata
        title = f"Amazing {video_subject} Video"
        description = f"Check out this incredible video about {video_subject}! #Shorts #Viral"
        keywords = [video_subject.lower(), "amazing", "viral", "shorts"]

        return title, description, keywords
