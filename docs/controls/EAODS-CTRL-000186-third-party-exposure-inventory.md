# EAODS-CTRL-000186 — Third-Party Exposure Inventory

**Domain:** Security engineering · **Classification:** Directive, Preventive, Detective · **Status:** Proposed — Control Definition stage, pending Architecture Review · **Source:** EAODS v17.3 Volume 11 control schema, lifecycle and traceability matrix; EAODS v6.3 External Attack Surface Management; Volumes 2, 4 and 6; EAODS v4.18 authorized scanning governance; THR-0004 finding F-2

## Control definition

The entry applies the Volume 11 canonical control schema field for field.

```yaml
control_id: EAODS-CTRL-000186
control_name: Third-Party Exposure Inventory
control_domain: Security engineering
control_classification: [Directive, Preventive, Detective]
constitutional_authority: "Volume 1 — Enterprise Digital Constitution"
architecture_reference: "EAODS v17.3 Volume 2 — service registration; Volume 4 — third-party identity; Volume 6 — Knowledge Graph provenance; External Attack Surface Management (EAODS v6.3)"
objective: "Every enterprise-attributable public asset that a supplier operates is declared, discovered within authorization, linked to an enterprise asset identifier, an accountable owner and a business service, reconciled on a recorded cadence, and retired before the supplier relationship ends."
implementation_guidance: "Write inventory, change-notification and offboarding obligations into supplier agreements; make each supplier a discovery coverage unit using only authorized sources; register each asset in the Knowledge Graph with provenance; reconcile declarations against enterprise-side discovery on schedule and on every notification; retire enterprise names before supplier resources are released; fail closed."
evidence_requirement: "Supplier obligation records, inventory declarations, Knowledge Graph linkage records, supplier notifications, scheduled and triggered reconciliation run-completion records, and offboarding records, integrity-sealed and registered with Continuous Assurance."
owner: "Enterprise Cyber Command"
maturity_target: Level4
```

`owner` is the accountable governance owner. It is not the implementation assignee, who is still pending triage (see [Lifecycle status](#lifecycle-status)). `maturity_target` is proposed at Level 4 (Measured) because every reconciliation run produces per-supplier, per-class counts. Architecture Review confirms or changes it. No current maturity rating is assigned, because there is no implementation evidence to assess.

The three classifications are each justified by specific requirements:

- **Directive** for the supplier obligations (R1, R5).
- **Preventive** for the gates on linkage, authorization and offboarding (R3, R4, R8).
- **Detective** for discovery, reconciliation and coverage (R2, R6, R7, R10).

## Scope

**In scope:** every internet-reachable asset that a supplier operates and that is attributable to the enterprise. An asset is enterprise-attributable when at least one of the following holds. These are the attribution bases.

| Basis | The asset… |
|---|---|
| Name | resolves under a DNS name the enterprise controls, including a record the enterprise publishes that points at a supplier-operated target |
| Address | is served from network addresses allocated to the enterprise |
| Certificate | presents a certificate issued for an enterprise name |
| Service | is presented to users as delivering, or forming part of, a service registered in the Enterprise Service Registry |

Names, addresses and certificates are the enterprise-attributable material that the THR-0004 attacker enumerates. The service basis covers assets an attacker would reach through an enterprise service, even when they carry no enterprise name.

**Out of scope, and owned elsewhere:**

- supplier assets that are not enterprise-attributable: supplier evaluation and periodic reassessment under the software supply chain standard, section 13;
- third-party software components inside enterprise systems: the same standard;
- the lifecycle of enterprise DNS records themselves: EAODS-CTRL-000185, which this control relies on at offboarding;
- authentication of callers that reach a supplier-operated service: EAODS-CTRL-000184.

## Control requirements

Each requirement is testable. The criteria column refers to the acceptance criteria of [issue #87](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/issues/87), numbered in order.

| # | Requirement | Classification | #87 criterion |
|---|---|---|---|
| R1 | **Inventory obligation in the agreement.** A supplier relationship that involves enterprise-attributable public assets is approved, and renewed, only when its agreement obliges the supplier to declare every such asset it operates, to notify changes (R5) and to support offboarding (R8). The contract owner confirms the obligation is in force. An existing agreement that lacks these obligations needs an approved architecture exception (Volume 11) until it is amended. The exception carries an expiry date and uses enterprise-side discovery as its compensating control. | Directive | 1, 3 |
| R2 | **Suppliers are in the discovery scope.** Every in-scope supplier is a coverage unit on the External Attack Surface Management discovery baseline, and its declared and discovered assets belong to the discovery set. | Detective | 1 |
| R3 | **Discovery stays within authorization.** Enterprise-side discovery of supplier assets uses only sources the enterprise is entitled to read: its own DNS zones and certificate inventories, supplier declarations and supplier notifications. Any scan, probe or test directed at a supplier-operated asset requires the supplier's documented authorization and the separate approved assessment workflow, with legal and executive authorization, that EAODS v4.18 requires for third-party scanning. Where it is unclear whether an activity counts as a scan, it is treated as one. The target for unauthorized third-party contact is zero. | Preventive | 1, 4 |
| R4 | **Linkage and provenance.** Each asset is registered as an enterprise asset in the Knowledge Graph. Its record links it to the supplier that operates it, its attribution basis, an enterprise accountable owner and the registered business service it supports. Each record also carries the Volume 6 provenance fields: originating source, ingestion timestamp, validation status, transformation history, approving authority and trust score. An asset that cannot be linked to an accountable owner and a service is a deviation and is not scored by default. This registered asset is also what EAODS-CTRL-000185 R1 needs before an enterprise DNS record may point at a supplier-operated target. | Preventive | 2, 4 |
| R5 | **Supplier change notification.** The supplier notifies the enterprise, within the window its agreement sets, of every addition, change or removal of an enterprise-attributable asset, and of any security incident affecting one. Each notification is recorded as an intelligence source with a confidence rating and a provenance record (EAODS v6.3), and it triggers reconciliation of that supplier (R6). | Directive | 3 |
| R6 | **Reconciliation cadence.** For each in-scope supplier, three sources are compared: the declared inventory, enterprise-side discovery and the Knowledge Graph. They are compared at a scheduled interval recorded for that supplier in the coverage baseline. They are also compared on every trigger: a change notification, a security incident notification, a contract renewal and offboarding. An in-scope supplier with no recorded interval is a deviation. | Detective | 3 |
| R7 | **Discrepancies are classified and escalated** as set out in [Discrepancy classes](#discrepancy-classes). | Detective | 4 |
| R8 | **Names retire before the relationship ends.** When a supplier relationship ends or its scope narrows, every affected asset is retired, in this order. First, enterprise DNS records pointing at it are removed and their removal verified under EAODS-CTRL-000185 R3, before the supplier is instructed to release the resource. Next, certificates issued for enterprise names on it are revoked (Volume 4), and third-party identities and credentials federated for it are revoked (Volume 4 third-party identity category). Then the supplier confirms decommissioning. Last, a final reconciliation shows that no asset remains enterprise-attributable. Offboarding is not complete until that final reconciliation evidence exists. | Preventive | 3 |
| R9 | **Objective evidence; human authority.** Supplier declarations and confirmations are inputs, not proof: Volume 11 determines compliance through objective evidence rather than self-attestation. A declared asset counts as verified only when enterprise-side discovery corroborates it, and its trust score reflects that verification status (Volume 6). Automation detects, classifies, correlates and recommends. It does not contact supplier systems outside R3, accept residual exposure, approve or close a supplier relationship, or close a deviation. | Preventive | 4 |
| R10 | **Coverage is evidenced.** Each supplier reconciliation emits run-completion evidence. An in-scope supplier with no current declaration, a missing run or a failed run is a deviation, never a clean result. | Detective | 4 |

### Discrepancy classes

| Class | Condition | Handling |
|---|---|---|
| Undeclared | Discovery finds an enterprise-attributable asset that no active supplier has declared and that the Knowledge Graph does not register as enterprise-operated. This includes an asset registered to a supplier but missing from that supplier's declaration | RUN-0003 deviation. If the Knowledge Graph does not hold it at all and no supplier confirms operating it, it is a potential security event and is escalated to Enterprise Cyber Command immediately (RUN-0003 step 3). An asset under an enterprise name that nobody claims may be hostile |
| Unlinked | A declared asset lacks an accountable owner or a business-service link | RUN-0003 architecture deviation |
| Uncorroborated | A declared asset, or an active asset registered to a supplier, is not observed by enterprise-side discovery | RUN-0003 deviation. It may also indicate a coverage gap under R10 |
| Post-offboarding | An asset is still enterprise-attributable after its supplier relationship ended or its scope was withdrawn | Trust-boundary exposure: RUN-0003 with immediate Enterprise Cyber Command escalation |
| Stale | A declaration or reconciliation is older than the supplier's recorded interval | Expected-evidence deviation under PAT-0003 |

R10 coverage deviations (no declaration from an active supplier, or discovery that skipped or failed for a supplier) are reported alongside these classes as expected-evidence deviations under PAT-0003. Severity is classified under RUN-0003 step 2. Unresolved high-risk findings are reported against the EAODS v4.24 key risk indicator *High-Risk Third-Party Findings*, which triggers governance review when any such finding is unresolved.

## Evidence requirement

This section breaks the schema's `evidence_requirement` into the records Continuous Assurance expects (PAT-0003). Each item is emitted as a side effect of the activity. None is a separate reporting step.

| Evidence item | Emitted by | Emitted when | Minimum content |
|---|---|---|---|
| Supplier obligation record | The contract owner | Onboarding, renewal and amendment | Supplier, agreement reference, which R1/R5/R8 obligations are in force, confirming authority. Or the approved exception reference |
| Inventory declaration | The supplier, recorded on ingestion | Onboarding, every change and every scheduled interval | Supplier, declared assets, attribution basis of each, declaration date, provenance record |
| Linkage record | Asset registration | Every registration and change | Knowledge Graph asset, supplier, business service, accountable owner, attribution basis, Volume 6 provenance fields |
| Supplier notification | The supplier, recorded on receipt | Every change or incident notification | Content, confidence rating, provenance record, reference to the reconciliation it triggered |
| Reconciliation run completion | The reconciliation | Every scheduled and triggered run, including failed runs | Supplier, trigger, run status, input digests, per-class finding counts, findings, integrity digest |
| Assessment authorization | The v4.18 assessment workflow | Any active assessment of a supplier-operated asset | Scan authorization record, rules-of-engagement summary, scope attestation, supplier authorization |
| Offboarding record | The offboarding change | Every offboarding or scope reduction | EAODS-CTRL-000185 name-removal verification, certificate revocations, identity revocations, supplier decommissioning confirmation, final reconciliation reference |
| Deviation record | RUN-0003 | Every finding | The RUN-0003 evidence set: detection record, severity classification, corrective workflow reference, re-validation result, closure decision |

**Expected-evidence rule.** The supplier scope baseline, each supplier's recorded interval and each notification together make up the expected-evidence baseline under PAT-0003. If evidence is absent when the baseline expects it, that absence is a deviation.

## Validation criteria

THR-0004 scenario 6 may be reported as mitigated only after every criterion below is met. Each criterion needs retained, integrity-verified evidence. Meeting the criteria lets Enterprise Cyber Command decide whether to close F-2. It does not close F-2 itself.

| # | Criterion | Evidence that satisfies it |
|---|---|---|
| V1 | Enterprise Cyber Command has recorded the supplier scope baseline (every supplier operating enterprise-attributable public assets), each supplier's reconciliation interval and notification window, and the observation period | The approved baseline record |
| V2 | Every in-scope supplier has the R1, R5 and R8 obligations in force, or an approved, unexpired exception | Supplier obligation records and exception records |
| V3 | Every in-scope supplier has a current declaration, and every declared asset is linked under R4 | Inventory declarations and linkage records |
| V4 | Every in-scope supplier was reconciled at every scheduled interval in the observation period and on every trigger, with no unexplained gaps. Every declared asset is either corroborated or carried as an Uncorroborated deviation | Run-completion records checked against the baseline, plus RUN-0003 references |
| V5 | Each discrepancy class has been detected from a seeded test case, classified correctly and routed to RUN-0003, and the Undeclared and Post-offboarding cases have reached Enterprise Cyber Command | Run records, RUN-0003 workflow references and escalation records |
| V6 | Every supplier offboarding or scope reduction in the observation period followed R8 in order, ending in a clean final reconciliation. If none occurred, a rehearsed offboarding of a test supplier record stands in | Offboarding records, showing the order |
| V7 | No unauthorized third-party contact occurred in the observation period, and every active assessment of a supplier asset has its v4.18 authorization record | Discovery configuration and run records, plus assessment authorization records |
| V8 | Every finding from the first complete baseline run has been remediated through RUN-0003 with a clean re-validation, or is covered by an approved architecture exception | RUN-0003 deviation records and exception records |
| V9 | Every evidence record passes integrity verification and sits in append-only storage. The evidence pipeline signs or countersigns records on receipt, because an integrity digest alone is not a signature (THR-0003 boundary) | Storage configuration and the signing record |
| V10 | The Architecture Review decision for this control is recorded (Volume 11 lifecycle) | The decision record |

**Safe seeding (V5).** Build seeded cases as test data. Never publish a real enterprise name pointing at a resource that nobody controls, and never direct testing at a real supplier's systems without R3 authorization. Either would itself create the exposure, or the unauthorized contact, that this control exists to prevent.

**Parameters not set here.** Validation needs several values: the supplier scope baseline, each supplier's reconciliation interval and notification window, any supplier criticality tiering used to vary them, and the observation period. Each is a decision for the control owner or, for notification windows, a term negotiated in each agreement. This entry sets no default for any of them.

## Lifecycle status

The stages are those of the Volume 11 control lifecycle.

| Stage | Status |
|---|---|
| Control Definition | This entry — Proposed |
| Architecture Review | Pending |
| Implementation | Pending. A read-only reference implementation of R6, R7 and R10 exists at `tools/thirdparty_reconcile/`. Supplier declaration intake, discovery exports, the run schedule and evidence storage are not deployed, and no implementing pattern exists |
| Validation | Pending. No validation evidence exists |
| Continuous Compliance | Not started |
| Recertification | Not applicable until the control is approved |

The implementation assignee, target date, review decision and closure evidence for F-2 are recorded in the single [F-2 closure record](../threat-models/THR-0004-unmanaged-external-attack-surface.md#f-2-closure-record) in THR-0004, not duplicated here. Every one of them is pending a named human authority. Automation does not fill them in.

**Open design questions for Architecture Review:**

- **Supplier identifier.** No supplier identifier prefix is registered under STD-0001, and this entry does not create one; suppliers are identified as Knowledge Graph entities. Whether suppliers need a dedicated prefix is a decision for Engineering Governance.
- **Implementation design.** Reconciliation tooling now exists at `tools/thirdparty_reconcile/`. Review decides whether the control also needs an implementing pattern, as PAT-0005 is for EAODS-CTRL-000185.

## Traceability

The Volume 11 control traceability matrix requires the following links.

| Trace | Value |
|---|---|
| Constitutional authority | Volume 1 — Enterprise Digital Constitution, through Volume 11 |
| Architecture domain | Security engineering (Volume 11 control domain) |
| Platform capability | Third-party exposure inventory, within External Attack Surface Management (EAODS v6.3) |
| Implemented service | Pending. No platform service is registered for supplier inventory yet; one is assigned at implementation |
| Validation evidence | Pending; see [Validation criteria](#validation-criteria) |
| Operational metrics | Findings by class per supplier and run, and run completion against the expected-evidence baseline, both carried in reconciliation evidence. Unresolved high-risk findings report to the v4.24 *High-Risk Third-Party Findings* key risk indicator. No performance indicator is registered under STD-0001 yet |
| Responsible owner | Enterprise Cyber Command (accountable governance owner); implementation assignee pending |

Relationships registered under STD-0002:

- RUN-0003 `applies_to` EAODS-CTRL-000186. Registration gives RUN-0003 the control identifier and the `evidence_requirement` its preconditions expect. Correlating to this control stays provisional until Architecture Review approves it.
- EAODS-CTRL-000186 `mitigates` THR-0004. This is a designed mitigation only. Scenario 6 stays unmitigated until V1–V10 are met.

Two dependencies run in the other direction. EAODS-CTRL-000185 R1 relies on this control's R4 for supplier-operated DNS targets, and this control's R8 relies on EAODS-CTRL-000185 R3 to retire names first. The registered edge types have no dependency type, so these are recorded here rather than in the graph.

## Related objects

- THR-0004 scenario 6 and finding F-2 · EAODS-CTRL-000185 · EAODS-CTRL-000184 · RUN-0003 · PAT-0003 · Volume 4 third-party identity · STD-0001 · STD-0002

## Sources

Paths beginning `history/…` expand to `history/original-sources/EAODS_AI_Operator_Suite_transmissions/units/`.

| Source (repo-relative) | Contribution |
|---|---|
| `docs/frameworks/EAODS-v17.3/volume-11-control-catalog.md` | Canonical control schema; control domains; classification model and multiple classification; control lifecycle; maturity levels; control traceability matrix; compliance through objective evidence rather than self-attestation; architecture exception governance |
| `history/…/v5.0-v6.6/EAODS-v6.3-alpha-enterprise-threat-intelligence-exposure-intelligence-and-attack-surface-management-architecture-standard.md` | Third-party exposures in the External Attack Surface Management discovery set; discovery results linked to enterprise asset identifiers in the Knowledge Graph; supplier notifications as an intelligence source; a confidence rating and provenance record for every intelligence source |
| `history/…/v4.17.1-v4.28/EAODS-v4.18-alpha-authorized-scanning-governance-standard.md` | No scan without documented authorization; unauthorized third-party scanning prohibited and routed to a separate approved assessment workflow with legal and executive authorization; zero unauthorized third-party contact; authorization record, rules of engagement and scope attestation |
| `history/…/v4.17.1-v4.28/EAODS-v4.24-alpha-enterprise-cybersecurity-metrics-kpis-kris-and-executive-scorecard-standard.md` | *High-Risk Third-Party Findings* key risk indicator, threshold above zero unresolved, triggering governance review |
| `docs/frameworks/EAODS-v17.3/volume-02-service-catalog-apis.md` | Enterprise Service Registry as the register of business services |
| `docs/frameworks/EAODS-v17.3/volume-04-identity-zero-trust.md` | Third-party identity category under federation and contractual controls; certificate lifecycle, including revocation |
| `docs/frameworks/EAODS-v17.3/volume-06-knowledge-graph-digital-twin.md` | Enterprise assets as a governed domain; relationships attributable to an authoritative source; provenance and trust model fields; trust scores reflect verification status |
| `docs/security/supply-chain-security.md` | Supplier evaluation and periodic reassessment before and during use (section 13), which defines the out-of-scope boundary |
| `docs/operations/incident-command-model.md` | Third-party coordination and contractual notification obligations |
| `docs/threat-models/THR-0004-unmanaged-external-attack-surface.md` | Scenario 6 and finding F-2; attacker enumeration of enterprise-attributable names, addresses and certificates; linkage before prioritization; discovery coverage over every supplier |
| `docs/runbooks/RUN-0003-compliance-deviation-response.md` | Control and `evidence_requirement` preconditions; severity classification; trust-boundary escalation; deviation evidence set |
| `docs/controls/EAODS-CTRL-000185-dns-record-lifecycle-integrity.md` | Retirement ordering (R3) relied on at offboarding; R1 linkage requirement this control satisfies for supplier targets |
| `tools/thirdparty_reconcile/README.md` | Reference implementation of R6, R7 and R10; input contract; evidence record content; integrity digest is not a signature |
