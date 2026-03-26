from enum import Enum
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class OrchestrationStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    BLOCKED = "blocked"
    SKIPPED = "skipped"


class OrchestrationRun(BaseModel):
    run_id: str
    pipeline_type: str
    scope_key: str
    status: OrchestrationStatus
    started_at: datetime = Field(default_factory=datetime.now)
    finished_at: Optional[datetime] = None
    steps_total: int = 0
    steps_completed: int = 0
    steps_failed: int = 0
    metadata_json: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class OrchestrationStep(BaseModel):
    run_id: str
    step_name: str
    status: OrchestrationStatus
    depends_on_json: Optional[str] = None  # JSON list of step names
    idempotency_key: Optional[str] = None
    output_summary_json: Optional[str] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    attempt_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class OrchestrationStepAttempt(BaseModel):
    attempt_id: Optional[int] = None
    run_id: str
    step_name: str
    attempt_number: int
    status: OrchestrationStatus
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    error_details_json: Optional[str] = None
    started_at: datetime = Field(default_factory=datetime.now)
    finished_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class OrchestrationScopeLock(BaseModel):
    scope_key: str
    run_id: str
    heartbeat_at: datetime = Field(default_factory=datetime.now)
    expires_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StepDefinition(BaseModel):
    name: str
    depends_on: List[str] = Field(default_factory=list)


class PipelineDefinition(BaseModel):
    pipeline_type: str
    steps: List[StepDefinition]
