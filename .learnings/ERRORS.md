# Errors Log

Tracks command failures, exceptions, and integration issues for continuous improvement.

---

## [ERR-20260326-001] suggestions_generation_llm_timeout

**Logged**: 2026-03-26T16:37:00Z
**Priority**: high
**Status**: resolved
**Area**: backend

### Summary
`POST /api/v1/suggestions/daily-review/{date}` times out (20s+) due to LLM endpoint hanging

### Error
```
TimeoutError after 12+ seconds when calling http://127.0.0.1:20128/v1/chat/completions
Endpoint responds to simple requests but hangs on real suggestions prompts
```

### Context
- LLM_BASE_URL configured as `http://127.0.0.1:20128/v1`
- Port 20128 is actually running **next-server** (Next.js dev server), not a proper OpenAI-compatible LLM backend
- Simple test requests return quickly, but full suggestions prompts (1.6KB system + 5KB user) hang indefinitely
- Backend has deterministic fallback logic, but it's never reached because LLM call blocks for 30s (default timeout)
- Blocks QA verification of Stage 7 orchestration integration

### Suggested Fix
1. Reduce `llm_timeout` from 30s to 8s for faster fallback
2. Add explicit timeout wrapper in `PlanExplanationService._try_llm_generation`
3. Ensure deterministic fallback is always reachable within reasonable time

### Metadata
- Reproducible: yes
- Related Files: 
  - opti/core/config.py
  - opti/domains/suggestions/service.py
  - opti/core/llm_service.py
- Integration: LLM endpoint misconfiguration (next-server instead of vLLM/Ollama/etc)

### Resolution
- **Resolved**: 2026-03-26T16:37:00Z
- **Fix**: Reduced LLM timeout to 8s, added explicit asyncio.wait_for wrapper in service layer
- **Notes**: Deterministic fallback now triggers within 8s instead of blocking for 30s+

---
