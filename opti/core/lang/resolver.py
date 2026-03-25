"""Language resolution utilities for Opti."""
import os
from typing import Optional

def get_preferred_language() -> str:
    """Get preferred language from settings/env, defaulting to 'ru'."""
    # Check environment variable (for dev)
    lang = os.getenv("OPTI_LANGUAGE", "ru")
    # Validate
    if lang not in ["ru", "en"]:
        lang = "ru"
    return lang

def resolve_language_for_service(lang_override: Optional[str] = None) -> str:
    """Resolve language for LLM service."""
    if lang_override and lang_override in ["ru", "en"]:
        return lang_override
    return get_preferred_language()