# THR-0004 — Unmanaged External Attack Surface Exposure

**Owner:** Enterprise Cyber Command · **Status:** Proposed — pending Enterprise Cyber Command review · **Source:** EAODS v6.3 External Attack Surface Management, EAODS v17.3 Volumes 2/4/6/11, PAT-0001, PAT-0003

## Scope & assets

Every enterprise-attributable asset reachable from the internet, and the flow that turns its discovery into a governed exposure record. In scope: internet-facing assets, exposed services, public cloud resources, DNS records, certificate inventories, third-party exposures, forgotten infrastructure and shadow IT — the External Attack Surface Management discovery set — together with the linkage from each discovered asset to an enterprise asset identifier in the Knowledge Graph and onward to the business service it supports.

Out of scope, and owned elsewhere: internal topology drift and legacy trust relationships (Band 2 candidate, Internal Attack Surface Drift); manipulation of the weighted priority computed for an asset that *is* linked (Band 2 candidate, Exposure Prioritization Manipulation); authentication of a caller once it reaches a service (THR-0001).

## Trust boundary

A discovered internet-facing asset versus the governed enterprise asset inventory. Every downstream exposure activity — prioritization, remediation assignment, verification and executive reporting — assumes that what the enterprise exposes and what the enterprise has registered are the same set. An asset outside the inventory is outside every control that keys on the inventory.

## Threat actors

- **External attacker holding only reachability.** Enumerates enterprise-attributable names, addresses and certificates and acts on whatever answers. Needs no stolen material to begin; the exposure itself is the starting position.
- **Defective internal automation.** Provisions public cloud resources, DNS records or service endpoints without registering them, or decommissions a resource while leaving its name, record or certificate behind.
- **Insider bypassing governance.** A team stands up infrastructure outside the Enterprise Service Registry to avoid review — usually to move faster, not to cause harm — and so removes it from monitoring, prioritization and recovery planning.
- **Third party operating under the enterprise name.** A supplier runs an internet-facing asset attributable to the enterprise that the enterprise neither operates nor inventories.

## Threat scenarios

1. **Unregistered exposure.** An internet-facing asset or exposed service exists with no enterprise asset identifier. The attacker gains a foothold on a system that no control, owner or detection was ever applied to.
2. **Reachability treated as trust.** An exposed service — including an administrative interface — accepts requests on the strength of network position rather than verified identity. The attacker converts discovery directly into access.
3. **Orphaned name or certificate.** A DNS record or certificate outlives the resource it named. The attacker presents content or a service under an enterprise-attributable name that the enterprise no longer controls.
4. **Prioritization starvation.** A discovered asset is never linked to a business service, so the weighted prioritization inputs that depend on that link — asset criticality and business dependency — cannot be evaluated. The exposure is never ranked high enough to be mobilized, and the attacker benefits from the queue rather than from any single weakness.
5. **Silent discovery decay.** Discovery stops covering part of the surface — a cloud account, a domain, a supplier — while the inventory continues to report as complete. New exposure accumulates behind a false picture of coverage.
6. **Third-party exposure outside enterprise view.** An asset operated by a supplier under the enterprise name is compromised; the enterprise learns of it from the outcome rather than from discovery.

## Mitigations

| Scenario | Mitigation | Implemented by |
|---|---|---|
| Unregistered exposure | Every service registers within the Enterprise Service Registry; discovery results are linked to enterprise asset identifiers in the Knowledge Graph; an exposed asset absent from the registry is an architecture deviation and opens a corrective engineering workflow | Volume 2 service registration · Volume 6 Knowledge Graph · Volume 11 continuous compliance · RUN-0003 |
| Reachability treated as trust | No ambient network trust: every privileged call is verified — signature, expiry, revocation — and fails closed, so an exposed service yields reachability, not access | PAT-0001 · EAODS-CTRL-000184 |
| Orphaned name or certificate — certificates | Certificate lifecycle governance covers issuance, validation, rotation, renewal, revocation and archival; certificate expiration is continuously monitored | Volume 4 certificate lifecycle |
| Orphaned name or certificate — DNS records | **Designed, not validated.** Every public record has an owner and a Knowledge Graph-linked target; a name is removed and verified before the resource it points to is released; continuous reconciliation detects orphaned, dangling and drifted records and routes them to RUN-0003, with dangling records escalated to Enterprise Cyber Command | PAT-0005 (Proposed) · EAODS-CTRL-000185 (Proposed) · RUN-0003 — **Finding F-1 remains open** until validated |
| Prioritization starvation | Linkage precedes prioritization: an asset that cannot be scored on criticality and business dependency enters the corrective workflow as a deviation instead of being scored by default | RUN-0003 · Volume 11 continuous compliance |
| Silent discovery decay | Discovery emits evidence as a side effect of each run; expected-evidence baselines make a missing run, account or domain a deviation in its own right | PAT-0003 · RUN-0003 |
| Third-party exposure | **Designed, not validated.** Supplier agreements oblige declaration, change notification and offboarding support. Supplier-operated, enterprise-attributable assets enter the discovery set through authorized sources only, are linked to enterprise asset identifiers, accountable owners and business services, and are reconciled on a recorded cadence and on every notification. Enterprise names are retired before the supplier releases the resource. Discrepancies route to RUN-0003, and unclaimed or post-offboarding assets are escalated to Enterprise Cyber Command | EAODS-CTRL-000186 (Proposed) · RUN-0003 — **Finding F-2 remains open** until validated |

### Open findings

Under the library method a threat with no mapped mitigation is a finding, not a footnote. This entry opens two:

- **F-1 — DNS record lifecycle is ungoverned.** Volume 4 governs the certificate lifecycle; nothing equivalent existed for DNS records. **Status: Open — design registered, validation pending.** PAT-0005 (Proposed) defines record ownership and asset linkage, the lifecycle, retirement sequencing and verification, and dangling-record reconciliation, and is registered under STD-0001 with a `mitigates` edge under STD-0002. Registration records a designed mitigation only; scenario 3 (DNS) is not mitigated until PAT-0005 is implemented and validated with retained evidence. The control dependency that PAT-0005 recorded is addressed by registration, not by validation. [EAODS-CTRL-000185 DNS Record Lifecycle Integrity](../controls/EAODS-CTRL-000185-dns-record-lifecycle-integrity.md) (Proposed) supplies the `evidence_requirement` that RUN-0003 expects, and it defines validation criteria V1–V7, which retained evidence must satisfy before scenario 3 (DNS) can be reported mitigated.
- **F-2 — Third-party exposure has no inventory obligation.** Resolution requires a control placing supplier-operated, enterprise-attributable assets into the discovery set and the Knowledge Graph. **Status: Open — control registered, validation pending.** [EAODS-CTRL-000186 Third-Party Exposure Inventory](../controls/EAODS-CTRL-000186-third-party-exposure-inventory.md) (Proposed) defines the attribution bases, the supplier obligations, authorization-bounded discovery, linkage and provenance, the reconciliation cadence, discrepancy escalation and offboarding order. It is registered under STD-0001 with a `mitigates` edge under STD-0002. Registration records a designed mitigation only; scenario 6 is not mitigated until the control is implemented and its validation criteria V1–V10 are met with retained evidence.

Corrective workflows: [F-1 / issue #86](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/issues/86) and [F-2 / issue #87](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/issues/87). Enterprise Cyber Command is the accountable governance owner; implementation assignees and target dates await owner triage. Merge eligibility remains pending the library section 7 governance disposition.

Neither finding is closed by this entry, and neither may be closed by recording a risk acceptance in its place without the human approval that risk acceptance requires.

#### F-1 closure record

Every field below must be completed by a named human authority before F-1 can close. Automation does not fill, infer or default any of them.

| Field | Value |
|---|---|
| Implementing design | PAT-0005 DNS Record Lifecycle Governance (Proposed) |
| Implementing control | EAODS-CTRL-000185 DNS Record Lifecycle Integrity (Proposed) |
| Implementation assignee | Pending — Enterprise Cyber Command triage |
| Target date | Pending — Enterprise Cyber Command triage |
| PAT-0005 review decision (Enterprise Architecture Review Board) | Pending |
| EAODS-CTRL-000185 Architecture Review decision (Volume 11 control lifecycle) | Pending |
| Validation evidence (retained, integrity-verified) | Pending — none exists yet; must satisfy EAODS-CTRL-000185 validation criteria V1–V7 |
| F-1 closure decision (Enterprise Cyber Command) | Pending — finding Open / Unmitigated |

#### F-2 closure record

Every field below must be completed by a named human authority before F-2 can close. Automation does not fill, infer or default any of them.

| Field | Value |
|---|---|
| Implementing control | EAODS-CTRL-000186 Third-Party Exposure Inventory (Proposed) |
| Implementation assignee | Pending — Enterprise Cyber Command triage |
| Target date | Pending — Enterprise Cyber Command triage |
| EAODS-CTRL-000186 Architecture Review decision (Volume 11 control lifecycle) | Pending |
| Validation evidence (retained, integrity-verified) | Pending — none exists yet; must satisfy EAODS-CTRL-000186 validation criteria V1–V10 |
| F-2 closure decision (Enterprise Cyber Command) | Pending — finding Open / Unmitigated |

### Assumptions register

| Form | Assumption | Consequence if it fails |
|---|---|---|
| Control | EAODS-CTRL-000184 is implemented and effective on every exposed service, including administrative interfaces | Scenario 2 reverts to unmitigated; the entry returns to review |
| Control | EAODS-CTRL-000186 supplier obligations (declaration, change notification, offboarding support) are in force and honoured for every in-scope supplier | Scenario 6 falls back to enterprise-side discovery alone. That cannot see supplier assets carrying no enterprise name, address or certificate, so the entry returns to review |
| Telemetry | Discovery output is complete, attributable, time-synchronized and schema validated, so a gap in coverage is visible as missing evidence | Scenario 5 becomes undetectable; a data-quality regression becomes a threat-model regression |
| Governance | Risk acceptance for any residual exposure passes the mandatory human approval gate; no automation accepts it | An unmitigated exposure could be closed administratively rather than remediated |

## Residual risk

An asset is exposed and unknown for the interval between its creation and the next discovery run that reaches it; discovery cadence bounds that window but cannot eliminate it, and the defective-automation and governance-bypassing actors operate entirely inside it. Scenarios 3 (DNS) and 6 remain unmitigated pending findings F-1 and F-2 and are reported as open rather than as accepted. Even once validated, scenario 6 stays bounded by authorization. Enterprise-side discovery may not scan supplier systems without authorization, so detecting a compromised supplier-operated asset depends on the supplier's incident notification unless an authorized assessment is in place. Scenario 2 depends wholly on service identity verification being present on every exposed interface; where it is absent, discovery by an attacker is equivalent to access.

## Assurance hooks

- **Linkage gap.** The count of discovered assets with no enterprise asset identifier, emitted per discovery run into the External Attack Surface Inventory; any non-zero value is a deviation routed through RUN-0003.
- **Discovery coverage.** Run-completion evidence for every account, domain and supplier in the discovery scope, checked against an expected-evidence baseline under PAT-0003; a missing run is itself a deviation.
- **Certificate expiry.** Continuous certificate-expiration monitoring under Volume 4.
- **Executive reporting.** Enterprise attack surface trend and critical asset exposure on the Executive Control Tower, drawn from the Exposure Intelligence Register.

These hooks are **advisory** until the discovery evidence they rely on reaches integrity-verified quality. Until then, Executive Control Tower views built on them must say so rather than present attack-surface posture as validated.

## Sources

Paths beginning `history/…` expand to `history/original-sources/EAODS_AI_Operator_Suite_transmissions/`.

| Source (repo-relative) | Contribution |
|---|---|
| `history/…/units/v5.0-v6.6/EAODS-v6.3-alpha-enterprise-threat-intelligence-exposure-intelligence-and-attack-surface-management-architecture-standard.md` | EASM discovery set; Knowledge Graph linkage requirement; CTEM lifecycle; weighted exposure prioritization inputs; exposure correlation chain; Executive Control Tower exposure views; Artifact Factory outputs |
| `docs/frameworks/EAODS-v17.3/volume-02-service-catalog-apis.md` | All services register within the Enterprise Service Registry |
| `docs/frameworks/EAODS-v17.3/volume-04-identity-zero-trust.md` | Certificate lifecycle; continuous certificate-expiration monitoring |
| `docs/frameworks/EAODS-v17.3/volume-06-knowledge-graph-digital-twin.md` | Enterprise assets as a governed entity domain; relationships attributable to an authoritative source |
| `docs/frameworks/EAODS-v17.3/volume-11-control-catalog.md` | Continuous compliance over architecture deviations; corrective engineering workflows |
| `docs/threat-models/threat-model-library.md` | Entry method, Band 1 candidate definition, actor classes, assumptions register, unmapped-mitigation rule |
