#!/usr/bin/env sh
set -eu

if ! command -v git >/dev/null 2>&1; then
  echo "backend-lint requires git to detect changed Python files" >&2
  exit 1
fi

if [ "$#" -gt 0 ]; then
  changed_files=$(printf '%s\n' "$@" | awk 'NF' | sort -u)
else
  changed_files=$( (
    git diff --name-only --diff-filter=ACMR HEAD -- '*.py' 2>/dev/null || true
    git diff --name-only --cached --diff-filter=ACMR -- '*.py' 2>/dev/null || true
    git ls-files --others --exclude-standard -- '*.py' 2>/dev/null || true
  ) | grep -E '^(opti|tests/unit|tests/integration)/.*\.py$' | sort -u || true )
fi

if [ -z "$changed_files" ]; then
  echo "No changed Python files in the automated backend lint scope (opti/, tests/unit/, tests/integration/)."
  echo "Repo-wide Ruff debt is still tracked separately; use 'make backend-lint-all' for the current baseline."
  exit 0
fi

echo "Linting backend Python files:"
printf '  %s\n' $changed_files

uv run ruff check $changed_files
