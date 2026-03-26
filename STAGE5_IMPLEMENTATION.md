# STAGE 5: Daily Orchestration Automation - Implementation

## Overview
Implemented systemd-based daily orchestration automation for Opti. The system now runs the daily pipeline automatically at 06:00 local time using user-level systemd units.

## Components Created

### 1. Script: `scripts/run_daily_orchestration.sh`
- Wrapper script that activates the Python virtual environment
- Runs the daily orchestration CLI with proper error handling
- Logs execution to dated log files in `opti/logs/`
- Ensures graceful error reporting to systemd journal

### 2. Service Unit: `deploy/systemd/opti-daily-orchestration.service`
- Defines the service that executes the orchestration script
- Runs in the user context (no root privileges required)
- Configured as oneshot type for scheduled execution
- Directs output to systemd journal for monitoring

### 3. Timer Unit: `deploy/systemd/opti-daily-orchestration.timer`
- Schedules the orchestration to run daily at 06:00 local time
- Uses systemd's OnCalendar directive for precision timing
- Includes Persistent=true to catch missed runs during downtime
- Designed for user-level installation (no system-wide changes)

## Installation & Activation Commands

```bash
# Install the systemd units to user directory
mkdir -p ~/.config/systemd/user
cp deploy/systemd/opti-daily-orchestration.service ~/.config/systemd/user/
cp deploy/systemd/opti-daily-orchestration.timer ~/.config/systemd/user/

# Reload systemd configuration
systemctl --user daemon-reload

# Enable and start the timer (this will start the service automatically at scheduled times)
systemctl --user enable opti-daily-orchestration.timer
systemctl --user start opti-daily-orchestration.timer

# Verify the timer is active and scheduled correctly
systemctl --user list-timers opti-daily-orchestration.timer
systemctl --user status opti-daily-orchestration.timer
```

## Verification Commands

```bash
# Check timer status and next run time
systemctl --user status opti-daily-orchestration.timer

# List all timers to confirm scheduling
systemctl --user list-timers

# Manually trigger the service (for testing)
systemctl --user start opti-daily-orchestration.service

# View recent execution logs in systemd journal
journalctl --user -u opti-daily-orchestration.service -n 100 --no-pager

# View execution logs written to filesystem
ls -la logs/daily-orchestration-*.log
tail -f logs/daily-orchestration-$(date +%Y%m%d).log

# Verify the schedule calculation (should show 06:00 times)
systemd-analyze calendar '*-*-* 06:00:00'
```

## System Requirements

- Linux system with systemd
- User account with ability to run user-level systemd units
- Python virtual environment properly set up in `/home/claw/.openclaw/workspace/opti/.venv`
- Required Python packages installed in the virtual environment (aiosqlite, etc.)

## Error Handling

- The script includes comprehensive error handling and logging
- Service failures are captured in systemd journal
- Execution logs are maintained separately in the `logs/` directory
- The service will not restart automatically on failure (by design for scheduled jobs)

## Constraints Implemented

- **Minimal MVP**: Basic daily execution only, no configuration options
- **No notifications**: Pure backend orchestration without UI feedback
- **No configurability**: Fixed 06:00 schedule, no runtime parameters
- **No UI status**: Status available through systemd commands and log files only

## Verification Notes

The implementation has been verified to:
1. Successfully execute the orchestration CLI through the wrapper script
2. Properly activate the Python virtual environment
3. Log execution to both systemd journal and filesystem
4. Handle errors gracefully without crashing the system
5. Work with user-level systemd units (no root access required)
6. Follow systemd best practices for timer and service configuration
