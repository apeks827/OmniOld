"""Orchestration presenter/serializer layer for UI-ready API responses."""

from __future__ import annotations

import json
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from opti.domains.orchestration.models import (
    OrchestrationRun,
    OrchestrationStatus,
    OrchestrationStep,
    OrchestrationStepAttempt,
)
from opti.domains.orchestration.pipeline_definitions import DAILY_PIPELINE
from opti.domains.orchestration.repository import OrchestrationRepository

PIPELINE_KEY = "daily_orchestration"
PIPELINE_LABEL = "Daily orchestration"
SCHEDULE_MODE = "systemd_timer"
SCHEDULE_TIME = "06:00"
SCHEDULE_VISIBILITY = "nominal_only"

STEP_LABELS: dict[str, str] = {
    "inbox_batch": "Inbox processing",
    "task_scoring": "Task scoring",
    "daily_explanation": "Daily explanation",
    "adaptive_suggestions": "Adaptive suggestions",
    "daily_review_materialization": "Daily review",
    "morning_brief_build": "Morning brief",
    "notification_delivery": "Notification delivery",
}

STEP_SEQUENCE: dict[str, int] = {
    step.name: index + 1 for index, step in enumerate(DAILY_PIPELINE.steps)
}

STEP_DEPENDENCIES: dict[str, list[str]] = {
    step.name: list(step.depends_on) for step in DAILY_PIPELINE.steps
}


class OrchestrationPipelineInfo(BaseModel):
    key: str
    label: str


class OrchestrationScheduleInfo(BaseModel):
    mode: str
    nominal_local_time: str
    visibility: str


class OrchestrationFailureSummary(BaseModel):
    step_name: str
    step_label: str
    error_code: Optional[str] = None
    error_message: Optional[str] = None


class OrchestrationRunSummary(BaseModel):
    run_id: str
    scope_key: str
    scope_date: Optional[str] = None
    status: str
    started_at: datetime
    finished_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    steps_total: int
    steps_completed: int
    steps_failed: int
    steps_blocked: int
    active_step: Optional[str] = None
    failure_summary: Optional[OrchestrationFailureSummary] = None
    status_summary: str
    step_count: int
    success_rate: float
    is_manual_retry: bool = False
    trigger_source: str = "systemd"
    error_summary: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class OrchestrationStatusResponse(BaseModel):
    pipeline: OrchestrationPipelineInfo
    schedule: OrchestrationScheduleInfo
    latest_run: Optional[OrchestrationRunSummary] = None


class OrchestrationRunListResponse(BaseModel):
    runs: List[OrchestrationRunSummary]
    total: int
    limit: int
    offset: int


class OrchestrationRunStatsResponse(BaseModel):
    period_days: int
    total_runs: int
    successful_runs: int
    failed_runs: int
    avg_duration_seconds: Optional[float] = None
    success_rate_percent: float
    failure_reasons: Dict[str, int] = Field(default_factory=dict)


class OrchestrationMetricBlock(BaseModel):
    key: str
    label: str
    value: Any


class OrchestrationStepSummaryBlock(BaseModel):
    headline: str
    metrics: List[OrchestrationMetricBlock] = Field(default_factory=list)
    raw: Optional[Dict[str, Any]] = None


class OrchestrationStepAttemptResponse(BaseModel):
    attempt_number: int
    status: str
    started_at: datetime
    finished_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    error_details: Optional[Any] = None


class OrchestrationStepDetailResponse(BaseModel):
    step_name: str
    step_label: str
    sequence: int
    status: str
    depends_on: List[str] = Field(default_factory=list)
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    summary: Optional[OrchestrationStepSummaryBlock] = None
    attempts: List[OrchestrationStepAttemptResponse] = Field(default_factory=list)


class OrchestrationTriggerInfo(BaseModel):
    source: str = "systemd"


class OrchestrationRunDetailEnvelope(BaseModel):
    run_id: str
    scope_key: str
    scope_date: Optional[str] = None
    status: str
    started_at: datetime
    finished_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    steps_total: int
    steps_completed: int
    steps_failed: int
    steps_blocked: int
    active_step: Optional[str] = None
    failure_summary: Optional[OrchestrationFailureSummary] = None
    status_summary: str
    trigger: OrchestrationTriggerInfo


class OrchestrationRunDetailResponse(BaseModel):
    run: OrchestrationRunDetailEnvelope
    steps: List[OrchestrationStepDetailResponse]


def _parse_json(raw: Optional[str]) -> Any:
    if not raw:
        return None
    try:
        return json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return None


def _duration_seconds(started_at: Optional[datetime], finished_at: Optional[datetime]) -> Optional[int]:
    if not started_at:
        return None
    end_time = finished_at or datetime.now(started_at.tzinfo)
    seconds = int((end_time - started_at).total_seconds())
    return max(seconds, 0)


def _scope_date(scope_key: str) -> Optional[str]:
    if scope_key.startswith("day:"):
        value = scope_key.split(":", 1)[1]
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:
            return None
    return None


def _step_label(step_name: str) -> str:
    return STEP_LABELS.get(step_name, step_name)


def _steps_blocked(steps: List[OrchestrationStep]) -> int:
    return sum(1 for step in steps if step.status == OrchestrationStatus.BLOCKED)


def _active_step(steps: List[OrchestrationStep]) -> Optional[str]:
    running = [step for step in steps if step.status == OrchestrationStatus.RUNNING]
    if not running:
        return None
    running.sort(key=lambda step: STEP_SEQUENCE.get(step.step_name, 999))
    return running[0].step_name


def _latest_failed_step(
    steps: List[OrchestrationStep],
    attempts_by_step: dict[str, list[OrchestrationStepAttempt]],
) -> Optional[OrchestrationFailureSummary]:
    failed_steps = [step for step in steps if step.status == OrchestrationStatus.FAILED]
    if not failed_steps:
        return None

    failed_steps.sort(
        key=lambda step: (
            step.finished_at or datetime.min,
            STEP_SEQUENCE.get(step.step_name, 999),
        ),
        reverse=True,
    )
    step = failed_steps[0]
    attempts = attempts_by_step.get(step.step_name, [])
    failed_attempts = [attempt for attempt in attempts if attempt.status == OrchestrationStatus.FAILED]
    failed_attempts.sort(key=lambda attempt: attempt.attempt_number, reverse=True)
    latest_attempt = failed_attempts[0] if failed_attempts else None
    return OrchestrationFailureSummary(
        step_name=step.step_name,
        step_label=_step_label(step.step_name),
        error_code=latest_attempt.error_code if latest_attempt else None,
        error_message=latest_attempt.error_message if latest_attempt else None,
    )


def _status_summary(
    run: OrchestrationRun,
    steps: List[OrchestrationStep],
    failure_summary: Optional[OrchestrationFailureSummary],
) -> str:
    if run.status == OrchestrationStatus.COMPLETED:
        return "completed_successfully"
    if run.status == OrchestrationStatus.FAILED:
        if failure_summary:
            return f"failed_in:{failure_summary.step_label}"
        return "failed"
    if run.status == OrchestrationStatus.RUNNING:
        active_step_name = _active_step(steps)
        if active_step_name:
            return f"running_step:{_step_label(active_step_name)}"
        return "running"
    if run.status == OrchestrationStatus.PENDING:
        return "pending"
    if run.status == OrchestrationStatus.BLOCKED:
        return "blocked"
    if run.status == OrchestrationStatus.CANCELLED:
        return "cancelled"
    if run.status == OrchestrationStatus.SKIPPED:
        return "skipped"
    return run.status.value


def _run_trigger(metadata: Optional[dict[str, Any]]) -> OrchestrationTriggerInfo:
    if metadata and isinstance(metadata, dict):
        source = metadata.get("trigger_source") or metadata.get("source") or "systemd"
        return OrchestrationTriggerInfo(source=str(source))
    return OrchestrationTriggerInfo(source="systemd")


def _is_manual_retry(metadata: Optional[dict[str, Any]]) -> bool:
    if not metadata or not isinstance(metadata, dict):
        return False
    trigger_source = str(metadata.get("trigger_source") or metadata.get("source") or "").lower()
    return trigger_source in {"manual_retry", "api", "cli"} or bool(metadata.get("original_run_id"))


def _error_summary(failure_summary: Optional[OrchestrationFailureSummary]) -> Optional[str]:
    if not failure_summary:
        return None
    if failure_summary.error_message:
        return failure_summary.error_message
    if failure_summary.error_code:
        return failure_summary.error_code
    return None


def _metric(key: str, label: str, value: Any) -> OrchestrationMetricBlock:
    return OrchestrationMetricBlock(key=key, label=label, value=value)


def _safe_int(value: Any) -> Optional[int]:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _summary_headline_from_data(step_name: str, data: dict[str, Any]) -> Optional[str]:
    if step_name == "inbox_batch":
        processed = _safe_int(data.get("processed_count")) or 0
        return f"Processed {processed} inbox items"

    if step_name == "task_scoring":
        scored = _safe_int(data.get("scored_count"))
        if scored is None:
            scored = _safe_int(data.get("pending_count"))
        if scored is not None:
            return f"Scored {scored} pending tasks"

    if step_name == "daily_explanation":
        for key in ("summary", "narrative_summary", "explanation_summary"):
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        bottleneck = data.get("bottleneck")
        if isinstance(bottleneck, str) and bottleneck.strip():
            return f"Identified bottleneck: {bottleneck.strip()}"
        return "Generated daily explanation"

    if step_name == "adaptive_suggestions":
        adaptation_count = _safe_int(data.get("adaptation_count"))
        if adaptation_count is None:
            adaptation_candidates = data.get("adaptation_candidates")
            if isinstance(adaptation_candidates, list):
                adaptation_count = len(adaptation_candidates)
        task_count = _safe_int(data.get("task_count"))
        if task_count is None:
            task_candidates = data.get("task_candidates")
            if isinstance(task_candidates, list):
                task_count = len(task_candidates)
        if adaptation_count is None:
            adaptation_count = 0
        if task_count is None:
            task_count = 0
        return f"Generated {adaptation_count} adaptation suggestions and {task_count} task suggestions"

    if step_name == "daily_review_materialization":
        created_new = data.get("created_new")
        if created_new is True:
            return "Created daily review"
        if created_new is False:
            return "Updated daily review"
        return "Updated daily review"

    return None


def _summary_metrics_from_data(step_name: str, data: dict[str, Any]) -> list[OrchestrationMetricBlock]:
    metrics: list[OrchestrationMetricBlock] = []

    if step_name == "inbox_batch":
        for key, label in (
            ("processed_count", "Processed"),
            ("failed_count", "Failed"),
            ("skipped_count", "Skipped"),
        ):
            value = _safe_int(data.get(key))
            if value is not None:
                metrics.append(_metric(key.replace("_count", ""), label, value))
        return metrics

    if step_name == "task_scoring":
        scored = _safe_int(data.get("scored_count"))
        if scored is None:
            scored = _safe_int(data.get("pending_count"))
        if scored is not None:
            metrics.append(_metric("scored", "Scored", scored))
        top_score = data.get("top_score")
        if isinstance(top_score, (int, float)):
            metrics.append(_metric("top_score", "Top score", top_score))
        return metrics

    if step_name == "daily_explanation":
        bottleneck = data.get("bottleneck")
        if isinstance(bottleneck, str) and bottleneck.strip():
            metrics.append(_metric("bottleneck", "Bottleneck", bottleneck.strip()))
        confidence = data.get("confidence")
        if isinstance(confidence, (int, float)):
            metrics.append(_metric("confidence", "Confidence", confidence))
        return metrics

    if step_name == "adaptive_suggestions":
        adaptation_count = _safe_int(data.get("adaptation_count"))
        if adaptation_count is None and isinstance(data.get("adaptation_candidates"), list):
            adaptation_count = len(data["adaptation_candidates"])
        task_count = _safe_int(data.get("task_count"))
        if task_count is None and isinstance(data.get("task_candidates"), list):
            task_count = len(data["task_candidates"])
        if adaptation_count is not None:
            metrics.append(_metric("adaptations", "Adaptations", adaptation_count))
        if task_count is not None:
            metrics.append(_metric("tasks", "Task suggestions", task_count))
        return metrics

    if step_name == "daily_review_materialization":
        review_id = data.get("review_id")
        if review_id:
            metrics.append(_metric("review_id", "Review ID", review_id))
        created_new = data.get("created_new")
        if isinstance(created_new, bool):
            metrics.append(_metric("mode", "Mode", "Created" if created_new else "Updated"))
        return metrics

    return metrics


def _step_summary(step: OrchestrationStep) -> Optional[OrchestrationStepSummaryBlock]:
    payload = _parse_json(step.output_summary_json)
    if not isinstance(payload, dict):
        return None

    headline = _summary_headline_from_data(step.step_name, payload)
    metrics = _summary_metrics_from_data(step.step_name, payload)

    if not headline:
        explicit_summary = payload.get("summary")
        if isinstance(explicit_summary, str) and explicit_summary.strip():
            headline = explicit_summary.strip()
        else:
            headline = "step_completed"

    return OrchestrationStepSummaryBlock(
        headline=headline,
        metrics=metrics,
        raw=payload,
    )


def _present_attempt(attempt: OrchestrationStepAttempt) -> OrchestrationStepAttemptResponse:
    return OrchestrationStepAttemptResponse(
        attempt_number=attempt.attempt_number,
        status=attempt.status.value,
        started_at=attempt.started_at,
        finished_at=attempt.finished_at,
        duration_seconds=_duration_seconds(attempt.started_at, attempt.finished_at),
        error_code=attempt.error_code,
        error_message=attempt.error_message,
        error_details=_parse_json(attempt.error_details_json),
    )


def _present_run_summary(
    run: OrchestrationRun,
    steps: List[OrchestrationStep],
    attempts_by_step: dict[str, list[OrchestrationStepAttempt]],
) -> OrchestrationRunSummary:
    failure_summary = _latest_failed_step(steps, attempts_by_step)
    metadata = _parse_json(run.metadata_json)
    metadata_dict = metadata if isinstance(metadata, dict) else None
    
    # Calculate success rate
    success_rate = 0.0
    if run.steps_total > 0:
        success_rate = (run.steps_completed / run.steps_total) * 100
    
    return OrchestrationRunSummary(
        run_id=run.run_id,
        scope_key=run.scope_key,
        scope_date=_scope_date(run.scope_key),
        status=run.status.value,
        started_at=run.started_at,
        finished_at=run.finished_at,
        duration_seconds=_duration_seconds(run.started_at, run.finished_at),
        steps_total=run.steps_total,
        steps_completed=run.steps_completed,
        steps_failed=run.steps_failed,
        steps_blocked=_steps_blocked(steps),
        active_step=_active_step(steps),
        failure_summary=failure_summary,
        status_summary=_status_summary(run, steps, failure_summary),
        step_count=len(steps),
        success_rate=round(success_rate, 2),
        is_manual_retry=_is_manual_retry(metadata_dict),
        trigger_source=_run_trigger(metadata_dict).source,
        error_summary=_error_summary(failure_summary),
    )


async def present_latest_status(repository: OrchestrationRepository) -> OrchestrationStatusResponse:
    run = await repository.get_latest_run()
    latest_run: Optional[OrchestrationRunSummary] = None

    if run:
        steps = await repository.list_steps(run.run_id)
        attempts = await repository.list_attempts_for_run(run.run_id)
        attempts_by_step = repository.group_attempts_by_step(attempts)
        latest_run = _present_run_summary(run, steps, attempts_by_step)

    return OrchestrationStatusResponse(
        pipeline=OrchestrationPipelineInfo(key=PIPELINE_KEY, label=PIPELINE_LABEL),
        schedule=OrchestrationScheduleInfo(
            mode=SCHEDULE_MODE,
            nominal_local_time=SCHEDULE_TIME,
            visibility=SCHEDULE_VISIBILITY,
        ),
        latest_run=latest_run,
    )


async def present_run_list(
    repository: OrchestrationRepository,
    limit: int,
    offset: int,
    status_filter: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
) -> OrchestrationRunListResponse:
    runs, total = await repository.list_runs(
        limit=limit,
        offset=offset,
        status_filter=status_filter,
        from_date=from_date,
        to_date=to_date,
    )
    presented_runs: list[OrchestrationRunSummary] = []

    for run in runs:
        steps = await repository.list_steps(run.run_id)
        attempts = await repository.list_attempts_for_run(run.run_id)
        attempts_by_step = repository.group_attempts_by_step(attempts)
        presented_runs.append(_present_run_summary(run, steps, attempts_by_step))

    return OrchestrationRunListResponse(
        runs=presented_runs,
        total=total,
        limit=limit,
        offset=offset,
    )


async def present_run_detail(repository: OrchestrationRepository, run_id: str) -> OrchestrationRunDetailResponse:
    run = await repository.get_run(run_id)
    steps = await repository.list_steps(run_id)
    attempts = await repository.list_attempts_for_run(run_id)
    attempts_by_step = repository.group_attempts_by_step(attempts)
    run_summary = _present_run_summary(run, steps, attempts_by_step)
    metadata = _parse_json(run.metadata_json)

    ordered_steps = sorted(
        steps,
        key=lambda step: (STEP_SEQUENCE.get(step.step_name, 999), step.step_name),
    )

    step_responses = [
        OrchestrationStepDetailResponse(
            step_name=step.step_name,
            step_label=_step_label(step.step_name),
            sequence=STEP_SEQUENCE.get(step.step_name, 999),
            status=step.status.value,
            depends_on=_parse_json(step.depends_on_json) or STEP_DEPENDENCIES.get(step.step_name, []),
            started_at=step.started_at,
            finished_at=step.finished_at,
            duration_seconds=_duration_seconds(step.started_at, step.finished_at),
            summary=_step_summary(step),
            attempts=[_present_attempt(attempt) for attempt in sorted(attempts_by_step.get(step.step_name, []), key=lambda item: item.attempt_number)],
        )
        for step in ordered_steps
    ]

    return OrchestrationRunDetailResponse(
        run=OrchestrationRunDetailEnvelope(
            run_id=run_summary.run_id,
            scope_key=run_summary.scope_key,
            scope_date=run_summary.scope_date,
            status=run_summary.status,
            started_at=run_summary.started_at,
            finished_at=run_summary.finished_at,
            duration_seconds=run_summary.duration_seconds,
            steps_total=run_summary.steps_total,
            steps_completed=run_summary.steps_completed,
            steps_failed=run_summary.steps_failed,
            steps_blocked=run_summary.steps_blocked,
            active_step=run_summary.active_step,
            failure_summary=run_summary.failure_summary,
            status_summary=run_summary.status_summary,
            trigger=_run_trigger(metadata if isinstance(metadata, dict) else None),
        ),
        steps=step_responses,
    )


async def present_run_stats(
    repository: OrchestrationRepository,
    days_back: int = 7,
    pipeline_type: str = "daily_orchestration",
) -> OrchestrationRunStatsResponse:
    """Present aggregated run statistics."""
    stats = await repository.get_run_stats(days_back=days_back, pipeline_type=pipeline_type)
    
    return OrchestrationRunStatsResponse(
        period_days=stats["period_days"],
        total_runs=stats["total_runs"],
        successful_runs=stats["successful_runs"],
        failed_runs=stats["failed_runs"],
        avg_duration_seconds=stats["avg_duration_seconds"],
        success_rate_percent=stats["success_rate_percent"],
        failure_reasons=stats["failure_reasons"],
    )


__all__ = [
    "OrchestrationStatusResponse",
    "OrchestrationRunListResponse",
    "OrchestrationRunStatsResponse",
    "OrchestrationRunDetailResponse",
    "present_latest_status",
    "present_run_list",
    "present_run_stats",
    "present_run_detail",
]

