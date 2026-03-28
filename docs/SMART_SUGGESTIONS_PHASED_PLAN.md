# Smart Suggestions: Phased Implementation Plan

**Date:** 2026-03-27  
**Context:** Post-Stage 8 (Notification Integration), addressing UX gaps in adaptive suggestions  
**Author:** architect role  
**Status:** Historical phased plan — Stage 11 and Stage 12 are now shipped; this doc reflects what was implemented vs what remains future work

---

## Executive Summary

**Problem:** Current adaptive suggestions implementation has several UX gaps:
1. Suggestions can duplicate (same semantic intent proposed multiple times)
2. After accepting a suggestion, user is redirected to /calendar instead of staying in context
3. No automatic enrichment (duration, context) for accepted tasks
4. No smart placement: accepted tasks don't consider current time, available windows, or context
5. No semantic deduplication guard

**Sergey's Vision:**
- After accept: look at current free windows, their context, enriched task context, and insert into the right free slot
- Example: if suggestion is "rest after colleague call", task should be created right after that call
- All tasks should be enriched with duration (LLM can estimate average values)
- If task is "buy bread" or "take something for the road", attach it to existing outing/departure task
- If feeding LLM the whole day, model plans it well
- Planning and adding tasks to today/calendar should consider current time and rentability
- Duplicate guard: LLM batch comparison of all tasks for current day to prevent semantic duplicates

**Approach:** Break this into separate stages (11, 12, 13) with clear boundaries, prioritizing what delivers value first.

**Shipped status as of 2026-03-28:**
- Stage 11: shipped (task enrichment, duration estimation, post-accept UX fix, advisory duplicate guard)
- Stage 12: shipped (generation-time dedup, accept-time duplicate advisory, accept-time placement recommendation)
- Stage 13: not shipped (whole-day planning, task attachment, holistic optimization remain future work)

---

## Current State Analysis

### What Exists (Stage 1-10)

**Stage 7: Adaptive Suggestions Consolidation**
- Orchestration-integrated suggestions generation
- Frontend visibility with freshness indicators
- Acceptance flow for adaptation candidates and task candidates
- Materialization services: `AdaptationCandidateService`, `TaskCandidateService`
- Basic duration estimation for task candidates

**Stage 8: Notification Integration**
- Morning brief delivery via OpenClaw
- Notification domain with delivery tracking
- Orchestration steps: `morning_brief_build`, `notification_delivery`

**Stage 9: Orchestration Observability**
- Historical run visibility
- Error correlation across layers
- Manual retry capability

**Stage 10: iOS Ecosystem Bridge**
- Apple Calendar sync (read-only import)
- Calendar view MVP with overlap semantics

### What's Missing (Sergey's Gaps)

**Gap 1: Semantic Deduplication**
- No guard against duplicate suggestions with same intent
- No LLM-based comparison of existing tasks vs new suggestions
- Same suggestion can appear multiple times across days

**Gap 2: Post-Accept UX**
- After accepting a suggestion, user is redirected to /calendar
- No "stay in context" option
- No immediate feedback on what was created

**Gap 3: Task Enrichment**
- Task candidates created without duration estimation
- No context enrichment (tags, related tasks, dependencies)
- No attachment to existing tasks (e.g., "buy bread" → attach to "grocery run")

**Gap 4: Smart Placement**
- Accepted tasks don't consider current time
- No analysis of free windows in calendar
- No context-aware scheduling (e.g., "rest after call" → schedule right after call)
- No rentability check (is it still worth doing this task today?)

**Gap 5: Whole-Day Planning**
- LLM can plan well when given full day context
- Current implementation generates suggestions in isolation
- No holistic day optimization

---

## Phased Implementation Plan

### Stage 11: Task Enrichment & Smart Duration

**Status:** Shipped  
**Goal:** Enrich accepted task candidates with duration and context before materialization.

**Shipped scope:**
1. **Duration Estimation for Task Candidates**
   - LLM-based duration estimation when accepting task candidate
   - Fallback to deterministic rules (e.g., 60 min default)
   - Store `estimated_duration_minutes` in task candidates table
   - Display estimated duration in suggestions UI

2. **Context Enrichment**
   - Extract tags from task text (e.g., "buy bread" → tag: "shopping")
   - Advisory duplicate guard: log exact-title collisions but do not block materialization
   - No user-facing duplicate warning or auto-reuse behavior in Stage 11
   - Related task detection and attachment remain out of scope for Stage 11

3. **Post-Accept UX Fix**
   - After accepting suggestion, stay on /suggestions page
   - Show toast notification: "Task created: [title]"
   - Add "View in Calendar" link in toast (optional navigation)
   - Failed accept shows visible toast feedback
   - Update suggestions list to reflect accepted state

**Why First:**
- Smallest scope, highest immediate value
- Fixes the most annoying UX issue (redirect to /calendar)
- Lays foundation for smart placement (need duration for scheduling)
- No complex calendar logic yet

**Out of Scope:**
- Smart placement (deferred to Stage 12)
- Semantic deduplication (deferred to Stage 12)
- Whole-day planning (deferred to Stage 13)

---

### Stage 12: Smart Placement & Semantic Deduplication

**Status:** Shipped  
**Goal:** Place accepted tasks intelligently in calendar and prevent duplicate suggestions.

**Shipped scope:**

#### Part A: Smart Placement (Recommendation-Only)

1. **Free Window Detection**
   - Query calendar for free windows on target date (current shipped scope: today only)
   - Consider existing events and buffer blocks
   - Identify windows by context (morning/afternoon/evening, pre/post meetings)

2. **Context-Aware Scheduling**
   - Parse suggestion text for temporal hints (e.g., "after call", "before lunch")
   - Match hints to calendar events (e.g., "after colleague call" → find call event)
   - Recommend placement in appropriate free window based on context

3. **Rentability Check**
   - Consider current time when accepting suggestion
   - If suggestion is for "today" and it's already late in day, confidence may be reduced to low
   - Check if task duration fits in remaining free time

4. **Placement Recommendation (Not Automatic Slot Creation)**
   - When accepting task candidate, compute placement recommendation
   - Persist `placement_json` on the candidate
   - Surface recommendation via toast/message path
   - **Current limitation:** no shipped schedule endpoint/button for automatic slot creation in this slice

#### Part B: Semantic Deduplication

1. **Generation-Time Duplicate Detection (Blocking)**
   - Before persisting suggestions, check existing tasks for target date
   - Deterministic prefilter: normalized exact match + token-overlap/Jaccard >80% (not Levenshtein)
   - Bounded LLM comparison for semantic duplicates when deterministic filter passes
   - Filter out suggestions that are deterministically or semantically duplicate

2. **Routine Task Exemption**
   - Reliable for routine-tagged candidates
   - Reliable for deterministic/high-overlap matches to existing routine tasks
   - **Current limitation:** semantic-only differently-worded routine candidates without markers are not guaranteed to bypass dedup blocking

3. **Accept-Time Duplicate Advisory (Informational)**
   - After task creation, check for similar existing tasks (deterministic only)
   - Return `duplicate_warning` in accept response
   - Frontend shows advisory toast when duplicate detected
   - Advisory is post-create only and does not block materialization

**Why Second:**
- Builds on Stage 11 (needs duration for placement)
- Addresses two related problems (placement + deduplication)
- High user value (no more duplicates, tasks land in right place)
- Still bounded scope (no whole-day replanning)

**What did NOT ship in Stage 12:**
- No schedule endpoint for creating calendar slots from `placement_json`
- No automatic slot creation from placement recommendation
- No shipped UI button flow for explicit slot creation from recommendation
- Cross-day or holistic planner behavior remains future work
- Task attachment to existing tasks remains future work

---

### Stage 13: Whole-Day Planning & Task Attachment

**Status:** Future work (not shipped)

**Goal:** Holistic day optimization and intelligent task attachment.

**Scope:**

#### Part A: Whole-Day Planning

1. **Full Day Context Assembly**
   - Gather all tasks, calendar events, suggestions for target date
   - Include current time, energy levels, priorities
   - Feed full context to LLM for holistic planning

2. **Day Optimization**
   - LLM generates optimized schedule considering:
     - Task priorities and deadlines
     - Free windows and context
     - Energy levels (morning vs afternoon)
     - Dependencies and sequencing
   - Output: ordered list of tasks with suggested time slots

3. **Plan Presentation**
   - Show optimized plan in UI
   - Allow user to accept/reject/modify
   - Bulk accept: create all calendar slots at once

#### Part B: Task Attachment

1. **Related Task Detection**
   - Identify tasks that should be grouped (e.g., "buy bread" + "grocery run")
   - Use LLM to detect semantic relationships
   - Suggest attachment: "This task could be done during [existing task]"

2. **Attachment Materialization**
   - When accepting suggestion, offer "Attach to existing task" option
   - Create subtask relationship or add to task description
   - Update calendar slot to reflect combined task

3. **Departure/Outing Detection**
   - Detect tasks that require leaving home (e.g., "buy bread", "pick up package")
   - Suggest batching with existing outings
   - Optimize route if multiple errands

**Why Third:**
- Most complex scope, requires Stages 11-12 foundation
- Highest value but also highest risk
- Can be split into smaller increments if needed

**Out of Scope:**
- Multi-day planning (future)
- Automatic replanning (future)
- Route optimization (future)

**Implementation Approach:**
- Add `DayPlanningService` for whole-day optimization
- Extend LLM prompts to handle full day context
- Add `TaskAttachmentService` for relationship detection
- Create new UI surface for optimized plan review

**Estimated Effort:** 28-36 hours

---

## Priority Rationale

### Why Stage 11 First?

1. **Smallest scope:** Duration estimation + post-accept UX fix
2. **Highest immediate value:** Fixes annoying redirect, adds useful duration info
3. **Foundation for later stages:** Smart placement needs duration
4. **Low risk:** No complex calendar logic, no LLM-heavy operations
5. **Quick win:** Can ship in 2-3 days

### Why Stage 12 Second?

1. **Builds on Stage 11:** Uses duration for placement
2. **High user value:** No more duplicates, tasks land in right place
3. **Bounded scope:** Still focused on single-task acceptance
4. **Moderate risk:** Calendar analysis is deterministic-first, LLM for deduplication only
5. **Addresses two gaps:** Placement + deduplication

### Why Stage 13 Third?

1. **Most complex:** Whole-day planning is LLM-heavy
2. **Requires Stages 11-12:** Needs duration, placement, deduplication
3. **Highest value but also highest risk:** Can fail gracefully
4. **Can be split:** Part A (planning) and Part B (attachment) are independent
5. **Future-proof:** Lays foundation for multi-day planning

---

## Integration Points

### Existing Domains

**Suggestions Domain:**
- `AdaptationCandidateService` — extend for smart placement
- `TaskCandidateService` — extend for enrichment and placement
- `SuggestionsRepository` — add deduplication queries

**Calendar Domain:**
- `CalendarService` — add free window detection
- `CalendarRepository` — add overlap queries

**Tasks Domain:**
- `TaskService` — extend for attachment relationships
- `TaskRepository` — add semantic search queries

**Orchestration Domain:**
- `adaptive_suggestions` step — add deduplication
- `daily_review_materialization` step — add whole-day planning (Stage 13)

### New Services (by Stage)

**Stage 11:**
- `TaskEnrichmentService` — duration estimation, context extraction
- No new tables

**Stage 12:**
- `CalendarAnalysisService` — free window detection, context matching
- `SuggestionDeduplicationService` — semantic comparison
- New table: `suggestion_dismissal_history` (for cross-day deduplication)

**Stage 13:**
- `DayPlanningService` — whole-day optimization
- `TaskAttachmentService` — relationship detection
- New table: `task_relationships` (for attachment tracking)

---

## Clear Boundaries

### Stage 11 Boundaries

**In Scope:**
- Duration estimation for task candidates
- Context enrichment (tags only)
- Advisory duplicate guard with logging only
- Post-accept UX fix (no redirect)
- Toast notifications, including visible failure feedback

**Not implemented in Stage 11:**
- user-facing duplicate warnings
- blocking or auto-reuse on duplicate detection
- related task detection or attachment behavior

**Out of Scope:**
- Smart placement (no calendar slot creation)
- Semantic deduplication (no LLM comparison)
- Whole-day planning (no holistic optimization)
- Task attachment (no relationship creation)

### Stage 12 Boundaries

**In Scope:**
- Free window detection
- Context-aware scheduling (temporal hints)
- Rentability check (current time consideration)
- Calendar slot creation for accepted tasks
- Semantic deduplication (LLM comparison)
- Cross-day deduplication (dismissal history)

**Out of Scope:**
- Whole-day optimization (no holistic replanning)
- Task attachment (no relationship creation)
- Multi-day planning (single day only)
- Automatic replanning (manual accept only)

### Stage 13 Boundaries

**In Scope:**
- Full day context assembly
- Whole-day optimization (LLM-driven)
- Optimized plan presentation and bulk accept
- Related task detection
- Task attachment materialization
- Departure/outing batching

**Out of Scope:**
- Multi-day planning (single day only)
- Automatic replanning (manual trigger only)
- Route optimization (simple batching only)
- Energy level tracking (use heuristics)

---

## Risk Assessment

### Stage 11 Risks

**Risk:** LLM duration estimation fails or is slow  
**Mitigation:** Deterministic fallback (60 min default), timeout after 3s

**Risk:** Context enrichment produces wrong tags  
**Mitigation:** Show tags in UI, allow user to edit before accept

**Risk:** Toast notifications are annoying  
**Mitigation:** Make dismissible, add "Don't show again" option

### Stage 12 Risks

**Risk:** Free window detection is too naive  
**Mitigation:** Start with simple logic (9-18 business hours), iterate based on feedback

**Risk:** Semantic deduplication is too aggressive  
**Mitigation:** Show "Similar task exists: [title]" warning, let user decide

**Risk:** Smart placement puts tasks in wrong slots  
**Mitigation:** Show preview before creating calendar slot, allow user to adjust

**Risk:** Rentability check is too strict  
**Mitigation:** Warn but don't block, let user override

### Stage 13 Risks

**Risk:** Whole-day planning is too slow  
**Mitigation:** Run in background, show loading state, timeout after 10s

**Risk:** LLM produces bad plan  
**Mitigation:** Show plan as suggestion, require explicit accept, allow editing

**Risk:** Task attachment creates wrong relationships  
**Mitigation:** Show preview, require explicit accept, allow detachment

**Risk:** Departure detection is too aggressive  
**Mitigation:** Only suggest batching, don't auto-attach

---

## Success Criteria

### Stage 11 Success

- [ ] Task candidates have estimated duration before materialization
- [ ] Accepting suggestion stays on /suggestions page
- [ ] Toast notification shows created task
- [ ] Context enrichment extracts at least 1 tag for 80% of tasks
- [ ] Duration estimation completes in <3s or falls back to default

### Stage 12 Success

- [ ] Accepted tasks create calendar slots in appropriate free windows
- [ ] Temporal hints (e.g., "after call") are matched to calendar events
- [ ] Rentability check warns when accepting late-day suggestions
- [ ] Semantic deduplication prevents >90% of obvious duplicates
- [ ] Cross-day deduplication prevents re-suggesting dismissed items within 7 days

### Stage 13 Success

- [ ] Whole-day planning generates optimized schedule for full day
- [ ] User can review and bulk-accept optimized plan
- [ ] Related task detection identifies >80% of obvious groupings
- [ ] Task attachment creates correct relationships
- [ ] Departure batching suggests combining errands

---

## Documentation Updates

### New Documents (by Stage)

**Stage 11:**
- `STAGE11_TASK_ENRICHMENT_DESIGN.md` — enrichment architecture
- `STAGE11_IMPLEMENTATION_SUMMARY.md` — what was built
- `STAGE11_QA_REPORT.md` — verification results

**Stage 12:**
- `STAGE12_SMART_PLACEMENT_DESIGN.md` — placement architecture
- `STAGE12_DEDUPLICATION_DESIGN.md` — deduplication logic
- `STAGE12_IMPLEMENTATION_SUMMARY.md` — what was built
- `STAGE12_QA_REPORT.md` — verification results

**Stage 13:**
- `STAGE13_WHOLE_DAY_PLANNING_DESIGN.md` — planning architecture
- `STAGE13_TASK_ATTACHMENT_DESIGN.md` — attachment logic
- `STAGE13_IMPLEMENTATION_SUMMARY.md` — what was built
- `STAGE13_QA_REPORT.md` — verification results

### Updated Documents

- `PHASE7_ADAPTIVE_SUGGESTIONS_DESIGN.md` — add references to Stages 11-13
- `NEXT_STAGE_AFTER_STAGE6_RECOMMENDATION.md` — mark as superseded by this plan
- `DOCUMENTATION_INDEX.md` — add new stage docs

---

## Alternatives Considered

### Alternative 1: Implement Everything in One Stage

**Pros:** Complete solution, no incremental complexity  
**Cons:** Too large, high risk, long implementation time, hard to test

**Verdict:** Rejected. Violates "practical > fancy" principle.

### Alternative 2: Start with Whole-Day Planning (Stage 13 First)

**Pros:** Most impressive feature, highest potential value  
**Cons:** Requires duration and placement foundation, high risk, complex LLM logic

**Verdict:** Rejected. Need Stages 11-12 foundation first.

### Alternative 3: Skip Duration Estimation (Stage 11)

**Pros:** Simpler, faster to ship  
**Cons:** Smart placement needs duration, user value is lower without it

**Verdict:** Rejected. Duration is foundation for placement.

### Alternative 4: Combine Stages 11 and 12

**Pros:** Faster delivery of smart placement  
**Cons:** Too large for one stage, harder to test, higher risk

**Verdict:** Rejected. Keep stages bounded and independently valuable.

---

## Conclusion

**Recommended Phased Plan:**

1. **Stage 11: Task Enrichment & Smart Duration** (12-16 hours)
   - Duration estimation for task candidates
   - Context enrichment (tags, related tasks)
   - Post-accept UX fix (no redirect)
   - Toast notifications

2. **Stage 12: Smart Placement & Semantic Deduplication** (20-28 hours)
   - Free window detection
   - Context-aware scheduling
   - Rentability check
   - Calendar slot creation
   - Semantic deduplication
   - Cross-day deduplication

3. **Stage 13: Whole-Day Planning & Task Attachment** (28-36 hours)
   - Full day context assembly
   - Whole-day optimization
   - Optimized plan presentation
   - Related task detection
   - Task attachment materialization
   - Departure/outing batching

**Total Estimated Effort:** 60-80 hours (~8-10 days)

**Why This Plan Works:**
- Each stage is independently valuable
- Clear boundaries prevent scope creep
- Builds foundation incrementally
- Practical > fancy (deterministic-first, LLM for enhancement)
- SQLite-first (simple tables, inspectable state)
- Testable at each stage
- Reversible (can disable features via settings)

**Next Steps:**
1. Pulse reviews and approves this plan
2. Update `NEXT_STAGE_AFTER_STAGE6_RECOMMENDATION.md` to reference this plan
3. Spawn architect to design Stage 11 in detail
4. Spawn developer to implement Stage 11
5. Iterate through Stages 12-13 after Stage 11 is complete

---

**End of Phased Plan**
