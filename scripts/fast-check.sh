#!/usr/bin/env bash
# Fast deterministic local check for fdbase/.github (bash 3.2 compatible).
# Usage:
#   ./scripts/fast-check.sh         # fast gate (~4s): hygiene, YAML syntax, sync check, unit tests
#   ./scripts/fast-check.sh --all   # full local gate: adds bash -n, shellcheck, offline health audit, actionlint
set -euo pipefail

RUN_ALL=0
for arg in "$@"; do
  case "${arg}" in
    --all)
      RUN_ALL=1
      ;;
    -h|--help)
      echo "Usage: $0 [--all]"
      exit 0
      ;;
    *)
      echo "ERROR: unknown argument: ${arg}" >&2
      echo "Usage: $0 [--all]" >&2
      exit 2
      ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${REPO_ROOT}"

START_TS="$(date +%s)"

USE_UV_YAML=0
if python3 -c 'import yaml' >/dev/null 2>&1; then
  USE_UV_YAML=0
elif command -v uv >/dev/null 2>&1; then
  USE_UV_YAML=1
else
  echo "ERROR: PyYAML is required (install pyyaml for python3 or install uv)." >&2
  exit 1
fi

run_py_yaml() {
  if [ "${USE_UV_YAML}" = "1" ]; then
    PYTHONDONTWRITEBYTECODE=1 uv run --quiet --with pyyaml python3 "$@"
  else
    PYTHONDONTWRITEBYTECODE=1 python3 "$@"
  fi
}

echo "==> [1/4] Zero-secret & org hygiene gate (scripts/org_hygiene.py)"
run_py_yaml scripts/org_hygiene.py .

echo "==> [2/4] Workflow YAML syntax validation (.github/workflows/*.yml)"
run_py_yaml -c '
import glob, sys, yaml
files = sorted(glob.glob(".github/workflows/*.yml"))
if not files:
    sys.exit("ERROR: no workflow files found")
for path in files:
    with open(path, "r", encoding="utf-8") as fh:
        docs = list(yaml.safe_load_all(fh))
    if not docs or not isinstance(docs[0], dict):
        sys.exit(f"ERROR: invalid YAML mapping in {path}")
print(f"PASS: validated {len(files)} workflow YAML file(s)")
'

echo "==> [3/4] Workflow pattern parity & Approved Action SHA sync (scripts/sync_workflows.py --check)"
PYTHONDONTWRITEBYTECODE=1 python3 scripts/sync_workflows.py --check

echo "==> [4/4] Repo unit & workflow contract test suite (tests/)"
run_py_yaml -m unittest discover -s tests -v

if [ "${RUN_ALL}" = "1" ]; then
  echo "==> [all 1/3] Shell syntax & ShellCheck (scripts/fast-check.sh)"
  bash -n scripts/fast-check.sh
  if command -v shellcheck >/dev/null 2>&1; then
    shellcheck -S warning scripts/fast-check.sh
    echo "PASS: shellcheck scripts/fast-check.sh"
  else
    echo "SKIP: shellcheck not installed"
  fi

  echo "==> [all 2/3] Offline org health audit (scripts/org_health_audit.py --skip-network --json)"
  PYTHONDONTWRITEBYTECODE=1 python3 scripts/org_health_audit.py --skip-network --json >/dev/null
  echo "PASS: org_health_audit.py --skip-network"

  echo "==> [all 3/3] actionlint (optional local check)"
  if command -v actionlint >/dev/null 2>&1; then
    actionlint -color .github/workflows/*.yml
    echo "PASS: actionlint"
  else
    echo "SKIP: actionlint not installed locally (enforced in cloud CI)"
  fi
fi

END_TS="$(date +%s)"
ELAPSED=$((END_TS - START_TS))
echo "PASS: fast-check completed in ${ELAPSED}s (mode=$( [ "${RUN_ALL}" = "1" ] && echo "all" || echo "fast" ))"
