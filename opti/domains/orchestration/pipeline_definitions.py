"""Pipeline definitions for orchestration."""

from opti.domains.orchestration.models import PipelineDefinition, StepDefinition

DAILY_PIPELINE_STEPS = [
    StepDefinition(name="ios_calendar_sync", depends_on=[]),
    StepDefinition(name="ios_reminders_sync", depends_on=[]),
    StepDefinition(name="inbox_batch", depends_on=["ios_reminders_sync"]),
    StepDefinition(name="task_scoring", depends_on=["inbox_batch"]),
    StepDefinition(name="daily_explanation", depends_on=["inbox_batch", "task_scoring", "ios_calendar_sync"]),
    StepDefinition(name="adaptive_suggestions", depends_on=["daily_explanation"]),
    StepDefinition(name="daily_review_materialization", depends_on=["inbox_batch", "task_scoring", "daily_explanation"]),
    StepDefinition(name="morning_brief_build", depends_on=["daily_review_materialization", "adaptive_suggestions"]),
    StepDefinition(name="notification_delivery", depends_on=["morning_brief_build"]),
]

DAILY_PIPELINE = PipelineDefinition(
    pipeline_type="daily_orchestration",
    steps=DAILY_PIPELINE_STEPS
)
