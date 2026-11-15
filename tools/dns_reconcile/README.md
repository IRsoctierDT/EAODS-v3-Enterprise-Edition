# dns_reconcile — PAT-0005 DNS record reconciliation

Reference implementation of the reconciliation described in
[PAT-0005 DNS Record Lifecycle Governance](../../docs/patterns/PAT-0005-dns-record-lifecycle-governance.md),
section 4, and of requirement R4 of control
[EAODS-CTRL-000185 DNS Record Lifecycle Integrity](../../docs/controls/EAODS-CTRL-000185-dns-record-lifecycle-integrity.md)
(Proposed). It is the tooling step toward closing THR-0004 finding F-1 (issue #86).

> **Status.** This tool can produce F-1 validation evidence. It does not close
> F-1. Closure needs the tool to run against the enterprise's real zones, the
> evidence to be retained and to meet the EAODS-CTRL-000185 validation criteria
> V1–V7, PAT-0005 and the control to pass review, and a recorded Enterprise
> Cyber Command decision (see the F-1 closure record in THR-0004).

## What it does

It compares three inputs and classifies every published record that disagrees:

| Class | Condition | Route (PAT-0005 §4) |
|---|---|---|
| `orphaned` | Published record has no ownership record | RUN-0003 architecture deviation |
| `dangling` | Linked asset is `retired`, `released`, or not registered | RUN-0003 **with immediate Enterprise Cyber Command escalation** |
| `drifted` | Published values differ from recorded targets, or the record is still published while its lifecycle state is `Retired`/`Archived` | RUN-0003 architecture deviation |
| `stale_verification` | Never verified, verified longer ago than the interval, or verified "in the future" | PAT-0003 expected-evidence deviation |

One record can carry more than one finding. For example, a released target that has also drifted produces both.

## What it never does

- **No changes.** It never removes, edits or creates DNS records, and it never closes a deviation. PAT-0005 reserves removal for a human-approved change, and closure for RUN-0003 step 7.
- **No network.** It makes no DNS queries and no API calls, and starts no subprocesses. It reads local JSON exports only.
- **No overwrites.** The evidence file is created exclusively, and an existing file is never overwritten.

## Usage

Python 3.11 or later, standard library only.

```bash
python tools/dns_reconcile/dns_reconcile.py reconcile \
  --zone exports/zone-example.com.json \
  --zone exports/zone-example.org.json \
  --ownership exports/ownership.json \
  --assets exports/assets.json \
  --max-verification-age-hours 24 \
  --output evidence/dns-reconciliation-$(date -u +%Y%m%dT%H%M%SZ).json

python tools/dns_reconcile/dns_reconcile.py verify evidence/dns-reconciliation-<timestamp>.json
```

`--max-verification-age-hours` is required and has **no default**. PAT-0005 does not fix a reconciliation interval, so the owner must set one; the allowed range is 1 to 8784 hours.

| Exit code | Meaning |
|---|---|
| 0 | Run complete, no findings |
| 1 | Run complete, findings present |
| 2 | Run **failed**: invalid input or arguments, or the evidence file already exists |
| 3 | `verify`: integrity digest does not match |

A failed run still writes an evidence record with `run_status: "failed"`, so a broken reconciliation shows up as a failure and never as a clean result.

Try it on the shipped examples, which trigger every class:

```bash
E=tools/dns_reconcile/examples
python tools/dns_reconcile/dns_reconcile.py reconcile --zone $E/zone-example.com.json \
  --ownership $E/ownership.json --assets $E/assets.json \
  --max-verification-age-hours 24 --output -
```

The example timestamps are fixed. Run them much later and every example record also reports `stale_verification`. That is expected.

## Input formats

All inputs are JSON. **Unknown fields, duplicate keys, `NaN`/`Infinity`, timezone-naive timestamps, malformed names and non-allowlisted record types are rejected, never repaired.** Names are compared lowercase with any trailing dot removed. A/AAAA addresses are compared in canonical form, and MX/SRV hosts are compared as normalized names. TXT and CAA values are compared exactly.

**Zone export**, one file per authoritative zone. Every record must sit inside the zone, and a name/type pair may appear only once across all zone files.

```json
{"zone": "example.com", "exported_at": "2026-10-12T11:00:00Z",
 "records": [{"name": "www.example.com.", "type": "CNAME", "values": ["app.example.net."]}]}
```

Allowed types: `A AAAA CNAME ALIAS MX NS TXT SRV CAA`. Converting a DNS provider's export into this format is the operator's job. Keep that adapter read-only too.

**Ownership records** use the PAT-0005 §1 attributes. There is exactly one record per name/type pair.

```json
{"records": [{"name": "www.example.com", "type": "CNAME", "targets": ["app.example.net"],
  "owning_service": "SVC-00387", "linked_asset": "KG-000942",
  "accountable_owner": "Platform Engineering", "change_reference": "CHG-1001",
  "lifecycle_state": "Active", "last_verified": "2026-10-12T06:00:00Z"}]}
```

`lifecycle_state` must be one of `Requested Active Retiring Retired Archived`. `last_verified` may be `null` only when the state is `Requested`. Identifier formats follow the STD-0001 registry: `SVC-` plus 5 digits, and `KG-` plus 6 digits.

**Knowledge Graph asset state**

```json
{"assets": [{"id": "KG-000942", "state": "active"}]}
```

`state` must be one of `active retired released`.

## Evidence record

Each run emits one JSON record for Continuous Assurance (PAT-0003). It contains:

- `evidence_id`, `event_type` (`dns_reconciliation_run`), `source_system`, `collection_method`, `generated_at` (UTC), `run_status`
- `governing_objects` (`EAODS-CTRL-000185`, `PAT-0005`, `THR-0004`), so RUN-0003 step 1 can correlate each deviation to its control, and `related_entities`, the `SVC-`/`KG-` IDs named in findings
- `inputs`: the role, **file basename only**, and SHA-256 of every input, so the evidence can be tied to the exact exports it judged without leaking local paths
- `summary`, `findings` and `errors`
- `integrity`: a SHA-256 digest over the canonical JSON of everything else, checked by `verify`

The digest detects accidental or naive edits. It is **not a signature**: anyone who can rewrite the file can recompute it. For certification-grade evidence, store records append-only and have the evidence pipeline sign or countersign them on receipt. This is the THR-0003 assurance-evidence-tampering boundary.

Fields that the evidence framework assigns at ingestion, such as classification, retention policy, confidence and lifecycle state, are deliberately left out. The tool does not guess them.

## Security notes

| Requirement | How it is met |
|---|---|
| Validate input; reject, don't repair | Allowlisted schema per document; strict types, lengths, record types, identifier formats and timestamps; duplicate keys, `NaN` and control characters rejected |
| Fail closed | Any validation error gives a `failed` evidence record and exit 2; no partial results are emitted as complete |
| Least privilege | Read-only file access plus one exclusive create; no network, subprocess, `eval` or deserialization of objects (`json` only) |
| Resource limits | 64 MiB per input file; 500,000 items per list; bounded string lengths |
| No secrets | Needs no credentials. Ownership exports should not contain secrets; the tool copies only IDs, names and values into evidence |
| Error handling | Errors name the field and the problem; local paths are not written into evidence |

**What the operator still has to provide:**
- read-only export credentials for the DNS providers, kept in a secret manager, used by the export step and never by this tool;
- a fixed run schedule, so a missed run appears as missing evidence under PAT-0003;
- append-only, access-controlled storage for evidence;
- routing of exit code 1 into RUN-0003, with `dangling` findings paging Enterprise Cyber Command.

## Tests

```bash
python -m unittest discover -s tools/dns_reconcile
```

The suite runs in the required `validate` CI check and in `scripts/run_checks.sh`.
