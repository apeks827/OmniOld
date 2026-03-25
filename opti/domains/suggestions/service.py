"""Suggestion domain service for Phase 7 Adaptive Suggestions."""

from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import json
import uuid

from pydantic import BaseModel, Field, ValidationError as PydanticValidationError

from opti.domains.suggestions.models import (
    DailyReview,
    AdaptationCandidate,
    TaskCandidate,
    BottleneckType,
    CandidateKind,
    SuggestionStatus,
    TaskPriority
)
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.tasks.repository import TaskRepository
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.tasks.models import TaskStatus
from opti.core.llm_service import LLMService


# Pydantic models for LLM payload validation
class ExecutionExplanation(BaseModel):
    """Execution explanation schema."""
    summary_text: str
    primary_bottleneck: BottleneckType
    contributing_factors: List[BottleneckType] = Field(default_factory=list)
    evidence_refs: List[str] = Field(default_factory=list)


class AdaptiveSuggestionsPayload(BaseModel):
    """Complete adaptive suggestions payload."""
    execution_explanation: ExecutionExplanation
    adaptation_candidates: List[dict] = Field(default_factory=list)
    task_candidates: List[dict] = Field(default_factory=list)


SYSTEM_PROMPT = """You are the execution analysis engine for Opti, a personal productivity system.

Your job is to analyze structured daily review evidence and return a strict JSON payload describing:
1. the most likely dominant execution bottleneck,
2. a short evidence-grounded explanation,
3. a small set of practical adaptation candidates,
4. optional task candidates revealed by the review.

You must follow these rules exactly:

OUTPUT RULES
- Output JSON only.
- Do not wrap the JSON in markdown fences.
- Do not include commentary before or after the JSON.
- The JSON must match the required schema exactly.

LANGUAGE RULES
- The user's preferred language is: {user_language}.
- Allowed values are: "ru" or "en".
- All user-facing text fields must be written in the user's preferred language:
  - execution_explanation.summary_text
  - adaptation_candidates[].proposed_change
  - adaptation_candidates[].reason_summary
  - task_candidates[].text
  - task_candidates[].reason_summary
- Taxonomy enum values must remain in canonical English enum form, never translated.

ALLOWED TAXONOMIES
Bottlenecks:
- capacity_mismatch
- focus_fragmentation
- unexpected_meetings
- low_energy_afternoon
- overestimation

Candidate kinds:
- reduce_scope
- schedule_buffer
- increase_energy
- delegate_task
- create_min_viable_version

Task priorities:
- low
- medium
- high

OUTPUT SCHEMA
{{
  "execution_explanation": {{
    "summary_text": "string",
    "primary_bottleneck": "capacity_mismatch | focus_fragmentation | unexpected_meetings | low_energy_afternoon | overestimation",
    "contributing_factors": ["bottleneck enum"],
    "evidence_refs": ["string"]
  }},
  "adaptation_candidates": [
    {{
      "candidate_kind": "reduce_scope | schedule_buffer | increase_energy | delegate_task | create_min_viable_version",
      "target_ref": "string or null",
      "proposed_change": "string",
      "reason_summary": "string",
      "acceptance_required": true
    }}
  ],
  "task_candidates": [
    {{
      "text": "string",
      "priority": "low | medium | high",
      "reason_summary": "string"
    }}
  ]
}}

EXPLANATION RULES
- summary_text must be 1-3 sentences.
- Explain the dominant pattern; do not merely restate raw metrics.
- Do not make medical, psychiatric, or personality diagnoses.
- Prefer concrete operational explanations over vague productivity advice.

BOTTLENECK SELECTION RULES
- Choose exactly one primary_bottleneck.
- contributing_factors may contain zero or more secondary bottlenecks.
- Do not repeat primary_bottleneck inside contributing_factors.
- Only use bottlenecks supported by the provided evidence.

ADAPTATION RULES
- Suggest 0 to 3 adaptation candidates.
- Suggestions must be small, practical, and reversible.
- Avoid generic advice like "work harder".
- proposed_change should be concrete enough for review.
- acceptance_required should always be true.
- Use target_ref when there is a clear target; otherwise null.

TASK CANDIDATE RULES
- Suggest 0 to 3 task candidates.
- Only suggest a new task if the review reveals missing follow-up work.
- text should be short enough to become a task title directly.

EVIDENCE RULES
- Prefer evidence_refs that point to explicit inputs (e.g., metric:completion_rate, task:<id>).
- Include only evidence actually supported by the provided input.
"""

USER_PROMPT = """Analyze the following daily review evidence and return the adaptive suggestions JSON payload.

USER CONTEXT
{{
  "user_language": "{user_language}",
  "review_id": "{review_id}",
  "date": "{date}"
}}

STRUCTURED METRICS
{metrics_json}

STRUCTURED EVIDENCE
{evidence_json}

OUTPUT REQUIREMENTS
- Return JSON only.
- Use the exact schema from the system prompt.
- All natural-language text must be in {user_language}.
- Enum values must remain canonical English taxonomy values.
- Maximum 3 adaptation candidates.
- Maximum 3 task candidates.
"""


class PlanExplanationService:
    """Service for generating adaptive suggestions based on daily review evidence."""

    def __init__(
        self,
        suggestions_repo: SuggestionsRepository,
        task_repo: TaskRepository,
        calendar_repo: CalendarRepository,
        llm_service: Optional[LLMService] = None,
    ):
        self.suggestions_repo = suggestions_repo
        self.task_repo = task_repo
        self.calendar_repo = calendar_repo
        self.llm_service = llm_service or LLMService()

    async def generate_for_review(
        self, target_date: str, user_language: str = "en"
    ) -> AdaptiveSuggestionsPayload:
        """
        Main entry point for generating daily review suggestions.
        
        Args:
            target_date: Date in YYYY-MM-DD format
            user_language: "en" or "ru"
            
        Returns:
            AdaptiveSuggestionsPayload with explanation and candidates
        """
        review_id = f"review_{target_date.replace('-', '_')}"
        
        # 1. Collect Metrics
        metrics, evidence = await self._collect_evidence(target_date)
        
        # 2. Try LLM
        payload = await self._try_llm_generation(
            review_id, target_date, user_language, metrics, evidence
        )
        
        # 3. Fallback to deterministic if LLM failed
        if not payload:
            payload = self._generate_deterministic_fallback(metrics, user_language)
            
        # 4. Save results to Repository
        await self._persist_suggestions(review_id, target_date, payload)
        
        return payload

    async def _collect_evidence(
        self, target_date: str
    ) -> tuple[Dict[str, Any], Dict[str, Any]]:
        """Collect metrics and evidence from tasks and calendar."""
        dt_start = datetime.strptime(target_date, "%Y-%m-%d")
        dt_end = dt_start + timedelta(days=1)
        
        # Fetch tasks for the day
        all_tasks = await self.task_repo.list_tasks(limit=1000)
        day_tasks = [
            t for t in all_tasks 
            if t.created_at and dt_start <= t.created_at < dt_end
        ]
        
        # Calculate basic metrics
        total = len(day_tasks)
        completed = [t for t in day_tasks if t.status == TaskStatus.COMPLETED]
        late = [t for t in day_tasks if t.is_overdue()]
        
        completion_rate = len(completed) / total if total > 0 else 1.0
        
        # Fetch calendar events for interruption detection
        calendar_slots = await self.calendar_repo.list_slots(
            start_date=dt_start, end_date=dt_end, limit=100
        )
        
        # Simple heuristic: count calendar events as potential interruptions
        interruptions_count = len(calendar_slots)
        
        # Build metrics dict
        metrics = {
            "completion_rate": completion_rate,
            "late_tasks": len(late),
            "deferred_tasks": 0,  # Would need tracking
            "carryover_tasks": 0,  # Would need tracking
            "interruptions_count": interruptions_count,
            "context_switch_count": 0,  # Would need tracking
            "morning_completion_rate": completion_rate,  # Simplified
            "afternoon_completion_rate": completion_rate,  # Simplified
        }
        
        evidence = {
            "completed_tasks": [{"id": t.id, "title": t.title} for t in completed],
            "late_or_missed_tasks": [
                {"id": t.id, "title": t.title, "late": True} for t in late
            ],
            "schedule_disruptions": [
                {"id": s.id, "title": s.title} for s in calendar_slots
            ],
        }
        
        return metrics, evidence

    async def _try_llm_generation(
        self,
        review_id: str,
        target_date: str,
        user_language: str,
        metrics: dict,
        evidence: dict,
    ) -> Optional[AdaptiveSuggestionsPayload]:
        """
        Attempt to generate suggestions using LLM.
        
        Returns None if LLM is unavailable or validation fails.
        """
        try:
            sys_prompt = SYSTEM_PROMPT.format(user_language=user_language)
            usr_prompt = USER_PROMPT.format(
                user_language=user_language,
                review_id=review_id,
                date=target_date,
                metrics_json=json.dumps(metrics, ensure_ascii=False, indent=2),
                evidence_json=json.dumps(evidence, ensure_ascii=False, indent=2),
            )
            
            # Call LLMService for structured generation
            # Note: We use the existing extract_task_draft_with_confidence pattern 
            # or a direct call if LLMService supports it.
            # For Phase 7 Stage 1, we use the completion simulation with proper prompts.
            
            response_text = await self.llm_service.generate_suggestions_raw(sys_prompt, usr_prompt)
            if not response_text:
                return None
                
            payload_data = json.loads(response_text)
            return AdaptiveSuggestionsPayload.model_validate(payload_data)
            
        except (PydanticValidationError, json.JSONDecodeError, Exception) as e:
            # LLM failed or returned invalid JSON
            import logging
            logging.getLogger(__name__).warning(f"LLM generation failed, falling back: {e}")
            return None

    def _generate_deterministic_fallback(
        self, metrics: dict, user_language: str = "en"
    ) -> AdaptiveSuggestionsPayload:
        """
        Generate suggestions using deterministic rules.
        
        Rules:
        - interruptions_count > 5 → unexpected_meetings
        - completion_rate < 0.5 and late_tasks > 3 → capacity_mismatch
        - afternoon_completion_rate < morning_completion_rate by >30% → low_energy_afternoon
        """
        comp_rate = metrics.get("completion_rate", 0)
        late_count = metrics.get("late_tasks", 0)
        int_count = metrics.get("interruptions_count", 0)
        m_comp = metrics.get("morning_completion_rate", 0)
        a_comp = metrics.get("afternoon_completion_rate", 0)
        
        primary = BottleneckType.OVERESTIMATION
        candidates = []
        
        # Localized summaries
        if user_language == "ru":
            summary_default = "Стандартное выполнение без значительных узких мест."
            summary_meetings = "План был нарушен из-за чрезмерных прерываний и незапланированных встреч."
            summary_capacity = "План оказался больше, чем день мог реально поддержать, несколько задач завершились поздно."
            summary_energy = "Качество выполнения значительно снизилось во второй половине дня по сравнению с утром."
            
            change_buffer = "Запланировать 1-часовой буферный блок для обработки неожиданных прерываний."
            reason_buffer = "Наблюдалось большое количество прерываний."
            
            change_reduce = "Сократить завтрашний объем, сосредоточившись только на 3 приоритетных задачах."
            reason_reduce = "Текущая нагрузка превысила доступные возможности, что привело к опозданию задач."
            
            change_energy = "Запланировать восстановительный перерыв или прогулку сразу после обеда."
            reason_energy = "Показатели завершения во второй половине дня значительно ниже утренних."
        else:
            summary_default = "Standard execution without major detected bottlenecks."
            summary_meetings = "The plan was disrupted by excessive interruptions and unexpected meetings."
            summary_capacity = "The plan appears larger than the day could realistically support, with multiple tasks finishing late."
            summary_energy = "Execution quality degraded significantly in the afternoon compared to the morning."
            
            change_buffer = "Schedule a 1-hour buffer block to handle unexpected interruptions."
            reason_buffer = "High number of interruptions observed."
            
            change_reduce = "Reduce tomorrow's scope by focusing on only the top 3 priority tasks."
            reason_reduce = "Current workload exceeded available capacity, leading to late tasks."
            
            change_energy = "Schedule a recovery break or walk right after lunch."
            reason_energy = "Afternoon completion rates are significantly lower than morning rates."
        
        summary = summary_default
        
        # Apply rules in priority order
        if int_count > 5:
            primary = BottleneckType.UNEXPECTED_MEETINGS
            summary = summary_meetings
            candidates.append({
                "candidate_kind": CandidateKind.SCHEDULE_BUFFER.value,
                "target_ref": None,
                "proposed_change": change_buffer,
                "reason_summary": reason_buffer,
                "acceptance_required": True,
            })
        elif comp_rate < 0.5 and late_count > 3:
            primary = BottleneckType.CAPACITY_MISMATCH
            summary = summary_capacity
            candidates.append({
                "candidate_kind": CandidateKind.REDUCE_SCOPE.value,
                "target_ref": None,
                "proposed_change": change_reduce,
                "reason_summary": reason_reduce,
                "acceptance_required": True,
            })
        elif (m_comp - a_comp) > 0.3:
            primary = BottleneckType.LOW_ENERGY_AFTERNOON
            summary = summary_energy
            candidates.append({
                "candidate_kind": CandidateKind.INCREASE_ENERGY.value,
                "target_ref": None,
                "proposed_change": change_energy,
                "reason_summary": reason_energy,
                "acceptance_required": True,
            })

        explanation = ExecutionExplanation(
            summary_text=summary,
            primary_bottleneck=primary,
            contributing_factors=[],
            evidence_refs=["metric:completion_rate", "metric:late_tasks"],
        )
        
        return AdaptiveSuggestionsPayload(
            execution_explanation=explanation,
            adaptation_candidates=candidates,
            task_candidates=[],
        )

    async def _persist_suggestions(
        self, review_id: str, target_date: str, payload: AdaptiveSuggestionsPayload
    ):
        """Persist DailyReview, AdaptationCandidates, and TaskCandidates."""
        # 1. Create DailyReview
        review = DailyReview(
            id=review_id,
            date=target_date,
            summary_text=payload.execution_explanation.summary_text,
            primary_bottleneck=payload.execution_explanation.primary_bottleneck,
            contributing_factors=payload.execution_explanation.contributing_factors,
            evidence_refs=payload.execution_explanation.evidence_refs,
        )
        
        # Check if review already exists
        existing = await self.suggestions_repo.get_daily_review_by_date(target_date)
        if not existing:
            await self.suggestions_repo.create_daily_review(review)
            
        # 2. Create AdaptationCandidates
        for c in payload.adaptation_candidates:
            ac = AdaptationCandidate(
                id=str(uuid.uuid4()),
                review_id=review_id,
                candidate_kind=CandidateKind(c["candidate_kind"]),
                target_ref=c.get("target_ref"),
                proposed_change=c["proposed_change"],
                reason_summary=c["reason_summary"],
            )
            await self.suggestions_repo.create_adaptation_candidate(ac)
            
        # 3. Create TaskCandidates
        for tc in payload.task_candidates:
            tk = TaskCandidate(
                id=str(uuid.uuid4()),
                review_id=review_id,
                text=tc["text"],
                priority=TaskPriority(tc["priority"]),
                reason_summary=tc["reason_summary"],
            )
            await self.suggestions_repo.create_task_candidate(tk)
