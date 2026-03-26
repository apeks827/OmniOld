# Force Re-Enrich API Design

**Date:** 2026-03-26  
**Author:** System Architect  
**Status:** Design proposal

---

## 1. Problem

Current `InboxService.enrich_item()` only proceeds when item status is `captured` or `failed`:

```python
if item.status not in [InboxItemStatus.CAPTURED, InboxItemStatus.FAILED]:
    logger.warning(f"Item {item_id} not in capturable state (status: {item.status}). Skipping enrichment.")
    return item
```

As a result:
- single-item re-enrich on already `enriched` items is ineffective;
- bulk re-enrich skips already `enriched` items;
- items stuck with deterministic fallback metadata never get a fresh real LLM pass;
- `metadata.model` may remain stale / misleading;
- the UI appears to support re-enrich, but backend semantics do not.

The fix must let the system **explicitly re-run extraction** without weakening the behavior of the existing `/enrich` endpoints.

---

## 2. Goals

### Required
- Work for both single-item and bulk re-enrich
- Bypass current status gate
- Actually re-run LLM extraction
- Update `metadata.model` to the actual model used
- Preserve backward compatibility for existing enrich routes
- Not break current auto-materialization behavior

### Non-goals
- No schema migration is required
- No change to normal `/enrich` semantics
- No attempt to retroactively relink already-materialized tasks

---

## 3. Recommended Contract

## 3.1 New API Endpoints

### Single force re-enrich
**Endpoint:** `POST /api/v1/inbox/{item_id}/force-enrich`

**Response:** `202 Accepted`
```json
{
  "id": "f4d9...",
  "status": "enriched"
}
```

### Bulk force re-enrich
**Endpoint:** `POST /api/v1/inbox/bulk/force-enrich`

**Request:**
```json
{
  "item_ids": ["id-1", "id-2", "id-3"]
}
```

**Response:** `200 OK`
```json
{
  "enriched": [
    {
      "id": "id-1",
      "task_draft_json": {
        "version": "1.1",
        "task": {
          "title": "Send quarterly report",
          "priority": "high"
        },
        "confidence": {
          "score": 0.93,
          "can_auto_materialize": true,
          "reason": "clear action + deadline"
        },
        "metadata": {
          "model": "gpt-4o-mini",
          "source": "llm",
          "timestamp": "2026-03-26T14:40:00+03:00"
        }
      },
      "metadata": {
        "model": "gpt-4o-mini",
        "source": "llm",
        "timestamp": "2026-03-26T14:40:00+03:00"
      }
    }
  ],
  "failed": [
    {
      "id": "id-2",
      "error": "Inbox item not found"
    }
  ],
  "summary": {
    "total": 3,
    "succeeded": 2,
    "failed": 1
  }
}
```

## Why dedicated endpoints instead of `?force=true`?

This is the better fit for the current product/API posture because:
- the existing `/enrich` route already has stable semantics;
- `force-enrich` is an explicitly different intent, not just a minor option;
- frontend code stays unambiguous;
- logs/metrics can distinguish normal enrich vs forced re-enrich cleanly;
- backward compatibility is easier: **old routes unchanged, new routes explicit**.

---

## 4. Service Layer Design

## 4.1 New public methods

Add:
- `async def force_enrich_item(self, item_id: str) -> InboxItem`
- `async def force_bulk_enrich(self, item_ids: List[str]) -> Dict[str, Any]`

Keep existing:
- `enrich_item()`
- `bulk_enrich()`

This preserves compatibility for current callers while giving the API/UI a dedicated explicit force path.

## 4.2 Internal refactor

To avoid duplicating enrichment logic, both normal and force paths should call a shared internal helper.

### Recommended internal helper
```python
async def _run_enrichment(
    self,
    item_id: str,
    *,
    force: bool,
    allow_auto_materialize: bool,
) -> InboxItem:
    ...
```

### Public method behavior
```python
async def enrich_item(self, item_id: str) -> InboxItem:
    return await self._run_enrichment(
        item_id,
        force=False,
        allow_auto_materialize=True,
    )

async def force_enrich_item(self, item_id: str) -> InboxItem:
    return await self._run_enrichment(
        item_id,
        force=True,
        allow_auto_materialize=False,
    )
```

And bulk:
```python
async def bulk_enrich(self, item_ids: List[str]) -> Dict[str, Any]:
    ... call enrich_item(...)

async def force_bulk_enrich(self, item_ids: List[str]) -> Dict[str, Any]:
    ... call force_enrich_item(...)
```

---

## 5. Core Behavior Rules

## 5.1 Normal enrich stays unchanged

`enrich_item()` should keep current gate:
- allowed: `captured`, `failed`
- skipped: `enriched`, `materialized`, `auto_materialized`, `discarded`, `enriching`

That means no regression for current behavior.

## 5.2 Force enrich bypasses the gate

`force_enrich_item()` should allow re-processing for any persisted item **except optionally `enriching`**.

### Recommended allowed statuses for force path
- `captured`
- `failed`
- `enriched`
- `materialized`
- `auto_materialized`
- `discarded` (optional but recommended to allow)

### Recommended special case
- `enriching` → reject with 409 conflict or skip with explicit error

Reason: forcing re-enrich while an item is already mid-enrichment creates race ambiguity and last-write-wins behavior.

**Recommendation:**
- normal enrich on `enriching`: current skip behavior may stay;
- force enrich on `enriching`: return a clear failure (`already_enriching`) rather than racing.

---

## 6. Status Transition Rules

## 6.1 Single-item transitions

### Normal enrich
- `captured -> enriching -> enriched`
- `failed -> enriching -> enriched`
- high confidence may continue into `auto_materialized`

### Force enrich
- `captured -> enriching -> enriched`
- `failed -> enriching -> enriched`
- `enriched -> enriching -> enriched`
- `materialized -> enriching -> enriched`
- `auto_materialized -> enriching -> enriched`
- `discarded -> enriching -> enriched` (if allowed)

## 6.2 Should it go back to `ENRICHING`?

**Yes.** Force re-enrich should explicitly transition through `ENRICHING`.

Why:
- reflects real work in progress;
- keeps UI semantics consistent;
- avoids pretending the item is still safely `enriched` while draft is being replaced;
- gives one consistent lifecycle for all enrich flows.

## 6.3 Final status after force re-enrich

**Recommended final status:** always `ENRICHED` on successful force re-enrich.

Even if the item was previously:
- `materialized`
- `auto_materialized`

### Why degrade to `ENRICHED`?
This is the cleanest contract for the inbox item itself: its *latest enrichment state* is now fresh, and the user can inspect the new draft.

### But what about already-created tasks?
This does **not** delete or alter previously materialized tasks. It only updates the inbox item draft.

### Important product implication
If an item was already materialized, after force re-enrich its inbox status no longer communicates “a task exists”. That is semantically imperfect.

Because of that, there are two possible policies:

#### Policy A — **recommended for now**
Keep current single-status model and set final status to `enriched`.
- simplest implementation;
- no schema change;
- acceptable because force re-enrich is an explicit maintenance action.

#### Policy B — future improvement
Preserve materialization state separately (e.g. `materialized_task_id` or a separate boolean / lifecycle dimension).
- architecturally cleaner;
- out of scope for this fix.

**Recommendation:** use Policy A for now, document the limitation.

---

## 7. Auto-Materialization Safety

This is the most important constraint.

## 7.1 Force re-enrich must re-run the LLM
It must:
- call `LLMService.extract_task_draft_with_confidence(item.text)` again;
- not short-circuit on existing `task_draft_json`;
- overwrite prior draft with fresh result.

## 7.2 Force re-enrich must not auto-materialize
Even if the new confidence is high, `force_enrich_item()` should **not** call:
```python
await self.materialize_item(item_id, is_auto_materialization=True)
```

### Why
If the item was already materialized or auto-materialized, auto-materializing again could create duplicate tasks.

### Result
- confidence may still say `can_auto_materialize = true`
- but the force path should treat that as informational only
- user may later choose manual action if desired

This preserves the logic of confidence scoring without triggering duplicate domain mutations.

---

## 8. `metadata.model` Contract

Current `LLMService.extract_task_draft_with_confidence()` already returns:
```python
"metadata": {
  "model": self._settings.llm_model if llm_payload else "deterministic-fallback",
  "language": lang,
  "timestamp": datetime.now().isoformat(),
  "input_length": len(text),
  "source": "llm" if llm_payload else "fallback",
}
```

So to satisfy the requirement, the force path must:
1. always call the LLM service again;
2. persist the newly returned draft as the new `task_draft_json`;
3. not preserve old metadata if a fresh LLM result exists.

### Expected outcomes
- old draft had `metadata.model = "deterministic-fallback"`
- LLM now succeeds
- new force-enriched draft should show:
  - `metadata.model = actual configured llm_model`
  - `metadata.source = "llm"`
  - fresh `metadata.timestamp`

If LLM still fails, deterministic fallback remains acceptable.

---

## 9. Error Handling

## 9.1 Single-item force enrich

### Error mapping
- item not found → `404`
- item currently `enriching` → `409` with code like `already_enriching`
- validation issue (bad item id shape if validated elsewhere) → existing validation behavior
- unexpected service failure → `500`

### LLM failure behavior
Same as normal enrich:
- if LLM unavailable / invalid, fall back deterministically;
- item ends as `enriched`, not `failed`, when fallback succeeds;
- item ends as `failed` only if the enrichment pipeline itself crashes beyond fallback handling.

## 9.2 Bulk force enrich

Bulk should remain **best-effort**, matching current bulk patterns.

Per item:
- success → appended to `enriched`
- failure → appended to `failed`

The endpoint itself still returns `200` unless the request payload is invalid.

### Recommended failure payload shape
```json
{
  "id": "item-id",
  "error": "Item is already enriching",
  "code": "already_enriching"
}
```

Adding `code` is preferable, though current bulk contracts only use `error`. If avoiding response-shape change, keep string-only `error` for now.

---

## 10. Backward Compatibility Plan

## 10.1 Keep existing routes untouched
No behavior changes for:
- `POST /api/v1/inbox/{item_id}/enrich`
- `POST /api/v1/inbox/bulk/enrich`

These continue to be the conservative enrich endpoints with the current status gate.

## 10.2 Add parallel explicit force routes
Add:
- `POST /api/v1/inbox/{item_id}/force-enrich`
- `POST /api/v1/inbox/bulk/force-enrich`

This gives frontend and future clients a clear contract without changing existing semantics.

## 10.3 Reuse existing response models where possible
To minimize churn:
- single `force-enrich` can reuse `InboxCaptureResponse`
- bulk `force-enrich` can reuse `BulkEnrichResponse`
- request body for bulk can reuse `BulkEnrichRequest`

So the compatibility story is:
- **new route paths**;
- **existing schemas** reused;
- **existing enrich routes unchanged**.

---

## 11. Proposed Route Signatures

## 11.1 Single
```python
@router.post(
    "/{item_id}/force-enrich",
    response_model=InboxCaptureResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Force re-enrich an inbox item",
    description="Bypasses the normal status gate and re-runs LLM extraction for an existing inbox item.",
)
async def force_enrich_inbox_item(
    item_id: str,
    inbox_service: InboxService = Depends(get_inbox_service),
):
    item = await inbox_service.force_enrich_item(item_id)
    return InboxCaptureResponse(id=item.id, status=item.status.value)
```

## 11.2 Bulk
```python
@router.post(
    "/bulk/force-enrich",
    response_model=BulkEnrichResponse,
    summary="Force re-enrich multiple inbox items",
    description="Bypasses the normal status gate and re-runs LLM extraction for multiple inbox items.",
)
async def force_bulk_enrich_inbox_items(
    request: BulkEnrichRequest,
    inbox_service: InboxService = Depends(get_inbox_service),
) -> BulkEnrichResponse:
    return await inbox_service.force_bulk_enrich(request.item_ids)
```

---

## 12. Proposed Service Signatures

```python
async def force_enrich_item(self, item_id: str) -> InboxItem:
    ...

async def force_bulk_enrich(self, item_ids: List[str]) -> Dict[str, Any]:
    ...
```

### Suggested implementation skeleton
```python
async def force_enrich_item(self, item_id: str) -> InboxItem:
    return await self._run_enrichment(
        item_id,
        force=True,
        allow_auto_materialize=False,
    )

async def force_bulk_enrich(self, item_ids: List[str]) -> Dict[str, Any]:
    if not item_ids:
        raise ValidationError("item_ids cannot be empty")

    enriched = []
    failed = []

    for item_id in item_ids:
        try:
            item = await self.force_enrich_item(item_id)
            parsed_draft = None
            metadata = {}
            if item.task_draft_json:
                try:
                    parsed_draft = json.loads(item.task_draft_json)
                    if isinstance(parsed_draft, dict):
                        metadata = parsed_draft.get("metadata", {}) or {}
                except json.JSONDecodeError:
                    parsed_draft = item.task_draft_json

            enriched.append({
                "id": item.id,
                "task_draft_json": parsed_draft,
                "metadata": metadata,
            })
        except Exception as e:
            failed.append({"id": item_id, "error": str(e)})

    return {
        "enriched": enriched,
        "failed": failed,
        "summary": {
            "total": len(item_ids),
            "succeeded": len(enriched),
            "failed": len(failed),
        },
    }
```

---

## 13. Auto-Materialization Compatibility Statement

The existing auto-materialization logic in `enrich_item()` is:
- valid for first-pass capture/enrich flows;
- unsafe for force re-enrich because it may duplicate already materialized tasks.

Therefore:
- `enrich_item()` keeps current behavior;
- `force_enrich_item()` explicitly disables auto-materialization.

This means the fix **does not break auto-materialization logic** for the normal path, while safely preventing accidental duplication in the force path.

---

## 14. Test Cases Required

## 14.1 Single-item
- `captured` item force-enriches successfully
- `failed` item force-enriches successfully
- `enriched` item force-enriches successfully and draft changes
- `materialized` item force-enriches successfully without creating a new task
- `auto_materialized` item force-enriches successfully without creating a new task
- `enriching` item force-enrich returns conflict/error
- `metadata.model` updates from `deterministic-fallback` to real model when LLM becomes available

## 14.2 Bulk
- mixed-status batch (`captured`, `enriched`, `materialized`) re-enriches best-effort
- one missing item does not fail whole batch
- one `enriching` item does not fail whole batch
- bulk result returns refreshed metadata per successful item

## 14.3 Regression
- normal `/enrich` still skips `enriched` items
- normal capture flow still auto-materializes high-confidence items
- no duplicate task creation in force path

---

## 15. Final Recommendation

Implement **dedicated force re-enrich endpoints and service methods**:

### API
- `POST /api/v1/inbox/{item_id}/force-enrich`
- `POST /api/v1/inbox/bulk/force-enrich`

### Service
- `force_enrich_item(item_id)`
- `force_bulk_enrich(item_ids)`

### Semantics
- bypass status gate;
- always re-run LLM extraction;
- transition through `ENRICHING`;
- persist a fresh draft with refreshed `metadata.model`;
- **never auto-materialize in force path**;
- preserve old `/enrich` behavior unchanged.

This is the lowest-risk design that solves the re-enrich bug cleanly, preserves compatibility, and avoids breaking or duplicating downstream materialization behavior.

---

## 16. Implementation Notes for Developer

Smallest safe implementation plan:
1. extract current enrich body into `_run_enrichment(force=False, allow_auto_materialize=True)`;
2. keep `enrich_item()` as wrapper over helper;
3. add `force_enrich_item()` wrapper with `force=True, allow_auto_materialize=False`;
4. add `force_bulk_enrich()` mirroring `bulk_enrich()`;
5. add two new routes;
6. add integration tests before frontend wiring.

This keeps the code diff focused and avoids changing established contracts in-place.
