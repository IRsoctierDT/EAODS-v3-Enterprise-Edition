#!/usr/bin/env bash
# Dependency vulnerability audit for the repository's hash-locked Python
# toolchains. This is the same check as the non-required `Dependency Audit`
# workflow (.github/workflows/dependency-audit.yml). Run from the repository
# root:
#
#   scripts/run_dependency_audit.sh [pypi|osv]    # default: pypi
#
# Needs pip-audit installed from requirements-audit.txt (set PIP_AUDIT to its
# path when it is not on PATH) and network access to the chosen advisory
# service. Exits non-zero on any known vulnerability, on any dependency that
# cannot be audited (--strict), on any requirement without a hash, or when the
# advisory service cannot be reached.
#
# Run both services: they complement each other. OSV also carries GitHub
# advisories that the PyPI feed can miss, but with --vulnerability-service osv
# pip-audit checks only that hashes are present, not that they are valid. Only
# the pypi run validates hashes against PyPI, so never drop it in favour of osv.
#
# Each lock file is a separate environment (they may pin the same package at
# different versions), so each is audited on its own. Every lock file is
# audited even after a failure, so one run reports all findings.
#
# Only the live lock files below are audited. The manifests under
# history/original-sources/ are frozen archival corpus evidence: they are
# never installed and must not be modified (AGENTS.md sections 2 and 6).
set -euo pipefail

SERVICE="${1:-pypi}"
case "$SERVICE" in
  pypi | osv) ;;
  *)
    echo "usage: $0 [pypi|osv]" >&2
    exit 2
    ;;
esac

PIP_AUDIT="${PIP_AUDIT:-pip-audit}"

LOCK_FILES=(
  requirements-docs.txt
  requirements-audit.txt
)

# Accepted-risk exceptions. Add an advisory ID only after a human risk
# decision has been recorded, and cite that decision on the same line: who
# accepted the risk, when, where it is recorded, and when it is reviewed, e.g.
#   GHSA-xxxx-xxxx-xxxx  # accepted by <owner> <date> in PR #<n>; review <date>
# Never add an entry to turn an unreviewed failure green.
IGNORE_VULNS=()

for lock_file in "${LOCK_FILES[@]}"; do
  if [[ ! -f "$lock_file" ]]; then
    echo "Lock file not found: $lock_file (run from the repository root)." >&2
    exit 2
  fi
done

args=(
  --vulnerability-service "$SERVICE"
  --disable-pip
  --require-hashes
  --strict
  --aliases on
  --progress-spinner off
)
for vuln_id in ${IGNORE_VULNS[@]+"${IGNORE_VULNS[@]}"}; do
  args+=(--ignore-vuln "$vuln_id")
done

failed=()
for lock_file in "${LOCK_FILES[@]}"; do
  echo "==> Auditing $lock_file (service: $SERVICE)"
  if ! "$PIP_AUDIT" "${args[@]}" --requirement "$lock_file"; then
    failed+=("$lock_file")
  fi
done

if ((${#failed[@]} > 0)); then
  echo "Dependency audit FAILED (service: $SERVICE): ${failed[*]}" >&2
  exit 1
fi
echo "Dependency audit passed (service: $SERVICE)."
