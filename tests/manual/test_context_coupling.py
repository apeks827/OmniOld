"""Manual test for Stage 3 context coupling and materialization."""

import pytest

pytestmark = [pytest.mark.manual, pytest.mark.asyncio]

import asyncio
import os
import sqlite3
import aiosqlite
import json
from datetime import datetime

from opti.domains.orchestration.service import OrchestrationService
from opti.domains.orchestration.repository import OrchestrationRepository
from opti.domains.orchestration.registry import build_default_registry
from opti.domains.orchestration.pipeline_definitions import DAILY_PIPELINE
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.inbox.repository import InboxRepository

DB_PATH = "test_orchestration.db"

async def setup_db():
    """Initialize a test database with necessary tables."""
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        
    async with aiosqlite.connect(DB_PATH) as db:
        # Create orchestration tables
        await db.execute("""
            CREATE TABLE orchestration_runs (
                run_id TEXT PRIMARY KEY,
                pipeline_type TEXT NOT NULL,
                scope_key TEXT NOT NULL,
                status TEXT NOT NULL,
                started_at TEXT,
                finished_at TEXT,
                steps_total INTEGER DEFAULT 0,
                steps_completed INTEGER DEFAULT 0,
                steps_failed INTEGER DEFAULT 0,
                metadata_json TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE orchestration_steps (
                run_id TEXT NOT NULL,
                step_name TEXT NOT NULL,
                status TEXT NOT NULL,
                depends_on_json TEXT,
                idempotency_key TEXT UNIQUE,
                output_summary_json TEXT,
                started_at TEXT,
                finished_at TEXT,
                attempt_count INTEGER DEFAULT 0,
                PRIMARY KEY (run_id, step_name)
            )
        """)
        await db.execute("""
            CREATE TABLE orchestration_step_attempts (
                attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                step_name TEXT NOT NULL,
                attempt_number INTEGER NOT NULL,
                status TEXT NOT NULL,
                error_code TEXT,
                error_message TEXT,
                error_details_json TEXT,
                started_at TEXT,
                finished_at TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE orchestration_scope_locks (
                scope_key TEXT PRIMARY KEY,
                run_id TEXT NOT NULL,
                heartbeat_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            )
        """)
        
        # Create inbox tables
        await db.execute("""
            CREATE TABLE inbox_items (
                id TEXT PRIMARY KEY,
                text TEXT NOT NULL,
                source TEXT NOT NULL,
                status TEXT NOT NULL,
                task_draft_json TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        
        # Create daily_reviews table
        await db.execute("""
            CREATE TABLE daily_reviews (
                id TEXT PRIMARY KEY,
                date TEXT NOT NULL UNIQUE,
                summary_text TEXT NOT NULL,
                primary_bottleneck TEXT NOT NULL,
                contributing_factors_json TEXT,
                evidence_refs_json TEXT,
                created_at TEXT NOT NULL
            )
        """)

        # Create adaptation_candidates table (needed for adaptive_suggestions)
        await db.execute("""
            CREATE TABLE adaptation_candidates (
                id TEXT PRIMARY KEY,
                review_id TEXT NOT NULL,
                candidate_kind TEXT NOT NULL,
                target_ref TEXT,
                proposed_change TEXT NOT NULL,
                reason_summary TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                action_spec_json TEXT NULL,
                applied_entity_type TEXT NULL,
                applied_entity_id TEXT NULL,
                applied_result_json TEXT NULL,
                applied_at TEXT NULL,
                FOREIGN KEY (review_id) REFERENCES daily_reviews(id) ON DELETE CASCADE
            )
        """)

        # Create task_candidates table (needed for adaptive_suggestions)
        await db.execute("""
            CREATE TABLE task_candidates (
                id TEXT PRIMARY KEY,
                review_id TEXT NOT NULL,
                text TEXT NOT NULL,
                priority TEXT NOT NULL,
                reason_summary TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                materialized_task_id TEXT,
                estimated_duration_minutes INTEGER NULL,
                FOREIGN KEY (review_id) REFERENCES daily_reviews(id) ON DELETE CASCADE
            )
        """)
        
        # Create calendar_slots table (needed for CalendarRepository)
        await db.execute("""
            CREATE TABLE calendar_slots (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                location TEXT,
                all_day INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                CHECK (all_day IN (0, 1))
            )
        """)
        
        # Create tasks table (needed for TaskRepository)
        await db.execute("""
            CREATE TABLE tasks (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT,
                status TEXT NOT NULL,
                priority TEXT NOT NULL,
                due_date TEXT,
                completed_at TEXT,
                tags_json TEXT,
                estimated_duration_minutes INTEGER,
                inbox_item_id TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        
        await db.commit()

async def run_test():
    print("Setting up test database...")
    await setup_db()
    
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        
        # 1. Seed some data
        inbox_repo = InboxRepository(db)
        await inbox_repo.create_item("Buy milk", "manual")
        await inbox_repo.create_item("Finish stage 3", "manual")
        
        # 2. Setup orchestration
        orch_repo = OrchestrationRepository(db)
        registry = await build_default_registry(db)
        service = OrchestrationService(orch_repo, registry.as_dict())
        
        # 3. Execute pipeline
        scope_key = "day:2026-03-26"
        print(f"Executing pipeline for {scope_key}...")
        run = await service.execute_pipeline(DAILY_PIPELINE, scope_key)
        
        print(f"Run status: {run.status}")
        print(f"Steps completed: {run.steps_completed}/{run.steps_total}")
        
        # 4. Verify context flow and materialization
        steps = await orch_repo.list_steps(run.run_id)
        print("\nStep results:")
        for step in sorted(steps, key=lambda s: s.finished_at if s.finished_at else ""):
            print(f"- {step.step_name}: {step.status}")
            if step.output_summary_json:
                summary = json.loads(step.output_summary_json)
                print(f"  Output: {json.dumps(summary, indent=2)}")
        
        # 5. Verify daily_reviews record
        suggestions_repo = SuggestionsRepository(db)
        date_str = "2026-03-26"
        review = await suggestions_repo.get_daily_review_by_date(date_str)
        
        if review:
            print(f"\nCreated Daily Review for {date_str}:")
            print(f"- ID: {review.id}")
            print(f"- Bottleneck: {review.primary_bottleneck}")
            print(f"- Summary: {review.summary_text}")
            print(f"- Evidence: {review.evidence_refs}")
            
            # Check if summary contains data from multiple steps
            has_inbox = "Inbox:" in review.summary_text
            has_tasks = "Tasks:" in review.summary_text
            has_explanation = "Day explanation:" in review.summary_text
            
            if has_inbox and has_tasks and has_explanation:
                print("\n✅ SUCCESS: Context flow verified - all sources found in summary.")
            else:
                print("\n❌ FAILURE: Missing data sources in summary.")
                if not has_inbox: print("  - Missing inbox data")
                if not has_tasks: print("  - Missing task data")
                if not has_explanation: print("  - Missing explanation data")
        else:
            print(f"\n❌ FAILURE: Daily review for {date_str} was not created.")

if __name__ == "__main__":
    asyncio.run(run_test())
