# Stage 7 Implementation Summary

**Design Document:** `opti/docs/STAGE7_IMPORTANCE_CONTEXT_SCORING_DESIGN.md`

---

## What Was Designed

**Basic importance/context scoring for tasks** to enable early MVP calendar suggestions.

### Core Concept

Composite scheduling score (0-100) computed from:
- **Base priority score:** User-set priority (urgent=70, high=50, medium=30, low=10)
- **Urgency boost:** Due date proximity (+30 overdue, +20 <24h, +10 1-3d, +5 4-7d)
- **Recency penalty:** Task age (-5 for 3-7d, -10 for 7-14d, -15 for >14d)

### Key Decisions

✅ **No schema changes** — scoring computed on-demand from existing fields  
✅ **Deterministic-first** — no LLM involvement in Stage 7  
✅ **Practical scope** — defers context tags, energy matching, strategic alignment  
✅ **Service-layer only** — new `scoring.py` module + `get_pending_tasks_scored()` method  
✅ **Optional API endpoint** — `/api/v1/tasks/scored` for frontend if needed

---

## What This Enables

1. **Calendar slot assignment (Stage 8):** Ranked task list for scheduling
2. **Time-sensitive elevation:** Overdue/urgent tasks automatically prioritized
3. **Stale task filtering:** Old pending tasks deprioritized
4. **Evidence-rich suggestions:** LLM gets scored task context

---

## What This Explicitly Does NOT Include

❌ Wheel of balance / life areas  
❌ Strategic goal alignment  
❌ Energy level / time-of-day matching  
❌ Carryover tracking / completion friction  
❌ Context tags or labels  
❌ LLM-based scoring  
❌ Multi-day optimization

**Rationale:** Practical > fancy. Get MVP calendar suggestions working first, iterate based on real usage.

---

## Implementation Checklist

### Core Implementation
- [ ] Create `opti/domains/tasks/scoring.py` with `calculate_scheduling_score()`
- [ ] Add `get_pending_tasks_scored()` to `TaskService`
- [ ] Update `PlanExplanationService._collect_evidence()` to include scored tasks
- [ ] (Optional) Add `GET /api/v1/tasks/scored` endpoint + schema

### Testing
- [ ] Unit tests: scoring formula (base, urgency, recency, edge cases)
- [ ] Unit tests: completed tasks return score=0
- [ ] Integration tests: scored task API endpoint (if implemented)
- [ ] Integration tests: verify score sorting order

### Review
- [ ] Critic review: scoring formula edge cases, value density
- [ ] Documentation: explain scoring model (if API exposed)

---

## Recommended Execution Order

1. **db-engineer:** Review design, confirm no schema changes needed (5 min)
2. **developer:** Implement `scoring.py` module (2-3h)
3. **developer:** Integrate into `TaskService` and suggestions evidence (1-2h)
4. **developer:** (Optional) Add API endpoint (1h)
5. **qa-engineer:** Write unit + integration tests (2-3h)
6. **critic:** Review formula, edge cases, and implementation clarity (30 min)
7. **tech-writer:** Document scoring model if API exposed (1h)

**Estimated total:** ~1 day focused work

---

## Success Criteria

✅ Pending tasks can be fetched with scheduling scores  
✅ Scores reflect priority + urgency + recency correctly  
✅ Scored task list available in suggestions evidence  
✅ All scoring dimensions covered by unit tests  
✅ Stage 8 calendar suggestions can consume scored task list

---

## Next Steps

**Immediate:** Hand off to `db-engineer` for schema review (confirm no changes).  
**Then:** `developer` implements scoring logic and service integration.  
**Finally:** `qa-engineer` verifies correctness, `critic` reviews value density.

**Do not implement code yet.** This is design only.
