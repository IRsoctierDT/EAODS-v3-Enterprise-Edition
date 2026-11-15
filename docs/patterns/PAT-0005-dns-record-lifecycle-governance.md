# PAT-0005 — DNS Record Lifecycle Governance

**Domain:** Exposure management · **Status:** Proposed — pending Enterprise Architecture Review Board review · **Source:** EAODS v17.3 Volume 4 certificate lifecycle (lifecycle model), Volume 2 service registration, Volume 6 Knowledge Graph, Volume 11 continuous compliance; EAODS v6.3 External Attack Surface Management (DNS records in the discovery set); THR-0004 finding F-1

## Context

DNS records name enterprise resources on the internet, and every name is enterprise-attributable whether or not the resource behind it still belongs to the enterprise. Volume 4 governs the full lifecycle of certificates — issuance, validation, rotation, renewal, revocation, archival, with expiration continuously monitored — but no equivalent lifecycle exists for the DNS records those certificates are issued against. THR-0004 records the consequence as finding F-1: a record can outlive the resource it names, leaving an enterprise name that resolves to something the enterprise no longer controls (THR-0004 scenario 3).

## Problem

How does the enterprise guarantee that every public DNS record has an accountable owner and a live, enterprise-controlled target, and that a name is always retired before — never after — the resource it points to is released?

## Solution

Treat each public DNS record as a governed object with the same lifecycle discipline Volume 4 applies to certificates, bound to the resource it names.

### 1. Ownership and linkage

Every public DNS record has exactly one ownership record, created before the DNS record is published. The ownership record carries:

| Attribute | Purpose |
|---|---|
| Record name and type | What is published |
| Target | What the name resolves to |
| Owning service (`SVC-` identifier) | Accountable service in the Enterprise Service Registry (Volume 2) |
| Linked asset (`KG-` identifier) | The target resource as an enterprise asset in the Knowledge Graph (Volume 6) |
| Accountable owner | The engineering owner of the owning service |
| Originating change reference | The approved change that created or last modified the record |
| Lifecycle state | One of the states in section 2 |
| Last verification timestamp | When the record was last confirmed to match its target and ownership |

A record whose target cannot be linked to a registered asset is not published. Linkage precedes publication for the same reason THR-0004 makes linkage precede prioritization: an object the enterprise cannot name cannot be governed.

### 2. Lifecycle states

| State | Entry condition | Exit condition |
|---|---|---|
| Requested | Ownership record created through an approved change | Target resource exists and is linked; record published |
| Active | Record published and verified against its ownership record | Change approved (returns to Active after verification) or retirement begins |
| Retiring | Retirement of the record or of its target resource approved | Record removed from the authoritative zone and removal verified |
| Retired | Removal verified | Ownership record archived after the retention period |
| Archived | Retention period reached | — (terminal; the ownership record is retained as history, never reused) |

Creation and change follow the same rule: the ownership record is updated by the approved change, and the record is re-verified before it returns to Active. A change that alters the target without updating the linked asset is a deviation.

### 3. Retirement sequencing

Resource retirement and DNS cleanup are a single governed sequence, executed in this order:

1. **Identify dependants.** Query the Knowledge Graph for every DNS record linked to the resource being retired.
2. **Move each record to Retiring** under the retirement change.
3. **Remove the records** from the authoritative zone.
4. **Verify removal.** Confirm that each name no longer resolves to the retiring resource; record the verification as evidence.
5. **Revoke certificates** issued for the retired names under the Volume 4 certificate lifecycle.
6. **Release the resource** only after steps 4 and 5 succeed.
7. **Move each record to Retired** and emit retirement evidence.

The ordering rule is the core of the pattern: **no resource is released while an enterprise name still points to it.** A retirement that cannot complete step 4 halts before step 6 and is handled as a deviation.

Removing a production DNS record is a production configuration change and a destructive operation, both of which require human approval under the platform governance model. The approval is carried by the retirement change; automation executes the approved sequence but never initiates a removal on its own authority.

### 4. Reconciliation and dangling-record detection

A continuous reconciliation compares three sources: the contents of every authoritative zone the enterprise operates, the ownership records, and asset state in the Knowledge Graph. It classifies every disagreement:

| Class | Condition | Handling |
|---|---|---|
| Orphaned | A published record has no ownership record | Architecture deviation → RUN-0003 |
| Dangling | A record's target is retired, released, or no longer linked to a registered asset | Trust-boundary exposure → RUN-0003 with immediate Enterprise Cyber Command escalation (RUN-0003 step 3) |
| Drifted | A record's published target differs from its ownership record | Architecture deviation → RUN-0003 |
| Stale verification | Last verification is older than the reconciliation interval | Deviation in its own right, under the PAT-0003 expected-evidence baseline |

Automation may detect, classify, correlate and recommend remediation. It may not remove a record, accept the residual exposure, or close a deviation; those remain human decisions under RUN-0003 step 7 and the risk-acceptance gate.

### 5. Evidence

Each lifecycle transition, each retirement verification (section 3, step 4) and each reconciliation run emits evidence to Continuous Assurance as a side effect of running (PAT-0003). Reconciliation run-completion evidence is itself on the expected-evidence baseline, so a reconciliation that stops running is detected as missing evidence rather than read as a clean result. Corrective evidence for a dangling or orphaned record is the RUN-0003 evidence set: detection record, severity classification, corrective workflow reference, re-validation result, and closure decision.

## Structure

```mermaid
flowchart TD
    A[Approved change] --> B[Ownership record: SVC + KG linkage]
    B --> C[Publish record: Active]
    C --> D[Continuous reconciliation: zones vs ownership vs Knowledge Graph]
    D -->|orphaned / drifted| E[RUN-0003 deviation]
    D -->|dangling| F[RUN-0003 + immediate Enterprise Cyber Command escalation]
    G[Approved resource retirement] --> H[Records to Retiring]
    H --> I[Remove records and verify]
    I --> J[Revoke certificates: Volume 4]
    J --> K[Release resource]
    K --> L[Records Retired]
    C & D & I & L -->|evidence| M[Continuous Assurance: PAT-0003]
```

## Consequences

- The window in which an enterprise name points to an uncontrolled resource is closed for planned retirements by ordering, and bounded for unplanned ones by the reconciliation interval.
- Retirement becomes slower and stricter: a resource cannot be released while any linked record fails verification.
- The pattern depends on complete zone visibility. A zone the reconciliation cannot read is a blind spot; under PAT-0003 its missing run-completion evidence must surface as a deviation, never as a clean result.
- RUN-0003's precondition that the affected control carries a defined `evidence_requirement` is addressed by EAODS-CTRL-000185 DNS Record Lifecycle Integrity (Proposed), which this pattern implements. RUN-0003 correlates DNS deviations to that control provisionally until the control passes Architecture Review.

## Validation status

This pattern is a design. It has not been implemented or validated, and it does not by itself mitigate THR-0004 scenario 3.

A read-only reference implementation of the section 4 reconciliation is in the repository at `tools/dns_reconcile/`. It classifies orphaned, dangling, drifted and stale-verification records, fails closed on invalid input, and emits one integrity-hashed evidence record per run for PAT-0003. The tool can produce validation evidence; it has not yet been run against enterprise zones, so no validation evidence exists. The evidence that validation must produce is defined by the validation criteria of EAODS-CTRL-000185. Finding F-1 stays open until the closure criteria recorded in THR-0004 are met, including validation with retained evidence and a recorded review decision.

## Governing controls

- Volume 4 certificate lifecycle (lifecycle model and step 5 revocation)
- Volume 11 continuous compliance and architecture exception governance
- [EAODS-CTRL-000185](../controls/EAODS-CTRL-000185-dns-record-lifecycle-integrity.md) — DNS Record Lifecycle Integrity (Preventive, Detective; Proposed), implemented by this pattern

## Related objects

- THR-0004 scenario 3 and finding F-1 · EAODS-CTRL-000185 · RUN-0003 deviation response · PAT-0003 evidence pipeline · STD-0001 · STD-0002
