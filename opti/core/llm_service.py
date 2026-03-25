"""Core service for LLM-based data extraction and enrichment."""

from typing import Dict, Any, Optional
import json
import logging
import re
from datetime import datetime

logger = logging.getLogger(__name__)


class LLMService:
    """A bounded service for interacting with a Large Language Model."""

    async def extract_task_draft_with_confidence(self, text: str) -> Optional[Dict[str, Any]]:
        """
        Extract structured task data with confidence scoring.
        
        Returns enriched draft matching EnrichedTaskDraft schema or None on failure.
        Implements Phase 7b confidence gating per PHASE7b_PROMPT_POLICY.md.
        """
        try:
            # Simulate LLM call (in production, this would call actual LLM API)
            if "fail" in text.lower():
                logger.warning(f"LLM extraction failed for text: {text[:50]}...")
                return None
            
            # Extract task draft
            task_draft = self._extract_task_structure(text)
            
            # Calculate confidence
            confidence = self._calculate_confidence(text, task_draft)
            
            # Build enriched response
            enriched = {
                "version": "1.0",
                "task": task_draft,
                "confidence": confidence,
                "metadata": {
                    "model": "simulated-llm",
                    "timestamp": datetime.now().isoformat(),
                    "input_length": len(text)
                }
            }
            
            logger.info(
                f"LLM extraction complete: confidence={confidence['score']:.2f}, "
                f"can_auto={confidence['can_auto_materialize']}"
            )
            
            return enriched
            
        except Exception as e:
            logger.error(f"LLM extraction error: {e}", exc_info=True)
            return None

    def _extract_task_structure(self, text: str) -> Dict[str, Any]:
        """Extract task structure from text (Russian-first)."""
        draft = {
            "title": text.strip(),
            "description": None,
            "priority": "medium",
            "due_date": None,
            "tags": [],
            "deadline_hint": None
        }
        
        text_lower = text.lower()
        
        # Priority extraction (Russian-first)
        if any(word in text_lower for word in ["срочно", "асап", "немедленно", "сейчас же"]):
            draft["priority"] = "high"
            draft["tags"].append("urgent")
        elif any(word in text_lower for word in ["urgent", "asap", "immediately", "now"]):
            draft["priority"] = "high"
            draft["tags"].append("urgent")
        elif any(word in text_lower for word in ["когда-нибудь", "как-нибудь", "не срочно"]):
            draft["priority"] = "low"
        elif "low priority" in text_lower:
            draft["priority"] = "low"
            
        # Date hints (Russian-first)
        if "завтра" in text_lower or "tomorrow" in text_lower:
            draft["deadline_hint"] = "tomorrow"
        elif "послезавтра" in text_lower:
            draft["deadline_hint"] = "day_after_tomorrow"
        elif "сегодня" in text_lower or "today" in text_lower:
            draft["deadline_hint"] = "today"
        elif any(phrase in text_lower for phrase in ["на следующей неделе", "на след неделе", "следующая неделя"]):
            draft["deadline_hint"] = "next_week"
        elif "next week" in text_lower:
            draft["deadline_hint"] = "next_week"
        elif any(phrase in text_lower for phrase in ["в пятницу", "к пятнице", "by friday", "on friday"]):
            draft["deadline_hint"] = "friday"
        elif any(phrase in text_lower for phrase in ["в понедельник", "к понедельнику", "by monday", "on monday"]):
            draft["deadline_hint"] = "monday"
        elif any(phrase in text_lower for phrase in ["сегодня вечером", "вечером", "tonight", "this evening"]):
            draft["deadline_hint"] = "today_evening"
        elif any(phrase in text_lower for phrase in ["утром", "завтра утром", "in the morning", "tomorrow morning"]):
            draft["deadline_hint"] = "morning"
        elif any(phrase in text_lower for phrase in ["после обеда", "днём", "днем", "in the afternoon", "this afternoon"]):
            draft["deadline_hint"] = "afternoon"
        elif any(phrase in text_lower for phrase in ["до конца дня", "к концу дня", "end of day", "eod"]):
            draft["deadline_hint"] = "end_of_day"

        if re.search(r"\b\d{1,2}:\d{2}\b", text_lower) or re.search(r"\bat\s+\d{1,2}(?::\d{2})?\s*(am|pm)?\b", text_lower):
            if draft["deadline_hint"] in {"tomorrow", "today", "friday", "monday", "today_evening", "morning", "afternoon"}:
                draft["deadline_hint"] = f"{draft['deadline_hint']}_time"
            else:
                draft["deadline_hint"] = draft["deadline_hint"] or "time_specific"
            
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

    def _calculate_confidence(self, text: str, task_draft: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculate confidence score and dimensions (Russian-first).
        
        Confidence routing per PHASE7b_LLM_MATERIALIZATION_DESIGN.md:
        - >= 0.89: auto-materialize (tuned for strong action+deadline inputs)
        - 0.60-0.88: review
        - < 0.60: review with low-confidence marker
        """
        dimensions = {}
        text_lower = text.lower()
        
        # Title clarity (0.0-1.0) - now checks for action verbs
        title = task_draft.get("title", "")
        title_lower = title.lower()
        
        # Russian action verbs (infinitive forms)
        russian_action_verbs = [
            "отправить", "позвонить", "купить", "написать", "оплатить",
            "забронировать", "записаться", "проверить", "сдать", "подготовить",
            "сделать", "выполнить", "завершить", "обновить", "исправить",
            "создать", "удалить", "добавить", "изменить", "отредактировать",
            "прочитать", "изучить", "просмотреть", "отправить", "получить",
            "связаться", "встретиться", "обсудить", "согласовать", "утвердить"
        ]
        
        # English action verbs
        english_action_verbs = [
            "submit", "call", "buy", "write", "pay", "book", "schedule",
            "check", "deliver", "prepare", "do", "complete", "finish",
            "update", "fix", "create", "delete", "add", "change", "edit",
            "read", "study", "review", "send", "receive", "contact",
            "meet", "discuss", "approve", "confirm"
        ]
        
        has_action_verb = (
            any(verb in title_lower for verb in russian_action_verbs) or
            any(verb in title_lower for verb in english_action_verbs)
        )
        
        # Vague Russian phrases (check early for strong penalty)
        vague_russian = [
            "подумать", "что-нибудь", "как-нибудь", "может быть",
            "наверное", "возможно", "что-то", "как-то"
        ]
        
        # Vague English phrases
        vague_english = [
            "think about", "something", "maybe", "perhaps",
            "possibly", "stuff", "thing"
        ]
        
        has_vague = (
            any(phrase in text_lower for phrase in vague_russian) or
            any(phrase in text_lower for phrase in vague_english)
        )
        
        # Title clarity scoring with vague penalty
        if has_vague:
            # Strong penalty for vague phrases - they override action verbs
            dimensions["title_clarity"] = 0.3
        elif has_action_verb and 5 < len(title) < 100:
            dimensions["title_clarity"] = 0.95
        elif len(title) > 5 and len(title) < 100:
            dimensions["title_clarity"] = 0.75
        elif len(title) > 0:
            dimensions["title_clarity"] = 0.5
        else:
            dimensions["title_clarity"] = 0.2
            
        # Structure completeness (0.0-1.0) - boost deadline weight
        has_description = bool(task_draft.get("description"))
        has_priority = task_draft.get("priority") in ["low", "medium", "high"]
        has_deadline = bool(task_draft.get("deadline_hint") or task_draft.get("due_date"))
        
        structure_score = 0.35  # lower base to make room for deadline boost
        if has_description:
            structure_score += 0.1
        if has_priority and task_draft.get("priority") != "medium":  # explicit priority
            structure_score += 0.1
        if has_deadline:
            structure_score += 0.47  # MAJOR boost for deadline
        dimensions["structure_completeness"] = min(structure_score, 1.0)
        
        # Input quality (0.0-1.0) - penalize vague/ambiguous phrasing
        text_len = len(text.strip())
        
        if has_vague:
            dimensions["input_quality"] = 0.2  # stronger penalty (was 0.4)
        elif 10 <= text_len <= 200:
            dimensions["input_quality"] = 0.95  # boost good inputs (was 0.9)
        elif text_len < 10:
            dimensions["input_quality"] = 0.3
        else:
            dimensions["input_quality"] = 0.7
            
        # Overall score (weighted average) - rebalance weights to favor action+deadline
        overall = (
            dimensions["title_clarity"] * 0.40 +
            dimensions["structure_completeness"] * 0.40 +
            dimensions["input_quality"] * 0.20
        )
        
        # Determine if can auto-materialize
        can_auto = overall >= 0.89
        
        # Generate reason
        if overall >= 0.89:
            reason = "High confidence: clear action, good structure, quality input"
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

    async def extract_task_draft(self, text: str) -> Optional[Dict[str, Any]]:
        """
        Legacy method for backward compatibility.
        Returns simple task draft without confidence.
        """
        enriched = await self.extract_task_draft_with_confidence(text)
        if enriched:
            return enriched["task"]
        return None
