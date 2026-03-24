"""Core service for LLM-based data extraction and enrichment."""

from typing import Dict, Any, Optional
import json

class LLMService:
    """A bounded service for interacting with a Large Language Model."""

    async def extract_task_draft(self, text: str) -> Optional[Dict[str, Any]]:
        """
        Uses an LLM to extract structured task data from raw text.
        
        This is a placeholder for a real LLM call. In a real implementation, this
        would involve constructing a prompt, making an API call to a service like
        OpenAI or a local model, and parsing the response.
        
        For this implementation, we simulate the behavior with hardcoded rules
        to demonstrate the data flow and error handling.
        """
        
        # Simulate an LLM call failing for certain inputs
        if "fail" in text.lower():
            return None
            
        # Simulate garbage or non-JSON response
        if "garbage" in text.lower():
            return {"raw_response": "This is not JSON"}

        # --- Start of simulated LLM logic ---
        draft = {
            "title": text,  # Default to raw text
            "description": None,
            "priority": "medium",
            "deadline_hint": None,
            "tags": [],
        }

        # Simple keyword-based extraction to simulate LLM behavior
        if "urgent" in text.lower():
            draft["priority"] = "high"
            draft["tags"].append("urgent")
            
        if "завтра" in text.lower():
            draft["deadline_hint"] = "tomorrow"
            
        if "сегодня" in text.lower():
            draft["deadline_hint"] = "today"

        # Example of title refinement
        if ":" in text:
            parts = text.split(":", 1)
            draft["title"] = parts[0].strip()
            draft["description"] = parts[1].strip()
        else:
            # Keep the first sentence as title if it's long
            sentences = text.split('.')
            if len(sentences) > 1 and sentences[0]:
                draft["title"] = sentences[0].strip()
                draft["description"] = ". ".join(s.strip() for s in sentences[1:] if s.strip())
        
        return draft
        # --- End of simulated LLM logic ---
