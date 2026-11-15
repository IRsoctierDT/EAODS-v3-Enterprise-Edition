# Engineering Control Register

The reference control catalog is defined by EAODS v17.3 [Volume 11](../frameworks/EAODS-v17.3/volume-11-control-catalog.md). Volume 11 sets the control schema, the classification model, the control lifecycle and the traceability matrix, and it publishes the canonical control EAODS-CTRL-000184. Volume 11 is a migrated framework volume. Its canonical content and control identifiers are preserved, not amended, as the historical [mapping matrix](../history/03_CANONICAL_MAPPING_MATRIX.md) requires.

Controls registered after migration are recorded in this register. Each entry applies the Volume 11 schema unchanged and is subordinate to Volume 11. If the register and Volume 11 conflict, Volume 11 prevails and the register entry is defective.

## Control index

| ID | Control | Domain | Classification | Status | Defined in |
|---|---|---|---|---|---|
| EAODS-CTRL-000184 | Service Identity Verification | Identity | Preventive | Canonical | [Volume 11](../frameworks/EAODS-v17.3/volume-11-control-catalog.md#canonical-engineering-control) |
| [EAODS-CTRL-000185](EAODS-CTRL-000185-dns-record-lifecycle-integrity.md) | DNS Record Lifecycle Integrity | Security engineering | Preventive, Detective | Proposed | This register |
| [EAODS-CTRL-000186](EAODS-CTRL-000186-third-party-exposure-inventory.md) | Third-Party Exposure Inventory | Security engineering | Directive, Preventive, Detective | Proposed | This register |

## Entry structure

Every entry documents: **Control definition (Volume 11 schema) · Scope · Control requirements · Evidence requirement · Validation criteria · Lifecycle status · Traceability · Related objects · Sources**.

## Registering a control

1. Confirm that an existing artifact requires the control (a pattern, a threat-model finding or a runbook precondition) and that neither Volume 11 nor this register already holds it.
2. Mint the next `EAODS-CTRL-` identifier from the registry sequence at authoring. Identifiers are six digits wide and are never reused.
3. Author the entry with every Volume 11 schema field. A field that needs a decision from the control owner is marked pending, never defaulted.
4. Register the control's `implements`, `applies_to` and `mitigates` edges in the STD-0002 relationship graph.
5. Enter at the Control Definition stage with Proposed status, and pass documentation validation and the Architecture Review stage of the Volume 11 control lifecycle.
6. Do not report a control as effective until evidence from its Validation stage is retained.

**Numbering.** EAODS-CTRL-000184 is the only control identifier published in Volume 11, and the only one anywhere in the recovered historical corpus, including the recovered deliverable archives. This register therefore mints upward from 000185. Lower numbers are not allocated here, so that a register entry can never collide with recovered Volume 11 material.
