# Stage 11: Task Enrichment & Smart Duration - Design

**Date:** 2026-03-27  
**Context:** Post-Stage 10, first phase of smart suggestions improvements  
**Author:** architect role  
**Status:** Historical Stage 11 design, updated to reflect implemented scope

---

## Executive Summary

**Goal:** Enrich accepted task candidates with duration and context before materialization, and fix post-accept UX.

**Why This Stage:**
- Smallest scope in the smart suggestions roadmap
- Fixes most annoying UX issue (redirect to /calendar after accept)
- Lays foundation for Stage 12 (smart placement needs duration)
- Low risk, high immediate value

**What Changes:**
- Task candidates get duration estimation when accepted
- Context enrichment extracts tags
- Accepting a task suggestion stays on `/suggestions`
- Success feedback is shown as a toast with an optional link to `/calendar`
- Failed accept shows visible toast feedback
- No automatic redirect to `/calendar` in Stage 11

**Stage 11 Boundaries Note:**
- Duplicate handling at accept time is advisory/logging-only in Stage 11
- No user-facing duplicate warning or blocking behavior is implemented yet
- Related task detection and real deduplication remain out of scope for this stage

---

## Current State

### What Exists

**Task Candidate Acceptance Flow:**
```python
# opti/domains/suggestions/task_candidate_service.py
async def accept_and_materialize(self, candidate_id: str) -> MaterializedTaskCandidateResult:
    # 1. Fetch candidate
    # 2. Create task with basic fields (title, description, priority)
    # 3. Update candidate status to ACCEPTED
    # 4. Return result
```

**Frontend Acceptance Flow:**
```vue
// opti-frontend/src/pages/SuggestionsPage.vue
async function acceptTaskCandidate(candidate) {
  await suggestionsStore.acceptTaskCandidate(candidate.id)
  // Problem: redirects to /calendar
  router.push('/calendar')
}
```

**Task Model:**
```python
@dataclass
class Task:
    id: str
    title: str
    description: Optional[str]
    status: TaskStatus
    priority: TaskPriority
    due_date: Optional[datetime]
    estimated_duration_minutes: Optional[int]  # Already exists but not populated
    tags: Optional[list[str]]  # Already exists but not populated
```

### What's Missing

1. **Duration Estimation:** `estimated_duration_minutes` is always None for accepted task candidates
2. **Context Enrichment:** `tags` is always None
3. **Post-Accept UX:** Always redirects to `/calendar`, no feedback on what was created
4. **Toast Notifications:** No UI component for transient feedback
5. **Accept-time Feedback:** Failed accept does not show visible user feedback

**Not part of Stage 11 missing scope:**
- related task detection
- attachment behavior
- user-facing duplicate handling beyond advisory logging

---

## Design

### Part 1: Duration Estimation

#### LLM-Based Estimation

**Prompt Design:**
```
System: You are a task duration estimator. Given a task title and description, estimate how long it will take in minutes. Return only a JSON object: {"estimated_duration_minutes": <integer>}. Rules: typical range 15-240 minutes; if uncertain, return 60; preserve input language; no explanations.

User: 
task_title: {title}
task_description: {description}
task_priority: {priority}
reason_summary: {reason_summary}

Estimate duration in minutes as JSON.
```

**Deterministic Fallback:**
```python
def _fallback_duration_estimate(task_title: str, priority: TaskPriority) -> int:
    """Deterministic fallback when LLM is unavailable."""
    # Simple heuristics
    title_lower = task_title.lower()
    
    # Quick tasks (15-30 min)
    quick_keywords = ['call', 'email', 'message', 'check', 'review', 'quick']
    if any(kw in title_lower for kw in quick_keywords):
        return 30
    
    # Long tasks (120-180 min)
    long_keywords = ['implement', 'design', 'write', 'create', 'build', 'develop']
    if any(kw in title_lower for kw in long_keywords):
        return 120
    
    # Priority-based
    if priority == TaskPriority.URGENT:
        return 45  # Urgent tasks tend to be shorter
    if priority == TaskPriority.HIGH:
        return 60
    if priority == TaskPriority.MEDIUM:
        return 60
    if priority == TaskPriority.LOW:
        return 90
    
    return 60  # Default
```

**Implementation:**
```python
# opti/domains/suggestions/enrichment.py

class TaskEnrichmentService:
    def __init__(self, llm_service: LLMService):
        self.llm_service = llm_service
    
    async def estimate_duration(
        self,
        title: str,
        description: Optional[str],
        priority: TaskPriority,
        reason_summary: str,
    ) -> int:
        """Estimate task duration in minutes."""
        try:
            sys_prompt = (
                "You are a task duration estimator. Given a task title and description, "
                "estimate how long it will take in minutes. Return only a JSON object: "
                "{\"estimated_duration_minutes\": <integer>}. Rules: typical range 15-240 minutes; "
                "if uncertain, return 60; preserve input language; no explanations."
            )
            usr_prompt = (
                f"task_title: {title}\n"
                f"task_description: {description or '(none)'}\n"
                f"task_priority: {priority.value}\n"
                f"reason_summary: {reason_summary}\n\n"
                "Estimate duration in minutes as JSON."
            )
            
            response = await asyncio.wait_for(
                self.llm_service.generate_suggestions_raw(sys_prompt, usr_prompt),
                timeout=3.0
            )
            
            if not response:
                return self._fallback_duration_estimate(title, priority)
            
            payload = json.loads(response)
            duration = payload.get("estimated_duration_minutes")
            
            if not isinstance(duration, int) or not (15 <= duration <= 240):
                return self._fallback_duration_estimate(title, priority)
            
            return duration
            
        except (asyncio.TimeoutError, json.JSONDecodeError, Exception):
            return self._fallback_duration_estimate(title, priority)
    
    def _fallback_duration_estimate(self, title: str, priority: TaskPriority) -> int:
        """Deterministic fallback when LLM is unavailable."""
        # Implementation as shown above
        ...
```

#### Integration with TaskCandidateService

```python
# opti/domains/suggestions/task_candidate_service.py

class TaskCandidateService:
    def __init__(
        self,
        suggestions_repository: SuggestionsRepository,
        task_service: TaskService,
        enrichment_service: TaskEnrichmentService,  # NEW
    ):
        self.suggestions_repository = suggestions_repository
        self.task_service = task_service
        self.enrichment_service = enrichment_service
    
    async def accept_and_materialize(self, candidate_id: str) -> MaterializedTaskCandidateResult:
        candidate = await self.suggestions_repository.get_task_candidate_by_id(candidate_id)
        if candidate is None:
            raise NotFoundError("Task candidate not found", {"candidate_id": candidate_id})
        
        # ... existing validation ...
        
        # NEW: Estimate duration if not already set
        if candidate.estimated_duration_minutes is None:
            estimated_duration = await self.enrichment_service.estimate_duration(
                title=candidate.text,
                description=candidate.reason_summary,
                priority=_PRIORITY_MAP[candidate.priority.value],
                reason_summary=candidate.reason_summary,
            )
        else:
            estimated_duration = candidate.estimated_duration_minutes
        
        # NEW: Extract tags
        tags = await self.enrichment_service.extract_tags(candidate.text)
        
        task = await self.task_service.create_task(
            title=candidate.text,
            description=candidate.reason_summary,
            priority=_PRIORITY_MAP[candidate.priority.value],
            estimated_duration_minutes=estimated_duration,  # NEW
            tags=tags,  # NEW
        )
        
        # ... rest of existing logic ...
```

---

### Part 2: Context Enrichment

#### Tag Extraction

**LLM-Based Extraction:**
```
System: You are a task tag extractor. Given a task title, extract 1-3 relevant tags. Return only a JSON object: {"tags": ["tag1", "tag2"]}. Rules: tags should be lowercase, single words or short phrases; common categories: work, personal, shopping, health, admin, communication, learning; preserve input language; no explanations.

User:
task_title: {title}

Extract tags as JSON.
```

**Deterministic Fallback:**
```python
def _fallback_tag_extraction(title: str) -> list[str]:
    """Deterministic fallback for tag extraction."""
    title_lower = title.lower()
    tags = []
    
    # Category keywords
    if any(kw in title_lower for kw in ['buy', 'shop', 'purchase', 'get']):
        tags.append('shopping')
    if any(kw in title_lower for kw in ['call', 'email', 'message', 'meet']):
        tags.append('communication')
    if any(kw in title_lower for kw in ['read', 'learn', 'study', 'research']):
        tags.append('learning')
    if any(kw in title_lower for kw in ['fix', 'repair', 'maintain']):
        tags.append('maintenance')
    if any(kw in title_lower for kw in ['plan', 'organize', 'schedule']):
        tags.append('planning')
    
    # Default if no matches
    if not tags:
        tags.append('general')
    
    return tags[:3]  # Max 3 tags
```

**Implementation:**
```python
# opti/domains/suggestions/enrichment.py

class TaskEnrichmentService:
    async def extract_tags(self, title: str) -> list[str]:
        """Extract relevant tags from task title."""
        try:
            sys_prompt = (
                "You are a task tag extractor. Given a task title, extract 1-3 relevant tags. "
                "Return only a JSON object: {\"tags\": [\"tag1\", \"tag2\"]}. Rules: tags should be "
                "lowercase, single words or short phrases; common categories: work, personal, shopping, "
                "health, admin, communication, learning; preserve input language; no explanations."
            )
            usr_prompt = f"task_title: {title}\n\nExtract tags as JSON."
            
            response = await asyncio.wait_for(
                self.llm_service.generate_suggestions_raw(sys_prompt, usr_prompt),
                timeout=2.0
            )
            
            if not response:
                return self._fallback_tag_extraction(title)
            
            payload = json.loads(response)
            tags = payload.get("tags", [])
            
            if not isinstance(tags, list) or not tags:
                return self._fallback_tag_extraction(title)
            
            # Validate and clean tags
            clean_tags = []
            for tag in tags[:3]:  # Max 3 tags
                if isinstance(tag, str) and tag.strip():
                    clean_tags.append(tag.strip().lower())
            
            return clean_tags if clean_tags else self._fallback_tag_extraction(title)
            
        except (asyncio.TimeoutError, json.JSONDecodeError, Exception):
            return self._fallback_tag_extraction(title)
    
    def _fallback_tag_extraction(self, title: str) -> list[str]:
        """Deterministic fallback for tag extraction."""
        # Implementation as shown above
        ...
```

#### Related Task Detection (Optional for Stage 11)

**Scope Decision:** Defer to Stage 12 (smart placement).

**Rationale:**
- Related task detection is useful for attachment (Stage 13)
- Not critical for duration estimation or post-accept UX
- Adds complexity without immediate user value
- Can be added in Stage 12 when implementing smart placement

#### Duplicate Task Guard (Stage 11 Scope)

**Implementation:** Logging-only advisory check.

**Behavior:**
- Before materializing a task candidate, check for existing tasks with exact title match (case-insensitive)
- If match found, log a warning but proceed with materialization anyway
- No user-facing behavior: no blocking, no UI warning, no auto-reuse of existing task
- Real deduplication policy and user-facing duplicate handling deferred to Stage 12

**Rationale:**
- Stage 11 focuses on enrichment and UX, not deduplication logic
- Logging provides observability for future Stage 12 design decisions
- Keeps Stage 11 scope minimal and low-risk
- Stage 12 will add semantic deduplication with LLM-based comparison and user-facing warnings

---

### Part 3: Post-Accept UX Fix

#### Frontend Changes

**Remove Redirect:**
```vue
// opti-frontend/src/pages/SuggestionsPage.vue

async function acceptTaskCandidate(candidate: TaskCandidate) {
  try {
    isAccepting.value = true
    
    const result = await suggestionsStore.acceptTaskCandidate(candidate.id)
    
    // NEW: Show toast notification instead of redirect
    toast.success(
      t('suggestions.taskAccepted', { title: result.task.title }),
      {
        action: {
          label: t('suggestions.viewInCalendar'),
          onClick: () => router.push('/calendar')
        }
      }
    )
    
    // OLD: router.push('/calendar')
    // NEW: Stay on current page, list will auto-refresh
    
  } catch (error) {
    toast.error(t('suggestions.acceptFailed'))
  } finally {
    isAccepting.value = false
  }
}
```

**Toast Notification Component:**
```vue
// opti-frontend/src/components/common/Toast.vue

<template>
  <Transition name="toast">
    <div v-if="visible" :class="['toast', `toast-${type}`]">
      <div class="toast-content">
        <Icon :name="iconName" class="toast-icon" />
        <span class="toast-message">{{ message }}</span>
      </div>
      <div v-if="action" class="toast-action">
        <button @click="handleAction" class="toast-action-btn">
          {{ action.label }}
        </button>
      </div>
      <button @click="close" class="toast-close">
        <Icon name="x" />
      </button>
    </div>
  </Transition>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'

interface ToastAction {
  label: string
  onClick: () => void
}

interface Props {
  message: string
  type?: 'success' | 'error' | 'info' | 'warning'
  duration?: number
  action?: ToastAction
}

const props = withDefaults(defineProps<Props>(), {
  type: 'info',
  duration: 5000
})

const emit = defineEmits<{
  close: []
}>()

const visible = ref(true)

let timeout: number | null = null

onMounted(() => {
  if (props.duration > 0) {
    timeout = window.setTimeout(() => {
      close()
    }, props.duration)
  }
})

function close() {
  visible.value = false
  if (timeout) clearTimeout(timeout)
  setTimeout(() => emit('close'), 300) // Wait for transition
}

function handleAction() {
  props.action?.onClick()
  close()
}

const iconName = computed(() => {
  switch (props.type) {
    case 'success': return 'check-circle'
    case 'error': return 'x-circle'
    case 'warning': return 'alert-triangle'
    default: return 'info'
  }
})
</script>

<style scoped>
.toast {
  position: fixed;
  bottom: 24px;
  right: 24px;
  max-width: 400px;
  background: white;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  padding: 16px;
  display: flex;
  align-items: center;
  gap: 12px;
  z-index: 9999;
}

.toast-success { border-left: 4px solid #10b981; }
.toast-error { border-left: 4px solid #ef4444; }
.toast-warning { border-left: 4px solid #f59e0b; }
.toast-info { border-left: 4px solid #3b82f6; }

.toast-content {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
}

.toast-icon {
  width: 20px;
  height: 20px;
}

.toast-message {
  font-size: 14px;
  color: #1f2937;
}

.toast-action-btn {
  font-size: 14px;
  font-weight: 500;
  color: #3b82f6;
  background: none;
  border: none;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 4px;
}

.toast-action-btn:hover {
  background: #eff6ff;
}

.toast-close {
  background: none;
  border: none;
  cursor: pointer;
  padding: 4px;
  color: #6b7280;
}

.toast-close:hover {
  color: #1f2937;
}

.toast-enter-active,
.toast-leave-active {
  transition: all 0.3s ease;
}

.toast-enter-from {
  transform: translateX(100%);
  opacity: 0;
}

.toast-leave-to {
  transform: translateY(20px);
  opacity: 0;
}
</style>
```

**Toast Service:**
```typescript
// opti-frontend/src/composables/useToast.ts

import { ref, h, render } from 'vue'
import Toast from '@/components/common/Toast.vue'

interface ToastOptions {
  message: string
  type?: 'success' | 'error' | 'info' | 'warning'
  duration?: number
  action?: {
    label: string
    onClick: () => void
  }
}

const toasts = ref<Array<{ id: number; options: ToastOptions }>>([])
let nextId = 0

function show(options: ToastOptions) {
  const id = nextId++
  toasts.value.push({ id, options })
  
  // Create toast element
  const container = document.createElement('div')
  document.body.appendChild(container)
  
  const vnode = h(Toast, {
    ...options,
    onClose: () => {
      render(null, container)
      document.body.removeChild(container)
      toasts.value = toasts.value.filter(t => t.id !== id)
    }
  })
  
  render(vnode, container)
}

export function useToast() {
  return {
    success: (message: string, options?: Partial<ToastOptions>) =>
      show({ message, type: 'success', ...options }),
    error: (message: string, options?: Partial<ToastOptions>) =>
      show({ message, type: 'error', ...options }),
    info: (message: string, options?: Partial<ToastOptions>) =>
      show({ message, type: 'info', ...options }),
    warning: (message: string, options?: Partial<ToastOptions>) =>
      show({ message, type: 'warning', ...options }),
  }
}
```

**Localization:**
```typescript
// opti-frontend/src/lang/en.ts
export default {
  suggestions: {
    taskAccepted: 'Task created: {title}',
    viewInCalendar: 'View in Calendar',
    acceptFailed: 'Failed to accept suggestion',
  }
}

// opti-frontend/src/lang/ru.ts
export default {
  suggestions: {
    taskAccepted: 'Задача создана: {title}',
    viewInCalendar: 'Открыть в календаре',
    acceptFailed: 'Не удалось принять предложение',
  }
}
```

---

## Implementation Plan

### Phase 1: Backend (8-10 hours)

1. **Create TaskEnrichmentService** (3-4 hours)
   - `estimate_duration()` with LLM + fallback
   - `extract_tags()` with LLM + fallback
   - Unit tests for fallback logic
   - Integration tests for LLM path

2. **Update TaskCandidateService** (2-3 hours)
   - Add enrichment_service dependency
   - Call enrichment before task creation
   - Update tests

3. **Update API Response** (1 hour)
   - Include `estimated_duration_minutes` and `tags` in task response
   - Update serialization schemas

4. **Integration Tests** (2 hours)
   - End-to-end test: accept candidate → verify duration and tags
   - Test LLM timeout fallback
   - Test invalid LLM response fallback

### Phase 2: Frontend (4-6 hours)

1. **Create Toast Component** (2 hours)
   - Toast.vue component
   - useToast composable
   - Styling and animations

2. **Update SuggestionsPage** (1-2 hours)
   - Remove redirect after accept
   - Add toast notification
   - Add "View in Calendar" action

3. **Update Localization** (30 min)
   - Add toast messages in EN and RU

4. **Manual Testing** (1-2 hours)
   - Test accept flow with toast
   - Test "View in Calendar" action
   - Test toast auto-dismiss
   - Test multiple toasts

### Phase 3: QA (2-3 hours)

1. **Backend QA**
   - Verify duration estimation works
   - Verify tag extraction works
   - Verify fallback logic triggers correctly
   - Verify API response includes new fields

2. **Frontend QA**
   - Verify no redirect after accept
   - Verify toast appears with correct message
   - Verify "View in Calendar" action works
   - Verify toast auto-dismisses
   - Verify toast can be manually closed

3. **Integration QA**
   - End-to-end: accept suggestion → verify task has duration and tags
   - Test with LLM unavailable (fallback path)
   - Test with slow LLM (timeout path)

---

## Success Criteria

- [ ] Task candidates have `estimated_duration_minutes` after acceptance
- [ ] Task candidates have `tags` after acceptance
- [ ] Duration estimation completes in <3s or falls back to default
- [ ] Tag extraction completes in <2s or falls back to default
- [ ] Accepting suggestion stays on /suggestions page
- [ ] Toast notification shows created task title
- [ ] "View in Calendar" action navigates to /calendar
- [ ] Toast auto-dismisses after 5 seconds
- [ ] Toast can be manually closed
- [ ] Fallback logic works when LLM is unavailable
- [ ] At least 80% of tasks get meaningful tags (not just "general")

---

## Out of Scope

- Smart placement (Stage 12)
- Semantic deduplication (Stage 12)
- Related task detection (Stage 12)
- Task attachment (Stage 13)
- Whole-day planning (Stage 13)
- Calendar slot creation (Stage 12)
- Rentability check (Stage 12)

---

## Risks & Mitigations

**Risk:** LLM duration estimation is too slow  
**Mitigation:** 3s timeout, deterministic fallback

**Risk:** LLM tag extraction produces irrelevant tags  
**Mitigation:** Show tags in UI, allow editing (future enhancement)

**Risk:** Toast notifications are annoying  
**Mitigation:** Auto-dismiss after 5s, can be manually closed

**Risk:** Users miss the toast and don't know task was created  
**Mitigation:** Suggestions list updates to show accepted state

---

## Next Stage

After Stage 11 is complete, proceed to **Stage 12: Smart Placement & Semantic Deduplication**.

Stage 12 will build on Stage 11 by:
- Using `estimated_duration_minutes` for calendar slot creation
- Using `tags` for context-aware scheduling
- Adding semantic deduplication to prevent duplicate suggestions

---

**End of Design**
