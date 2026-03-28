"""Core service for LLM-based data extraction and enrichment."""

import json
import logging
import os
import re
from datetime import datetime
from typing import Any, Dict, Optional

import httpx

from opti.core.config import get_settings
from opti.core.lang.heuristics_en import (
    ACTION_VERBS as ACTION_VERBS_EN,
)
from opti.core.lang.heuristics_en import (
    TEMPORAL_PHRASES as TEMPORAL_PHRASES_EN,
)
from opti.core.lang.heuristics_en import (
    VAGUE_PHRASES as VAGUE_PHRASES_EN,
)
from opti.core.lang.heuristics_ru import (
    ACTION_VERBS as ACTION_VERBS_RU,
)
from opti.core.lang.heuristics_ru import (
    TEMPORAL_PHRASES as TEMPORAL_PHRASES_RU,
)
from opti.core.lang.heuristics_ru import (
    VAGUE_PHRASES as VAGUE_PHRASES_RU,
)
from opti.core.lang.prompts_en import SYSTEM_PROMPT as SYSTEM_PROMPT_EN
from opti.core.lang.prompts_en import USER_PROMPT_TEMPLATE as USER_PROMPT_TEMPLATE_EN
from opti.core.lang.prompts_ru import SYSTEM_PROMPT as SYSTEM_PROMPT_RU
from opti.core.lang.prompts_ru import USER_PROMPT_TEMPLATE as USER_PROMPT_TEMPLATE_RU
from opti.core.lang.resolver import resolve_language_for_service

logger = logging.getLogger(__name__)


class LLMService:
    """A bounded service for interacting with a Large Language Model."""

    def __init__(self):
        settings = get_settings()
        self._settings = settings
        self._prompts = {
            "ru": SYSTEM_PROMPT_RU,
            "en": SYSTEM_PROMPT_EN,
        }
        self._user_prompt_templates = {
            "ru": USER_PROMPT_TEMPLATE_RU,
            "en": USER_PROMPT_TEMPLATE_EN,
        }
        self._heuristics = {
            "ru": {
                "action_verbs": ACTION_VERBS_RU,
                "temporal_phrases": TEMPORAL_PHRASES_RU,
                "vague_phrases": VAGUE_PHRASES_RU,
            },
            "en": {
                "action_verbs": ACTION_VERBS_EN,
                "temporal_phrases": TEMPORAL_PHRASES_EN,
                "vague_phrases": VAGUE_PHRASES_EN,
            },
        }

    async def extract_task_draft_with_confidence(
        self, text: str, language: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Extract structured task data with confidence scoring.

        Returns enriched draft matching EnrichedTaskDraft schema or None on failure.
        Implements Phase 7b confidence gating per PHASE7b_PROMPT_POLICY.md.
        """
        lang = self._detect_language(text, language)

        try:
            llm_result = await self._extract_via_llm_with_status(text, lang)
            llm_payload = llm_result["task"]
            task_draft = llm_payload or self._extract_task_structure(text, lang)

            confidence = self._calculate_confidence(text, task_draft, lang)

            enriched = {
                "version": "1.1",
                "task": task_draft,
                "confidence": confidence,
                "metadata": {
                    "model": self._settings.llm_model if llm_payload else "deterministic-fallback",
                    "language": lang,
                    "timestamp": datetime.now().isoformat(),
                    "input_length": len(text),
                    "source": "llm" if llm_payload else "fallback",
                    "llm_attempted": llm_result["attempted"],
                    "llm_status": llm_result["status"],
                },
            }

            logger.info(
                "LLM extraction complete [%s]: confidence=%.2f, "
                "can_auto=%s, source=%s, llm_status=%s",
                lang,
                confidence["score"],
                confidence["can_auto_materialize"],
                enriched["metadata"]["source"],
                llm_result["status"],
            )
            return enriched

        except Exception as e:
            logger.error(f"LLM extraction error: {e}", exc_info=True)
            return None

    async def generate_suggestions_raw(self, sys_prompt: str, usr_prompt: str) -> Optional[str]:
        """Generate raw JSON string for adaptive suggestions."""
        if os.getenv("PYTEST_CURRENT_TEST"):
            return None
        result = await self._chat_json(sys_prompt=sys_prompt, usr_prompt=usr_prompt)
        if result:
            return result

        logger.warning(
            "Adaptive suggestions LLM call unavailable, "
            "returning None for fallback path"
        )
        return None

    async def _extract_via_llm(self, text: str, lang: str) -> Optional[Dict[str, Any]]:
        """Call configured LLM endpoint for task extraction."""
        if os.getenv("PYTEST_CURRENT_TEST"):
            return None
        if not self._settings.llm_enabled or not self._settings.llm_base_url:
            return None

        sys_prompt = self._prompts[lang]
        usr_prompt = self._user_prompt_templates[lang].format(user_text=text)
        response_text = await self._chat_json(sys_prompt=sys_prompt, usr_prompt=usr_prompt)
        if not response_text:
            return None

        try:
            payload = json.loads(response_text)
        except json.JSONDecodeError as e:
            logger.warning("LLM task extraction returned invalid JSON: %s", e)
            return None

        task = payload.get("task") if isinstance(payload, dict) and "task" in payload else payload
        if not isinstance(task, dict):
            logger.warning("LLM task extraction returned unexpected payload shape")
            return None

        normalized = self._normalize_task_draft(task)
        if not self._is_usable_llm_task_draft(normalized, text):
            logger.warning("LLM task extraction returned weak draft, using deterministic fallback")
            return None

        return normalized

    async def _extract_via_llm_with_status(self, text: str, lang: str) -> Dict[str, Any]:
        """Call configured LLM endpoint and preserve whether LLM was actually contacted."""
        if os.getenv("PYTEST_CURRENT_TEST"):
            return {"task": None, "attempted": False, "status": "pytest_disabled"}
        if not self._settings.llm_enabled or not self._settings.llm_base_url:
            return {"task": None, "attempted": False, "status": "disabled"}

        sys_prompt = self._prompts[lang]
        usr_prompt = self._user_prompt_templates[lang].format(user_text=text)
        response_text = await self._chat_json(sys_prompt=sys_prompt, usr_prompt=usr_prompt)
        if not response_text:
            return {"task": None, "attempted": True, "status": "no_response"}

        try:
            payload = json.loads(response_text)
        except json.JSONDecodeError as e:
            logger.warning("LLM task extraction returned invalid JSON: %s", e)
            return {"task": None, "attempted": True, "status": "invalid_json"}

        task = payload.get("task") if isinstance(payload, dict) and "task" in payload else payload
        if not isinstance(task, dict):
            logger.warning("LLM task extraction returned unexpected payload shape")
            return {"task": None, "attempted": True, "status": "invalid_shape"}

        normalized = self._normalize_task_draft(task)
        if not self._is_usable_llm_task_draft(normalized, text):
            logger.warning("LLM task extraction returned weak draft, using deterministic fallback")
            return {"task": None, "attempted": True, "status": "weak_draft"}

        return {"task": normalized, "attempted": True, "status": "ok"}

    async def _chat_json(self, sys_prompt: str, usr_prompt: str) -> Optional[str]:
        """Call OpenAI-compatible chat completions endpoint and return text content."""
        if not self._settings.llm_enabled or not self._settings.llm_base_url:
            return None

        base_url = self._settings.llm_base_url.rstrip("/")
        url = f"{base_url}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self._settings.llm_api_key:
            headers["Authorization"] = f"Bearer {self._settings.llm_api_key}"

        payload = {
            "model": self._settings.llm_model,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": usr_prompt},
            ],
        }

        try:
            async with httpx.AsyncClient(timeout=self._settings.llm_timeout) as client:
                response = await client.post(url, headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
        except Exception as e:
            logger.warning("LLM HTTP call failed: %s", e)
            return None

        try:
            choices = data.get("choices", [])
            if choices and len(choices) > 0:
                content = choices[0]["message"]["content"]
                if content:
                    return content
        except (KeyError, TypeError) as e:
            logger.warning("Unexpected LLM response shape: %s", e)
            return None

        # Fallback: some models don't support response_format, retry without it
        logger.info("LLM returned empty content with response_format, retrying without it")
        payload_no_format = {
            "model": self._settings.llm_model,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": usr_prompt},
            ],
        }

        try:
            async with httpx.AsyncClient(timeout=self._settings.llm_timeout) as client:
                response = await client.post(url, headers=headers, json=payload_no_format)
                response.raise_for_status()
                data = response.json()
        except Exception as e:
            logger.warning("LLM HTTP fallback call failed: %s", e)
            return None

        try:
            choices = data.get("choices", [])
            if not choices or len(choices) == 0:
                return None
            content = choices[0]["message"]["content"]
            if not content:
                return None
            # Strip markdown code fences if present
            content = content.strip()
            if content.startswith("```json"):
                content = content[7:]
            elif content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            return content.strip()
        except (KeyError, TypeError) as e:
            logger.warning("Unexpected LLM fallback response shape: %s", e)
            return None

    def _detect_language(self, text: str, language: Optional[str]) -> str:
        """Detect active language with Russian default and EN override on clear signals."""
        lang = resolve_language_for_service(language)
        if language is not None:
            return lang

        text_lower = text.lower()
        english_signals = self._heuristics["en"]["action_verbs"] + [
            p for phrases in self._heuristics["en"]["temporal_phrases"].values() for p in phrases
        ] + self._heuristics["en"]["vague_phrases"]
        russian_signals = self._heuristics["ru"]["action_verbs"] + [
            p for phrases in self._heuristics["ru"]["temporal_phrases"].values() for p in phrases
        ] + self._heuristics["ru"]["vague_phrases"]
        en_hits = sum(1 for signal in english_signals if signal.lower() in text_lower)
        ru_hits = sum(1 for signal in russian_signals if signal.lower() in text_lower)

        if en_hits > ru_hits and en_hits > 0:
            return "en"
        if ru_hits > 0:
            return "ru"
        return lang

    def _normalize_task_draft(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize arbitrary LLM output into Opti task draft shape."""
        normalized = {
            "title": str(task.get("title") or "").strip(),
            "description": task.get("description"),
            "priority": task.get("priority") or "medium",
            "due_date": task.get("due_date"),
            "tags": task.get("tags") if isinstance(task.get("tags"), list) else [],
            "deadline_hint": task.get("deadline_hint"),
            "estimated_duration_minutes": task.get("estimated_duration_minutes"),
        }

        if normalized["priority"] not in {"low", "medium", "high", "urgent"}:
            normalized["priority"] = "medium"
        if not normalized["title"]:
            normalized["title"] = "Untitled task"

        # Apply duration fallback heuristics if LLM didn't provide one
        if not normalized["estimated_duration_minutes"]:
            normalized["estimated_duration_minutes"] = self._estimate_duration_fallback(
                normalized["title"]
            )

        # Apply priority heuristics for domestic/maintenance tasks
        normalized["priority"] = self._adjust_priority_heuristic(
            normalized["title"],
            normalized["priority"],
        )

        return normalized

    def _is_usable_llm_task_draft(self, draft: Dict[str, Any], original_text: str) -> bool:
        """Check if LLM draft is usable or should fall back to deterministic extraction."""
        title = draft.get("title", "").strip()

        # Reject if title is generic placeholder
        if title in {"Untitled task", "Task", "Задача", ""}:
            return False

        # Reject if title is too short and doesn't capture intent
        if len(title) < 3:
            return False

        # Reject if title is just a copy of input without any structure
        if title.lower() == original_text.lower().strip():
            return False

        return True

    def _extract_task_structure(self, text: str, lang: str) -> Dict[str, Any]:
        """Extract task structure from text using language-specific heuristics."""
        draft = {
            "title": text.strip(),
            "description": None,
            "priority": "medium",
            "due_date": None,
            "tags": [],
            "deadline_hint": None,
            "estimated_duration_minutes": None,
        }

        text_lower = text.lower()
        heuristics = self._heuristics[lang]

        if any(
            word in text_lower
            for word in [
                "срочно",
                "асап",
                "немедленно",
                "сейчас же",
                "urgent",
                "asap",
                "immediately",
            ]
        ):
            draft["priority"] = "high"
            draft["tags"].append("urgent")
        elif any(
            word in text_lower
            for word in ["когда-нибудь", "как-нибудь", "не срочно", "low priority", "not urgent"]
        ):
            draft["priority"] = "low"

        for key, phrases in heuristics["temporal_phrases"].items():
            if any(phrase.lower() in text_lower for phrase in phrases):
                draft["deadline_hint"] = key
                break

        if re.search(r"\b\d{1,2}:\d{2}\b", text_lower) or re.search(
            r"\bat\s+\d{1,2}(?::\d{2})?\s*(am|pm)?\b", text_lower
        ):
            if draft.get("deadline_hint"):
                draft["deadline_hint"] = f"{draft['deadline_hint']}_time"
            else:
                draft["deadline_hint"] = "time_specific"

        if ":" in text:
            parts = text.split(":", 1)
            draft["title"] = parts[0].strip()
            draft["description"] = parts[1].strip()
        elif "." in text and len(text) > 50:
            sentences = text.split(".", 1)
            draft["title"] = sentences[0].strip()
            draft["description"] = sentences[1].strip()

        # Apply duration fallback heuristics
        draft["estimated_duration_minutes"] = self._estimate_duration_fallback(draft["title"])

        # Apply priority heuristics for domestic/maintenance tasks
        draft["priority"] = self._adjust_priority_heuristic(draft["title"], draft["priority"])

        return draft

    def _estimate_duration_fallback(self, title: str) -> Optional[int]:
        """Estimate duration for common task types when LLM doesn't provide one."""
        if not title:
            return None

        title_lower = title.lower()

        # Tea, coffee, snack (15-20 min)
        if any(
            word in title_lower
            for word in ["чай", "кофе", "tea", "coffee", "snack", "перекус"]
        ):
            return 15

        # Full meal (30-45 min)
        if any(
            word in title_lower
            for word in [
                "обед",
                "ужин",
                "завтрак",
                "поесть",
                "lunch",
                "dinner",
                "breakfast",
                "meal",
                "eat",
            ]
        ):
            return 35

        # Shower, grooming (15-20 min)
        if any(
            word in title_lower
            for word in ["душ", "умыться", "shower", "wash", "grooming", "гигиена"]
        ):
            return 20

        # Quick cleaning (10-15 min)
        if any(
            word in title_lower
            for word in ["убрать", "вынести мусор", "clean", "tidy", "trash"]
        ):
            return 15

        # Short call/check (10-15 min)
        if any(word in title_lower for word in ["позвонить", "проверить", "call", "check", "sync"]):
            return 15

        return None

    def _adjust_priority_heuristic(self, title: str, current_priority: str) -> str:
        """Adjust priority for domestic/maintenance tasks to 'low' unless urgent."""
        if not title or current_priority in ["high", "urgent"]:
            return current_priority

        title_lower = title.lower()

        # Domestic/maintenance task keywords
        domestic_keywords = [
            # Russian
            "чай", "кофе", "перекус", "поесть", "обед", "ужин", "завтрак",
            "душ", "умыться", "отдохнуть", "посмотреть", "почитать",
            "убрать", "помыть", "постирать", "погладить", "вынести мусор",
            # English
            "tea", "coffee", "snack", "eat", "lunch", "dinner", "breakfast", "meal",
            "shower", "wash", "rest", "relax", "watch", "read",
            "clean", "tidy", "laundry", "iron", "trash", "organize"
        ]

        if any(keyword in title_lower for keyword in domestic_keywords):
            return "low"

        return current_priority

    def _calculate_confidence(
        self,
        text: str,
        task_draft: Dict[str, Any],
        lang: str,
    ) -> Dict[str, Any]:
        """Calculate confidence score using language-specific heuristics."""
        dimensions: Dict[str, float] = {}
        text_lower = text.lower()
        heuristics = self._heuristics[lang]

        title = task_draft.get("title", "")
        title_lower = title.lower()

        has_action_verb = any(verb.lower() in title_lower for verb in heuristics["action_verbs"])
        has_vague = any(phrase.lower() in text_lower for phrase in heuristics["vague_phrases"])

        if not has_action_verb and lang == "ru":
            if any(verb.lower() in title_lower for verb in self._heuristics["en"]["action_verbs"]):
                has_action_verb = True
            if any(
                phrase.lower() in text_lower
                for phrase in self._heuristics["en"]["vague_phrases"]
            ):
                has_vague = True
                lang = "en"
        elif not has_action_verb and lang == "en":
            if any(
                verb.lower() in title_lower
                for verb in self._heuristics["ru"]["action_verbs"]
            ):
                has_action_verb = True
            if any(
                phrase.lower() in text_lower
                for phrase in self._heuristics["ru"]["vague_phrases"]
            ):
                has_vague = True
                lang = "ru"

        if has_vague:
            dimensions["title_clarity"] = 0.3
        elif has_action_verb and 3 < len(title) < 150:
            dimensions["title_clarity"] = 0.95
        elif 5 < len(title) < 150:
            dimensions["title_clarity"] = 0.75
        elif len(title) > 0:
            dimensions["title_clarity"] = 0.5
        else:
            dimensions["title_clarity"] = 0.2

        has_description = bool(task_draft.get("description"))
        has_priority = task_draft.get("priority") in ["low", "medium", "high", "urgent"]
        has_deadline = bool(task_draft.get("deadline_hint") or task_draft.get("due_date"))
        has_duration = bool(task_draft.get("estimated_duration_minutes"))

        structure_score = 0.35
        if has_description:
            structure_score += 0.05
        if has_priority and task_draft.get("priority") != "medium":
            structure_score += 0.1
        if has_deadline:
            structure_score += 0.45
        if has_duration:
            structure_score += 0.05
        dimensions["structure_completeness"] = min(structure_score, 1.0)

        text_len = len(text.strip())
        if has_vague:
            dimensions["input_quality"] = 0.2
        elif 10 <= text_len <= 200:
            dimensions["input_quality"] = 0.95
        elif text_len < 10:
            dimensions["input_quality"] = 0.3
        else:
            dimensions["input_quality"] = 0.7

        overall = (
            dimensions["title_clarity"] * 0.40
            + dimensions["structure_completeness"] * 0.40
            + dimensions["input_quality"] * 0.20
        )
        can_auto = overall >= 0.89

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
            "reason": reason,
        }
