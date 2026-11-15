# Contributing to EAODS

## Feedback and problems

Report problems and propose enhancements through
[GitHub issues](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/issues).
Report vulnerabilities privately per [SECURITY.md](SECURITY.md) — never in a
public issue.

## Branches

Use short-lived branches:

- `docs/<topic>`
- `feature/<capability>`
- `fix/<issue>`
- `chore/<maintenance>`

## Pull requests

Pull requests must explain business and architecture impact, identify affected
EAODS volumes, pass documentation validation, preserve YAML front matter, and
exclude secrets.

## Commit convention

Use Conventional Commits (`docs:`, `feat:`, `fix:`, `chore:`), scoped where
useful, e.g. `docs(history): …`, `docs(governance): …`.

## Quality gates

Every change must pass the automated quality gates locally before the pull
request is opened, and again in CI as the required `validate` status check:

```bash
./scripts/run_checks.sh
```

The runner executes the same gates as CI:

- `mkdocs build --strict` — full portal build with every warning treated as an
  error
- `scripts/validate_front_matter.py` — required front-matter fields on
  framework volumes
- `scripts/validate_traceability.py` — identifier and knowledge-graph
  traceability against the STD-0001 and STD-0002 registries
- `scripts/validate_links.py` — internal link and navigation resolution
- `scripts/validate_controls.py` — Engineering Control Register entries
  against the Volume 11 control schema
- the unit tests of the reconciliation tools under `tools/dns_reconcile/` and
  `tools/thirdparty_reconcile/`
- the prohibited secret-like file check

## Dependency audit

A separate `Dependency Audit` workflow audits the hash-locked Python
toolchains (`requirements-docs.txt` and `requirements-audit.txt`) with
`pip-audit` against both the PyPI and OSV advisory databases. It runs when
those files change and weekly, and it fails on any known vulnerability, on any
dependency it cannot audit, and when an advisory service is unreachable. It is
not a required status check. Making it one changes branch protection and needs
human approval (AGENTS.md section 6).

Run it locally with Python 3.12 in its own virtual environment. Never install
it into the `.venv` used for the documentation build, because the two lock
files pin some shared packages at different versions:

```bash
python3.12 -m venv .venv-audit
.venv-audit/bin/pip install --require-hashes -r requirements-audit.txt
PIP_AUDIT=.venv-audit/bin/pip-audit ./scripts/run_dependency_audit.sh pypi
PIP_AUDIT=.venv-audit/bin/pip-audit ./scripts/run_dependency_audit.sh osv
```

An advisory may be excepted only after a human risk decision has been
recorded. Add its ID to `IGNORE_VULNS` in `scripts/run_dependency_audit.sh`
with that decision cited on the same line. Never add an exception to make an
unreviewed failure pass.

## Extending the validators

When a change introduces new document types, identifiers, or structural rules,
extend the CI validators under `scripts/` to cover them in the same pull
request. New identifier prefixes must be registered in
`standards/vocabulary/` (STD-0001) before use.
