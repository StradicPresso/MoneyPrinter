import re
import os
import json
from typing import Tuple, List, Optional
from dotenv import load_dotenv

# Import the AI Orchestrator for unified API management
from ai_orchestrator import get_orchestrator, colored

# Import JSON schemas for validation
from json_schemas import validate_json_response, get_schema_as_json, get_circuit_breaker_status, get_fallback_prompt

# Load environment variables
load_dotenv("../.env")

# Initialize the AI Orchestrator with unlimited OpenAI quota
orchestrator = get_orchestrator(openai_quota=50)  # Higher quota for reliability

# Mapping between frontend model names and orchestrator identifiers
MODEL_MAPPING = {
    "g4f": "g4f",
    "gemini": "gemini",
    "gemini-pro": "gemini",
    "gemini pro": "gemini",
    "gemmini": "gemini",
    "openai-gpt4o": "openai-gpt4o",
    "openai": "openai-gpt4o",
    "gpt-4o": "openai-gpt4o",
    "gpt4o": "openai-gpt4o",
    "gpt4": "openai-gpt4o",
}

JSON_ENFORCED_MODELS = set()

EMERGENCY_LANGUAGE_ASSETS = {
    "French": {
        "body_templates": [
            "Accroche {index} : {detail} autour de {subject} crée immédiatement la curiosité.",
            "Ensuite, on met en lumière {detail} pour montrer pourquoi {subject} compte aujourd'hui.",
            "On conclut en rappelant que {detail} transforme la façon d'aborder {subject}."
        ],
        "details": [
            "l'origine surprenante",
            "un geste concret à appliquer",
            "la conséquence la plus visuelle"
        ],
        "visual_theme": "Plans immersifs sur {subject}, alternant gros plans, texte et mouvements rapides",
        "keyword_suffix": "tendance",
        "core_keyword": "conseil express",
        "mood": "energetic"
    },
    "English": {
        "body_templates": [
            "Hook {index}: highlight {detail} about {subject} to grab instant attention.",
            "Then reinforce the idea with {detail} so viewers can picture {subject} clearly.",
            "Close with {detail} to leave a memorable takeaway about {subject}."
        ],
        "details": [
            "the unexpected origin",
            "a quick action viewers can take",
            "the most visual outcome"
        ],
        "visual_theme": "Dynamic shots of {subject} mixed with bold typography and kinetic zooms",
        "keyword_suffix": "viral",
        "core_keyword": "short insight",
        "mood": "professional"
    }
}


def normalize_model_name(ai_model: str) -> str:
    """Normalize model aliases to orchestrator identifiers."""
    if not ai_model:
        return "g4f"
    return MODEL_MAPPING.get(ai_model.lower(), "g4f")


def should_force_json(schema_name: Optional[str], normalized_model: str) -> bool:
    """Determine if we can instruct the provider to respond with JSON."""
    return bool(schema_name) and normalized_model in JSON_ENFORCED_MODELS


def invalidate_cached_response(prompt: str, ai_model: str, schema_name: Optional[str] = None) -> None:
    """Invalidate cached AI responses when downstream validation fails."""
    normalized_model = normalize_model_name(ai_model)
    response_format = {"type": "json_object"} if should_force_json(schema_name, normalized_model) else None
    orchestrator.invalidate_cache_entry(prompt, normalized_model, response_format=response_format)


def generate_response(prompt: str, ai_model: str, schema_name: str = None) -> str:
    """
    Generate a response using the AI Orchestrator with optional JSON validation.

    Args:
        prompt (str): The prompt to generate a response for.
        ai_model (str): The AI model to use for generation.
        schema_name (str, optional): Schema name for JSON validation.

    Returns:
        str: The response from the AI model.
    """
    # Normalize the model name - default to G4F (free)
    normalized_model = normalize_model_name(ai_model)

    # Determine if we can enforce JSON output (OpenAI only)
    response_format = {"type": "json_object"} if should_force_json(schema_name, normalized_model) else None

    # Use orchestrator to generate response
    response = orchestrator.generate_response(prompt, normalized_model, response_format=response_format)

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

    # Initialize search_terms to avoid UnboundLocalError
    search_terms = []

    # Generate search terms
    response = generate_response(prompt, ai_model, schema_name='search_terms')
    print(response)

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

    # Initialize search_terms to avoid UnboundLocalError
    search_terms = []

    # Generate search terms
    response = generate_response(prompt, ai_model, schema_name='search_terms')
    print(response)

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


def build_emergency_structured_script(video_subject: str, paragraph_number: int, video_duration: int, script_lang: str) -> dict:
    """Create a deterministic structured script when AI generation fails."""
    assets = EMERGENCY_LANGUAGE_ASSETS.get(script_lang, EMERGENCY_LANGUAGE_ASSETS["English"])
    subject_clean = video_subject.strip() or "cette histoire"
    sections = []
    paragraph_number = max(1, min(paragraph_number, 8))
    base_duration = max(5, video_duration // paragraph_number) if video_duration else 10
    remainder = max(0, video_duration - base_duration * paragraph_number)

    for idx in range(paragraph_number):
        detail = assets["details"][idx % len(assets["details"])]
        template = assets["body_templates"][idx % len(assets["body_templates"])]
        text = template.format(subject=subject_clean, detail=detail, index=idx + 1)
        duration = base_duration + (1 if idx < remainder else 0)
        keywords = [
            subject_clean.lower(),
            f"{subject_clean.lower()} {assets['keyword_suffix']}",
            assets["core_keyword"]
        ]

        sections.append({
            "id": f"section_{idx + 1}",
            "text": text,
            "visual_theme": assets["visual_theme"].format(subject=subject_clean),
            "search_keywords": keywords,
            "duration_estimate": f"{duration}s",
            "key_elements": [subject_clean, detail, "impact"],
            "mood": assets["mood"]
        })

    return {"sections": sections}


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
        base_prompt = customPrompt
    else:
        schema_json = get_schema_as_json('script')
        base_prompt = f"""
        Generate a professional storyboard script for a YouTube Short video, structured like a cinematic storyboard with clear visual scenes.

        CRITICAL: Respond ONLY with a valid JSON object that conforms exactly to this schema:
        {schema_json}

        Requirements for professional storyboard creation:
        - Divide the content into logical storyboard panels/scenes (typically 3-5 scenes for a YouTube Short)
        - Each scene should have a clear visual theme that can be matched with stock videos
        - Include specific search keywords that would find relevant stock footage
        - IMPORTANT: All search_keywords MUST be in {script_lang} (not English) to find appropriate videos
        - For French content, use French keywords like "cuisine française", "chef cuisinier", etc.
        - For German content, use German keywords, etc.
        - Estimate realistic duration for voiceover (aim for scenes totaling exactly {video_duration} seconds)
        - IMPORTANT: The sum of all scene durations should equal {video_duration} seconds
        - For longer videos ({video_duration} > 60), create more detailed scenes with longer durations
        - For shorter videos ({video_duration} < 45), keep scenes concise but complete
        - Focus on visual storytelling - describe what the viewer SEES in each scene while hearing the narration
        - Make scenes flow naturally like a professional storyboard: introduction → development → climax → conclusion
        - Include visual transitions between scenes for cinematic flow
        - Generate content in {script_lang} only, including all keywords and descriptions

        Subject: {video_subject}
        Number of scenes: {paragraph_number}
        Language: {script_lang}
        Target duration: {video_duration} seconds

        CRITICAL: Return ONLY the JSON object, no additional text, no markdown, no explanations, no code blocks. Just the raw JSON that validates against the schema above.
        """

    fallback_prompt = get_fallback_prompt('script', base_prompt, script_lang)
    fallback_prompt += f"\nSubject: {video_subject}\nLanguage: {script_lang}\nTarget duration: {video_duration} seconds\n"

    prompt_variants = [
        ("primary", base_prompt),
        ("fallback", fallback_prompt)
    ]

    # Generate structured script with intelligent retry logic
    max_retries = 3
    successful_response = None
    successful_prompt_text = None

    circuit_status = get_circuit_breaker_status()

    if circuit_status['is_open']:
        print(colored(f"🚫 Circuit breaker is OPEN (failure rate: {circuit_status['failure_rate']:.1%})", "red"))
        print(colored("Using emergency fallback script", "yellow"))
        return build_emergency_structured_script(video_subject, paragraph_number, video_duration, script_lang)

    for prompt_label, current_prompt in prompt_variants:
        for attempt in range(1, max_retries + 1):
            try:
                response = generate_response(current_prompt, ai_model, schema_name='script')

                cleaned_response = (response or "").strip()
                if cleaned_response.startswith('```json'):
                    cleaned_response = cleaned_response[7:]
                elif cleaned_response.startswith('```'):
                    cleaned_response = cleaned_response[3:]
                if cleaned_response.endswith('```'):
                    cleaned_response = cleaned_response[:-3]
                cleaned_response = cleaned_response.strip()

                json_match = re.search(r'\{.*\}', cleaned_response, re.DOTALL)
                if json_match:
                    cleaned_response = json_match.group(0)

                if not cleaned_response or not cleaned_response.startswith('{'):
                    raise ValueError("Response does not appear to contain JSON")

                json.loads(cleaned_response)
                print(colored("✓ Early JSON validation passed", "green"))

                if not response or response == "Unable to generate response at this time. Please try again.":
                    print(colored(f"⚠️ Attempt {attempt}/{max_retries} ({prompt_label}): Empty response", "yellow"))
                    continue

                is_valid, error_msg = validate_json_response(cleaned_response, 'script')
                if is_valid:
                    successful_response = cleaned_response
                    successful_prompt_text = current_prompt
                    break
                else:
                    print(colored(f"⚠️ Attempt {attempt}/{max_retries} ({prompt_label}): Schema validation failed: {error_msg}", "yellow"))
            except (json.JSONDecodeError, ValueError) as early_error:
                print(colored(f"⚠️ Attempt {attempt}/{max_retries} ({prompt_label}): Early JSON validation failed: {early_error}", "yellow"))
                invalidate_cached_response(current_prompt, ai_model, schema_name='script')
                continue

        if attempt == max_retries and not successful_response:
            print(colored(f"⚠️ Exhausted attempts for {prompt_label} prompt", "yellow"))

        if successful_response:
            break

        if attempt == max_retries:
            invalidate_cached_response(current_prompt, ai_model, schema_name='script')

        # Loop continues to next prompt variant

    if not successful_response:
        normalized_model = normalize_model_name(ai_model)
        if normalized_model != 'openai-gpt4o':
            print(colored("Retrying with OpenAI as final attempt...", "yellow"))
            return generate_structured_script(video_subject, paragraph_number, 'openai-gpt4o', voice, customPrompt, video_duration, script_language)

        print(colored("All AI attempts failed, returning emergency structured script", "red"))
        return build_emergency_structured_script(video_subject, paragraph_number, video_duration, script_lang)

    try:
        structured_script = json.loads(successful_response)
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
        # Invalidate cache for this prompt since the cached response is invalid
        invalidate_cached_response(successful_prompt_text or base_prompt, ai_model, schema_name='script')
        normalized_model = normalize_model_name(ai_model)
        if normalized_model != 'openai-gpt4o':
            print(colored("Retrying with OpenAI...", "yellow"))
            return generate_structured_script(video_subject, paragraph_number, 'openai-gpt4o', voice, customPrompt, video_duration, script_language)
        print(colored("OpenAI also failed, returning emergency script", "red"))
        return build_emergency_structured_script(video_subject, paragraph_number, video_duration, script_lang)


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
        schema_json = get_schema_as_json('search_terms')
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
        - ALL search terms MUST be in the SAME LANGUAGE as the script section (e.g., if script is in French, use French terms like "château médiéval", "pierres anciennes", "forêt mystérieuse")

        Examples for medieval castle theme:
        - "château médiéval brume" (castle in fog)
        - "murs anciens hantés" (haunted old walls)
        - "exploration château sombre" (dark castle exploration)
        - "fantôme château français" (ghost in French castle)

        CRITICAL: Respond ONLY with a valid JSON array that conforms exactly to this schema:
        {schema_json}

        Do not include any explanation or additional text - return only the JSON array.
        """

        # Generate with intelligent retry
        max_retries = 3
        fallback_used = False

        for attempt in range(max_retries):
            # Check circuit breaker
            circuit_status = get_circuit_breaker_status()

            if circuit_status['is_open']:
                print(colored(f"🚫 Circuit breaker OPEN for search terms (failure rate: {circuit_status['failure_rate']:.1%})", "red"))
                section_terms[section_id] = [text.lower()[:20], 'video', 'content']
                break

            # No fallback prompt - force failure and retry with OpenAI
            # if attempt == max_retries - 1 and not fallback_used:
            #     print(colored(f"🔄 Section {section_id} attempt {attempt + 1}/{max_retries}: Using fallback prompt", "yellow"))
            #     prompt = get_fallback_prompt('search_terms', prompt, 'fr' if 'fr' in text.lower() else 'en')
            #     fallback_used = True
            #     attempt = -1  # Reset for fallback attempt
            #     continue

            response = generate_response(prompt, ai_model, schema_name='search_terms')

            # Clean the response - remove markdown code blocks
            response = response.strip()
            if response.startswith('```json'):
                response = response[7:]
            if response.startswith('```'):
                response = response[3:]
            if response.endswith('```'):
                response = response[:-3]
            response = response.strip()

            # Validate
            is_valid, error_msg = validate_json_response(response, 'search_terms')
            if is_valid:
                terms = json.loads(response)
                section_terms[section_id] = terms
                print(colored(f"✓ Section {section_id}: {terms}", "cyan"))
                break
            else:
                print(colored(f"⚠️ Section {section_id} attempt {attempt + 1}/{max_retries}: Validation failed: {error_msg}", "yellow"))
                if attempt == max_retries - 1:
                    print(colored(f"⚠️ Section {section_id}: JSON parse failed, using fallback ['{text.lower()[:20]}', 'video', 'content']", "yellow"))
                    section_terms[section_id] = [text.lower()[:20], 'video', 'content']
        else:
            # Fallback to basic terms
            section_terms[section_id] = section.get('search_keywords', [visual_theme.lower()])
            print(colored(f"⚠️ Section {section_id}: Using fallback terms {section_terms[section_id]}", "yellow"))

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
        SEARCH TERMS FOR THIS SECTION: {', '.join(section_terms.get(section_id, []))}

        AVAILABLE VIDEOS (numbered 1 to {len(videos)}):
        {chr(10).join([f"{i+1}. Video from search term: {section_terms.get(section_id, ['unknown'])[min(i, len(section_terms.get(section_id, []))-1)]}" for i in range(len(videos))])}

        Consider:
        - Direct relevance to the search terms and script content
        - Logical flow: Does the video visually follow the narrative thread of the text?
        - Coherence for human viewers: Images should make sense in sequence with the spoken words
        - Emotional and visual alignment with the theme and mood
        - STRICT THEME COMPLIANCE: Ensure videos directly relate to the VISUAL THEME ({visual_theme}) and avoid any unrelated or off-topic content like sports, modern activities, or mismatched subjects.

        Return ONLY the number (1, 2, 3, etc.) of the best matching video that ensures logical storytelling.
        Do not include any explanation, just the number.
        """

        try:
            response = generate_response(prompt, ai_model, schema_name='metadata')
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

        # Build prompt for metadata
        schema_json = get_schema_as_json('metadata')
        prompt = f"""
        Generate metadata for a YouTube Shorts video about {video_subject}.

        The video is based on the following script summary:
        {sanitized_script}

        CRITICAL: Respond ONLY with a valid JSON object that conforms exactly to this schema:
        {schema_json}

        Requirements:
        - Title should be catchy, SEO-friendly, and under 100 characters
        - Description should be engaging, under 500 characters, and include relevant hashtags
        - Keywords should be relevant search terms for YouTube discovery
        - All content should be in the same language as the video subject

        Return only the JSON object, no additional text.
        """

        # Generate with intelligent retry
        max_retries = 3
        fallback_used = False

        for attempt in range(max_retries):
            # Check circuit breaker
            circuit_status = get_circuit_breaker_status()

            if circuit_status['is_open']:
                print(colored(f"🚫 Circuit breaker OPEN for metadata (failure rate: {circuit_status['failure_rate']:.1%})", "red"))
                break  # Will use fallback below

            # No fallback prompt - force failure and retry with OpenAI
            # if attempt == max_retries - 1 and not fallback_used:
            #     print(colored(f"🔄 Metadata attempt {attempt + 1}/{max_retries}: Using fallback prompt", "yellow"))
            #     prompt = get_fallback_prompt('metadata', prompt, 'fr' if 'fr' in video_subject.lower() else 'en')
            #     fallback_used = True
            #     attempt = -1  # Reset for fallback attempt
            #     continue

            response = generate_response(prompt, ai_model)

            # Clean response
            response = response.strip()
            if response.startswith('```json'):
                response = response[7:]
            if response.startswith('```'):
                response = response[3:]
            if response.endswith('```'):
                response = response[:-3]
            response = response.strip()

            # Validate
            is_valid, error_msg = validate_json_response(response, 'metadata')
            if is_valid:
                metadata = json.loads(response)
                return metadata['title'], metadata['description'], metadata['keywords']
            else:
                print(colored(f"⚠️ Metadata attempt {attempt + 1}/{max_retries}: Validation failed: {error_msg}", "yellow"))
                if attempt == max_retries - 1:
                    print(colored("All metadata generation attempts failed, using fallback", "yellow"))

    except Exception as e:
        print(colored(f"⚠️ Error generating metadata: {e}", "yellow"))

    # Fallback metadata
    print(colored("Using fallback metadata...", "yellow"))
    title = f"Amazing {video_subject} Video"
    description = f"Check out this incredible video about {video_subject}! #Shorts #Viral"
    keywords = [video_subject.lower(), "amazing", "viral", "shorts"]

    return title, description, keywords
