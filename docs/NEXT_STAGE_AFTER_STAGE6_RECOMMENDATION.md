# Next Stage After Stage 6: Recommendation

**Date:** 2026-03-26  
**Context:** Phase 9 Daily Orchestration, post-Stage 6 (frontend visibility/status)  
**Current commit:** 7099b93  
**Status:** SUPERSEDED by `SMART_SUGGESTIONS_PHASED_PLAN.md` (2026-03-27)

---

## Note

This document recommended Stage 7 (Adaptive Suggestions Consolidation) which has been completed.

For the next stages after Stage 10, see:
- `SMART_SUGGESTIONS_PHASED_PLAN.md` — Phased plan for Stages 11-13 (smart suggestions UX improvements)
- `NEXT_STAGE_AFTER_STAGE7_RECOMMENDATION.md` — Stage 8 recommendation (Notification Integration, completed)

---

## Executive Summary

**Recommendation:** The next main product stage should be **Stage 7: Adaptive Suggestions Consolidation & Orchestration Integration**.

This is NOT a greenfield Stage 7 design. The adaptive suggestions domain already exists with substantial implementation. The gap is between "implemented but disconnected" and "product-ready orchestration-integrated behavior."

---

## Current Reality: What Exists Today

### 1. Suggestions Domain Implementation (Complete)

**Schema:**
- `daily_reviews` table (migration `0009_adaptive_suggestions.sql`)
- `adaptation_candidates` table with lifecycle tracking (pending/accepted/dismissed)
- `task_candidates` table with materialization linkage

**Backend:**
- `opti/domains/suggestions/models.py` — Full domain models (DailyReview, AdaptationCandidate, TaskCandidate, enums)
- `opti/domains/suggestions/repository.py` — SuggestionsRepository with CRUD operations
- `opti/domains/suggestions/service.py` — PlanExplanationService with LLM + deterministic fallback
- `opti/domains/suggestions/adaptation_candidate_service.py` — Materialization service for adaptations (schedule_buffer, reduce_scope, task_to_calendar)
- `opti/domains/suggestions/task_candidate_service.py` — Materialization service for task candidates

**API:**
- `POST /api/v1/suggestions/daily-review/{date}` — Generate suggestions
- `GET /api/v1/suggestions/daily-review/{date}` — Retrieve existing review
- `PATCH /api/v1/suggestions/adaptation-candidates/{id}/status` — Accept/dismiss adaptations
- `PATCH /api/v1/suggestions/task-candidates/{id}/status` — Accept/dismiss task candidates
- `GET /api/v1/suggestions/reviews/{review_id}/adaptation-candidates` — List adaptations
- `GET /api/v1/suggestions/reviews/{review_id}/task-candidates` — List task candidates

**Frontend:**
- `opti-frontend/src/pages/SuggestionsPage.vue` — Full suggestions page
- `opti-frontend/src/components/dashboard/AdaptiveSuggestionsWidget.vue` — Dashboard widget
- `opti-frontend/src/stores/suggestions.ts` — Pinia store with full CRUD
- `opti-frontend/src/features/suggestions/AdaptationCandidateCard.vue` — Candidate UI component
- `opti-frontend/src/features/suggestions/TaskCandidateCard.vue` — Task candidate UI component
- `opti-frontend/src/api/suggestions.ts` — API client

**Orchestration Integration:**
- `adaptive_suggestions` step exists in orchestration pipeline
- Step is registered in `opti/domains/orchestration/registry.py`
- Step is defined in `opti/domains/orchestration/pipeline_definitions.py`
- Step runs after `daily_explanation` step
- `daily_review_materialization` step consumes adaptive_suggestions context

**Materialization:**
- `schedule_buffer` → creates calendar slots (with legacy fallback for rows without action_spec)
- `reduce_scope` → LLM-driven task decomposition into 2-3 subtasks
- `task_to_calendar` → creates calendar slots for high-priority tasks (Stage 8)
- Task candidates → creates real tasks with duration/priority

**Test Coverage:**
- `tests/integration/api/test_adaptive_suggestions_contract.py`
- `tests/integration/api/test_adaptation_materialization.py`
- `tests/integration/api/test_task_to_calendar_suggestions.py`
- `tests/integration/api/test_reduce_scope_materialization.py`
- `tests/integration/api/test_legacy_schedule_buffer_compatibility.py`
- `tests/integration/test_stage4_grounding.py`

### 2. What Works Today

✅ Suggestions can be generated via API  
✅ Suggestions can be accepted/dismissed via API  
✅ Materialization creates real calendar slots and tasks  
✅ Frontend displays suggestions and allows interaction  
✅ Orchestration step runs and persists suggestions  
✅ Daily review materialization includes suggestion summaries  
✅ Task scoring provides high-priority task context  
✅ Duration estimation supports workload ratio calculation  

### 3. Observed Runtime Gap (2026-03-26)

**API check:**
```bash
curl -s http://localhost:8000/api/v1/suggestions/daily-review/2026-03-26 | jq -c '{review_exists: (.review != null), adaptation_count: (.adaptation_candidates | length), task_count: (.task_candidates | length)}'
```

**Result:**
```json
{"review_exists":true,"adaptation_count":11,"task_count":7}
```

**Candidate status breakdown:**
- 11 adaptation candidates exist
- Most are `accepted` or `dismissed`
- 1 pending `schedule_buffer` candidate with `can_accept: true` but `has_action_spec: false`
- 1 pending `create_min_viable_version` candidate with `can_accept: false` (no action_spec)

**Key observation:** Suggestions exist, but:
- No fresh suggestions for today (all are from prior manual generation)
- No automatic daily orchestration trigger surfacing new suggestions
- No clear user-facing explanation of why suggestions exist or don't exist
- Acceptance flow works, but user must manually navigate to `/suggestions` page

---

## The Gap: Implemented vs Product-Ready

### What's Missing for Product-Grade Behavior

1. **Automatic Daily Generation**
   - Suggestions are generated only when user manually clicks "Generate" button
   - Daily orchestration runs `adaptive_suggestions` step, but user doesn't see results unless they navigate to `/suggestions` page
   - No proactive notification or dashboard prominence for new suggestions

2. **Orchestration-to-UI Bridge**
   - Orchestration step runs and persists suggestions
   - But frontend doesn't know orchestration ran
   - No "new suggestions available" indicator
   - No automatic refresh after orchestration completes

3. **Explanation Clarity**
   - User sees suggestions but doesn't understand why they were generated
   - No link between daily review explanation and suggestions
   - No visibility into orchestration run that generated them

4. **Acceptance UX Polish**
   - Some candidates show `can_accept: false` without clear reason
   - Legacy candidates without `action_spec` are stuck in limbo
   - No bulk accept/dismiss for multiple suggestions
   - No undo for accepted suggestions

5. **Dashboard Integration**
   - `AdaptiveSuggestionsWidget` exists but shows stale data
   - No automatic refresh when new suggestions arrive
   - No prominence for high-value suggestions

6. **Orchestration Feedback Loop**
   - User accepts a suggestion (e.g., schedule_buffer)
   - But orchestration doesn't know about acceptance
   - Next day's orchestration doesn't adjust based on accepted suggestions

---

## Recommended Next Stage: Stage 7 Consolidation

### Stage Name
**Stage 7: Adaptive Suggestions Consolidation & Orchestration Integration**

### Purpose
Bridge the gap between "suggestions exist" and "suggestions are genuinely useful in the daily orchestration flow."

### Core Principle
**Practical > fancy.** Don't build new suggestion types. Make existing suggestions feel like a product, not a disconnected feature.

---

## Stage 7 Scope (In-Scope)

### 1. Automatic Daily Suggestion Generation
- Daily orchestration automatically generates suggestions for today
- No manual "Generate" button required for daily flow
- Suggestions are generated as part of morning orchestration run (06:00)

### 2. Orchestration-to-Frontend Bridge
- After orchestration completes, frontend knows new suggestions are available
- Dashboard widget shows "new suggestions" badge
- Suggestions page auto-refreshes when new suggestions arrive
- Clear timestamp: "Generated 2 hours ago via daily orchestration"

### 3. Explanation Integration
- Suggestions page shows daily review explanation alongside suggestions
- Clear link: "These suggestions are based on yesterday's execution bottleneck: [bottleneck]"
- Evidence refs link to specific tasks/calendar events

### 4. Acceptance UX Polish
- Clear reason text for `can_accept: false` candidates
- Legacy candidates without `action_spec` are either:
  - Migrated to have action_spec, OR
  - Explicitly marked as "manual only" with clear reason
- Acceptance confirmation with preview of what will be created
- Undo for recently accepted suggestions (within same session)

### 5. Dashboard Prominence
- `AdaptiveSuggestionsWidget` shows top 3 pending suggestions
- Auto-refreshes when new suggestions arrive
- Clear CTA: "View all suggestions" → `/suggestions`
- Empty state: "No suggestions yet. Daily orchestration runs at 06:00."

### 6. Orchestration Feedback Loop (Minimal)
- When user accepts a suggestion, log acceptance event
- Next day's orchestration can see acceptance history
- Don't auto-adjust suggestions based on acceptance (too complex for Stage 7)
- Just log for future analysis

---

## Stage 7 Scope (Out-of-Scope)

❌ New suggestion types (e.g., `delegate_task`, `increase_energy` materialization)  
❌ LLM prompt tuning or quality improvements  
❌ Bulk accept/dismiss UI  
❌ Suggestion history/analytics page  
❌ Suggestion effectiveness tracking  
❌ Automatic suggestion acceptance based on rules  
❌ Cross-day suggestion carryover logic  
❌ Suggestion priority/ranking beyond existing scoring  
❌ Mobile-specific suggestion UI  
❌ Notification system for new suggestions  

---

## Implementation Approach

### Role Sequence
1. **architect** — Define orchestration-to-frontend contract, acceptance UX flow, feedback loop schema
2. **developer** — Implement automatic generation, frontend bridge, acceptance polish
3. **qa-engineer** — Verify automatic generation, acceptance flow, dashboard refresh
4. **critic** — Review whether suggestions feel product-ready, not feature-theater

### Key Technical Decisions

**1. Automatic Generation Trigger**
- Daily orchestration already runs `adaptive_suggestions` step
- No code change needed for generation
- Gap is frontend awareness

**2. Orchestration-to-Frontend Bridge**
- Option A: WebSocket push notification when orchestration completes
- Option B: Frontend polls `/api/v1/orchestration/runs?scope=day:{today}&limit=1` and checks `completed_at`
- Option C: Add `last_suggestions_generated_at` to `/api/v1/suggestions/daily-review/{date}` response
- **Recommendation:** Option C (simplest, no new infra)

**3. Acceptance UX Polish**
- Add `acceptance.reason_code` and `acceptance.reason_text` to candidate serialization
- Frontend shows reason text when `can_accept: false`
- Backend validates acceptance before materialization

**4. Dashboard Refresh**
- `AdaptiveSuggestionsWidget` polls `/api/v1/suggestions/daily-review/{today}` every 5 minutes
- Shows "new suggestions" badge if `last_suggestions_generated_at` is recent
- Auto-refreshes on mount and on interval

**5. Feedback Loop**
- Add `suggestion_acceptance_log` table (optional for Stage 7)
- Log acceptance events with timestamp, candidate_id, user_id
- Don't consume in orchestration yet (deferred to Stage 8+)

---

## Success Criteria

### User-Facing
- [ ] User opens Opti dashboard at 08:00, sees "3 new suggestions" badge
- [ ] User clicks badge, sees suggestions page with clear explanation
- [ ] User accepts a suggestion, sees confirmation with preview
- [ ] User sees accepted suggestion reflected in calendar/tasks immediately
- [ ] User returns to dashboard, sees suggestion count updated

### Technical
- [ ] Daily orchestration generates suggestions automatically
- [ ] Frontend knows when new suggestions are available
- [ ] Acceptance flow is clear and predictable
- [ ] Dashboard widget shows pending suggestions prominently
- [ ] No manual "Generate" button required for daily flow

### Quality
- [ ] Suggestions feel like a product feature, not a disconnected experiment
- [ ] User understands why suggestions exist
- [ ] Acceptance flow is trustworthy (clear preview, no surprises)
- [ ] Dashboard is the primary entry point, not buried in settings

---

## Why This is the Right Next Step

1. **High Value:** Suggestions already exist but feel disconnected. Consolidation makes them useful.
2. **Low Risk:** No new domain logic, no schema changes, no new suggestion types.
3. **User-Facing:** Directly improves daily workflow, not backend plumbing.
4. **Foundation for Future:** Once suggestions feel product-ready, we can add new types, analytics, etc.
5. **Grounded in Reality:** Based on actual runtime observation (2026-03-26), not roadmap fantasy.

---

## Alternative Considered: Greenfield Stage 7 (Rejected)

**Why not start fresh with new suggestion types?**
- Existing suggestions aren't product-ready yet
- Adding more suggestion types before consolidation = more disconnected features
- User won't trust new suggestions if existing ones feel half-baked

**Why not focus on LLM prompt quality?**
- Deterministic fallback already works
- LLM quality is secondary to orchestration integration
- Prompt tuning is endless; product integration is finite

**Why not build suggestion analytics first?**
- No point tracking effectiveness if suggestions aren't being used
- Analytics is valuable after consolidation, not before

---

## Estimated Effort

- **architect:** 4-6 hours (contract design, UX flow, feedback loop schema)
- **developer:** 12-16 hours (automatic generation awareness, frontend bridge, acceptance polish, dashboard refresh)
- **qa-engineer:** 6-8 hours (verify automatic generation, acceptance flow, dashboard behavior)
- **critic:** 2-3 hours (review product-readiness, UX clarity, orchestration integration)

**Total:** ~24-33 hours (~3-4 days)

---

## Conclusion

Stage 7 should be **Adaptive Suggestions Consolidation & Orchestration Integration**, not greenfield Stage 7 design.

The suggestions domain is substantially complete. The gap is orchestration integration and product polish.

This stage makes suggestions feel like a core product feature, not a disconnected experiment.

After Stage 7, we can confidently add new suggestion types, analytics, and advanced orchestration feedback loops.

But first: make existing suggestions genuinely useful.
