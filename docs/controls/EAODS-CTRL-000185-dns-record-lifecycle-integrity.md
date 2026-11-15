# EAODS-CTRL-000185 — DNS Record Lifecycle Integrity

**Domain:** Security engineering · **Classification:** Preventive, Detective · **Status:** Proposed — Control Definition stage, pending Architecture Review · **Source:** EAODS v17.3 Volume 11 control schema, lifecycle and traceability matrix; PAT-0005; THR-0004 finding F-1; RUN-0003 preconditions

## Control definition

The entry applies the Volume 11 canonical control schema field for field.

```yaml
control_id: EAODS-CTRL-000185
control_name: DNS Record Lifecycle Integrity
control_domain: Security engineering
control_classification: [Preventive, Detective]
constitutional_authority: "Volume 1 — Enterprise Digital Constitution"
architecture_reference: "PAT-0005 DNS Record Lifecycle Governance; EAODS v17.3 Volume 4 — certificate lifecycle"
objective: "Every public DNS record has one accountable owner and a Knowledge Graph-linked, enterprise-controlled target, and no resource is released while an enterprise name still points to it."
implementation_guidance: "Create the ownership record before publication; update and re-verify it on every approved change; remove and verify names, then revoke their certificates, before a resource is released; reconcile every authoritative zone against ownership records and Knowledge Graph asset state on a fixed schedule; fail closed."
evidence_requirement: "Ownership-record lifecycle transitions, retirement-verification results, and scheduled reconciliation run-completion records, integrity-sealed and registered with Continuous Assurance."
owner: "Enterprise Cyber Command"
maturity_target: Level4
```

`owner` is the accountable governance owner. It is not the implementation assignee, who is still pending triage (see [Lifecycle status](#lifecycle-status)). `maturity_target` is proposed at Level 4 (Measured) because every reconciliation run produces quantitative evidence. Architecture Review confirms or changes it. No current maturity rating is assigned, because there is no implementation evidence to assess.

## Scope

**In scope:** every public DNS record in every authoritative zone the enterprise operates, together with the resource each record names.

**Out of scope, and owned elsewhere:**

- certificates issued for those names: Volume 4 certificate lifecycle (this control depends on step 5 revocation but does not govern it);
- assets that a supplier operates under the enterprise name: EAODS-CTRL-000186 (THR-0004 finding F-2). Its R4 supplies the registered asset that R1 requires for a supplier-operated target, and its R8 relies on R3 here at offboarding;
- authentication of callers that reach a named service: EAODS-CTRL-000184.

## Control requirements

Each requirement is testable. Each one restates a PAT-0005 obligation as a control obligation.

| # | Requirement | Classification | PAT-0005 |
|---|---|---|---|
| R1 | **Ownership precedes publication.** A public record is published only after it has an ownership record carrying every PAT-0005 §1 attribute, including a registered owning service and a linked Knowledge Graph asset. A record whose target cannot be linked is not published. | Preventive | §1 |
| R2 | **Changes are governed.** An approved change updates the ownership record, and the record is re-verified before it returns to Active. If a change alters the target without updating the linked asset, that is a deviation. | Preventive | §2 |
| R3 | **Names retire before resources.** No resource is released until every linked record has been removed, removal has been verified, and certificates for the retired names have been revoked. A retirement that cannot verify removal halts before release. | Preventive | §3 |
| R4 | **Reconciliation runs on schedule.** Every authoritative zone is reconciled against ownership records and Knowledge Graph asset state at an interval the control owner sets. Orphaned, dangling, drifted and stale-verification records are classified and routed to RUN-0003, and dangling records are escalated to Enterprise Cyber Command immediately. | Detective | §4 |
| R5 | **Coverage is evidenced.** Every authoritative zone in scope is on the reconciliation baseline. A zone that cannot be read, a missing scheduled run, or a `failed` run is a deviation. It is never read as a clean result. | Detective | §4, §5 |
| R6 | **Humans hold destructive and closing authority.** Automation detects, classifies, correlates and recommends. It does not remove a record, accept residual exposure, or close a deviation. | Preventive | §3, §4 |
| R7 | **Evidence is sealed and retained.** Evidence records are integrity-sealed when emitted and stored append-only. They are retained under the policy the evidence framework assigns at ingestion. | Detective | §5 |

## Evidence requirement

This section breaks the schema's `evidence_requirement` into the records Continuous Assurance expects (PAT-0003). Each item is emitted as a side effect of the activity. None is a separate reporting step.

| Evidence item | Emitted by | Emitted when | Minimum content |
|---|---|---|---|
| Ownership-record transition | The approved change that drives the transition | Every lifecycle transition (PAT-0005 §2) | Record name and type, owning service, linked asset, change reference, prior and new state, timestamp |
| Retirement verification | The retirement change, at PAT-0005 §3 step 4 | Every retirement | Names verified, resolution result for each name, verification timestamp |
| Certificate revocation | Volume 4 certificate lifecycle, at PAT-0005 §3 step 5 | Every retirement that has issued certificates | Revoked certificates, mapped to the retired names |
| Resource release | The retirement change, at PAT-0005 §3 step 6 | Every retirement | Release timestamp, which must be later than the verification and revocation timestamps |
| Reconciliation run completion | The reconciliation, e.g. the reference implementation in `tools/dns_reconcile/` | Every scheduled run, including failed runs | Run status, input digests, per-class finding counts, findings, integrity digest |
| Deviation record | RUN-0003 | Every finding | The RUN-0003 evidence set: detection record, severity classification, corrective workflow reference, re-validation result, closure decision |

**Expected-evidence rule.** The schedule of reconciliation runs and the zone baseline make up the expected-evidence baseline under PAT-0003. If evidence is absent when the baseline expects it, that absence is a deviation.

## Validation criteria

THR-0004 scenario 3 (DNS) may be reported as mitigated only after every criterion below is met. Each criterion needs retained, integrity-verified evidence. Meeting the criteria lets Enterprise Cyber Command decide whether to close F-1. It does not close F-1 itself.

| # | Criterion | Evidence that satisfies it |
|---|---|---|
| V1 | Enterprise Cyber Command has recorded the zone coverage baseline (every authoritative zone in scope), the reconciliation interval and the observation period | The approved baseline record |
| V2 | Every baseline zone has reconciliation run-completion evidence for every scheduled interval in the observation period, with no unexplained gaps | The run-completion records, checked against the baseline |
| V3 | Each finding class (orphaned, dangling, drifted, stale verification) has been detected from a seeded test case, classified correctly and routed to RUN-0003, and the dangling case has reached Enterprise Cyber Command | Run records, RUN-0003 workflow references and the escalation record |
| V4 | Every resource retirement in the observation period followed R3, with verification and revocation recorded before release. If none occurred, a rehearsed retirement of a non-production resource stands in | Retirement-verification, revocation and release records showing the order |
| V5 | Every finding from the first complete baseline run has been remediated through RUN-0003 with a clean re-validation, or is covered by an approved architecture exception | RUN-0003 deviation records and exception records |
| V6 | Every evidence record passes integrity verification and sits in append-only storage. The evidence pipeline signs or countersigns records on receipt, because the integrity digest alone is not a signature (THR-0003 boundary) | Storage configuration and the signing record |
| V7 | Architecture Review decisions are recorded for this control (Volume 11 lifecycle) and for PAT-0005 (Enterprise Architecture Review Board) | The decision records |

**Safe seeding (V3).** Seeded test cases must sit in a zone that is not publicly delegated, or must be built as test exports. Never publish a seeded dangling record in a production zone: a name pointing at a released resource is the exposure this control exists to prevent.

**Parameters not set here.** Validation needs the reconciliation interval, the zone coverage baseline and the observation period. Each is a decision for the control owner, and this entry sets no default for any of them. The reference implementation also refuses to run without an explicit interval.

## Lifecycle status

The stages are those of the Volume 11 control lifecycle.

| Stage | Status |
|---|---|
| Control Definition | This entry — Proposed |
| Architecture Review | Pending |
| Implementation | Pending. A read-only reference implementation of R4 exists at `tools/dns_reconcile/`. Ownership records, zone-export adapters, the run schedule and evidence storage are not deployed |
| Validation | Pending. No validation evidence exists |
| Continuous Compliance | Not started |
| Recertification | Not applicable until the control is approved |

The implementation assignee, target date, review decisions and closure evidence for F-1 are recorded in the single [F-1 closure record](../threat-models/THR-0004-unmanaged-external-attack-surface.md#f-1-closure-record) in THR-0004, not duplicated here. Every one of them is pending a named human authority. Automation does not fill them in.

## Traceability

The Volume 11 control traceability matrix requires the following links.

| Trace | Value |
|---|---|
| Constitutional authority | Volume 1 — Enterprise Digital Constitution, through Volume 11 |
| Architecture domain | Security engineering (Volume 11 control domain) |
| Platform capability | DNS record lifecycle governance (PAT-0005), within External Attack Surface Management (EAODS v6.3) |
| Implemented service | Pending. No platform service is registered for DNS operations yet; one is assigned at implementation |
| Validation evidence | Pending; see [Validation criteria](#validation-criteria) |
| Operational metrics | Findings by class per run, and run completion against the expected-evidence baseline, both carried in reconciliation evidence. No performance indicator is registered yet |
| Responsible owner | Enterprise Cyber Command (accountable governance owner); implementation assignee pending |

Relationships registered under STD-0002:

- PAT-0005 `implements` EAODS-CTRL-000185.
- RUN-0003 `applies_to` EAODS-CTRL-000185. Registration gives RUN-0003 the control identifier and `evidence_requirement` its preconditions expect. Correlating to this control stays provisional until Architecture Review approves it.
- EAODS-CTRL-000185 `mitigates` THR-0004. This is a designed mitigation only. Scenario 3 (DNS) stays unmitigated until V1–V7 are met.

## Related objects

- THR-0004 scenario 3 and finding F-1 · PAT-0005 · RUN-0003 · PAT-0003 · Volume 4 certificate lifecycle · EAODS-CTRL-000184 · EAODS-CTRL-000186 · STD-0001 · STD-0002

## Sources

| Source (repo-relative) | Contribution |
|---|---|
| `docs/frameworks/EAODS-v17.3/volume-11-control-catalog.md` | Canonical control schema; control domains; classification model and multiple classification; control lifecycle; maturity levels; control traceability matrix; architecture exception governance; continuous compliance |
| `docs/patterns/PAT-0005-dns-record-lifecycle-governance.md` | Ownership attributes; lifecycle states; retirement sequencing and ordering rule; reconciliation classes and routing; evidence obligations; human authority over removal and closure |
| `docs/threat-models/THR-0004-unmanaged-external-attack-surface.md` | Scenario 3 and finding F-1; accountable governance owner; F-1 closure record |
| `docs/runbooks/RUN-0003-compliance-deviation-response.md` | Control and `evidence_requirement` preconditions; trust-boundary escalation; deviation evidence set |
| `docs/patterns/PAT-0003-continuous-assurance-evidence-pipeline.md` | Evidence emitted as a side effect; per-control evidence requirements; expected evidence |
| `docs/frameworks/EAODS-v17.3/volume-04-identity-zero-trust.md` | Certificate lifecycle, including revocation |
| `tools/dns_reconcile/README.md` | Reference implementation of R4; evidence record content; integrity digest is not a signature |
