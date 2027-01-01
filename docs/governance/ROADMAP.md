# EAODS v3 Roadmap

## Completed framework lines

- v17.0 Domain 03 Cyber Defense and Digital Resilience
- v17.1 Domain 03 Reference Architecture and Implementation Blueprint
- v17.2 Domain 03 Operations Manual and Executive Playbook

## Active line

### v17.3 Reference Implementation and Platform Engineering

- [x] Volumes 1–8 drafted
- [x] Volume 9 — Infrastructure Resilience, High Availability, and Disaster Recovery
- [x] Volume 10 — Enterprise Platform Operations Center, SRE, and Operational Engineering
- [x] Volume 11 — Enterprise Reference Control Catalog, Engineering Standards, and Architecture Compliance

## Platform evolution

- [x] Define EAODS as an Enterprise Reference Operating Model
- [x] Establish Govern, Design, Operate, and Build as the four enduring pillars
- [x] Establish canonical terminology and object identifiers
- [x] Create the security and governance control catalog
- [x] Create the threat-model library
- [x] Create the operational runbook library
- [x] Create the architecture pattern library
- [x] Implement cross-artifact traceability
- [x] Introduce machine-readable knowledge-graph metadata
- [x] Add reference implementations

## Repository maturity

- [x] Governance baseline
- [x] Documentation portal
- [x] Documentation CI
- [x] CODEOWNERS
- [x] Dependabot
- [x] Issue templates
- [x] Release workflow
- [x] GitHub Pages activation
- [x] Branch protection (required `validate` check, strict, admin-enforced)
- [x] Historical migration-control baseline (Unified Historical Corpus registered under docs/history/)
- [x] Agent operating manual (AGENTS.md / CLAUDE.md) governing autonomous AI work
- [x] Full historical migration — all 18 corpus exceptions closed (2026-08-03); v17.3 Volumes 1–12 published in `docs/frameworks/EAODS-v17.3/`; historical corpora and band transmissions registered under `history/` with accepted reconstructions

## THR-0004 governance and remediation

- [ ] Record Enterprise Cyber Command review and Security Architecture Review Board / Program Owner disposition for Proposed THR-0004 and its coverage baseline (PR #85).
- [x] F-1 DNS lifecycle — design and registration increment ([issue #86](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/issues/86), closed 2026-11-15). Design registered as PAT-0005 (Proposed); implementing control registered as EAODS-CTRL-000185 DNS Record Lifecycle Integrity (Proposed), with its evidence requirement and validation criteria V1–V7; read-only reconciliation tooling added at `tools/dns_reconcile/`.
- [ ] F-1 DNS lifecycle — validation and closure. Finding F-1 remains Open / Unmitigated: issue #86 was closed with its validation-evidence and closure-record acceptance criteria unmet, and no open issue currently tracks them. Outstanding: control and pattern review, operational deployment against enterprise zones, retained validation evidence, and a recorded closure decision.
- [x] F-2 third-party exposure inventory — design and registration increment ([issue #87](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/issues/87), closed 2026-11-15). Control registered as EAODS-CTRL-000186 Third-Party Exposure Inventory (Proposed), with supplier obligations, authorization-bounded discovery, its evidence requirement and validation criteria V1–V10; read-only reconciliation tooling added at `tools/thirdparty_reconcile/`.
- [ ] F-2 third-party exposure inventory — validation and closure. Finding F-2 remains Open / Unmitigated: issue #87 was closed with its validation-evidence and closure-record acceptance criteria unmet, and no open issue currently tracks them. Outstanding: control review, the supplier scope baseline and per-supplier parameters, contractual adoption, operational deployment against real supplier declarations and enterprise-side discovery, retained validation evidence, and a recorded closure decision.

Implementation assignees and target dates remain pending Enterprise Cyber Command triage. Closing a tracking issue or passing documentation validation does not close a finding; F-1 and F-2 close only on retained validation evidence and a recorded human decision.
