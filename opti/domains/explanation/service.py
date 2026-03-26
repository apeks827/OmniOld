"""Explanation service (business rules only)."""

from typing import Optional, List
from datetime import datetime

from opti.domains.explanation.models import (
    DayExecutionExplanation,
    ReplanExplanation,
    PrimaryBottleneck
)
from opti.core.llm_service import LLMService
from opti.core.errors import ValidationError


class ExplanationService:
    """Service for explanation business logic."""

    def __init__(self, llm_service: LLMService = None) -> None:
        self.llm_service = llm_service or LLMService()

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
        
        In a full implementation, this would query:
        - Tasks table for completion status
        - Calendar events for the day
        - Daily review records
        - Energy/recovery logs
        
        Additionally, it can incorporate orchestration context from prior steps:
        - inbox_batch results
        - task_scoring results
        - other step outputs
        
        For now, returns placeholder data merged with orchestration context.
        """
        # Base placeholder evidence structure
        evidence = {
            'day_key': day_key,
            'planned_tasks': 8,
            'completed_tasks': 5,
            'deferred_tasks': 2,
            'cancelled_tasks': 1,
            'unplanned_interruptions': 3,
            'energy_level': 'medium',
            'focus_blocks_planned': 3,
            'focus_blocks_completed': 1,
            'admin_time_minutes': 120,
            'has_review': False,
        }
        
        # Merge orchestration context if available
        if orchestration_context:
            # Integrate inbox_batch data
            inbox_data = orchestration_context.get('inbox_batch', {})
            if inbox_data:
                evidence['inbox_processed_count'] = inbox_data.get('processed_count', 0)
                evidence['inbox_materialized_summary'] = inbox_data.get('materialized_summary', '')
                # Adjust admin_time based on inbox processing workload
                evidence['admin_time_minutes'] += inbox_data.get('processed_count', 0) * 15
            
            # Integrate task_scoring data
            task_scoring_data = orchestration_context.get('task_scoring', {})
            if task_scoring_data:
                evidence['tasks_scored_count'] = task_scoring_data.get('tasks_scored_count', 0)
                evidence['top_task_score'] = task_scoring_data.get('top_task_score', 0)
                
                # Higher task count suggests potential capacity mismatch
                if task_scoring_data.get('tasks_scored_count', 0) > 20:
                    evidence['planned_tasks'] += min(task_scoring_data.get('tasks_scored_count', 0) - 20, 10)
            
            # Integrate daily_review_materialization context if present
            if 'daily_review_materialization' in orchestration_context:
                evidence['has_review'] = True
        
        return evidence

    def _analyze_deterministic(self, evidence: dict) -> DayExecutionExplanation:
        """
        Deterministic analysis of day execution based on evidence.
        
        Uses simple rules to identify bottlenecks.
        """
        day_key = evidence['day_key']
        planned = evidence.get('planned_tasks', 0)
        completed = evidence.get('completed_tasks', 0)
        deferred = evidence.get('deferred_tasks', 0)
        interruptions = evidence.get('unplanned_interruptions', 0)
        admin_time = evidence.get('admin_time_minutes', 0)
        focus_planned = evidence.get('focus_blocks_planned', 0)
        focus_completed = evidence.get('focus_blocks_completed', 0)
        
        # Identify primary bottleneck
        completion_rate = completed / planned if planned > 0 else 0
        
        primary_bottleneck = PrimaryBottleneck.CAPACITY_MISMATCH
        contributing_factors = []
        adaptation_suggestions = []
        
        if completion_rate < 0.5:
            primary_bottleneck = PrimaryBottleneck.CAPACITY_MISMATCH
            contributing_factors.append("Planned significantly more tasks than could be completed")
            adaptation_suggestions.append("Reduce daily task count by 30-40%")
        
        if interruptions > 2:
            if primary_bottleneck == PrimaryBottleneck.CAPACITY_MISMATCH:
                contributing_factors.append(f"{interruptions} unplanned interruptions disrupted flow")
            else:
                primary_bottleneck = PrimaryBottleneck.UNEXPECTED_EVENTS
            adaptation_suggestions.append("Schedule buffer blocks for handling interruptions")
        
        if admin_time > 90:
            contributing_factors.append(f"Administrative tasks consumed {admin_time} minutes")
            if primary_bottleneck == PrimaryBottleneck.CAPACITY_MISMATCH:
                primary_bottleneck = PrimaryBottleneck.ADMIN_LEAKAGE
            adaptation_suggestions.append("Batch administrative tasks into dedicated time blocks")
        
        if focus_planned > 0 and focus_completed < focus_planned / 2:
            contributing_factors.append("Failed to complete planned deep work sessions")
            if not contributing_factors or len(contributing_factors) == 1:
                primary_bottleneck = PrimaryBottleneck.FOCUS_FRAGMENTATION
            adaptation_suggestions.append("Protect focus blocks with stricter boundaries")
        
        # Generate summary
        summary = f"Day {day_key}: Completed {completed}/{planned} tasks. "
        summary += f"Primary issue: {primary_bottleneck.value.replace('_', ' ')}. "
        if deferred > 0:
            summary += f"{deferred} tasks deferred to next day."
        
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
