# thirdparty_reconcile — EAODS-CTRL-000186 third-party exposure reconciliation

Reference implementation of requirements R6, R7 and R10 of control
[EAODS-CTRL-000186 Third-Party Exposure Inventory](../../docs/controls/EAODS-CTRL-000186-third-party-exposure-inventory.md)
(Proposed). It is the tooling step toward closing THR-0004 finding F-2 (issue #87).

> **Status.** This tool can produce F-2 validation evidence. It does not close
> F-2. Closure needs several things: the tool must run against real supplier
> declarations and enterprise-side discovery; the evidence must be retained and
> must meet the control's validation criteria V1–V10; the control must pass
> Architecture Review; and Enterprise Cyber Command must record a decision (see
> the F-2 closure record in THR-0004). The tool implements the control as
> Proposed. If review changes the control, the tool changes with it.

## What it does

For every supplier on the scope baseline, the tool compares three sources:

1. the supplier's **inventory declaration**;
2. **enterprise-side discovery**;
3. the **Knowledge Graph**.

It then classifies every disagreement:

| Class | Condition | Route | Escalation |
|---|---|---|---|
| `undeclared` | Observed, but no active supplier declares it, and it is not registered as enterprise-operated | RUN-0003 deviation | **Immediate** if it is also not registered in the Knowledge Graph (nobody claims it) |
| `unlinked` | Declared, but not registered, registered to another supplier, registered as enterprise-operated, or missing an accountable owner or business service | RUN-0003 architecture deviation | — |
| `uncorroborated` | Declared, or registered to an active supplier, but not observed by enterprise-side discovery | RUN-0003 deviation | — |
| `post_offboarding` | Still observed, declared or registered as active after the supplier relationship ended, or after the asset was retired (withdrawn from scope) | RUN-0003 trust-boundary exposure | **Immediate** |
| `stale` | The declaration or the discovery coverage is older than the supplier's interval, or is dated in the future | PAT-0003 expected-evidence deviation | — |
| `coverage_gap` (R10) | No declaration from an active supplier, or discovery skipped or failed for a supplier | PAT-0003 expected-evidence deviation | — |

One asset can carry more than one finding; for example, a declared asset can be both unlinked and uncorroborated. Assets that the Knowledge Graph registers as enterprise-operated are outside this control and are skipped, unless a supplier declares one.

## What it never does

- **No contact with supplier systems (R3).** It makes no network connections, no DNS queries and no scans, and it starts no subprocesses. It reads local JSON exports only.
- **No unauthorized evidence.** An observation from `authorized_assessment` with no `authorization_ref` **fails the run**, so unauthorized third-party contact can never become evidence (EAODS v4.18).
- **No self-corroboration (R9).** Observations are accepted only from allowlisted enterprise-side sources. Supplier declarations and notifications are never observations, so a supplier cannot corroborate its own declaration.
- **No changes.** It never edits declarations, Knowledge Graph records or contracts, never contacts a supplier, and never closes a deviation.
- **No overwrites.** The evidence file is created exclusively, and an existing file is never overwritten.

## What it does not check

These parts of the control need human or document evidence that the tool cannot see:

- **R1 contractual obligations, or exception status (V2):** this is the contract owner's record.
- **R5 notification windows:** these are contract terms. A notification should trigger a run; the tool does not track the window itself.
- **R8 offboarding order (V6):** this comes from the offboarding change record. The tool detects the result of an offboarding that went wrong (`post_offboarding`), not the order of steps.
- **Validity of an `authorization_ref`:** the tool checks that a reference is present, not that the authorization behind it is genuine or in scope. That is the v4.18 workflow's job.

## Usage

Python 3.11 or later, standard library only.

```bash
python tools/thirdparty_reconcile/thirdparty_reconcile.py reconcile \
  --baseline exports/supplier-baseline.json \
  --declarations exports/supplier-declarations.json \
  --discovery exports/discovery.json \
  --assets exports/kg-assets.json \
  --output evidence/thirdparty-reconciliation-$(date -u +%Y%m%dT%H%M%SZ).json

python tools/thirdparty_reconcile/thirdparty_reconcile.py verify evidence/thirdparty-reconciliation-<timestamp>.json
```

There is no command-line interval. Each supplier's `reconciliation_interval_hours` comes from the baseline. It is required, has **no default**, and must be 1 to 8784 hours. EAODS-CTRL-000186 leaves the value to the control owner.

| Exit code | Meaning |
|---|---|
| 0 | Run complete, no findings |
| 1 | Run complete, findings present |
| 2 | Run **failed**: invalid input or arguments, or the evidence file already exists |
| 3 | `verify`: integrity digest does not match |

A failed run still writes an evidence record with `run_status: "failed"`, so a broken reconciliation shows up as a failure and never as a clean result.

Try it on the shipped examples, which trigger every class:

```bash
E=tools/thirdparty_reconcile/examples
python tools/thirdparty_reconcile/thirdparty_reconcile.py reconcile --baseline $E/baseline.json \
  --declarations $E/declarations.json --discovery $E/discovery.json --assets $E/assets.json --output -
```

The example timestamps are fixed. If you run them much later, the declarations and coverage also report `stale`. That is expected.

## Input formats

All inputs are JSON. The following are rejected, never repaired:

- unknown fields and duplicate keys;
- `NaN` and `Infinity`, and booleans in numeric fields;
- timezone-naive timestamps;
- malformed or wildcard locators;
- networks with host bits set;
- attribution claims outside the baseline.

An asset is identified by its **locator kind** and **value**. Hostnames are compared lowercase with any trailing dot removed. Addresses are compared in canonical form. Certificates are identified by their SHA-256 fingerprint: 64 hex digits, compared lowercase.

Each locator carries the **attribution basis** that makes it enterprise-attributable (control Scope), and the basis must agree with the locator:

| Basis | Locator kind | Checked against the baseline |
|---|---|---|
| `name` | `hostname` | Must equal, or sit under, an `enterprise_domains` entry. `notexample.com` does not match `example.com` |
| `address` | `address` | Must fall inside an `enterprise_networks` entry |
| `certificate` | `certificate` | — |
| `service` | `hostname` | — (for example, a supplier-domain host presented as a registered service) |

**Supplier scope baseline** (V1). Keep ended suppliers on the baseline with `relationship_state: "ended"` until a final reconciliation is clean. An active Knowledge Graph asset that names a supplier missing from the baseline fails the run.

```json
{"enterprise_domains": ["example.com"],
 "enterprise_networks": ["192.0.2.0/24", "2001:db8::/32"],
 "suppliers": [{"supplier": "KG-000950", "name": "Example Status Pages",
   "relationship_state": "active", "reconciliation_interval_hours": 168}]}
```

**Inventory declarations.** There is one declaration per supplier, and each supplier must be on the baseline. An empty `assets` list is a valid declaration of nothing.

```json
{"declarations": [{"supplier": "KG-000950", "declared_at": "2026-11-14T09:00:00Z",
  "assets": [{"kind": "hostname", "value": "status.example.com", "basis": "name"}]}]}
```

**Enterprise-side discovery.** `coverage` records discovery completion for each supplier (R10). `source` must be one of the following:

- `enterprise_dns_zone`
- `enterprise_certificate_inventory`
- `enterprise_address_registry`
- `enterprise_service_registry`
- `authorized_assessment`, which also needs an `authorization_ref`

```json
{"exported_at": "2026-11-15T10:00:00Z",
 "coverage": [{"supplier": "KG-000950", "status": "complete", "completed_at": "2026-11-15T09:00:00Z"}],
 "observations": [{"kind": "hostname", "value": "status.example.com", "basis": "name",
   "source": "enterprise_dns_zone", "observed_at": "2026-11-15T09:00:00Z", "authorization_ref": null}]}
```

**Knowledge Graph asset records.** Export **every** registered record that matches a discovered locator, including enterprise-operated ones. Otherwise the enterprise's own assets are reported as unclaimed `undeclared` findings. That is noisy, but it fails closed.

- `provenance` carries the six Volume 6 fields.
- `operator` is `supplier` or `enterprise`; `supplier` is required for the first and forbidden for the second.
- `accountable_owner` and `service` may be `null`. A null on a supplier-operated asset is reported as `unlinked`, not rejected.

```json
{"assets": [{"id": "KG-000960", "kind": "hostname", "value": "status.example.com", "basis": "name",
  "operator": "supplier", "supplier": "KG-000950", "accountable_owner": "Platform Engineering",
  "service": "SVC-00387", "state": "active",
  "provenance": {"originating_source": "supplier_declaration", "ingested_at": "2026-11-14T10:00:00Z",
    "validation_status": "corroborated", "transformation_history": ["normalized locator"],
    "approving_authority": "Platform Engineering", "trust_score": 0.9}}]}
```

Identifier formats follow the STD-0001 registry: `KG-` plus 6 digits for suppliers and assets, and `SVC-` plus 5 digits for services. No supplier-specific prefix exists (see the control's open design questions).

## Evidence record

Each run emits one JSON record for Continuous Assurance (PAT-0003). Its format matches `tools/dns_reconcile`:

- `evidence_id`, `event_type` (`third_party_reconciliation_run`), `source_system`, `collection_method`, `generated_at` (UTC), `run_status`.
- `governing_objects` (`EAODS-CTRL-000186`, `THR-0004`), so RUN-0003 step 1 can correlate each deviation to its control.
- `related_entities`: the supplier, Knowledge Graph and service identifiers named in findings.
- `parameters`: the per-supplier intervals used.
- `inputs`: the role, **file basename only**, and SHA-256 of every input.
- `summary`: suppliers and assets evaluated, per-class counts, and `immediate_escalations`.
- `findings`: each with its `class`, `requirement` (R7 or R10), `route`, `escalation`, supplier, locator and detail.
- `errors`.
- `integrity`: a SHA-256 digest over the canonical JSON of everything else, checked by `verify`.

The digest detects accidental or naive edits. It is **not a signature**: anyone who can rewrite the file can recompute it. For certification-grade evidence (V9), store records append-only and have the evidence pipeline sign or countersign them on receipt. This is the THR-0003 assurance-evidence-tampering boundary.

## Security notes

| Requirement | How it is met |
|---|---|
| Validate input; reject, don't repair | Allowlisted schema per document; strict types (booleans rejected as numbers), lengths, enums, identifier formats and timestamps; duplicate keys, `NaN` and control characters rejected; attribution bases checked against the baseline |
| Fail closed | Any validation error, including an assessment observation without authorization, gives a `failed` evidence record and exit 2; no partial results are emitted as complete |
| Least privilege; no third-party contact | Read-only file access plus one exclusive create; no network, subprocess, `eval` or deserialization of objects (`json` only) |
| Resource limits | 64 MiB per input file; 500,000 items per list; bounded string lengths. Domain and network membership take a constant number of lookups per locator, so cost grows linearly with input size |
| No secrets | Needs no credentials. Exports should not contain secrets; the tool copies only identifiers, locators and owner names into evidence |
| Error handling | Errors name the field and the problem; local paths are not written into evidence |

**What the operator still has to provide:**

- read-only export steps for declarations, discovery and the Knowledge Graph, using credentials kept in a secret manager. The export steps use those credentials; this tool never does;
- discovery that itself stays within R3. This tool rejects unauthorized assessment evidence but cannot stop an unauthorized scan from happening upstream;
- a fixed run schedule per supplier, plus a run on every supplier notification, so a missed run appears as missing evidence under PAT-0003;
- append-only, access-controlled storage for evidence;
- routing of exit code 1 into RUN-0003, with `escalation: "immediate"` findings paging Enterprise Cyber Command.

## Tests

```bash
python -m unittest discover -s tools/thirdparty_reconcile
```

The suite runs in the required `validate` CI check and in `scripts/run_checks.sh`.
