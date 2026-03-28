"""Generation-time semantic deduplication service for smart suggestions (Stage 12 Phase 1)."""

import asyncio
import logging
import re
from typing import List, Dict, Any, Optional, Set
from datetime import datetime

from opti.core.llm_service import LLMService

logger = logging.getLogger(__name__)


class DeduplicationService:
    """
    Generation-time semantic deduplication for smart suggestions.
    
    Implements Stage 12 Phase 1: deterministic prefilter + LLM semantic comparison
    for ambiguous cases.
    
    Design principles:
    - Deterministic prefilter catches obvious duplicates (exact/normalized title match, high token overlap)
    - LLM semantic comparison for ambiguous cases (max 20 candidates, 5s timeout, fail-open)
    - Suppression logging for observability
    - Fail-open: if LLM times out or fails, allow the candidate through
    """

    def __init__(self, llm_service: Optional[LLMService] = None):
        self.llm_service = llm_service or LLMService()

    async def deduplicate_task_candidates(
        self,
        candidates: List[Dict[str, Any]],
        existing_tasks: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """
        Deduplicate task candidates against existing tasks.
        
        Args:
            candidates: List of task candidate dicts with 'text' field
            existing_tasks: List of existing task dicts with 'title' and 'tags' fields
            
        Returns:
            Filtered list of candidates with duplicates removed, preserving original order
        """
        if not candidates:
            return []
        
        if not existing_tasks:
            return candidates
        
        # Phase 1: Deterministic prefilter with order preservation
        kept_candidates: list[dict[str, Any]] = []
        semantic_candidates: list[dict[str, Any]] = []
        suppressed_count = 0
        
        for candidate in candidates:
            candidate_text = candidate.get("text", "")
            if not candidate_text:
                continue
            
            # Routine/recurring task exemption - bypass all dedup blocking
            # Check BOTH candidate tags AND matched existing task tags
            candidate_tags = candidate.get("tags", []) or []
            is_routine_candidate = self._is_routine_task(candidate_tags)
            
            # Check deterministic rules
            is_duplicate, reason, matched_task = self._is_deterministic_duplicate(
                candidate_text, existing_tasks
            )
            
            # If candidate matches an existing routine task, exempt it
            if is_duplicate and matched_task:
                matched_task_tags = matched_task.get("tags", []) or []
                is_routine_existing = self._is_routine_task(matched_task_tags)
                
                if is_routine_candidate or is_routine_existing:
                    logger.info(
                        "Routine task exemption: allowing '%s' despite match (candidate_routine=%s, existing_routine=%s)",
                        candidate_text[:50],
                        is_routine_candidate,
                        is_routine_existing,
                    )
                    kept_candidates.append(candidate)
                    continue
            
            if is_duplicate:
                suppressed_count += 1
                logger.info(
                    "Suppressed duplicate task candidate (deterministic): '%s' - %s",
                    candidate_text[:50],
                    reason,
                )
                continue
            
            semantic_candidates.append(candidate)
            kept_candidates.append(candidate)
        
        # Phase 2: LLM semantic comparison for ambiguous cases
        # Only invoke LLM for non-exempt/non-suppressed candidates if we have a reasonable number of candidates
        if semantic_candidates and len(semantic_candidates) <= 20:
            semantic_filtered = await self._semantic_dedup_tasks(
                semantic_candidates, existing_tasks
            )
            semantic_suppressed = len(semantic_candidates) - len(semantic_filtered)
            suppressed_count += semantic_suppressed

            allowed_ids = {id(candidate) for candidate in semantic_filtered}
            filtered_candidates = []
            for candidate in kept_candidates:
                if candidate in semantic_candidates and id(candidate) not in allowed_ids:
                    continue
                filtered_candidates.append(candidate)
        else:
            filtered_candidates = kept_candidates
        
        if suppressed_count > 0:
            logger.info(
                "Task candidate deduplication: %d suppressed, %d kept",
                suppressed_count,
                len(filtered_candidates),
            )
        
        return filtered_candidates

    async def deduplicate_adaptation_candidates(
        self,
        candidates: List[Dict[str, Any]],
        existing_adaptations: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """
        Deduplicate adaptation candidates against existing adaptations.
        
        Args:
            candidates: List of adaptation candidate dicts with 'proposed_change' field
            existing_adaptations: List of existing adaptation dicts with 'proposed_change' field
            
        Returns:
            Filtered list of candidates with duplicates removed
        """
        if not candidates:
            return []
        
        if not existing_adaptations:
            return candidates
        
        # Phase 1: Deterministic prefilter
        filtered_candidates = []
        suppressed_count = 0
        
        for candidate in candidates:
            candidate_text = candidate.get("proposed_change", "")
            if not candidate_text:
                continue
            
            # Check deterministic rules
            is_duplicate, reason = self._is_deterministic_duplicate_adaptation(
                candidate_text, existing_adaptations
            )
            
            if is_duplicate:
                suppressed_count += 1
                logger.info(
                    "Suppressed duplicate adaptation candidate (deterministic): '%s' - %s",
                    candidate_text[:50],
                    reason,
                )
                continue
            
            filtered_candidates.append(candidate)
        
        # Phase 2: LLM semantic comparison for ambiguous cases
        if filtered_candidates and len(filtered_candidates) <= 20:
            semantic_filtered = await self._semantic_dedup_adaptations(
                filtered_candidates, existing_adaptations
            )
            semantic_suppressed = len(filtered_candidates) - len(semantic_filtered)
            suppressed_count += semantic_suppressed
            filtered_candidates = semantic_filtered
        
        if suppressed_count > 0:
            logger.info(
                "Adaptation candidate deduplication: %d suppressed, %d kept",
                suppressed_count,
                len(filtered_candidates),
            )
        
        return filtered_candidates

    def _is_deterministic_duplicate(
        self, candidate_text: str, existing_tasks: List[Dict[str, Any]]
    ) -> tuple[bool, str, Optional[Dict[str, Any]]]:
        """
        Check if candidate is a deterministic duplicate of any existing task.
        
        Returns:
            (is_duplicate, reason, matched_task)
        """
        candidate_normalized = self._normalize_text(candidate_text)
        candidate_tokens = self._tokenize(candidate_normalized)
        
        for task in existing_tasks:
            task_title = task.get("title", "")
            if not task_title:
                continue
            
            # Rule 1: Exact match (case-insensitive)
            if candidate_normalized == self._normalize_text(task_title):
                return True, f"exact match with task '{task_title}'", task
            
            # Rule 2: High token overlap (>80%)
            task_tokens = self._tokenize(self._normalize_text(task_title))
            overlap = self._calculate_token_overlap(candidate_tokens, task_tokens)
            
            if overlap > 0.8:
                return True, f"high token overlap ({overlap:.0%}) with task '{task_title}'", task
        
        return False, "", None

    def is_routine_exempt_match(
        self,
        candidate: Dict[str, Any],
        existing_tasks: List[Dict[str, Any]],
    ) -> bool:
        """Check if a candidate should be exempt from dedup due to routine markers.
        
        Phase 1 practical rule: exempt when either:
        - candidate itself is marked routine/daily, or
        - it deterministically matches an existing routine/daily task
        """
        candidate_tags = candidate.get("tags", []) or []
        if self._is_routine_task(candidate_tags):
            return True
        
        candidate_text = candidate.get("text", "")
        if not candidate_text:
            return False
        
        is_duplicate, _, matched_task = self._is_deterministic_duplicate(candidate_text, existing_tasks)
        if not is_duplicate or not matched_task:
            return False
        
        matched_task_tags = matched_task.get("tags", []) or []
        return self._is_routine_task(matched_task_tags)

    def _is_deterministic_duplicate_adaptation(
        self, candidate_text: str, existing_adaptations: List[Dict[str, Any]]
    ) -> tuple[bool, str]:
        """
        Check if adaptation candidate is a deterministic duplicate.
        
        Returns:
            (is_duplicate, reason)
        """
        candidate_normalized = self._normalize_text(candidate_text)
        candidate_tokens = self._tokenize(candidate_normalized)
        
        for adaptation in existing_adaptations:
            adaptation_text = adaptation.get("proposed_change", "")
            if not adaptation_text:
                continue
            
            # Rule 1: Exact match (case-insensitive)
            if candidate_normalized == self._normalize_text(adaptation_text):
                return True, f"exact match with adaptation '{adaptation_text}'"
            
            # Rule 2: High token overlap (>80%)
            adaptation_tokens = self._tokenize(self._normalize_text(adaptation_text))
            overlap = self._calculate_token_overlap(candidate_tokens, adaptation_tokens)
            
            if overlap > 0.8:
                return True, f"high token overlap ({overlap:.0%}) with adaptation '{adaptation_text}'"
        
        return False, ""

    async def _semantic_dedup_tasks(
        self,
        candidates: List[Dict[str, Any]],
        existing_tasks: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """
        Use LLM to check for semantic duplicates.
        
        Fail-open: if LLM times out or fails, return all candidates.
        """
        if not candidates or not existing_tasks:
            return candidates
        
        try:
            # Build prompt
            candidate_texts = [c.get("text", "") for c in candidates]
            existing_titles = [t.get("title", "") for t in existing_tasks]
            
            sys_prompt = """You are a semantic duplicate detector for task suggestions.

Given a list of new task candidates and existing tasks, identify which candidates are semantic duplicates of existing tasks.

A semantic duplicate means the candidate represents the same intent/action as an existing task, even if worded differently.

Return JSON with a list of candidate indices (0-based) that are duplicates.

Example:
{
  "duplicate_indices": [0, 2]
}

If no duplicates, return empty list:
{
  "duplicate_indices": []
}
"""
            
            usr_prompt = f"""Candidates:
{self._format_list(candidate_texts)}

Existing tasks:
{self._format_list(existing_titles)}

Return JSON with duplicate_indices."""
            
            # Call LLM with timeout
            result = await asyncio.wait_for(
                self.llm_service.generate_suggestions_raw(sys_prompt, usr_prompt),
                timeout=5.0,
            )
            
            if not result:
                logger.warning("LLM semantic dedup returned no result, fail-open")
                return candidates
            
            # Parse result
            import json
            data = json.loads(result)
            duplicate_indices = set(data.get("duplicate_indices", []))
            
            # Filter out duplicates
            filtered = [
                c for i, c in enumerate(candidates)
                if i not in duplicate_indices
            ]
            
            suppressed = len(candidates) - len(filtered)
            if suppressed > 0:
                logger.info(
                    "LLM semantic dedup suppressed %d task candidates",
                    suppressed,
                )
            
            return filtered
            
        except asyncio.TimeoutError:
            logger.warning("LLM semantic dedup timed out (5s), fail-open")
            return candidates
        except Exception as e:
            logger.warning("LLM semantic dedup failed: %s, fail-open", e)
            return candidates

    async def _semantic_dedup_adaptations(
        self,
        candidates: List[Dict[str, Any]],
        existing_adaptations: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """
        Use LLM to check for semantic duplicates in adaptations.
        
        Fail-open: if LLM times out or fails, return all candidates.
        """
        if not candidates or not existing_adaptations:
            return candidates
        
        try:
            # Build prompt
            candidate_texts = [c.get("proposed_change", "") for c in candidates]
            existing_texts = [a.get("proposed_change", "") for a in existing_adaptations]
            
            sys_prompt = """You are a semantic duplicate detector for adaptation suggestions.

Given a list of new adaptation candidates and existing adaptations, identify which candidates are semantic duplicates of existing adaptations.

A semantic duplicate means the candidate represents the same adaptation intent, even if worded differently.

Return JSON with a list of candidate indices (0-based) that are duplicates.

Example:
{
  "duplicate_indices": [0, 2]
}

If no duplicates, return empty list:
{
  "duplicate_indices": []
}
"""
            
            usr_prompt = f"""Candidates:
{self._format_list(candidate_texts)}

Existing adaptations:
{self._format_list(existing_texts)}

Return JSON with duplicate_indices."""
            
            # Call LLM with timeout
            result = await asyncio.wait_for(
                self.llm_service.generate_suggestions_raw(sys_prompt, usr_prompt),
                timeout=5.0,
            )
            
            if not result:
                logger.warning("LLM semantic dedup returned no result, fail-open")
                return candidates
            
            # Parse result
            import json
            data = json.loads(result)
            duplicate_indices = set(data.get("duplicate_indices", []))
            
            # Filter out duplicates
            filtered = [
                c for i, c in enumerate(candidates)
                if i not in duplicate_indices
            ]
            
            suppressed = len(candidates) - len(filtered)
            if suppressed > 0:
                logger.info(
                    "LLM semantic dedup suppressed %d adaptation candidates",
                    suppressed,
                )
            
            return filtered
            
        except asyncio.TimeoutError:
            logger.warning("LLM semantic dedup timed out (5s), fail-open")
            return candidates
        except Exception as e:
            logger.warning("LLM semantic dedup failed: %s, fail-open", e)
            return candidates

    def _normalize_text(self, text: str) -> str:
        """Normalize text for comparison."""
        # Lowercase
        text = text.lower()
        # Remove punctuation
        text = re.sub(r'[^\w\s]', '', text)
        # Collapse whitespace
        text = re.sub(r'\s+', ' ', text)
        # Strip
        text = text.strip()
        return text

    def _tokenize(self, text: str) -> Set[str]:
        """Tokenize normalized text into words."""
        return set(text.split())

    def _calculate_token_overlap(self, tokens1: Set[str], tokens2: Set[str]) -> float:
        """Calculate Jaccard similarity between two token sets."""
        if not tokens1 or not tokens2:
            return 0.0
        
        intersection = tokens1 & tokens2
        union = tokens1 | tokens2
        
        return len(intersection) / len(union) if union else 0.0

    def _format_list(self, items: List[str]) -> str:
        """Format list of strings for prompt."""
        return "\n".join(f"{i}. {item}" for i, item in enumerate(items))

    def _is_routine_task(self, tags: list) -> bool:
        """Check if task should be exempt from dedup blocking."""
        if not tags:
            return False
        tag_set = {tag.lower() for tag in tags if isinstance(tag, str)}
        return (
            tag_set == {"routine", "recurring"}
            or tag_set == {"daily"}
            or ("routine" in tag_set and "recurring" in tag_set)
            or "daily" in tag_set
        )
