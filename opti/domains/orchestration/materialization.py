"""Materialization step for daily reviews (Stage 3)."""

import logging
from typing import Dict, Any, List
import aiosqlite
import uuid
from datetime import datetime

from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.suggestions.models import DailyReview, BottleneckType

logger = logging.getLogger(__name__)


async def daily_review_materialization_step_factory(connection: aiosqlite.Connection) -> 'StepFunction':
    """
    Create the daily_review_materialization orchestration step.
    
    Reads combined context from all previous steps and creates/updates
    a daily_reviews record with meaningful summary data.
    """
    suggestions_repo = SuggestionsRepository(connection)

    async def daily_review_materialization(run_id: str, scope_key: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Materialize daily review from orchestration context.
        
        Expected context structure:
        {
          "inbox_batch": {
            "step": "inbox_batch",
            "processed": int,
            "failed": int,
            "skipped": int,
            "total_items": int
          },
          "task_scoring": {
            "step": "task_scoring",
            "tasks_scored_count": int,
            "top_task_id": str,
            "top_task_score": float
          },
          "daily_explanation": {
            "step": "daily_explanation",
            "day_key": str,
            "primary_bottleneck": str,
            "summary": str
          }
        }
        """
        # Extract date from scope key (e.g., 'day:2026-03-26' -> '2026-03-26')
        if ":" in scope_key:
            date_str = scope_key.split(":", 1)[1]
        else:
            date_str = scope_key

        # Build summary from context
        summary_parts = []
        primary_bottleneck = BottleneckType.CAPACITY_MISMATCH  # Default fallback
        
        # Process inbox batch results
        inbox_data = context.get("inbox_batch", {})
        if inbox_data:
            processed = inbox_data.get("processed_count", 0)
            failed = inbox_data.get("failed_count", 0)
            total_items = inbox_data.get("total_items", 0)
            summary_parts.append(f"Inbox: Processed {processed}, Failed {failed} out of {total_items} items.")

        # Process task scoring results
        task_scoring_data = context.get("task_scoring", {})
        if task_scoring_data:
            tasks_scored = task_scoring_data.get("scored_count", 0)
            top_scoring_tasks = task_scoring_data.get("top_scoring_tasks", [])
            top_task_score = top_scoring_tasks[0].get("score", 0) if top_scoring_tasks else 0
            summary_parts.append(f"Tasks: Scored {tasks_scored} tasks, highest score {top_task_score:.2f}.")

        # Process daily explanation results
        daily_exp_data = context.get("daily_explanation", {})
        if daily_exp_data:
            summary_text_exp = daily_exp_data.get("narrative", "")
            if summary_text_exp:
                summary_parts.append(f"Day explanation: {summary_text_exp}")
            
            # Extract bottleneck if available
            bottleneck_str = daily_exp_data.get("bottleneck", "")
            if bottleneck_str:
                try:
                    primary_bottleneck = BottleneckType(bottleneck_str)
                except ValueError:
                    logger.warning(f"Invalid bottleneck type '{bottleneck_str}', using default")

        # Process adaptive suggestions results
        adaptive_suggestions_data = context.get("adaptive_suggestions", {})
        if adaptive_suggestions_data:
            proposal_summaries = adaptive_suggestions_data.get("proposal_summaries", [])
            if proposal_summaries:
                proposals_text = "; ".join(proposal_summaries[:3])
                summary_parts.append(f"Proposals: {proposals_text}")

        # Build overall summary
        summary_text = " ".join(summary_parts) if summary_parts else f"No significant activity recorded for {date_str}."

        # Check if review already exists for this date
        existing_review = await suggestions_repo.get_daily_review_by_date(date_str)
        
        if existing_review:
            # Update existing review (for resumability)
            review = DailyReview(
                id=existing_review.id,
                date=date_str,
                summary_text=summary_text,
                primary_bottleneck=primary_bottleneck,
                contributing_factors=[],  # Will be populated based on context in future iterations
                evidence_refs=[f"orchestration_run:{run_id}"],  # Link to orchestration run
                created_at=existing_review.created_at,
                # Preserve orchestration linkage and timestamps from existing review
                orchestration_run_id=existing_review.orchestration_run_id,
                last_suggestions_generated_at=existing_review.last_suggestions_generated_at
            )
            saved_review = await suggestions_repo.update_daily_review(review)
        else:
            # Create new review
            review = DailyReview(
                id=str(uuid.uuid4()),
                date=date_str,
                summary_text=summary_text,
                primary_bottleneck=primary_bottleneck,
                contributing_factors=[],  # Will be populated based on context in future iterations
                evidence_refs=[f"orchestration_run:{run_id}"],  # Link to orchestration run
                created_at=datetime.now(),
                # For new reviews, initialize orchestration fields as None
                orchestration_run_id=None,
                last_suggestions_generated_at=None
            )
            saved_review = await suggestions_repo.create_daily_review(review)

        # Return standardized output format
        return {
            "step": "daily_review_materialization",
            "review_id": saved_review.id,
            "date": saved_review.date,
            "summary_length": len(summary_text),
            "primary_bottleneck": saved_review.primary_bottleneck.value,
            "context_sources_used": list(context.keys()),
            "created_new": existing_review is None
        }

    return daily_review_materialization


# Type alias for step function
StepFunction = callable  # Note: Would be properly typed as Callable[[str, str, Dict[str, Any]], Awaitable[Dict[str, Any]]]