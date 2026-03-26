#!/usr/bin/env bash
# Daily orchestration wrapper for systemd timer execution
# Runs the daily pipeline with proper environment and error handling

set -euo pipefail

# Configuration
OPTI_ROOT="/home/claw/.openclaw/workspace/opti"
VENV_PATH="${OPTI_ROOT}/.venv"
LOG_DIR="${OPTI_ROOT}/logs"
LOG_FILE="${LOG_DIR}/daily-orchestration-$(date +%Y%m%d).log"

# Ensure log directory exists
mkdir -p "${LOG_DIR}"

# Log execution start
echo "[$(date -Iseconds)] Starting daily orchestration" >> "${LOG_FILE}"

# Activate virtual environment
if [[ ! -f "${VENV_PATH}/bin/activate" ]]; then
    echo "[$(date -Iseconds)] ERROR: Virtual environment not found at ${VENV_PATH}" >> "${LOG_FILE}"
    exit 1
fi

source "${VENV_PATH}/bin/activate"

# Change to opti directory
cd "${OPTI_ROOT}"

# Run orchestration CLI
if python3 -m opti.cli.orchestration_cli >> "${LOG_FILE}" 2>&1; then
    EXIT_CODE=0
else
    EXIT_CODE=$?
fi

# Log completion
if [[ ${EXIT_CODE} -eq 0 ]]; then
    echo "[$(date -Iseconds)] Daily orchestration completed successfully" >> "${LOG_FILE}"
else
    echo "[$(date -Iseconds)] Daily orchestration failed with exit code ${EXIT_CODE}" >> "${LOG_FILE}"
fi

exit ${EXIT_CODE}
