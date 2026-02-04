import os
import json
import re
from typing import Dict, Optional, List, Any
from dotenv import load_dotenv
from datetime import datetime, timedelta

# Load environment variables
load_dotenv("../.env")

# Set environment variables
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY')

# Import transmission optimizer
from transmission_optimizer import get_optimizer, sanitize_text, monitor_ai_call

# Import AI libraries conditionally to avoid errors if not available
try:
    import google.generativeai as genai
    genai.configure(api_key=GOOGLE_API_KEY)
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

try:
    import openai
    openai.api_key = OPENAI_API_KEY
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

try:
    import g4f
    G4F_AVAILABLE = True
except ImportError:
    G4F_AVAILABLE = False


def colored(text, color):
    """Simple colored output function"""
    return text


def sanitize_prompt(prompt: str) -> str:
    """
    Sanitize prompts to prevent information leakage.
    Removes or masks sensitive information from prompts.

    Args:
        prompt (str): The original prompt

    Returns:
        str: Sanitized prompt safe for external AI services
    """
    # Remove API keys and sensitive patterns
    prompt = re.sub(r'API_KEY\s*[:=]\s*["\']?[^"\']*["\']?', 'API_KEY: [REDACTED]', prompt, flags=re.IGNORECASE)
    prompt = re.sub(r'key\s*[:=]\s*["\']?[^"\']*["\']?', 'key: [REDACTED]', prompt, flags=re.IGNORECASE)
    prompt = re.sub(r'token\s*[:=]\s*["\']?[^"\']*["\']?', 'token: [REDACTED]', prompt, flags=re.IGNORECASE)

    # Remove file paths that might contain sensitive info
    prompt = re.sub(r'[A-Za-z]:\\[^\s\'"]*', '[PATH REDACTED]', prompt)
    prompt = re.sub(r'/[^\s\'"]*', '[PATH REDACTED]', prompt)

    # Remove email addresses
    prompt = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[EMAIL REDACTED]', prompt)

    return prompt


class AIOrchestrator:
    """
    Orchestrates AI model interactions with cost optimization and smart routing.

    Features:
    - Primary: G4F (free, multiple providers)
    - Secondary: Gemini Pro (free, limited quota)
    - Premium: OpenAI GPT-4o (paid, quota management)
    - Caching: In-memory response cache to reduce API calls
    - Quotas: 5 OpenAI calls per session with automatic fallback
    - Sanitization: All prompts are sanitized before sending to external services
    - Error Handling: Graceful fallback between services
    """

    def __init__(self, openai_quota: int = 1000):
        """
        Initialize the AI Orchestrator.

        Args:
            openai_quota (int): Maximum number of OpenAI calls per session (default: 5)
        """
        self.openai_quota = openai_quota
        self.openai_calls_used = 0
        self.cache: Dict[str, str] = {}
        self.session_start = datetime.now()
        self.default_model = "g4f"  # Default to free G4F
        self.valid_models = {"g4f", "gemini", "openai-gpt4o", "openai", "gpt-4o", "gpt4o"}

        # Track model availability
        self.models_available = {
            'g4f': G4F_AVAILABLE,
            'gemini': GEMINI_AVAILABLE,
            'openai': OPENAI_AVAILABLE
        }

        print(colored(f"[Orchestrator] Available models: {', '.join([k for k, v in self.models_available.items() if v])}", "blue"))
        print(colored(f"[Orchestrator] Initialized with OpenAI quota: {openai_quota} calls/session", "blue"))
    
    def _normalize_model_name(self, ai_model: str) -> str:
        """Normalize user-provided model names and fall back when unknown."""
        normalized = (ai_model or "").lower()
        if normalized not in self.valid_models:
            print(colored(f"[Orchestrator] Unknown model '{ai_model}'. Defaulting to {self.default_model}.", "yellow"))
            return self.default_model
        return normalized
        
    def _get_cache_key(self, prompt: str, model: str, response_format: Optional[Dict[str, Any]] = None) -> str:
        """Generate a cache key from prompt and model."""
        format_key = json.dumps(response_format, sort_keys=True) if response_format else ""
        return f"{model}:{hash((prompt, format_key))}"
    
    def _check_cache(self, prompt: str, model: str, response_format: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """Check if response is in cache."""
        cache_key = self._get_cache_key(prompt, model, response_format)
        return self.cache.get(cache_key)
    
    def _invalidate_cache(self, prompt: str, model: str, response_format: Optional[Dict[str, Any]] = None) -> None:
        """Remove response from cache."""
        sanitized_prompt = sanitize_text(prompt)
        cache_key = self._get_cache_key(sanitized_prompt, model, response_format)
        if cache_key in self.cache:
            del self.cache[cache_key]
            print(colored(f"[Cache] Invalidated cache for {model}", "yellow"))
    
    def _cache_response(self, prompt: str, model: str, response: str, response_format: Optional[Dict[str, Any]] = None) -> None:
        """Store response in cache."""
        cache_key = self._get_cache_key(prompt, model, response_format)
        self.cache[cache_key] = response
        print(colored(f"[Cache] Stored response for {model}", "cyan"))

    def invalidate_cache_entry(self, prompt: str, ai_model: str, response_format: Optional[Dict[str, Any]] = None) -> None:
        """Public helper to invalidate cached entries with consistent normalization."""
        normalized_model = self._normalize_model_name(ai_model)
        self._invalidate_cache(prompt, normalized_model, response_format=response_format)

    def _should_retry_without_response_format(self, error: Exception) -> bool:
        """Detect OpenAI errors that stem from unsupported response_format usage."""
        status_code = getattr(error, 'status_code', None)
        message = str(error).lower()
        if status_code == 400:
            # OpenAI typically returns 400 for unsupported structured outputs
            keywords = ["response_format", "json", "structured", "schema"]
            if any(keyword in message for keyword in keywords):
                return True
        return False
    
    def _generate_with_g4f(self, prompt: str) -> Optional[str]:
        """
        Generate response using G4F (free, multiple providers).

        Args:
            prompt (str): The prompt to send to G4F

        Returns:
            Optional[str]: The generated response or None on failure
        """
        if not G4F_AVAILABLE:
            print(colored("[G4F] G4F library not available", "yellow"))
            return None

        try:
            # Try different G4F providers in order of reliability
            providers_to_try = [
                g4f.Provider.Gemini,      # Google's Gemini through G4F
                g4f.Provider.DeepAi,      # DeepAI
                g4f.Provider.ChatGptEs,   # ChatGPT Spanish
                g4f.Provider.GptGo,       # GPT Go
            ]

            for provider in providers_to_try:
                try:
                    print(colored(f"[G4F] Trying provider: {provider.__name__}", "blue"))

                    response = g4f.ChatCompletion.create(
                        model=g4f.models.gpt_4o,  # Use GPT-4o model
                        messages=[{"role": "user", "content": prompt}],
                        provider=provider,
                        timeout=30  # 30 second timeout
                    )

                    if response and isinstance(response, str) and len(response.strip()) > 0:
                        print(colored(f"[G4F] Successfully generated response using {provider.__name__}", "green"))
                        return response.strip()

                except Exception as e:
                    print(colored(f"[G4F] Provider {provider.__name__} failed: {str(e)}", "yellow"))
                    continue

            print(colored("[G4F] All providers failed", "red"))
            return None

        except Exception as e:
            print(colored(f"[G4F] Provider unavailable", "yellow"))
            return None

    def _generate_with_gemini(self, prompt: str) -> Optional[str]:
        """
        Generate response using Google Gemini (free).
        Tries available models in order of preference
        
        Args:
            prompt (str): The prompt to send to Gemini
            
        Returns:
            Optional[str]: The generated response or None on failure
        """
        try:
            # Try available models in order of preference (fastest first)
            models_to_try = [
                'gemini-2.0-flash',        # Fast and capable
                'gemini-2.5-flash-lite',   # Lite version
                'gemini-2.5-flash',        # Latest fast model
                'gemini-2.5-pro',          # More capable but slower
                'gemini-pro',              # Legacy fallback
            ]
            model_obj = None
            used_model = None
            
            for model_name in models_to_try:
                try:
                    model_obj = genai.GenerativeModel(model_name)
                    used_model = model_name
                    print(colored(f"[Gemini] Using model: {model_name}", "blue"))
                    break
                except Exception as e:
                    print(colored(f"[Gemini] Model {model_name} not available: {str(e)}", "yellow"))
                    continue
            
            if not model_obj:
                raise ValueError(f"No compatible Gemini model found. Tried: {models_to_try}")
            
            # Configure strict generation parameters
            generation_config = genai.types.GenerationConfig(
                temperature=0.1,
                max_output_tokens=4000,
                top_p=0.1,
            )
            
            response = model_obj.generate_content(
                prompt,
                generation_config=generation_config
            )
            result = response.text
            print(colored(f"[Gemini {used_model}] Successfully generated response", "green"))
            return result
        except Exception as e:
            print(colored(f"[Gemini] API quota exceeded or unavailable", "yellow"))
            return None
    
    def _generate_with_openai(self, prompt: str, model_name: str = "gpt-4o", response_format: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """
        Generate response using OpenAI GPT-4o.
        
        Args:
            prompt (str): The prompt to send to OpenAI
            model_name (str): The OpenAI model to use (default: gpt-4o)
            
        Returns:
            Optional[str]: The generated response or None on failure
        """
        try:
            # Check if we've exceeded the quota
            if self.openai_calls_used >= self.openai_quota:
                print(colored(
                    f"[OpenAI] Quota exceeded ({self.openai_calls_used}/{self.openai_quota}). "
                    f"Falling back to Gemini Pro.",
                    "yellow"
                ))
                return self._generate_with_gemini(prompt)
            
            request_args: Dict[str, Any] = {
                "model": model_name,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.1,
                "max_tokens": 4000,
                "top_p": 0.1,
            }
            if response_format:
                request_args["response_format"] = response_format

            response = openai.chat.completions.create(**request_args)
            
            self.openai_calls_used += 1
            result = response.choices[0].message.content
            print(colored(
                f"[OpenAI {model_name}] Successfully generated response "
                f"({self.openai_calls_used}/{self.openai_quota} calls used)",
                "green"
            ))
            return result
        except Exception as e:
            if response_format and self._should_retry_without_response_format(e):
                print(colored("[OpenAI] Structured output rejected, retrying without response_format...", "yellow"))
                return self._generate_with_openai(prompt, model_name, response_format=None)

            print(colored(f"[OpenAI] Request failed: {e}", "yellow"))
            return self._generate_with_gemini(prompt)
    
    @monitor_ai_call
    def generate_response(self, prompt: str, ai_model: str = "g4f", response_format: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """
        Generate a response using the specified AI model with intelligent routing.

        Implements:
        - Smart routing: G4F (free) -> Gemini (free) -> OpenAI (paid)
        - Sanitization: All prompts are sanitized before sending to external services
        - Caching: Responses are cached to avoid duplicate API calls
        - Fallback: Automatic fallback through all available models
        - Quota management: Automatic switching when quotas are exceeded

        Args:
            prompt (str): The prompt to generate a response for
            ai_model (str): The AI model to use ("g4f", "gemini", or "openai-gpt4o")

        Returns:
            Optional[str]: The generated response or None on failure
        """
        # Sanitize the prompt first
        sanitized_prompt = sanitize_text(prompt)
        if sanitized_prompt != prompt:
            print(colored("[Security] Prompt sanitized for external API call", "cyan"))

        # Normalize model name
        normalized_model = self._normalize_model_name(ai_model)

        # Check cache first
        cached_response = self._check_cache(sanitized_prompt, normalized_model, response_format)
        if cached_response:
            print(colored(f"[Cache Hit] Returning cached response for {normalized_model}", "cyan"))
            return cached_response

        response: Optional[str] = None

        # Route based on selected model
        if normalized_model in ["openai-gpt4o", "openai", "gpt-4o", "gpt4o"]:
            # User explicitly chose OpenAI - use it directly with their API key
            print(colored("[Orchestrator] Using OpenAI directly (user choice)...", "blue"))
            if self.models_available['openai']:
                response = self._generate_with_openai(sanitized_prompt, "gpt-4o", response_format=response_format)
                if response:
                    print(colored("[Orchestrator] OpenAI succeeded!", "green"))
                else:
                    print(colored("[Orchestrator] OpenAI failed!", "red"))
            else:
                print(colored("[Orchestrator] OpenAI not available!", "red"))
        else:
            # Default routing: G4F -> Gemini -> OpenAI
            # Always try G4F first (free and unlimited)
            if self.models_available['g4f']:
                print(colored("[Orchestrator] Trying G4F first (free)...", "blue"))
                response = self._generate_with_g4f(sanitized_prompt)
                if response:
                    print(colored("[Orchestrator] G4F succeeded!", "green"))
                else:
                    print(colored("[Orchestrator] G4F failed, trying Gemini...", "yellow"))

            # If G4F failed or not available, try Gemini
            if not response and self.models_available['gemini']:
                response = self._generate_with_gemini(sanitized_prompt)
                if response:
                    print(colored("[Orchestrator] Gemini succeeded!", "green"))
                else:
                    print(colored("[Orchestrator] Gemini failed, trying OpenAI...", "yellow"))

            # If all free options failed, try OpenAI (with quota check)
            if not response and self.models_available['openai']:
                response = self._generate_with_openai(sanitized_prompt, "gpt-4o", response_format=response_format)
                if response:
                    print(colored("[Orchestrator] OpenAI succeeded!", "green"))
                else:
                    print(colored("[Orchestrator] All models failed!", "red"))

        # Cache successful response
        if response:
            self._cache_response(sanitized_prompt, normalized_model, response, response_format)

        return response
    
    def get_quota_status(self) -> Dict:
        """
        Get the current quota status.
        
        Returns:
            Dict: Contains openai_calls_used, openai_quota, remaining_quota, and session_duration
        """
        session_duration = datetime.now() - self.session_start
        return {
            "openai_calls_used": self.openai_calls_used,
            "openai_quota": self.openai_quota,
            "remaining_quota": max(0, self.openai_quota - self.openai_calls_used),
            "session_duration": str(session_duration),
            "cache_size": len(self.cache)
        }
    
    def reset_quota(self) -> None:
        """Reset the OpenAI quota for a new session."""
        self.openai_calls_used = 0
        self.session_start = datetime.now()
        print(colored("[Orchestrator] Quota reset for new session", "cyan"))
    
    def clear_cache(self) -> None:
        """Clear the response cache."""
        self.cache.clear()
        print(colored("[Orchestrator] Cache cleared", "cyan"))


# Global orchestrator instance
_orchestrator_instance: Optional[AIOrchestrator] = None


def get_orchestrator(openai_quota: int = 10) -> AIOrchestrator:
    """
    Get or create the global orchestrator instance.
    
    Args:
        openai_quota (int): Maximum number of OpenAI calls per session
        
    Returns:
        AIOrchestrator: The global orchestrator instance
    """
    global _orchestrator_instance
    if _orchestrator_instance is None:
        _orchestrator_instance = AIOrchestrator(openai_quota=openai_quota)
        print(colored(
            f"[Orchestrator] Initialized with OpenAI quota: {openai_quota} calls/session",
            "blue"
        ))
    return _orchestrator_instance
