# Stage 5: Scheduling Automation Implementation

## Summary

Stage 5 adds user-level scheduling for the daily orchestration pipeline using systemd. The daily pipeline now runs automatically at **06:00 local time** via a persistent timer, with execution delegated to a shell wrapper script that prepares the runtime environment and writes execution logs.

This stage ships the minimum automation needed for hands-off daily runs. It does **not** yet provide first-class UI visibility into timer state or execution health.

---

## Implemented Components

### 1. systemd service unit

File: `deploy/systemd/opti-daily-orchestration.service`

The service is a `Type=oneshot` user service that:
- runs from the Opti project directory;
- sets `PYTHONPATH` to the project root;
- delegates execution to `scripts/run_daily_orchestration.sh`;
- writes stdout/stderr to the user journal.

This keeps scheduling concerns in systemd while leaving application startup details in a script that can evolve independently.

### 2. systemd timer unit

File: `deploy/systemd/opti-daily-orchestration.timer`

The timer is configured with:
- `OnCalendar=*-*-* 06:00:00`
- `Persistent=true`
- `Unit=opti-daily-orchestration.service`

#### Default schedule

The default run time is **06:00 local time**.

This is intentionally simple: one daily execution anchored to the machine user's local systemd calendar rather than introducing application-level scheduling logic.

#### Persistent catch-up behavior

`Persistent=true` means missed runs are not silently dropped. If the machine is off or the user session is unavailable at the scheduled time, systemd will trigger the service on the next opportunity after the timer becomes active again.

That behavior is appropriate for an MVP daily orchestration flow because the pipeline is designed to be resumable/idempotent at the application layer.

### 3. shell wrapper script

File: `scripts/run_daily_orchestration.sh`

The wrapper script exists to provide a stable execution boundary between systemd and the Python CLI.

Its responsibilities are:
- define the Opti root, virtual environment path, and log file location;
- ensure the log directory exists;
- fail early if the virtual environment is missing;
- activate the virtual environment;
- run `python3 -m opti.cli.orchestration_cli` from the correct working directory;
- append structured timestamped entries to a daily log file;
- preserve the underlying CLI exit code for systemd.

This avoids overloading the systemd unit with shell/env setup and makes manual debugging easier.

---

## Logging and Operational Surface

Current execution output is available in two places:
- **systemd journal** for the user service;
- daily file logs under `logs/daily-orchestration-YYYYMMDD.log`.

This is enough for manual inspection and debugging, but it is not a complete observability surface.

---

## Known MVP Debt

### Observability remains incomplete

Stage 5 intentionally stops at reliable scheduling automation.

What is still missing:
- UI-visible timer status;
- UI-visible last run / next run state;
- easier step/run inspection from the product surface;
- stronger operator-facing health and failure visibility.

This is an accepted MVP debt, not an overlooked requirement. The current implementation is operationally usable, but status remains too hidden in systemd/journal/log files.

## Next stage

The next priority is **Stage 6: UI status / orchestration visibility**.

That stage should expose scheduling and execution state in the product UI so the system is not operationally opaque to the user.

---

## Outcome

Stage 5 is complete when:
- the user-level timer schedules the orchestration service for **06:00 local time**;
- missed runs are caught up via `Persistent=true`;
- execution is routed through a dedicated wrapper script;
- operators can inspect output through journal and file logs;
- richer observability is explicitly deferred to Stage 6.
