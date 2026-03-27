# Documentation Index

**Last Updated:** 2026-03-27  
**Purpose:** Central index for all Opti documentation

This file provides a structured index of all documentation in the repository.

---

## Quick Start

New to Opti? Start here:

1. `../README.md` — project overview and setup
2. `DEVELOPMENT_WORKFLOW.md` — development rules and workflow
3. `PHASE9_DAILY_ORCHESTRATION.md` — daily orchestration feature overview

---

## Architecture Documentation

### Core Architecture

- `ARCHITECTURE.md` — overall system architecture
- `DOMAIN_STRUCTURE.md` — domain module organization
- `API_DESIGN.md` — API design principles

### Feature Architecture

- **Stage 11 status:**
  - `STAGE11_PASS1_STATUS.md` — truthful status for the bounded operator foundation and `/operator` Web Operator Inbox MVP
  - `STAGE11_PASS2_STATUS.md` — canonical PASS 2 cleanup/status note for the active Apple surface boundary
  - `STAGE11_PASS3_STATUS.md` — canonical PASS 3 completion/status note for Apple Calendar projection semantics
  - `STAGE11_PASS4_STATUS.md` — canonical PASS 4 completion/status note for Calendar View MVP, including single-day inspection-first surface, overlap semantics, and source/read-only truthfulness

- **Stage 9 Observability:**
  - `STAGE9_OBSERVABILITY_ARCHITECTURE.md` — orchestration observability architecture
  - `STAGE9_OBSERVABILITY_API.md` — orchestration observability API reference

- **Unified Error Storage:**
  - `UNIFIED_ERROR_STORAGE_ARCHITECTURE.md` — error storage architecture and correlation flow
  - `ERROR_STORAGE_API.md` — error storage API reference
  - `ERROR_STORAGE_IMPLEMENTATION.md` — implementation details and operational notes

- **Daily Orchestration:**
  - `PHASE9_DAILY_ORCHESTRATION.md` — orchestration feature overview
  - `ORCHESTRATION_DESIGN.md` — orchestration system design

---

## API Documentation

### Endpoint References

- `STAGE9_OBSERVABILITY_API.md` — orchestration observability endpoints
- `ERROR_STORAGE_API.md` — unified error storage endpoints
- `API_DESIGN.md` — general API design patterns

### Integration Guides

- `FRONTEND_INTEGRATION.md` — frontend integration patterns
- `API_CLIENT_PATTERNS.md` — API client best practices

---

## Implementation Documentation

### Stage 9: Orchestration Observability

- `STAGE9_OBSERVABILITY_DESIGN.md` — original design document
- `STAGE9_OBSERVABILITY_ARCHITECTURE.md` — implemented architecture
- `STAGE9_OBSERVABILITY_API.md` — API reference
- `STAGE9_IMPLEMENTATION_SUMMARY.md` — implementation summary
- `STAGE9_FIXES_SUMMARY.md` — critical fixes applied
- `STAGE9_QA_REPORT.md` — QA verification report

### Unified Error Storage

- `ERROR_STORAGE_IMPLEMENTATION.md` — implementation summary
- `UNIFIED_ERROR_STORAGE_ARCHITECTURE.md` — architecture document
- `ERROR_STORAGE_API.md` — API reference
- `UNIFIED_ERROR_STORAGE_QA_VERIFICATION_REPORT.md` — QA verification report
- `QA_UNIFIED_ERROR_STORAGE_VERIFICATION.md` — runtime verification checklist
- `ERROR_DETECTION_CRON.md` — automated error analysis

### Daily Orchestration

- `PHASE9_DAILY_ORCHESTRATION.md` — feature overview
- `ORCHESTRATION_DESIGN.md` — system design
- `ORCHESTRATION_STEP_REGISTRY.md` — step implementation guide

---

## Quality Assurance Documentation

### QA Reports

- `STAGE9_QA_REPORT.md` — Stage 9 observability QA verification
- `UNIFIED_ERROR_STORAGE_QA_VERIFICATION_REPORT.md` — unified error storage QA
- `QA_UNIFIED_ERROR_STORAGE_VERIFICATION.md` — runtime verification checklist

### Testing Guides

- `TESTING_STRATEGY.md` — testing approach and patterns
- `INTEGRATION_TESTING.md` — integration test guidelines

---

## Operational Documentation

### Deployment and Operations

- `DEPLOYMENT.md` — deployment procedures
- `OPERATIONS.md` — operational runbooks
- `ERROR_DETECTION_CRON.md` — automated error analysis setup

### Database

- `DATABASE_SCHEMA.md` — database schema documentation
- `MIGRATIONS.md` — migration strategy and guidelines

---

## Development Documentation

### Workflow and Standards

- `DEVELOPMENT_WORKFLOW.md` — mandatory development workflow
- `CODE_STYLE.md` — code style guidelines
- `GIT_WORKFLOW.md` — git commit and branch conventions

### Domain Guides

- `DOMAIN_STRUCTURE.md` — domain module organization
- `ORCHESTRATION_STEP_REGISTRY.md` — orchestration step development

---

## Historical Documentation

### Design Documents

- `STAGE9_OBSERVABILITY_DESIGN.md` — Stage 9 original design
- `ORCHESTRATION_DESIGN.md` — orchestration system design
- `RESET_BLUEPRINT.md` — Stage 0 reset plan (if applicable)

### Implementation Summaries

- `STAGE9_IMPLEMENTATION_SUMMARY.md` — Stage 9 implementation details
- `STAGE9_FIXES_SUMMARY.md` — Stage 9 critical fixes
- `ERROR_STORAGE_IMPLEMENTATION.md` — error storage implementation

---

## Documentation by Audience

### For New Developers

Start with:
1. `../README.md`
2. `DEVELOPMENT_WORKFLOW.md`
3. `ARCHITECTURE.md`
4. `DOMAIN_STRUCTURE.md`

### For Frontend Developers

Focus on:
1. `FRONTEND_INTEGRATION.md`
2. `API_CLIENT_PATTERNS.md`
3. `ERROR_STORAGE_API.md`
4. `STAGE9_OBSERVABILITY_API.md`

### For Backend Developers

Focus on:
1. `ARCHITECTURE.md`
2. `DOMAIN_STRUCTURE.md`
3. `API_DESIGN.md`
4. `DATABASE_SCHEMA.md`
5. `ORCHESTRATION_STEP_REGISTRY.md`

### For QA Engineers

Focus on:
1. `TESTING_STRATEGY.md`
2. `STAGE9_QA_REPORT.md`
3. `UNIFIED_ERROR_STORAGE_QA_VERIFICATION_REPORT.md`
4. `QA_UNIFIED_ERROR_STORAGE_VERIFICATION.md`

### For Operators

Focus on:
1. `DEPLOYMENT.md`
2. `OPERATIONS.md`
3. `ERROR_DETECTION_CRON.md`
4. `PHASE9_DAILY_ORCHESTRATION.md`
5. `STAGE11_PASS1_STATUS.md`
6. `STAGE11_PASS2_STATUS.md`
7. `STAGE11_PASS3_STATUS.md`
8. `STAGE11_PASS4_STATUS.md`
9. `apple_sync_setup.md` (calendar-only active Apple sync surface)
10. `apple_sync_troubleshooting.md` (calendar-only active Apple sync diagnostics)

---

## Documentation Status

### Complete and Current

- ✅ `STAGE9_OBSERVABILITY_ARCHITECTURE.md`
- ✅ `STAGE9_OBSERVABILITY_API.md`
- ✅ `UNIFIED_ERROR_STORAGE_ARCHITECTURE.md`
- ✅ `ERROR_STORAGE_API.md`
- ✅ `STAGE9_QA_REPORT.md`
- ✅ `UNIFIED_ERROR_STORAGE_QA_VERIFICATION_REPORT.md`
- ✅ `ERROR_STORAGE_IMPLEMENTATION.md`
- ✅ `PHASE9_DAILY_ORCHESTRATION.md`
- ✅ `STAGE11_PASS4_STATUS.md`

### Needs Update

Documents that may need updates based on recent changes:
- `ARCHITECTURE.md` — may need Stage 9 and error storage sections
- `DATABASE_SCHEMA.md` — should include error_events table
- `API_DESIGN.md` — may need observability patterns

### Planned

Documents planned but not yet created:
- `FRONTEND_INTEGRATION.md`
- `API_CLIENT_PATTERNS.md`
- `TESTING_STRATEGY.md`
- `INTEGRATION_TESTING.md`
- `CODE_STYLE.md`
- `GIT_WORKFLOW.md`

---

## Documentation Conventions

### File Naming

- Use `SCREAMING_SNAKE_CASE.md` for top-level docs
- Use descriptive names that indicate content
- Prefix with feature/stage name when applicable

### Document Structure

All documentation should include:
- Title and last updated date
- Status indicator (draft, complete, deprecated)
- Purpose/overview section
- Clear section hierarchy
- Related documents section

### Status Indicators

- ✅ Complete and current
- ⚠️ Needs update
- 📝 Draft
- 🗄️ Historical/archived
- ❌ Deprecated

---

## Contributing to Documentation

### When to Update Documentation

Update documentation when:
- implementing new features
- changing existing behavior
- fixing bugs that affect documented behavior
- adding new APIs or endpoints
- changing architecture or design patterns

### Documentation Review

All documentation changes should:
- be reviewed for accuracy
- be checked for consistency with code
- include update date
- link to related documents
- follow documentation conventions

---

## Related Files

- `../README.md` — project README
- `../AGENTS.md` — team operating model
- `../SOUL.md` — agent identity and posture
- `../USER.md` — user context
- `../TOOLS.md` — local tooling notes
