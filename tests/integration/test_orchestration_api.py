"""Integration tests for orchestration API endpoints."""

import json
from datetime import datetime, timedelta

import pytest
from httpx import AsyncClient

from opti.core.db import Database
from opti.domains.orchestration.models import (
    OrchestrationRun,
    OrchestrationStatus,
    OrchestrationStep,
    OrchestrationStepAttempt,
)
from opti.domains.orchestration.repository import OrchestrationRepository


@pytest.mark.asyncio
async def test_get_orchestration_status_no_runs(async_client: AsyncClient) -> None:
    """GET /api/v1/orchestration/status should return empty latest_run when no runs exist."""
    response = await async_client.get("/api/v1/orchestration/status")

    assert response.status_code == 200
    data = response.json()

    assert "pipeline" in data
    assert data["pipeline"]["key"] == "daily_orchestration"
    assert data["pipeline"]["label"] == "Daily orchestration"

    assert "schedule" in data
    assert data["schedule"]["mode"] == "systemd_timer"
    assert data["schedule"]["nominal_local_time"] == "06:00"

    assert "latest_run" in data
    assert data["latest_run"] is None


@pytest.mark.asyncio
async def test_list_orchestration_runs_empty(async_client: AsyncClient) -> None:
    """GET /api/v1/orchestration/runs should return empty list when no runs exist."""
    response = await async_client.get("/api/v1/orchestration/runs")

    assert response.status_code == 200
    data = response.json()

    assert "runs" in data
    assert data["runs"] == []
    assert data["total"] == 0
    assert data["limit"] == 20
    assert data["offset"] == 0


@pytest.mark.asyncio
async def test_get_orchestration_run_not_found(async_client: AsyncClient) -> None:
    """GET /api/v1/orchestration/runs/{run_id} should return 404 for non-existent run."""
    response = await async_client.get("/api/v1/orchestration/runs/nonexistent-run-id")

    assert response.status_code == 404
    data = response.json()
    assert data["code"] == "not_found"


@pytest.mark.asyncio
async def test_orchestration_status_with_completed_run(
    async_client: AsyncClient,
    initialized_db: Database,
) -> None:
    """GET /api/v1/orchestration/status should return latest run summary."""
    repo = OrchestrationRepository(initialized_db.get_connection())

    run = OrchestrationRun(
        run_id="test-run-001",
        pipeline_type="daily_orchestration",
        scope_key="day:2026-03-26",
        status=OrchestrationStatus.COMPLETED,
        started_at=datetime(2026, 3, 26, 6, 0, 0),
        finished_at=datetime(2026, 3, 26, 6, 1, 30),
        steps_total=5,
        steps_completed=5,
        steps_failed=0,
        metadata_json=json.dumps({"trigger_source": "systemd"}),
    )
    await repo.create_run(run)

    step = OrchestrationStep(
        run_id="test-run-001",
        step_name="inbox_batch",
        status=OrchestrationStatus.COMPLETED,
        depends_on_json=None,
        idempotency_key="day:2026-03-26:inbox_batch",
        output_summary_json=json.dumps({"processed_count": 3, "failed_count": 0, "skipped_count": 12}),
        started_at=datetime(2026, 3, 26, 6, 0, 1),
        finished_at=datetime(2026, 3, 26, 6, 0, 5),
        attempt_count=1,
    )
    await repo.create_step(step)

    response = await async_client.get("/api/v1/orchestration/status")

    assert response.status_code == 200
    data = response.json()

    assert data["latest_run"] is not None
    latest_run = data["latest_run"]

    assert latest_run["run_id"] == "test-run-001"
    assert latest_run["scope_key"] == "day:2026-03-26"
    assert latest_run["scope_date"] == "2026-03-26"
    assert latest_run["status"] == "completed"
    assert latest_run["steps_total"] == 5
    assert latest_run["steps_completed"] == 5
    assert latest_run["steps_failed"] == 0
    assert latest_run["steps_blocked"] == 0
    assert latest_run["status_summary"] == "completed_successfully"
    assert latest_run["duration_seconds"] == 90


@pytest.mark.asyncio
async def test_orchestration_run_detail(
    async_client: AsyncClient,
    initialized_db: Database,
) -> None:
    """GET /api/v1/orchestration/runs/{run_id} should return detailed run information."""
    repo = OrchestrationRepository(initialized_db.get_connection())

    run = OrchestrationRun(
        run_id="test-run-002",
        pipeline_type="daily_orchestration",
        scope_key="day:2026-03-25",
        status=OrchestrationStatus.FAILED,
        started_at=datetime(2026, 3, 25, 6, 0, 0),
        finished_at=datetime(2026, 3, 25, 6, 0, 32),
        steps_total=5,
        steps_completed=3,
        steps_failed=1,
        metadata_json=json.dumps({"trigger_source": "cli"}),
    )
    await repo.create_run(run)

    step1 = OrchestrationStep(
        run_id="test-run-002",
        step_name="inbox_batch",
        status=OrchestrationStatus.COMPLETED,
        depends_on_json=json.dumps([]),
        idempotency_key="day:2026-03-25:inbox_batch",
        output_summary_json=json.dumps({"processed_count": 5}),
        started_at=datetime(2026, 3, 25, 6, 0, 1),
        finished_at=datetime(2026, 3, 25, 6, 0, 5),
        attempt_count=1,
    )
    await repo.create_step(step1)

    step2 = OrchestrationStep(
        run_id="test-run-002",
        step_name="task_scoring",
        status=OrchestrationStatus.COMPLETED,
        depends_on_json=json.dumps(["inbox_batch"]),
        idempotency_key="day:2026-03-25:task_scoring",
        output_summary_json=json.dumps({"scored_count": 42}),
        started_at=datetime(2026, 3, 25, 6, 0, 6),
        finished_at=datetime(2026, 3, 25, 6, 0, 10),
        attempt_count=1,
    )
    await repo.create_step(step2)

    step3 = OrchestrationStep(
        run_id="test-run-002",
        step_name="daily_explanation",
        status=OrchestrationStatus.FAILED,
        depends_on_json=json.dumps(["inbox_batch", "task_scoring"]),
        idempotency_key="day:2026-03-25:daily_explanation",
        output_summary_json=None,
        started_at=datetime(2026, 3, 25, 6, 0, 11),
        finished_at=datetime(2026, 3, 25, 6, 0, 32),
        attempt_count=1,
    )
    await repo.create_step(step3)

    step4 = OrchestrationStep(
        run_id="test-run-002",
        step_name="adaptive_suggestions",
        status=OrchestrationStatus.BLOCKED,
        depends_on_json=json.dumps(["daily_explanation"]),
        idempotency_key="day:2026-03-25:adaptive_suggestions",
        output_summary_json=None,
        started_at=None,
        finished_at=datetime(2026, 3, 25, 6, 0, 32),
        attempt_count=0,
    )
    await repo.create_step(step4)

    step5 = OrchestrationStep(
        run_id="test-run-002",
        step_name="daily_review_materialization",
        status=OrchestrationStatus.COMPLETED,
        depends_on_json=json.dumps(["inbox_batch", "task_scoring", "daily_explanation"]),
        idempotency_key="day:2026-03-25:daily_review_materialization",
        output_summary_json=json.dumps({"created_new": True}),
        started_at=datetime(2026, 3, 25, 6, 0, 11),
        finished_at=datetime(2026, 3, 25, 6, 0, 15),
        attempt_count=1,
    )
    await repo.create_step(step5)

    attempt = OrchestrationStepAttempt(
        run_id="test-run-002",
        step_name="daily_explanation",
        attempt_number=1,
        status=OrchestrationStatus.FAILED,
        error_code="step_execution_error",
        error_message="LLM timeout",
        error_details_json=None,
        started_at=datetime(2026, 3, 25, 6, 0, 11),
        finished_at=datetime(2026, 3, 25, 6, 0, 32),
    )
    await repo.create_attempt(attempt)

    response = await async_client.get("/api/v1/orchestration/runs/test-run-002")

    assert response.status_code == 200
    data = response.json()

    assert "run" in data
    assert "steps" in data

    run_data = data["run"]
    assert run_data["run_id"] == "test-run-002"
    assert run_data["status"] == "failed"
    assert run_data["steps_completed"] == 3
    assert run_data["steps_failed"] == 1
    assert run_data["steps_blocked"] == 1
    assert run_data["status_summary"] == "failed_in:Daily explanation"
    assert run_data["trigger"]["source"] == "cli"

    assert run_data["failure_summary"] is not None
    assert run_data["failure_summary"]["step_name"] == "daily_explanation"
    assert run_data["failure_summary"]["step_label"] == "Daily explanation"
    assert run_data["failure_summary"]["error_code"] == "step_execution_error"
    assert run_data["failure_summary"]["error_message"] == "LLM timeout"

    steps = data["steps"]
    assert len(steps) == 5

    assert steps[0]["step_name"] == "inbox_batch"
    assert steps[0]["sequence"] == 1
    assert steps[0]["status"] == "completed"
    assert steps[0]["summary"]["headline"] == "Processed 5 inbox items"

    assert steps[1]["step_name"] == "task_scoring"
    assert steps[1]["sequence"] == 2
    assert steps[1]["status"] == "completed"

    assert steps[2]["step_name"] == "daily_explanation"
    assert steps[2]["sequence"] == 3
    assert steps[2]["status"] == "failed"
    assert len(steps[2]["attempts"]) == 1
    assert steps[2]["attempts"][0]["error_message"] == "LLM timeout"

    assert steps[3]["step_name"] == "adaptive_suggestions"
    assert steps[3]["sequence"] == 4
    assert steps[3]["status"] == "blocked"

    assert steps[4]["step_name"] == "daily_review_materialization"
    assert steps[4]["sequence"] == 5
    assert steps[4]["status"] == "completed"


@pytest.mark.asyncio
async def test_list_orchestration_runs_pagination(
    async_client: AsyncClient,
    initialized_db: Database,
) -> None:
    """GET /api/v1/orchestration/runs should support pagination."""
    repo = OrchestrationRepository(initialized_db.get_connection())

    for i in range(25):
        run = OrchestrationRun(
            run_id=f"test-run-{i:03d}",
            pipeline_type="daily_orchestration",
            scope_key=f"day:2026-03-{i + 1:02d}",
            status=OrchestrationStatus.COMPLETED,
            started_at=datetime(2026, 3, i + 1, 6, 0, 0),
            finished_at=datetime(2026, 3, i + 1, 6, 1, 0),
            steps_total=5,
            steps_completed=5,
            steps_failed=0,
        )
        await repo.create_run(run)

    response = await async_client.get("/api/v1/orchestration/runs?limit=10&offset=0")
    assert response.status_code == 200
    data = response.json()
    assert len(data["runs"]) == 10
    assert data["total"] == 25
    assert data["limit"] == 10
    assert data["offset"] == 0

    response = await async_client.get("/api/v1/orchestration/runs?limit=10&offset=10")
    assert response.status_code == 200
    data = response.json()
    assert len(data["runs"]) == 10
    assert data["total"] == 25
    assert data["offset"] == 10

    response = await async_client.get("/api/v1/orchestration/runs?limit=10&offset=20")
    assert response.status_code == 200
    data = response.json()
    assert len(data["runs"]) == 5
    assert data["total"] == 25
    assert data["offset"] == 20


@pytest.mark.asyncio
async def test_get_orchestration_run_stats(
    async_client: AsyncClient,
    initialized_db: Database,
) -> None:
    """GET /api/v1/orchestration/runs/stats should return aggregated statistics."""
    repo = OrchestrationRepository(initialized_db.get_connection())

    # Create runs for the past 10 days (excluding today to avoid date boundary issues)
    base_date = datetime.now().replace(hour=6, minute=0, second=0, microsecond=0)
    for i in range(1, 11):  # Start from 1 day ago, not today
        run_date = base_date - timedelta(days=i)
        run = OrchestrationRun(
            run_id=f"stats-test-run-{i:02d}",
            pipeline_type="daily_orchestration",
            scope_key=f"day:{run_date.strftime('%Y-%m-%d')}",
            status=OrchestrationStatus.COMPLETED if i % 2 == 0 else OrchestrationStatus.FAILED,
            started_at=run_date,
            finished_at=run_date.replace(minute=5) if i % 2 == 0 else run_date.replace(minute=2),
            steps_total=5,
            steps_completed=5 if i % 2 == 0 else 2,
            steps_failed=0 if i % 2 == 0 else 3,
            metadata_json=json.dumps({"trigger_source": "systemd"}) if i % 2 == 0 else json.dumps({"trigger_source": "manual"}),
        )
        await repo.create_run(run)

    # Test default stats (7 days back)
    response = await async_client.get("/api/v1/orchestration/runs/stats")
    assert response.status_code == 200
    data = response.json()
    
    assert "period_days" in data
    assert "total_runs" in data
    assert "successful_runs" in data
    assert "failed_runs" in data
    assert "avg_duration_seconds" in data
    assert "success_rate_percent" in data
    assert "failure_reasons" in data
    
    # Should have 7 runs in the last 7 days (days 1-7)
    assert data["period_days"] == 7
    assert data["total_runs"] == 7
    assert data["successful_runs"] == 3  # Even indices: 2, 4, 6
    assert data["failed_runs"] == 4     # Odd indices: 1, 3, 5, 7
    assert abs(data["success_rate_percent"] - 42.86) < 0.1  # (3/7)*100
    
    # Test with custom days_back parameter
    response = await async_client.get("/api/v1/orchestration/runs/stats?days_back=10")
    assert response.status_code == 200
    data = response.json()
    
    assert data["period_days"] == 10
    assert data["total_runs"] == 10
    assert data["successful_runs"] == 5  # Even indices: 2, 4, 6, 8, 10
    assert data["failed_runs"] == 5     # Odd indices: 1, 3, 5, 7, 9
    assert data["success_rate_percent"] == 50.00


@pytest.mark.asyncio
async def test_retry_failed_run_success(
    async_client: AsyncClient,
    initialized_db: Database,
) -> None:
    """POST /api/v1/orchestration/runs/{run_id}/retry should create new run for failed run."""
    repo = OrchestrationRepository(initialized_db.get_connection())

    # Create a failed run
    failed_run = OrchestrationRun(
        run_id="failed-run-001",
        pipeline_type="daily_orchestration",
        scope_key="day:2026-03-26",
        status=OrchestrationStatus.FAILED,
        started_at=datetime(2026, 3, 26, 6, 0, 0),
        finished_at=datetime(2026, 3, 26, 6, 0, 30),
        steps_total=3,
        steps_completed=1,
        steps_failed=1,
        metadata_json=json.dumps({"trigger_source": "systemd"}),
    )
    await repo.create_run(failed_run)

    # Create steps for the failed run
    step1 = OrchestrationStep(
        run_id="failed-run-001",
        step_name="inbox_batch",
        status=OrchestrationStatus.COMPLETED,
        depends_on_json=None,
        idempotency_key="day:2026-03-26:inbox_batch",
        output_summary_json=json.dumps({"processed_count": 5}),
        started_at=datetime(2026, 3, 26, 6, 0, 1),
        finished_at=datetime(2026, 3, 26, 6, 0, 5),
        attempt_count=1,
    )
    await repo.create_step(step1)

    step2 = OrchestrationStep(
        run_id="failed-run-001",
        step_name="task_scoring",
        status=OrchestrationStatus.FAILED,
        depends_on_json=json.dumps(["inbox_batch"]),
        idempotency_key="day:2026-03-26:task_scoring",
        output_summary_json=None,
        started_at=datetime(2026, 3, 26, 6, 0, 6),
        finished_at=datetime(2026, 3, 26, 6, 0, 30),
        attempt_count=1,
    )
    await repo.create_step(step2)

    # Retry the failed run
    response = await async_client.post("/api/v1/orchestration/runs/failed-run-001/retry", json={})
    assert response.status_code == 200
    data = response.json()
    
    assert data["success"] is True
    assert "new_run_id" in data
    assert data["message"].startswith("Retry initiated for scope")
    
    new_run_id = data["new_run_id"]
    assert new_run_id != "failed-run-001"  # Should be a different run ID
    
    # Verify the new run was created independently with retry metadata
    new_run = await repo.get_run(new_run_id)
    assert new_run.run_id != "failed-run-001"
    assert new_run.scope_key == "day:2026-03-26"
    assert new_run.pipeline_type == "daily_orchestration"
    assert new_run.started_at is not None
    assert new_run.status in {
        OrchestrationStatus.PENDING,
        OrchestrationStatus.RUNNING,
        OrchestrationStatus.COMPLETED,
        OrchestrationStatus.FAILED,
        OrchestrationStatus.CANCELLED,
    }
    assert new_run.metadata_json is not None
    new_metadata = json.loads(new_run.metadata_json)
    assert new_metadata["trigger_source"] == "manual_retry"
    assert new_metadata["original_run_id"] == "failed-run-001"
    assert "retry_timestamp" in new_metadata
    
    # Verify the original failed run is unchanged
    original_run = await repo.get_run("failed-run-001")
    assert original_run.status == OrchestrationStatus.FAILED
    assert original_run.run_id == "failed-run-001"

    # Verify retry created a second independent run for the same scope (did not resume original)
    cursor = await initialized_db.get_connection().execute(
        "SELECT COUNT(*) AS count FROM orchestration_runs WHERE scope_key = ?",
        ("day:2026-03-26",),
    )
    row = await cursor.fetchone()
    assert row["count"] == 2


@pytest.mark.asyncio
async def test_retry_cancelled_run_success(
    async_client: AsyncClient,
    initialized_db: Database,
) -> None:
    """POST /api/v1/orchestration/runs/{run_id}/retry should work for cancelled runs too."""
    repo = OrchestrationRepository(initialized_db.get_connection())

    # Create a cancelled run
    cancelled_run = OrchestrationRun(
        run_id="cancelled-run-001",
        pipeline_type="daily_orchestration",
        scope_key="day:2026-03-27",
        status=OrchestrationStatus.CANCELLED,
        started_at=datetime(2026, 3, 27, 6, 0, 0),
        finished_at=datetime(2026, 3, 27, 6, 0, 15),
        steps_total=2,
        steps_completed=1,
        steps_failed=0,
        metadata_json=json.dumps({"trigger_source": "manual"}),
    )
    await repo.create_run(cancelled_run)

    # Retry the cancelled run
    response = await async_client.post("/api/v1/orchestration/runs/cancelled-run-001/retry", json={})
    assert response.status_code == 200
    data = response.json()
    
    assert data["success"] is True
    assert "new_run_id" in data
    assert data["message"].startswith("Retry initiated for scope")
    
    new_run_id = data["new_run_id"]
    assert new_run_id != "cancelled-run-001"  # Should be a different run ID
    
    # Verify the new run was created independently
    new_run = await repo.get_run(new_run_id)
    assert new_run.run_id != "cancelled-run-001"
    assert new_run.scope_key == "day:2026-03-27"
    assert new_run.started_at is not None
    assert new_run.metadata_json is not None
    new_metadata = json.loads(new_run.metadata_json)
    assert new_metadata["trigger_source"] == "manual_retry"
    assert new_metadata["original_run_id"] == "cancelled-run-001"
    assert "retry_timestamp" in new_metadata
    
    # Verify the original cancelled run is unchanged
    original_run = await repo.get_run("cancelled-run-001")
    assert original_run.status == OrchestrationStatus.CANCELLED

    # Verify retry created a second independent run for the same scope
    cursor = await initialized_db.get_connection().execute(
        "SELECT COUNT(*) AS count FROM orchestration_runs WHERE scope_key = ?",
        ("day:2026-03-27",),
    )
    row = await cursor.fetchone()
    assert row["count"] == 2


@pytest.mark.asyncio
async def test_retry_non_retryable_run_fails(
    async_client: AsyncClient,
    initialized_db: Database,
) -> None:
    """POST /api/v1/orchestration/runs/{run_id}/retry should fail for completed runs."""
    repo = OrchestrationRepository(initialized_db.get_connection())

    # Create a completed run
    completed_run = OrchestrationRun(
        run_id="completed-run-001",
        pipeline_type="daily_orchestration",
        scope_key="day:2026-03-28",
        status=OrchestrationStatus.COMPLETED,
        started_at=datetime(2026, 3, 28, 6, 0, 0),
        finished_at=datetime(2026, 3, 28, 6, 1, 0),
        steps_total=2,
        steps_completed=2,
        steps_failed=0,
        metadata_json=json.dumps({"trigger_source": "systemd"}),
    )
    await repo.create_run(completed_run)

    # Try to retry the completed run - should fail
    response = await async_client.post("/api/v1/orchestration/runs/completed-run-001/retry", json={})
    assert response.status_code == 400
    data = response.json()
    
    assert "Cannot retry run" in data["detail"]


@pytest.mark.asyncio
async def test_retry_nonexistent_run_fails(
    async_client: AsyncClient,
    initialized_db: Database,
) -> None:
    """POST /api/v1/orchestration/runs/{run_id}/retry should fail for nonexistent runs."""
    # Try to retry a non-existent run
    response = await async_client.post("/api/v1/orchestration/runs/nonexistent-run-001/retry", json={})
    assert response.status_code == 404
    data = response.json()
    
    assert "not found" in data["detail"].lower()
