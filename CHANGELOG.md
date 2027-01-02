# Changelog

## [Unreleased]

## [1.1.0] - 2027-01-01

First feature release after general availability. It adds the first
discovery-anchored threat model (THR-0004), the Engineering Control Register
with two Proposed controls, a DNS lifecycle pattern and two read-only
reconciliation tools, and it hardens the repository's CI and supply chain.
THR-0004 is Proposed and its findings F-1 and F-2 remain Open / Unmitigated;
see the v1.1.0 release-readiness record (EAODS-GOV-REL-002) for the open
findings and limitations.

### Fixed

- Preserved historical source
  `history/original-sources/EAODS-v3-repository-upgrade/requirements-docs.txt`
  restored to its original bytes from tag `v1.0.0`. A Dependabot security
  update (PR #76, 2026-09-08) had changed a version pin in it, so it no
  longer matched its registered SHA-256. A new validator,
  `scripts/validate_preserved_sources.py`, runs in the `validate` job and
  `scripts/run_checks.sh` and fails on any registered preserved file that is
  modified or unexpectedly missing. All 576 tracked preserved files match.
- Dependabot now updates every `github/codeql-action/*` step in one grouped
  pull request. Separate pull requests for `init` and `analyze` cannot pass:
  CodeQL rejects a workflow whose steps run different action versions.
- `.github/dependabot.yml` restored to its configuration from before
  2026-12-09 (monthly version updates for `pip` and `github-actions`, five
  open pull requests each). The file had been left empty, which is not a
  valid Dependabot configuration, so the SHA-pinned actions and hash-pinned
  Python requirements were receiving no automated update pull requests.
- `.github/workflows/codeql1.yml` ("CodeQL Advanced", added in PR #108) is
  now the repository's CodeQL configuration and is hardened to match the
  other workflows: actions pinned by commit SHA, a read-only default token,
  checkout without persisted credentials, the `security-and-quality` query
  suite, and `history/original-sources` excluded from analysis. Its jobs
  failed on every pull request because CodeQL default setup was also
  enabled and GitHub rejects advanced-configuration uploads in that state;
  default setup must be turned off in repository settings for this workflow
  to upload.

### Removed

- `.github/workflows/codeql.yml`, the superseded CodeQL workflow. It was
  manually disabled and configured never to upload results;
  `.github/workflows/codeql1.yml` is the repository's CodeQL configuration.

### Changed

- OpenSSF Best Practices self-assessment: the four CodeQL evidence links
  and the weekly schedule now refer to `.github/workflows/codeql1.yml`, the
  active CodeQL configuration since PR #109, instead of the disabled
  `codeql.yml`. References only; the criteria were not re-audited. The
  approved v1.0.0 release-readiness record is unchanged, because it
  describes the repository as reviewed at that release.
- Roadmap THR-0004 section reconciled with the tracker: issues #86 and #87
  were closed on 2026-11-15 while the roadmap still cited them as the open
  tracking items for F-1 and F-2. Each finding is now split into a completed
  design-and-registration increment (the work those issues delivered) and an
  open validation-and-closure item. Findings F-1 and F-2 remain Open /
  Unmitigated; no validation evidence, approval or finding closure is
  asserted.
- Portal navigation now lists the three history registration pages that
  PRs #44, #46 and #47 added without nav entries:
  `14_V173_VOLUME_TRANSMISSIONS_REGISTRATION.md`,
  `15_LONGGAP_AND_ORIGINAL_REPO_REGISTRATION.md` and
  `16_COMPLETE_CORPUS_RECOVERY_REGISTRATION.md`. Until now they were
  reachable only by direct URL. They follow page 13, matching how pages 10–13
  were added. The page-13 nav label now reads v4.17.1–v8.7, matching the
  title the page has carried since PR #46. Corpus page content is unchanged.
- PR #85 separates Proposed THR-0004 coverage from approved coverage, reconciles
  identifier assignment at authoring, and exposes status in the library register.
  The unmapped-mitigation gate remains unresolved pending a recorded human
  governance disposition; F-1 and F-2 corrective workflows are tracked in issues
  #86 and #87 and the roadmap. No approval or finding closure is asserted.

### Added

- v1.1.0 release readiness and security review record (EAODS-GOV-REL-002),
  in draft pending Program Owner approval.
- Read-only third-party reconciliation tool `tools/thirdparty_reconcile/`,
  the reference implementation of EAODS-CTRL-000186 R6, R7 and R10 for
  THR-0004 finding F-2 (issue #87). For each supplier on the scope baseline
  it compares the supplier's inventory declaration, enterprise-side discovery
  and Knowledge Graph records. It reports five discrepancy classes and R10
  coverage gaps, and flags unclaimed and post-offboarding assets for
  immediate Enterprise Cyber Command escalation. It never contacts supplier
  systems. An observation from an active assessment without a v4.18
  authorization reference fails the run, and only enterprise-side sources can
  corroborate, so supplier data never corroborates itself. Name and address
  attribution is checked against the baseline's enterprise domains and
  networks, and every run emits one SHA-256 integrity-sealed evidence record
  in the `tools/dns_reconcile` format. Standard library only; 38 unit tests
  run in the `validate` CI check and `scripts/run_checks.sh`. Building it
  exposed two gaps in the Proposed control's class definitions, now amended
  to widen detection: an asset registered to a supplier but missing from that
  supplier's declaration is now Undeclared, and a registered asset that is
  neither declared nor observed is now Uncorroborated. F-2 remains Open /
  Unmitigated: no evidence from real declarations or discovery exists yet.
- EAODS-CTRL-000186 Third-Party Exposure Inventory (Proposed; Directive,
  Preventive and Detective), the implementing control for THR-0004 finding
  F-2 (issue #87). It defines four attribution bases (name, address,
  certificate, service) and ten testable requirements: contractual
  declaration, change-notification and offboarding obligations; suppliers
  as discovery coverage units; discovery bounded by EAODS v4.18
  authorization, so supplier systems are never scanned without the
  supplier's documented authorization and a separately approved assessment;
  Knowledge Graph linkage with Volume 6 provenance; reconciliation on a
  recorded per-supplier interval and on every notification; five
  discrepancy classes routed to RUN-0003 with escalation to Enterprise Cyber
  Command; offboarding that retires enterprise names under
  EAODS-CTRL-000185 before supplier resources are released; and objective
  evidence over supplier self-attestation. Validation criteria V1–V10 must
  be met before scenario 6 is reported mitigated. Registered with
  `applies_to` and `mitigates` edges. THR-0004 gains an F-2 closure record
  with every field pending, a control assumption and a residual-risk note
  on the authorization bound. The threat-model library's stale "PR #85
  remains Draft" statement is corrected. F-2 remains Open / Unmitigated: no
  implementation or validation evidence exists, and the scope baseline,
  intervals, notification windows, assignee, target date and review
  decision are pending human decision.
- EAODS-CTRL-000185 DNS Record Lifecycle Integrity (Proposed, Preventive and
  Detective), the implementing control for THR-0004 finding F-1 (issue #86),
  and a new Engineering Control Register at `docs/controls/`. The register
  records post-migration controls in the Volume 11 schema without amending
  migrated Volume 11. The control turns PAT-0005 into seven testable
  requirements, an itemized `evidence_requirement` (which meets the RUN-0003
  precondition PAT-0005 recorded as missing), and validation criteria V1–V7
  that retained evidence must satisfy before scenario 3 (DNS) is reported
  mitigated. Registered under STD-0001, with `implements`, `applies_to` and
  `mitigates` edges under STD-0002. Reconciliation evidence now names the
  control in `governing_objects`. A new validator, `scripts/validate_controls.py`,
  runs in the `validate` job and `scripts/run_checks.sh`. It rejects register
  entries that leave the Volume 11 schema or its allowlisted values, that
  mismatch their filename or title, that collide with Volume 11 numbering,
  or that are missing from the index or the graph. F-1 remains Open / Unmitigated: no
  validation evidence exists, and the reconciliation interval, zone baseline,
  observation period, assignee, target date and review decisions are all
  pending human decision.
- Read-only DNS reconciliation tool `tools/dns_reconcile/`, the reference
  implementation of PAT-0005 section 4 for THR-0004 finding F-1 (issue #86).
  It classifies orphaned, dangling, drifted and stale-verification records
  from JSON zone exports, ownership records and Knowledge Graph asset state;
  rejects invalid input and fails closed with a `failed` evidence record; and
  writes one SHA-256 integrity-sealed evidence record per run, never
  overwriting an existing file. Standard library only; 26 unit tests run in
  the `validate` CI check and `scripts/run_checks.sh`. F-1 remains open: no
  evidence from enterprise zones exists yet.
- PAT-0005 DNS Record Lifecycle Governance (Proposed), the designed mitigation
  for THR-0004 finding F-1 (issue #86): record ownership and Knowledge Graph
  asset linkage, a five-state lifecycle, retirement sequencing that removes and
  verifies a name before its resource is released, and reconciliation that
  routes orphaned, dangling and drifted records to RUN-0003. Registered under
  STD-0001 with `mitigates`, `emits_evidence_to` and `governed_by` edges.
  THR-0004 gains an F-1 closure record with every field pending human triage.
  F-1 remains Open / Unmitigated: no implementation or validation evidence
  exists, and no review decision is asserted.
- THR-0004 Unmanaged External Attack Surface Exposure (Proposed), the first
  discovery-anchored threat model and the first entry authored under the
  library method: six outcome-stated scenarios, mitigations mapped to
  PAT-0001, PAT-0003, RUN-0003 and EAODS-CTRL-000184, an assumptions register,
  and two open unmapped-mitigation findings (F-1 DNS record lifecycle, F-2
  third-party exposure inventory). The library register, detection-taxonomy
  coverage (Network and Cloud now partial), exposure-lifecycle analysis and
  Band 1 backlog are updated to 1.1.0, and four `mitigates` edges plus a
  `governed_by` edge are registered in the knowledge graph.
- OpenSSF Best Practices passing-level self-assessment (67 criteria: 51 met,
  13 not applicable, 3 pending the licensing decision) published as a
  governance document, ready for transcription into a bestpractices.dev badge
  entry.
- Canonical quality-gate runner `scripts/run_checks.sh` mirroring the required
  `validate` CI check; CONTRIBUTING.md (root and portal) expanded with the
  quality gates and the validator-extension policy, which the pull-request
  template now enforces as a QA checklist item.
- The release workflow publishes the curated CHANGELOG section as the release
  body (and fails if a release has no CHANGELOG section); README gains
  feedback/contributing and private-security-reporting pointers; the issue
  template's security contact now uses the canonical post-rename repository
  URL.

### Security

- Dependabot alert triage (2026-11-15). Every advisory affecting the
  pre-PR #90 documentation lock is cleared on `main` by the already-merged
  PR #90. certifi 2026.10.18 clears GHSA-6q48-6c7w-9gw2, a critical advisory
  for bundled emSign roots whose intermediate CA keys were compromised.
  GitPython 3.2.1 clears GHSA-83vg-56qc-22m7, GHSA-23mf-xhv8-69c2,
  GHSA-f9j4-qggq-h239, GHSA-m64x-33q8-m5h7, GHSA-w8jc-g24h-crhw,
  GHSA-fx3j-rwgx-fr94 and GHSA-gq48-pqfc-9p58. `requirements-docs.in` gains
  a `certifi>=2026.10.18` security floor and annotates each floor with its
  advisories, and its regeneration command now matches the lock header. The
  regenerated lock keeps every version and hash unchanged. No alert was
  dismissed. The mapping from alerts to advisories was rebuilt from advisory
  data and still needs confirming on the Dependabot page. The frozen
  `history/original-sources/**/runtime/requirements.txt` manifests declare
  `pytest>=8.0.0`, a range covered by GHSA-6w46-j5rx-g56g. They are never
  installed and stay unmodified under the corpus rules. Any alert raised on
  them needs a recorded human disposition.
- OpenSSF Scorecard remediation: every GitHub Action across the five workflows
  is pinned to a full commit SHA, the deprecated CodeQL Action v3 is upgraded
  to v4, and `release.yml` scopes `contents: write` to the release job instead
  of granting it workflow-wide.
- The documentation toolchain is hash-locked: `requirements-docs.txt` is now
  compiled from `requirements-docs.in` with `--generate-hashes`, CI installs
  with `--require-hashes`, and the resolved `pymdown-extensions` 11.0.1 clears
  GHSA-9xwg-3r6f-jcx2.
- `SECURITY.md` now documents the private vulnerability reporting channel,
  response expectations, supported versions, and scope.
- CodeQL no longer analyzes `history/original-sources/` — frozen archival
  evidence that corpus governance prohibits modifying, so findings there were
  unactionable.

## [1.0.0] - 2026-08-03

First general-availability release of EAODS Enterprise Edition as a complete
Enterprise Reference Operating Model: the historical corpus recovered and
governed, the twelve-volume v17.3 framework published, and the enterprise
architecture, cybersecurity, governance, operations, documentation, and
reference-implementation layers authored on top of it.

### Historical migration — complete

- All 18 corpus exceptions closed. Every version line from v3.1 through v17.3,
  plus the v8.6/v8.7 AI Operator Suite standards, has recovered bodies on the
  register with SHA-256 integrity and provenance.
- 105 recovery units registered across EAODS-HIST-ENT/PKG/V46/AIO/V173/GAP/
  CORPUS-001, each independently verified for completeness and contamination
  before acceptance.
- v17.3 Volumes 1-12 published in `docs/frameworks/EAODS-v17.3/`.

### Added

- Enterprise Architecture Framework (epic #24): architecture principles, enterprise reference architecture, business architecture, capability model, value streams, solution architecture templates, and the architecture governance model.
- Cybersecurity Domain 03 expansion (epic #25): Zero Trust architecture, identity/access/secrets management, secure development lifecycle, software supply chain security, AI risk management, the MITRE ATT&CK mapping standard, and the threat-model library register.
- Governance Modernization (epic #26): governance manual, Change Advisory Board and change governance, risk management and register, exception management, standards lifecycle, and the decision register with RACI matrices.
- Platform Engineering & Operations (epic #27): EPOC framework, incident command model, observability and monitoring standards, SRE guidance with service levels, and operational dashboard specifications.
- GitHub enterprise automation (epic #28): CodeQL analysis, OpenSSF Scorecard, SPDX SBOM generation per release, and internal link/navigation validation enforced in CI.
- Documentation Excellence (epic #29): documentation standards and style guide, documentation QA framework, and document templates.
- Public site improvements (epic #30): canonical repository URL and site URL, accessibility statement with measured audit results, releases and version-navigation guidance, and a per-release PDF library of the v17.3 framework volumes.
- Reference Implementations (epic #31): implementation guide, two illustrative case studies (governed AI agent operations; Domain 03 detection and response), and reusable record templates.
- v1.0.0 release readiness and security review record (EAODS-GOV-REL-001).

### Changed

- Third-party GitHub Actions pinned to commit SHAs, bringing the repository into line with the software supply chain security standard it publishes.
- STD-0001: the THR/RUN/PAT prefix reservation note corrected — those libraries are established, the prefixes are registered, and the registry is authoritative.

### Previously recorded

- Production repository scaffold.
- Governance and security documentation.
- MkDocs documentation portal configuration.
- Domain 03 v17.3 security engineering reference volume.
- Domain 03 v17.3 Volume 10 — Enterprise Platform Operations Center, SRE, and operational engineering reference.
- Domain 03 v17.3 Volume 11 — Enterprise Reference Control Catalog, engineering standards, and architecture compliance framework.
- STD-0001 canonical terminology and object identifier standard with machine-readable registries under standards/vocabulary/.
- Architecture pattern library (PAT-0001 through PAT-0004) extracted from framework volumes 8-11.
- Operational runbook library (RUN-0001 through RUN-0003) operationalizing volumes 9-11.
- Threat-model library (THR-0001 through THR-0003) covering identity, LLM injection, and evidence-integrity boundaries.
- STD-0002 cross-artifact traceability standard with machine-readable knowledge graph (standards/graph/) and CI-enforced validation.
- Reference implementation index linking the IANUA Agent Trust Broker as the realization of PAT-0001 and EAODS-CTRL-000184.
- Unified Historical Corpus (1.0.0-reconstructed) under docs/history/ — migration-control baseline with source inventory, provenance ledger, exception queue, and Volume 10 north-star charter.
- Documentation quality workflow.
- Agent operating manual (AGENTS.md, vendor-neutral) with CLAUDE.md importing it — repository policy for autonomous AI increments, quality gates, and human approval boundaries.
- v4.6 Executive Control Tower reconstruction accepted and published (EAODS-HIST-V46-001); EXC-009 closed. Owner acceptance of the recovered Orchestrator Handbook recorded; EXC-008 closed.
- Complete v4.6 Executive Control Tower transmission and the "EAODS V3 Continuation" shared-conversation provenance record registered as corpus evidence (SRC-026 upgraded, SRC-027 added).
- Recovered EAODS v3.2 Enhanced Operator Edition and v4.0-4.5 runtime packages registered under history/ with SHA-256 manifest (EAODS-HIST-PKG-001); EXC-007 closed (v3.2.0-alpha recovered; no Git tag ever existed), EXC-009 advanced with registered conversation evidence.
- Recovered 29-file EAODS v3 Enterprise Edition source corpus registered under history/ with SHA-256 integrity manifest (EAODS-HIST-ENT-001); exceptions EXC-005 and EXC-006 closed, EXC-008 advanced to pending-review; committed source-archive package evidence referenced by the reconciliation record.
- Recovered Enterprise AI Operator Documentation Suite transmissions (36 standards, v4.17.1-alpha through v8.3-alpha) registered under history/ with per-unit SHA-256 manifest (EAODS-HIST-AIO-001); new exceptions EXC-014 through EXC-017 opened for versions referenced but not recovered (v4.12/v4.15/v4.16/v4.17, v6.7, v8.2, v8.4/v8.5).

### Fixed

- Documentation workflows check out full Git history (`fetch-depth: 0`) so the portal's git-revision "last updated" dates reflect real file history instead of the shallow-checkout commit date.
