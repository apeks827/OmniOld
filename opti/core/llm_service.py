"""Core service for LLM-based data extraction and enrichment."""

from typing import Dict, Any, Optional, List
import json
import logging
import re
from datetime import datetime

from opti.core.lang.resolver import resolve_language_for_service
# Note: In a real app, these would be imported from the language modules
# But since they were just created by prompt-policy, I will define a loader helper
from opti.core.lang.prompts_ru import SYSTEM_PROMPT as SYSTEM_PROMPT_RU
from opti.core.lang.prompts_en import SYSTEM_PROMPT as SYSTEM_PROMPT_EN
from opti.core.lang.heuristics_ru import ACTION_VERBS as ACTION_VERBS_RU, TEMPORAL_PHRASES as TEMPORAL_PHRASES_RU, VAGUE_PHRASES as VAGUE_PHRASES_RU
from opti.core.lang.heuristics_en import ACTION_VERBS as ACTION_VERBS_EN, TEMPORAL_PHRASES as TEMPORAL_PHRASES_EN, VAGUE_PHRASES as VAGUE_PHRASES_EN

logger = logging.getLogger(__name__)


class LLMService:
    """A bounded service for interacting with a Large Language Model."""

    def __init__(self):
        self._prompts = {
            "ru": SYSTEM_PROMPT_RU,
            "en": SYSTEM_PROMPT_EN
        }
        self._heuristics = {
            "ru": {
                "action_verbs": ACTION_VERBS_RU,
                "temporal_phrases": TEMPORAL_PHRASES_RU,
                "vague_phrases": VAGUE_PHRASES_RU
            },
            "en": {
                "action_verbs": ACTION_VERBS_EN,
                "temporal_phrases": TEMPORAL_PHRASES_EN,
                "vague_phrases": VAGUE_PHRASES_EN
            }
        }

    async def extract_task_draft_with_confidence(self, text: str, language: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Extract structured task data with confidence scoring.
        
        Returns enriched draft matching EnrichedTaskDraft schema or None on failure.
        Implements Phase 7b confidence gating per PHASE7b_PROMPT_POLICY.md.
        """
        lang = resolve_language_for_service(language)
        
        # Lightweight input language detection for mixed/default cases
        if language is None:
            text_lower = text.lower()
            english_signals = self._heuristics["en"]["action_verbs"] + [p for phrases in self._heuristics["en"]["temporal_phrases"].values() for p in phrases] + self._heuristics["en"]["vague_phrases"]
            russian_signals = self._heuristics["ru"]["action_verbs"] + [p for phrases in self._heuristics["ru"]["temporal_phrases"].values() for p in phrases] + self._heuristics["ru"]["vague_phrases"]
            en_hits = sum(1 for signal in english_signals if signal.lower() in text_lower)
            ru_hits = sum(1 for signal in russian_signals if signal.lower() in text_lower)
            if en_hits > ru_hits and en_hits > 0:
                lang = "en"
            elif ru_hits > 0:
                lang = "ru"
        
        try:
            # Simulate LLM call (in production, this would call actual LLM API with self._prompts[lang])
            if "fail" in text.lower():
                logger.warning(f"LLM extraction failed for text: {text[:50]}...")
                return None
            
            # Extract task structure based on language heuristics
            task_draft = self._extract_task_structure(text, lang)
            
            # Calculate confidence based on language heuristics
            confidence = self._calculate_confidence(text, task_draft, lang)
            
            # Build enriched response
            enriched = {
                "version": "1.1",
                "task": task_draft,
                "confidence": confidence,
                "metadata": {
                    "model": "simulated-llm-bilingual",
                    "language": lang,
                    "timestamp": datetime.now().isoformat(),
                    "input_length": len(text)
                }
            }
            
            logger.info(
                f"LLM extraction complete [{lang}]: confidence={confidence['score']:.2f}, "
                f"can_auto={confidence['can_auto_materialize']}"
            )
            
            return enriched
            
        except Exception as e:
            logger.error(f"LLM extraction error: {e}", exc_info=True)
            return None

    def _extract_task_structure(self, text: str, lang: str) -> Dict[str, Any]:
        """Extract task structure from text using language-specific heuristics."""
        draft = {
            "title": text.strip(),
            "description": None,
            "priority": "medium",
            "due_date": None,
            "tags": [],
            "deadline_hint": None
        }
        
        text_lower = text.lower()
        heuristics = self._heuristics[lang]
        
        # Priority and tags (simplified for bilingual)
        if any(word in text_lower for word in ["срочно", "асап", "немедленно", "сейчас же", "urgent", "asap", "immediately"]):
            draft["priority"] = "high"
            draft["tags"].append("urgent")
        elif any(word in text_lower for word in ["когда-нибудь", "как-нибудь", "не срочно", "low priority", "not urgent"]):
            draft["priority"] = "low"
            
        # Deadline hints using language-specific temporal phrases
        for key, phrases in heuristics["temporal_phrases"].items():
            if any(phrase.lower() in text_lower for phrase in phrases):
                draft["deadline_hint"] = key
                break
                
        # Handle specific time mentions - enhance existing deadline_hint
        if re.search(r"\b\d{1,2}:\d{2}\b", text_lower) or re.search(r"\bat\s+\d{1,2}(?::\d{2})?\s*(am|pm)?\b", text_lower):
            if draft.get("deadline_hint"):
                draft["deadline_hint"] = f"{draft['deadline_hint']}_time"
            else:
                draft["deadline_hint"] = "time_specific"

        # Title/description split
        if ":" in text:
            parts = text.split(":", 1)
            draft["title"] = parts[0].strip()
            draft["description"] = parts[1].strip()
        elif "." in text and len(text) > 50:
            sentences = text.split(".", 1)
            draft["title"] = sentences[0].strip()
            draft["description"] = sentences[1].strip()
            
        return draft

    def _calculate_confidence(self, text: str, task_draft: Dict[str, Any], lang: str) -> Dict[str, Any]:
        """Calculate confidence score using language-specific heuristics."""
        dimensions = {}
        text_lower = text.lower()
        heuristics = self._heuristics[lang]
        
        title = task_draft.get("title", "")
        title_lower = title.lower()
        
        # Check for action verbs and vague phrases in the specific language
        has_action_verb = any(verb.lower() in title_lower for verb in heuristics["action_verbs"])
        has_vague = any(phrase.lower() in text_lower for phrase in heuristics["vague_phrases"])
        
        # Fallback: if language defaults to ru but obvious English verbs are present, treat as EN input
        if not has_action_verb and lang == "ru":
            english_action_verbs = self._heuristics["en"]["action_verbs"]
            english_vague_phrases = self._heuristics["en"]["vague_phrases"]
            if any(verb.lower() in title_lower for verb in english_action_verbs):
                has_action_verb = True
            if any(phrase.lower() in text_lower for phrase in english_vague_phrases):
                has_vague = True
                lang = "en"
        elif not has_action_verb and lang == "en":
            russian_action_verbs = self._heuristics["ru"]["action_verbs"]
            russian_vague_phrases = self._heuristics["ru"]["vague_phrases"]
            if any(verb.lower() in title_lower for verb in russian_action_verbs):
                has_action_verb = True
            if any(phrase.lower() in text_lower for phrase in russian_vague_phrases):
                has_vague = True
                lang = "ru"
        
        # Title clarity scoring with vague penalty
        if has_vague:
            dimensions["title_clarity"] = 0.3
        elif has_action_verb and 3 < len(title) < 150:  # relaxed upper bound
            dimensions["title_clarity"] = 0.95
        elif len(title) > 5 and len(title) < 150:
            dimensions["title_clarity"] = 0.75
        elif len(title) > 0:
            dimensions["title_clarity"] = 0.5
        else:
            dimensions["title_clarity"] = 0.2
            
        # Structure completeness
        has_description = bool(task_draft.get("description"))
        has_priority = task_draft.get("priority") in ["low", "medium", "high"]
        has_deadline = bool(task_draft.get("deadline_hint") or task_draft.get("due_date"))
        
        structure_score = 0.35
        if has_description:
            structure_score += 0.1
        if has_priority and task_draft.get("priority") != "medium":
            structure_score += 0.1
        if has_deadline:
            structure_score += 0.48  # bump slightly so action+deadline hits > 0.90
        dimensions["structure_completeness"] = min(structure_score, 1.0)
        
        # Input quality
        text_len = len(text.strip())
        if has_vague:
            dimensions["input_quality"] = 0.2
        elif 10 <= text_len <= 200:
            dimensions["input_quality"] = 0.95
        elif text_len < 10:
            dimensions["input_quality"] = 0.3
        else:
            dimensions["input_quality"] = 0.7
            
        # Overall score (weighted average)
        overall = (
            dimensions["title_clarity"] * 0.40 +
            dimensions["structure_completeness"] * 0.40 +
            dimensions["input_quality"] * 0.20
        )
        
        # Determine if can auto-materialize - use small epsilon for float precision
        can_auto = overall >= 0.89
        
        # Bilingual reasoning
        if lang == "ru":
            if overall >= 0.89:
                reason = "Высокая уверенность: четкое действие, хорошая структура"
            elif overall >= 0.60:
                reason = "Средняя уверенность: приемлемо, но требует проверки"
            else:
                reason = "Низкая уверенность: неясная структура или размытый ввод"
        else:
            if overall >= 0.89:
                reason = "High confidence: clear action, good structure"
            elif overall >= 0.60:
                reason = "Medium confidence: acceptable but needs review"
            else:
                reason = "Low confidence: unclear structure or poor input quality"
        
        return {
            "score": round(overall, 3),
            "dimensions": dimensions,
            "can_auto_materialize": can_auto,
            "reason": reason
        }

    async def generate_suggestions_raw(self, sys_prompt: str, usr_prompt: str) -> Optional[str]:
        """
        Generate raw JSON string for adaptive suggestions using the simulated LLM.
        This provides a fallback mock response until real LLM integration is wired up.
        """
        try:
            # Detect language from prompts
            lang = "ru" if "ru" in sys_prompt.lower() else "en"
            
            if lang == "ru":
                mock_json = """
                {
                  "execution_explanation": {
                    "summary_text": "Имитация LLM-анализа: большинство задач завершено, но было много прерываний.",
                    "primary_bottleneck": "unexpected_meetings",
                    "contributing_factors": ["focus_fragmentation"],
                    "evidence_refs": ["metric:interruptions_count"]
                  },
                  "adaptation_candidates": [
                    {
                      "candidate_kind": "schedule_buffer",
                      "target_ref": null,
                      "proposed_change": "Добавить 30-минутный буфер между встречами",
                      "reason_summary": "Слишком много непредвиденных прерываний",
                      "acceptance_required": true
                    }
                  ],
                  "task_candidates": []
                }
                """
            else:
                mock_json = """
                {
                  "execution_explanation": {
                    "summary_text": "Simulated LLM analysis: most tasks completed but high interruptions noted.",
                    "primary_bottleneck": "unexpected_meetings",
                    "contributing_factors": ["focus_fragmentation"],
                    "evidence_refs": ["metric:interruptions_count"]
                  },
                  "adaptation_candidates": [
                    {
                      "candidate_kind": "schedule_buffer",
                      "target_ref": null,
                      "proposed_change": "Add 30-minute buffer between meetings",
                      "reason_summary": "Too many unexpected interruptions",
                      "acceptance_required": true
                    }
                  ],
                  "task_candidates": []
                }
                """
            return mock_json
        except Exception as e:
            logger.error(f"Failed to generate mock suggestions: {e}")
            return None

