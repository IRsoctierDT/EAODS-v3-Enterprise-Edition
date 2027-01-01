---
title: EAODS v1.1.0 Release Readiness and Security Review
document_id: EAODS-GOV-REL-002
version: 0.1.0
status: draft
owner: Program Owner
review_gate: Program Owner executive approval
governing_architecture: EAODS v17.3 Volume 10
related:
  - CHANGELOG.md
  - docs/governance/ROADMAP.md
  - docs/governance/release-readiness-v1.0.0.md
  - .github/workflows/docs-quality.yml
---

# EAODS v1.1.0 Release Readiness and Security Review

## 1. Purpose

This record is the evidence package for the proposed v1.1.0 release of EAODS
Enterprise Edition. It follows the structure of the v1.0.0 record
(EAODS-GOV-REL-001) and states what was verified, how, and what remains open,
so the approval decision is made against measured facts.

It is a **draft**. No approval, tag or publication is asserted. Every state
below was measured on 2027-01-01 against `main` at commit `a3b4478`; anything
that could not be measured is marked **Not verified**.

## 2. Readiness against the release criteria

| Criterion | State | Evidence |
|---|---|---|
| Critical roadmap items complete | Partly met | Repository-maturity items are complete. Three THR-0004 governance items are open and are disclosed in section 6 |
| All documentation validated | Met | `scripts/run_checks.sh` passes locally; `validate` is green on `main` |
| CI/CD pipelines passing | Met | `validate`, Scorecard and the CodeQL analyses pass on `main` |
| Security review completed | Met — with findings | Section 4. Finding R-1 needs an owner decision before approval |
| Release notes prepared | Met | `CHANGELOG.md` §1.1.0 |
| Version tagged | Pending | Owner action after approval |
| GitHub Release published | Pending | Published by the release workflow on tag |
| GitHub Pages updated | Automatic | `pages.yml` deploys on merge to `main` |
| Executive approval | **Pending** | Section 7 |

## 3. Documentation quality gate

`scripts/run_checks.sh` mirrors the `validate` CI job. Since v1.0.0 the gate
has gained a control-register validator and the unit tests of the two
reconciliation tools. Measured result on `a3b4478`:

| Check | Result |
|---|---|
| Strict MkDocs build | Pass, no warnings |
| Front-matter validation | Pass — 12 framework documents |
| Traceability validation | Pass — 33 cited identifiers, 38 graph edges, 15 registered prefixes |
| Preserved-source integrity | Pass — 576 files match their registered digests (added after finding R-5) |
| Tool unit tests | Pass — `tools/dns_reconcile` (27 tests) and `tools/thirdparty_reconcile` (38 tests) |

## 4. Security review

### 4.1 Verified

| Check | Result |
|---|---|
| GitHub Actions pinning | Every `uses:` reference in the five workflows is pinned to a full commit SHA. This closes the residual accepted under v1.0.0 finding F-1 |
| Workflow permissions | Least privilege — `contents: read` default in `docs-quality.yml`, `release.yml` and `codeql1.yml`; elevation only where required. `scorecard.yml` uses `read-all` |
| Static analysis | `codeql1.yml` analyzes `actions` and `python` with the security-and-quality suite and uploads to code scanning. CodeQL default setup is off |
| Secret scanning with push protection | Enabled |
| Dependabot security updates | Enabled |
| Dependabot version updates | Configured for `pip` and `github-actions`, monthly. The configuration was empty from 2026-12-09 until it was restored on 2027-01-01 |
| Private vulnerability reporting | Enabled. This closes v1.0.0 finding F-3 |
| Rules on `main` | Two active rulesets: branch deletion and force pushes blocked; pull request required with code-owner review; CodeQL and Scorecard code-scanning results required |

### 4.2 Findings

| ID | Finding | Severity | Disposition |
|---|---|---|---|
| R-1 | The `validate` check is not a required status check on `main`. Neither active ruleset has a required-status-check rule, and classic branch protection is off. The v1.0.0 record lists a required status check as verified, so this is a regression. The roadmap and the OpenSSF self-assessment still state that `validate` is enforced. | Moderate | **Open.** Repository setting; owner decision. |
| R-2 | The `protection` ruleset lets the repository admin role and five integrations bypass it in all cases. One commit (`e2143cb`, 2026-12-09) reached `main` without a pull request, before that ruleset existed. | Low | **Open.** Owner decision on the bypass list. |
| R-3 | Signed commits are not required on `main`. Carried from v1.0.0 finding F-2. | Low | **Accepted** at v1.0.0; unchanged. |
| R-4 | Open code-scanning and Dependabot alerts were **not verified**: the review had no API access to them. | Unknown | **Open.** The owner confirms the Security tab before approval. |
| R-5 | One preserved historical source did not match its registered checksum. See section 5. | Moderate | **Remediated 2027-01-01.** The original bytes were restored from tag `v1.0.0`, and `scripts/validate_preserved_sources.py` now fails the `validate` job on any mismatch. |
| R-6 | The release workflow has not run since v1.0.0 and can only be exercised by pushing a tag. | Low | **Open.** Accepted risk or owner-run rehearsal. |
| R-7 | Generated PDFs are not verified for tagging or reading order. Carried from v1.0.0 finding F-4. | Low | **Open.** |

R-1 contradicts statements this repository publishes about itself. It is
the finding to resolve, or to accept explicitly, before approval. R-5 was
the other such finding and is remediated.

## 5. Content integrity

| Property | State |
|---|---|
| Exception queue | 18 of 18 closed; unchanged since v1.0.0 |
| Framework volumes | 12 v17.3 volumes; unchanged since v1.0.0 |
| Preserved sources | `history/migration/checksums.sha256` registers 599 files under `history/original-sources/` and `history/source-archives/`. 576 are tracked in git; the other 23 (archives, `.DS_Store`, bytecode) are excluded by `.gitignore`, as at v1.0.0. At first measurement 575 of the 576 matched. After the restoration below, **all 576 match.** |

The mismatch is
`history/original-sources/EAODS-v3-repository-upgrade/requirements-docs.txt`.
A Dependabot pull request (PR #76, merged 2026-09-08) changed its
`mkdocs-material` pin from 9.6.14 to 9.7.7. The file at tag `v1.0.0` matches
the registered digest; the file on `main` does not. Preserved sources are
never to be rewritten, so this was recorded as finding R-5. The original
bytes were restored from `v1.0.0` on 2027-01-01, and a validator in the
`validate` job now checks every registered preserved file on each pull
request.

The restored file pins `mkdocs-material==9.6.14`. It is frozen evidence and
is never installed, but Dependabot may raise an alert on it again. Such an
alert needs a recorded owner disposition; it must not be resolved by editing
the file.

## 6. Known limitations at release

1. THR-0004 Unmanaged External Attack Surface Exposure is **Proposed**. The
   Enterprise Cyber Command review and the Security Architecture Review Board
   / Program Owner disposition are not recorded.
2. THR-0004 findings **F-1** (DNS record lifecycle) and **F-2** (third-party
   exposure inventory) are **Open / Unmitigated**. PAT-0005,
   EAODS-CTRL-000185 and EAODS-CTRL-000186 are Proposed. The reconciliation
   tools are reference implementations; no evidence from enterprise zones or
   real supplier declarations exists. No open issue tracks the remaining
   validation and closure work.
3. Authored documents continue to carry `status: proposed` where their board
   review gates remain open, as disclosed at v1.0.0.
4. A single governed baseline is published, so no version selector is
   rendered.
5. No third-party accessibility audit or assistive-technology testing has
   been performed.

## 7. Approval

**Pending.** The Program Owner has not approved this release. This record
does not assert approval.

## 7.1 Recommendation as submitted

The documentation is technically ready: all automated gates pass and the
release notes are prepared. The release is **not recommended for approval as
it stands**, because finding R-1 leaves published statements about branch
enforcement untrue. Resolving it, and confirming R-4, would leave executive
approval as the remaining gate.

## 8. Sources and traceability

| Source (repo-relative) | Contribution |
|---|---|
| `.github/workflows/docs-quality.yml` · `scripts/run_checks.sh` · `scripts/validate_preserved_sources.py` | The quality gate measured in section 3 |
| `.github/workflows/codeql1.yml` · `.github/workflows/scorecard.yml` · `.github/workflows/release.yml` · `.github/dependabot.yml` | Configuration reviewed in section 4 |
| `history/migration/checksums.sha256` | Registered digests compared in section 5 |
| `docs/history/05_EXCEPTION_QUEUE.md` | Exception closure state cited in section 5 |
| `docs/governance/ROADMAP.md` | Open THR-0004 items restated in sections 2 and 6 |
| `docs/governance/release-readiness-v1.0.0.md` | Criteria, structure and carried findings |
| `CHANGELOG.md` | Release notes referenced in section 2 |
