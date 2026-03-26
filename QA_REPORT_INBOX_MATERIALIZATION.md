# QA Report: Inbox and Task Materialization Issues

**Date:** 2026-03-26  
**QA Engineer:** Subagent (qa-engineer)  
**Frontend:** http://192.168.1.58:5173/  
**Backend:** http://192.168.1.58:8000/

---

## Executive Summary

Investigated 5 reported UI/product issues around Inbox and task materialization. **3 issues confirmed**, **1 issue partially confirmed**, **1 issue requires clarification**.

---

## Issue 1: Deleted Inbox Items Reappear After Refresh

**Status:** ❌ **CONFIRMED - Critical Bug**

### Reproduction Steps
1. Navigate to Tasks page (Inbox section)
2. Click "Удалить" (Delete) button on any inbox item
3. Observe item disappears from UI
4. Click refresh button or reload page
5. **Result:** Deleted item reappears in the inbox

### Root Cause Analysis
- **Frontend:** `InboxFeed.vue` has a `discardItem()` method that calls the store
- **Store:** `inbox.ts` has **NO `discardItem` or `deleteItem` action implemented**
- **Backend:** No DELETE endpoint exists for `/api/v1/inbox/{id}`
- **Conclusion:** Delete button is **non-functional**. It only removes the item from local state, but never persists the deletion to the backend.

### Evidence
```typescript
// opti-frontend/src/stores/inbox.ts
// Missing action:
async discardItem(id: string) {
  // NOT IMPLEMENTED
}
```

```bash
# Backend API check - no DELETE endpoint found
$ rg "delete.*inbox|/inbox/.+delete|DELETE /api/v1/inbox" opti/api/v1/inbox.py
# (no results)
```

### Impact
- **Severity:** High
- **User Experience:** Confusing and frustrating - users cannot actually delete inbox items
- **Data Integrity:** No impact (items are never deleted from DB)

---

## Issue 2: Tasks Materialized from Inbox Missing `estimated_duration_minutes`

**Status:** ✅ **CONFIRMED - Design/Implementation Gap**

### Reproduction Steps
1. Create inbox item: "QA Test Task 1774516166"
2. Wait for enrichment (status: enriched)
3. Click "Принять и создать задачу" (Accept and create task)
4. Materialize the task
5. Query backend API for the created task
6. **Result:** `estimated_duration_minutes` is `null`

### Evidence
```bash
$ curl -s http://192.168.1.58:8000/api/v1/tasks | jq '.tasks[] | select(.title | contains("QA Test Task"))'
{
  "id": "5ce8c7bf-de23-42d1-abe8-7ab512ebe324",
  "title": "QA Test Task - Create New - EDITED",
  "estimated_duration_minutes": null
}
```

### Root Cause Analysis
**Backend logic exists but AI is not populating the field:**

1. **Schema supports it:**
   - Migration `0012_task_duration.sql` added `estimated_duration_minutes` to `tasks` table
   - Field exists in `Task` model, `TaskService`, `TaskRepository`

2. **LLM extraction does NOT include duration:**
   - `InboxService.enrich_item()` calls `LLMService.extract_task_draft_with_confidence()`
   - LLM prompt in `core/llm_service.py` does **NOT request `estimated_duration_minutes`**
   - `EnrichedTaskDraft` schema in `inbox/schemas.py` does **NOT include `estimated_duration_minutes`**

3. **Materialization path preserves what exists:**
   - `InboxService.materialize_item()` correctly passes `task_draft` fields to `TaskService.create_task()`
   - But since `estimated_duration_minutes` is never extracted, it's never passed

### Impact
- **Severity:** Medium
- **User Experience:** Tasks created from inbox lack duration estimates, reducing usefulness for scheduling/planning features
- **Workaround:** Users can manually edit tasks after creation to add duration

---

## Issue 3: Materialization Should Be Single-Click Action

**Status:** ⚠️ **PARTIALLY CONFIRMED - UX Friction**

### Current Behavior
1. User clicks "Принять и создать задачу" (Accept and create task)
2. Modal opens with editable fields (title, description, priority, due date)
3. User must click "Принять и создать задачу" again to confirm
4. Task is created

### Observations
- **Two-click flow:** Button → Modal → Confirm button
- **Modal always shows**, even when AI draft is high-confidence
- **No direct "quick accept" path** for high-confidence items

### User Expectation (from report)
> "Confirmation/materialization should work as a single-click action without extra steps"

### Assessment
- Current flow provides **safety and editability** before committing
- But for **high-confidence AI drafts**, this adds unnecessary friction
- **Recommendation:** Add a "Quick Accept" button for high-confidence items that materializes immediately, while keeping "Review & Edit" as a secondary option

### Impact
- **Severity:** Low-Medium (UX polish)
- **User Experience:** Extra click feels slow for routine inbox processing

---

## Issue 4: Separate Button/Path Needed to Inspect/Edit AI Interpretation

**Status:** ✅ **CONFIRMED - Missing Feature**

### Current Behavior
- Clicking "Далее ▼" (Next) expands inline preview of AI draft
- Clicking "Принять и создать задачу" opens modal for editing
- **No dedicated "Inspect AI Draft" or "Edit Interpretation" button**

### Observations
- Inline preview shows: title, description, priority, due_date
- Modal allows editing before materialization
- But there's **no way to inspect/edit the AI interpretation without committing to materialization**

### User Expectation (from report)
> "Separate button/path needed to inspect/edit AI interpretation"

### Assessment
- Users want to **review AI quality** without starting the materialization flow
- Current UX conflates "inspect draft" with "start creating task"
- **Recommendation:** Add "Review AI Draft" button that opens a read-only or editable view of the interpretation, separate from materialization

### Impact
- **Severity:** Low-Medium (UX clarity)
- **User Experience:** Users cannot casually inspect AI quality without committing to action

---

## Issue 5: All Important Task Info Should Be Visible in Inbox UI

**Status:** ⚠️ **NEEDS CLARIFICATION - Partially Addressed**

### Current Behavior
- **Collapsed view shows:**
  - Status badge
  - Timestamp
  - Original text
  - Action buttons

- **Expanded view (after clicking "Далее ▼") shows:**
  - AI draft title
  - AI draft description
  - Priority
  - Due date

### Observations
- Important info (priority, due date, AI-interpreted title) is **hidden by default**
- User must click "Далее ▼" to see AI interpretation
- **No duration estimate shown** (because it's not extracted - see Issue 2)

### User Expectation (from report)
> "All important task info visible directly in the Inbox UI without drilling in"

### Assessment
- **Unclear what "important info" means:**
  - Original text? ✅ Visible
  - AI-interpreted title? ❌ Hidden (requires expand)
  - Priority? ❌ Hidden (requires expand)
  - Due date? ❌ Hidden (requires expand)
  - Duration estimate? ❌ Not extracted (Issue 2)

- **Design tradeoff:** Showing all info inline would make the list very dense
- **Recommendation:** Show AI-interpreted title and priority as inline badges/chips, keep description/due date in expanded view

### Impact
- **Severity:** Low (UX preference)
- **User Experience:** Requires extra click to see AI interpretation quality

---

## Summary Table

| # | Issue | Status | Severity | Reproduction |
|---|-------|--------|----------|--------------|
| 1 | Deleted inbox items reappear after refresh | ❌ Confirmed | **High** | ✅ Reproduced |
| 2 | Tasks missing `estimated_duration_minutes` | ✅ Confirmed | Medium | ✅ Reproduced |
| 3 | Materialization requires extra click | ⚠️ Partial | Low-Medium | ✅ Observed |
| 4 | No separate "Inspect AI Draft" button | ✅ Confirmed | Low-Medium | ✅ Observed |
| 5 | Important info hidden in collapsed view | ⚠️ Unclear | Low | ✅ Observed |

---

## Recommended Fix Priority

### P0 (Critical - Fix Immediately)
1. **Issue 1:** Implement inbox item deletion
   - Add `DELETE /api/v1/inbox/{id}` endpoint
   - Add `discardItem()` action to inbox store
   - Wire up frontend button

### P1 (High - Fix Soon)
2. **Issue 2:** Add `estimated_duration_minutes` to AI extraction
   - Update LLM prompt to request duration estimate
   - Update `EnrichedTaskDraft` schema to include `estimated_duration_minutes`
   - Ensure materialization path preserves it

### P2 (Medium - UX Improvements)
3. **Issue 3:** Add "Quick Accept" for high-confidence items
   - Add single-click materialization button for `confidence.can_auto_materialize == true`
   - Keep modal as "Review & Edit" option

4. **Issue 4:** Add "Inspect AI Draft" button
   - Add dedicated button to view AI interpretation without materializing
   - Consider read-only modal or expanded inline view

5. **Issue 5:** Show key info inline
   - Display AI-interpreted title as primary text (with original as subtitle)
   - Show priority as colored badge
   - Keep description/due date in expanded view

---

## Test Environment Notes

- **Frontend:** Vue 3 + Pinia store
- **Backend:** FastAPI + SQLite
- **Browser:** Chromium (via agent-browser and OpenClaw browser tools)
- **Network:** All API calls successful, no CORS issues observed
- **Console:** No JavaScript errors during testing

---

## Attachments

- Browser snapshots captured during testing
- API response samples included in report
- Code references for root cause analysis

---

**End of Report**
