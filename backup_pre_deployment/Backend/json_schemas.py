"""
JSON Schemas for AI Response Validation
Ensures strict compliance with expected data structures for reliable parsing.
"""

import json
import time
import logging
from typing import Dict, Any, Tuple, Optional
from jsonschema import validate, ValidationError, SchemaError
from functools import lru_cache

logger = logging.getLogger(__name__)

# Circuit breaker for validation failures
class ValidationCircuitBreaker:
    """Circuit breaker to prevent cascade failures when validation consistently fails."""

    def __init__(self, failure_threshold: float = 0.5, time_window: int = 3600):
        self.failure_threshold = failure_threshold  # 50% failure rate
        self.time_window = time_window  # 1 hour
        self.failures = []
        self.is_open = False

    def record_attempt(self, success: bool):
        """Record a validation attempt."""
        current_time = time.time()
        self.failures.append((current_time, success))

        # Clean old records
        cutoff_time = current_time - self.time_window
        self.failures = [(t, s) for t, s in self.failures if t > cutoff_time]

        # Check if circuit should open
        if len(self.failures) >= 10:  # Minimum attempts
            recent_failures = [s for _, s in self.failures]
            failure_rate = 1 - (sum(recent_failures) / len(recent_failures))

            if failure_rate > self.failure_threshold:
                self.is_open = True
                logger.warning(f"🚨 Circuit breaker OPENED: {failure_rate:.1%} failure rate > {self.failure_threshold:.0%}")
            elif self.is_open and failure_rate < self.failure_threshold * 0.8:
                self.is_open = False
                logger.info(f"✅ Circuit breaker CLOSED: {failure_rate:.1%} failure rate normalized")

    def should_attempt(self) -> bool:
        """Check if validation should be attempted."""
        return not self.is_open

# Global circuit breaker instance
_circuit_breaker = ValidationCircuitBreaker()

# Script Generation Schema
SCRIPT_SCHEMA = {
    "type": "object",
    "properties": {
        "sections": {
            "type": "array",
            "minItems": 1,
            "maxItems": 10,
            "items": {
                "type": "object",
                "properties": {
                    "id": {
                        "type": "string",
                        "pattern": "^section_\\d+$"
                    },
                    "text": {
                        "type": "string",
                        "minLength": 10
                    },
                    "duration_estimate": {
                        "type": "string",
                        "minLength": 5
                    },
                    "visual_theme": {
                        "type": "string",
                        "minLength": 5
                    },
                    "key_elements": {
                        "type": "array",
                        "items": {
                            "type": "string"
                        }
                    },
                    "mood": {
                        "type": "string",
                        "enum": ["energetic", "calm", "professional", "dramatic", "funny", "inspirational"]
                    },
                    "search_keywords": {
                        "type": "array",
                        "items": {
                            "type": "string"
                        },
                        "minItems": 3,
                        "maxItems": 5
                    }
                },
                "required": ["id", "text", "visual_theme", "search_keywords"]
            }
        }
    },
    "required": ["sections"]
}

# Search Terms Schema (for section-specific terms)
SEARCH_TERMS_SCHEMA = {
    "type": "array",
    "items": {
        "type": "string",
        "minLength": 2,
        "maxLength": 50
    },
    "minItems": 3,
    "maxItems": 5
}

# Metadata Schema
METADATA_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {
            "type": "string",
            "minLength": 10,
            "maxLength": 100
        },
        "description": {
            "type": "string",
            "minLength": 50,
            "maxLength": 500
        },
        "keywords": {
            "type": "array",
            "items": {
                "type": "string",
                "minLength": 2,
                "maxLength": 30
            },
            "minItems": 3,
            "maxItems": 15
        }
    },
    "required": ["title", "description", "keywords"]
}

# Video Matching Schema
VIDEO_MATCHING_SCHEMA = {
    "type": "object",
    "patternProperties": {
        "^section_\\d+$": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "format": "uri"},
                    "duration": {"type": "number", "minimum": 1},
                    "score": {"type": "number", "minimum": 0, "maximum": 100}
                },
                "required": ["url", "duration"]
            },
            "minItems": 1
        }
    }
}

def get_schema(schema_name: str) -> Dict[str, Any]:
    """
    Get a JSON schema by name with caching.

    Args:
        schema_name (str): Name of the schema ('script', 'search_terms', 'metadata', 'video_matching')

    Returns:
        Dict[str, Any]: The JSON schema
    """
    schemas = {
        'script': SCRIPT_SCHEMA,
        'search_terms': SEARCH_TERMS_SCHEMA,
        'metadata': METADATA_SCHEMA,
        'video_matching': VIDEO_MATCHING_SCHEMA
    }

    if schema_name not in schemas:
        raise ValueError(f"Unknown schema: {schema_name}")

    return schemas[schema_name]

@lru_cache(maxsize=32)
def get_compiled_schema(schema_name: str) -> Dict[str, Any]:
    """
    Get a compiled/cached JSON schema to avoid re-parsing.

    Args:
        schema_name (str): Name of the schema

    Returns:
        Dict[str, Any]: The cached schema
    """
    return get_schema(schema_name)

def get_schema_as_json(schema_name: str) -> str:
    """
    Get a JSON schema as a formatted JSON string for inclusion in prompts.

    Args:
        schema_name (str): Name of the schema

    Returns:
        str: JSON schema as string
    """
    schema = get_schema(schema_name)
    return json.dumps(schema, indent=2)

def get_fallback_prompt(schema_name: str, original_prompt: str, language: str = 'en') -> str:
    """
    Generate a simplified fallback prompt when validation consistently fails.

    Args:
        schema_name (str): The schema that failed
        original_prompt (str): The original prompt
        language (str): Language code

    Returns:
        str: Simplified fallback prompt
    """
    fallbacks = {
        'script': f"""
        Create a simple video script in {language}.

        Return ONLY a JSON object like this:
        {{
            "sections": [
                {{
                    "id": "section_1",
                    "text": "Script text here",
                    "visual_theme": "Visual description",
                    "search_keywords": ["keyword1", "keyword2"]
                }}
            ]
        }}

        Keep it simple and valid JSON.
        """,

        'search_terms': f"""
        Generate 3-5 search terms for video footage in {language}.

        Return ONLY a JSON array: ["term1", "term2", "term3"]
        """,

        'metadata': f"""
        Generate video metadata in {language}.

        Return ONLY a JSON object:
        {{
            "title": "Video Title",
            "description": "Video description",
            "keywords": ["keyword1", "keyword2"]
        }}
        """
    }

    return fallbacks.get(schema_name, "Return valid JSON only.")

def get_circuit_breaker_status() -> Dict[str, Any]:
    """
    Get the current status of the validation circuit breaker.

    Returns:
        Dict[str, Any]: Circuit breaker status
    """
    return {
        'is_open': _circuit_breaker.is_open,
        'failure_threshold': _circuit_breaker.failure_threshold,
        'time_window': _circuit_breaker.time_window,
        'recent_attempts': len(_circuit_breaker.failures),
        'failure_rate': 1 - (sum(s for _, s in _circuit_breaker.failures) / max(1, len(_circuit_breaker.failures)))
    }

def validate_json_response(json_str: str, schema_name: str) -> Tuple[bool, str]:
    """
    Validate a JSON response against a schema with circuit breaker protection.

    Args:
        json_str (str): JSON string to validate
        schema_name (str): Name of the schema to validate against

    Returns:
        Tuple[bool, str]: (is_valid, error_message)
    """
    start_time = time.time()

    # Check circuit breaker
    if not _circuit_breaker.should_attempt():
        error_msg = "Circuit breaker is OPEN - validation temporarily disabled"
        logger.warning(f"🚨 {error_msg}")
        return False, error_msg

    try:
        # Parse JSON
        data = json.loads(json_str)

        # Get and validate against schema
        schema = get_compiled_schema(schema_name)
        validate(data, schema)

        # Record success
        _circuit_breaker.record_attempt(True)

        validation_time = time.time() - start_time
        logger.info(f"✅ JSON validation successful for {schema_name} in {validation_time:.4f}s")
        return True, ""

    except json.JSONDecodeError as e:
        error_msg = f"Invalid JSON: {str(e)}"
    except ValidationError as e:
        error_msg = f"Schema validation failed: {e.message}"
    except SchemaError as e:
        error_msg = f"Schema error: {str(e)}"
    except Exception as e:
        error_msg = f"Unexpected validation error: {str(e)}"

    # Record failure
    _circuit_breaker.record_attempt(False)

    validation_time = time.time() - start_time
    logger.warning(f"❌ JSON validation failed for {schema_name} in {validation_time:.4f}s: {error_msg}")
    return False, error_msg