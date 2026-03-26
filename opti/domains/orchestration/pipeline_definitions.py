"""Pipeline definitions for orchestration."""

from opti.domains.orchestration.models import PipelineDefinition, StepDefinition

DAILY_PIPELINE_STEPS = [
    StepDefinition(name="inbox_batch"),
    StepDefinition(name="daily_explanation"),
    StepDefinition(name="task_scoring"),
    StepDefinition(name="adaptive_suggestions"),
]

DAILY_PIPELINE = PipelineDefinition(
    pipeline_type="daily_orchestration",
    steps=DAILY_PIPELINE_STEPS
)
