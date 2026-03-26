"""Explanation service (business rules only)."""

from typing import Optional, List
from datetime import datetime, timedelta

from opti.domains.explanation.models import (
    DayExecutionExplanation,
    ReplanExplanation,
    PrimaryBottleneck
)
from opti.core.llm_service import LLMService
from opti.core.errors import ValidationError


class ExplanationService:
    """Service for explanation business logic."""

    def __init__(self, llm_service: LLMService = None, task_repo=None, calendar_repo=None) -> None:
        self.llm_service = llm_service or LLMService()
        self.task_repo = task_repo
        self.calendar_repo = calendar_repo

    async def explain_day_execution(self, day_key: str, orchestration_context: Optional[dict] = None) -> DayExecutionExplanation:
        """
        Explain why a day didn't close cleanly.
        
        Analyzes persisted evidence:
        - Current day plan / completion status
        - Carryover/deferred tasks
        - Daily review artifacts
        - Energy/recovery state
        
        Args:
            day_key: Date string in YYYY-MM-DD format
            orchestration_context: Context passed from orchestration steps
        
        Returns:
            Structured explanation with bottleneck analysis and suggestions.
        """
        # Validate day_key format
        if not self._validate_day_key(day_key):
            raise ValidationError(f"Invalid day_key format: {day_key}. Expected YYYY-MM-DD.")
        
        # Gather evidence from persisted artifacts and orchestration context
        evidence = await self._gather_day_evidence(day_key, orchestration_context)
        
        # Deterministic analysis first
        deterministic_analysis = self._analyze_deterministic(evidence)
        
        # Bounded LLM analysis
        llm_analysis = await self._analyze_with_llm(day_key, evidence)
        
        # Combine or fallback
        if llm_analysis:
            explanation = llm_analysis
        else:
            # Fallback to deterministic
            explanation = deterministic_analysis
        
        return explanation

    async def explain_replan(
        self,
        plan_before: dict,
        plan_after: dict
    ) -> ReplanExplanation:
        """
        Explain why a plan was changed.
        
        Analyzes the differences between two plan states and provides
        a structured explanation of the changes.
        """
        # Generate unique ID for this replan explanation
        import uuid
        replan_id = str(uuid.uuid4())
        
        # Analyze differences
        differences = self._analyze_plan_differences(plan_before, plan_after)
        
        # Generate explanation
        summary = self._generate_replan_summary(differences)
        primary_reason = self._identify_primary_replan_reason(differences)
        
        return ReplanExplanation(
            replan_id=replan_id,
            plan_before_ref=str(plan_before.get('id', 'unknown')),
            plan_after_ref=str(plan_after.get('id', 'unknown')),
            summary_text=summary,
            primary_reason=primary_reason,
            evidence_refs=[],
            created_at=datetime.now()
        )

    def _validate_day_key(self, day_key: str) -> bool:
        """Validate day_key format (YYYY-MM-DD)."""
        import re
        pattern = r'^\d{4}-\d{2}-\d{2}$'
        if not re.match(pattern, day_key):
            return False
        
        # Try to parse as date
        try:
            datetime.strptime(day_key, '%Y-%m-%d')
            return True
        except ValueError:
            return False

    async def _gather_day_evidence(self, day_key: str, orchestration_context: Optional[dict] = None) -> dict:
        """
        Gather evidence from persisted artifacts for the given day.
        
        Queries:
        - Tasks table for completion status
        - Calendar events for the day
        - Orchestration context from prior steps (inbox_batch, task_scoring)
        """
        # Parse day boundaries
        day_start = datetime.strptime(day_key, '%Y-%m-%d')
        day_end = day_start + timedelta(days=1)
        
        # Initialize evidence with real data
        evidence = {
            'day_key': day_key,
            'planned_tasks': 0,
            'completed_tasks': 0,
            'pending_tasks': 0,
            'calendar_event_count': 0,
            'calendar_total_minutes': 0,
            'inbox_materialized_count': 0,
            'scored_task_count': 0,
        }
        
        # Query real task counts if repository available
        if self.task_repo:
            from opti.domains.tasks.models import TaskStatus
            
            # Get all tasks (simple approach for personal scale)
            all_tasks = await self.task_repo.list_tasks(limit=1000)
            
            # Filter tasks created on this day
            day_tasks = [
                t for t in all_tasks
                if t.created_at and day_start <= t.created_at < day_end
            ]
            
            evidence['planned_tasks'] = len(day_tasks)
            evidence['completed_tasks'] = sum(1 for t in day_tasks if t.status == TaskStatus.COMPLETED)
            evidence['pending_tasks'] = sum(1 for t in day_tasks if t.status == TaskStatus.PENDING)
        
        # Query real calendar events if repository available
        if self.calendar_repo:
            calendar_slots = await self.calendar_repo.list_slots(
                start_date=day_start,
                end_date=day_end,
                limit=100
            )
            
            evidence['calendar_event_count'] = len(calendar_slots)
            evidence['calendar_total_minutes'] = sum(
                max(0, int((slot.end_time - slot.start_time).total_seconds() / 60))
                for slot in calendar_slots
            )
        
        # Merge orchestration context if available
        if orchestration_context:
            # Integrate inbox_batch data
            inbox_data = orchestration_context.get('inbox_batch', {})
            if inbox_data:
                evidence['inbox_materialized_count'] = inbox_data.get('processed_count', 0)
                evidence['inbox_materialized_summary'] = inbox_data.get('materialized_summary', '')
            
            # Integrate task_scoring data
            task_scoring_data = orchestration_context.get('task_scoring', {})
            if task_scoring_data:
                evidence['scored_task_count'] = task_scoring_data.get('scored_count', 0)
                top_scoring_tasks = task_scoring_data.get('top_scoring_tasks', [])
                if top_scoring_tasks:
                    evidence['top_task_score'] = top_scoring_tasks[0].get('score', 0)
        
        return evidence

    def _analyze_deterministic(self, evidence: dict) -> DayExecutionExplanation:
        """
        Deterministic analysis of day execution based on grounded evidence.
        """
        day_key = evidence['day_key']
        planned = evidence.get('planned_tasks', 0)
        completed = evidence.get('completed_tasks', 0)
        interruptions = evidence.get('calendar_event_count', 0)
        total_minutes = evidence.get('calendar_total_minutes', 0)
        
        # Identify primary bottleneck
        completion_rate = completed / planned if planned > 0 else 1.0
        
        primary_bottleneck = PrimaryBottleneck.CAPACITY_MISMATCH
        contributing_factors = []
        adaptation_suggestions = []
        
        if planned > 0 and completion_rate < 0.7:
            primary_bottleneck = PrimaryBottleneck.CAPACITY_MISMATCH
            contributing_factors.append(f"Completion rate was only {completion_rate:.0%}")
            adaptation_suggestions.append("Reduce daily task count")
        
        if interruptions > 3:
            contributing_factors.append(f"{interruptions} calendar events disrupted the flow")
            if primary_bottleneck == PrimaryBottleneck.CAPACITY_MISMATCH:
                primary_bottleneck = PrimaryBottleneck.UNEXPECTED_EVENTS
            adaptation_suggestions.append("Schedule buffer blocks for handling interruptions")
        
        if total_minutes > 180:
            contributing_factors.append(f"Calendar commitments consumed {total_minutes} minutes")
            if primary_bottleneck == PrimaryBottleneck.CAPACITY_MISMATCH:
                primary_bottleneck = PrimaryBottleneck.SWITCHING_OVERLOAD
        
        # Generate summary
        summary = f"Day {day_key}: Completed {completed}/{planned} tasks. "
        summary += f"Primary issue: {primary_bottleneck.value.replace('_', ' ')}. "
        
        return DayExecutionExplanation(
            day_key=day_key,
            summary_text=summary,
            primary_bottleneck=primary_bottleneck,
            contributing_factors=contributing_factors,
            adaptation_suggestions=adaptation_suggestions,
            evidence_refs=[f"day_plan:{day_key}"],
            created_at=datetime.now()
        )

    async def _analyze_with_llm(
        self,
        day_key: str,
        evidence: dict
    ) -> Optional[DayExecutionExplanation]:
        """
        Use bounded LLM to generate explanation.
        
        This is a placeholder for real LLM integration.
        In production, this would:
        1. Construct a prompt with evidence
        2. Call LLM API with strict output schema
        3. Parse and validate response
        4. Return structured explanation
        """
        # For now, return None to fall back to deterministic
        # In real implementation, this would call self.llm_service
        return None

    def _analyze_plan_differences(self, plan_before: dict, plan_after: dict) -> dict:
        """Analyze differences between two plan states."""
        differences = {
            'tasks_added': [],
            'tasks_removed': [],
            'tasks_reordered': False,
            'priority_changes': [],
            'time_changes': [],
        }
        
        # Simple comparison logic
        before_tasks = set(plan_before.get('tasks', []))
        after_tasks = set(plan_after.get('tasks', []))
        
        differences['tasks_added'] = list(after_tasks - before_tasks)
        differences['tasks_removed'] = list(before_tasks - after_tasks)
        
        return differences

    def _generate_replan_summary(self, differences: dict) -> str:
        """Generate human-readable summary of plan changes."""
        parts = []
        
        if differences['tasks_added']:
            parts.append(f"Added {len(differences['tasks_added'])} tasks")
        
        if differences['tasks_removed']:
            parts.append(f"Removed {len(differences['tasks_removed'])} tasks")
        
        if differences['tasks_reordered']:
            parts.append("Reordered task priorities")
        
        if not parts:
            return "Plan updated with minor adjustments"
        
        return "Plan modified: " + ", ".join(parts)

    def _identify_primary_replan_reason(self, differences: dict) -> str:
        """Identify the primary reason for replanning."""
        if differences['tasks_added'] and not differences['tasks_removed']:
            return "new_tasks_emerged"
        
        if differences['tasks_removed'] and not differences['tasks_added']:
            return "capacity_reduction"
        
        if differences['tasks_added'] and differences['tasks_removed']:
            return "priority_shift"
        
        if differences['tasks_reordered']:
            return "priority_reordering"
        
        return "minor_adjustment"
