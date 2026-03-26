# Stage 5 Design: Automatic Daily Pipeline Scheduling

**Goal:** enable automatic scheduled execution of the existing daily pipeline with the smallest practical slice.

## Recommendation

### 1) Scheduling mechanism
**Use a user-level systemd timer** (`systemctl --user`), not OpenClaw cron.

### Why
- The current pipeline is already executable as a local Python CLI: `python -m opti.cli.orchestration_cli`.
- `openclaw cron` is Gateway-oriented and schedules agent/system-event jobs, not a plain repo-local Python command directly.
- Using OpenClaw cron here would require an extra indirection layer or new command surface just to reach the existing CLI.
- A **user systemd timer** is small, reliable, local-first, restart-friendly, and gives logs via `journalctl --user`.
- It avoids root/system-level setup if installed as a per-user unit.

### Why not classic cron
- Plain cron would work, but systemd timer is slightly better operationally for this project:
  - explicit working directory/environment;
  - cleaner logging;
  - better restart/missed-run behavior (`Persistent=true`);
  - clearer service/timer separation.

---

## 2) Default schedule
**Daily at 06:00 local time**.

For this environment, that means the host's local timezone (currently Europe/Moscow).

### Rationale
- Early enough that the daily review is ready before active work starts.
- Not so early that it runs at midnight while the previous day may still be in flux.
- Good default for a personal planning/review pipeline.

---

## 3) Configuration strategy
**Hardcoded for MVP.**

Stage 5 should ship with one default timer schedule baked into the timer unit.

### Why hardcoded now
- The goal is automation, not schedule productization.
- Settings-backed schedule editing would require:
  - new settings keys;
  - validation rules for schedule format;
  - wiring settings changes to timer regeneration/reload;
  - likely UI controls.
- That is useful, but it is the next slice, not the smallest one.

### Practical MVP shape
- Timer file contains the default schedule.
- If Sergey wants a different time before Stage 6, he can edit the timer unit manually.

---

## 4) Failure notifications
**Silent execution is acceptable for Stage 5.**

### Stage 5 should include
- systemd/journal logs for the scheduled service;
- existing orchestration run persistence in `orchestration_runs` / `orchestration_steps` / `orchestration_step_attempts`;
- non-zero exit on failure from the wrapper/service command.

### Stage 5 should not include
- chat/push/email notifications;
- alert routing;
- retries beyond existing orchestration behavior.

### Why
- Notifications are a separate product/ops slice.
- For MVP, the important thing is: the job runs automatically and failures are inspectable.
- Adding notifications now expands scope into delivery channels and user preferences.

---

## 5) UI last-run indicator
**Defer to Stage 6.**

### Why
- Stage 5 should stay backend/ops-only.
- A UI status indicator needs an API/status contract and frontend work.
- The backend already records run state, so the data foundation exists and can be exposed later.

---

## Files / services likely to change

### New files
- `scripts/run_daily_orchestration.sh`
  - thin wrapper that:
    - sets working directory;
    - activates `.venv` if needed;
    - runs the existing CLI;
    - exits non-zero on failure.
- `deploy/systemd/opti-daily-orchestration.service`
- `deploy/systemd/opti-daily-orchestration.timer`

### Likely docs changes
- `README.md` or a small scheduling doc section explaining:
  - how to install the user units;
  - how to enable/start the timer;
  - how to inspect logs;
  - how to run once manually.

### Code changes
- Ideally **no orchestration domain changes**.
- Possibly no CLI changes either, if the existing CLI entrypoint is already sufficient.

---

## Suggested unit shape

### Service
Runs the wrapper script once.

### Timer
- `OnCalendar=*-*-* 06:00:00`
- `Persistent=true`

`Persistent=true` is important: if the machine was off at 06:00, systemd can run the missed job on next user session/start, which is useful for a personal machine.

---

## Explicitly out of scope for Stage 5
- OpenClaw cron integration
- settings-based schedule editing
- UI controls for schedule management
- last-run UI/status badge
- failure notifications
- retry policy / backoff policy
- orchestration history page
- manual trigger button in UI
- multi-schedule support
- morning/evening split schedules

---

## Concise answers to the 5 questions

1. **Scheduling mechanism:** user-level **systemd timer**.
2. **Default schedule:** **daily at 06:00 local time**.
3. **Configurable or hardcoded:** **hardcoded for MVP**.
4. **Failure notifications:** **silent execution is acceptable** for Stage 5; logs + persisted run records are enough.
5. **Last-run UI indicator:** **defer to Stage 6**.

---

## Bottom line
Stage 5 should be a **small ops slice**, not a product/settings slice:
- keep the existing manual CLI as the execution path;
- add a thin wrapper;
- install a user-level systemd service + timer;
- rely on logs and persisted orchestration tables for observability.

That gets automatic daily execution with minimal new complexity.