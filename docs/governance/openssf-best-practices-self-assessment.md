---
title: OpenSSF Best Practices Self-Assessment
document_id: EAODS-GOV-OSSF-001
version: 1.0.0
status: draft
owner: Program Owner
review_gate: Program Owner approval and bestpractices.dev registration
related:
  - EAODS-GOV-MAN-001
---

# OpenSSF Best Practices Self-Assessment

Criterion-by-criterion self-assessment of this repository against the
[OpenSSF Best Practices badge](https://www.bestpractices.dev/) **passing**
level (67 criteria), audited on 2026-08-10 against the canonical criteria
source (`coreinfrastructure/best-practices-badge`, criteria level 0).
Each entry below is written as a questionnaire-ready justification with its
evidence link, so the badge entry can be completed by transcription once the
project is registered.

## Summary

| Group | Met | N/A | Unmet |
|---|---|---|---|
| Basics | 10 | 1 | 2 |
| Change control | 8 | 1 | 0 |
| Reporting | 7 | 1 | 0 |
| Quality | 12 | 0 | 1 |
| Security | 7 | 9 | 0 |
| Analysis | 7 | 1 | 0 |
| **Total** | **51** | **13** | **3** |

All three remaining Unmet criteria trace to a single pending owner decision —
the repository license:

- **floss_license** (MUST) and **floss_license_osi** (SUGGESTED): the
  top-level LICENSE is proprietary. The badge requires the released results
  to be FLOSS via any one of four routes (OSI, FSF, Debian main, Fedora).
  CC-BY-4.0 qualifies for the documentation content via the FSF, Debian,
  and Fedora routes; Apache-2.0 or MIT qualifies for the tooling.
- **test** (MUST): the automated gate exists and runs on every change, but
  the custom validators under `scripts/` are covered by the proprietary
  license, so the suite is not “released as FLOSS”. The minimal fix is
  dual-licensing `scripts/` (e.g. MIT) without relicensing the corpus.
- **tests_documented_added** (SUGGESTED): resolved — the validator-extension
  policy is now documented in CONTRIBUTING.md and the pull-request template.

## Basics

- **description_good** (MUST) — **Met.** The README and the MkDocs site home page open with a one-sentence description: EAODS is an enterprise architecture, governance, cybersecurity, and operationalization framework for governed AI-assisted organizations, and mkdocs.yml carries a matching site_description. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/README.md)
- **interact** (MUST) — **Met.** The GitHub project site provides all three: the repository and GitHub Releases (with source archive, SBOM, and PDF library, plus the site's 'Releases & Versions' page) explain how to obtain the material; GitHub Issues with bug_report.yml and feature_request.yml templates accept feedback; CONTRIBUTING.md explains how to contribute. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition)
- **contribution** (MUST) — **Met.** CONTRIBUTING.md documents the process: short-lived branches (docs/, feature/, fix/, chore/), all changes via pull request, PR content requirements (business/architecture impact, affected volumes, passing documentation validation), and Conventional Commits; AGENTS.md sections 3-5 elaborate the full increment workflow and the required 'validate' check. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/CONTRIBUTING.md)
- **contribution_requirements** (SHOULD) — **Met.** Acceptable-contribution requirements are stated: Conventional Commits, YAML front matter preserved on portal pages (enforced by scripts/validate_front_matter.py), no secrets, and the quality gates (mkdocs build --strict plus the front-matter, traceability, and link validators) that must pass as the required 'validate' CI check. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/CONTRIBUTING.md)
- **floss_license** (MUST) — **Unmet.** The top-level LICENSE is proprietary (SPDX LicenseRef-EAODS-Proprietary, 'All rights reserved', published for portfolio review and controlled evaluation only), which does not meet the Open Source Definition or Free Software Definition. Relicensing is a pending owner decision.
- **floss_license_osi** (SUGGESTED) — **Unmet.** The single required license, LicenseRef-EAODS-Proprietary, is not OSI-approved. This resolves automatically with the floss_license relicensing decision.
- **license_location** (MUST) — **Met.** The license is posted in the standard location: a top-level LICENSE file with an SPDX identifier (LicenseRef-EAODS-Proprietary) on the first line. Note this criterion concerns location only; the license terms themselves fail floss_license. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/LICENSE)
- **documentation_basics** (MUST) — **Met.** The project provides extensive basic documentation: a README with purpose, structure, and local-build instructions; a published MkDocs portal (vision, repository map, releases and version navigation, governance, frameworks); and AGENTS.md/CONTRIBUTING.md covering how to work with the repository. Documentation is itself the project's product. [Evidence](https://irsoctierdt.github.io/EAODS-v3-Enterprise-Edition/)
- **documentation_interface** (MUST) — **N/A.** The project's results are governed documentation and architecture artifacts, not reusable software with an external API; there is no production application runtime. The only executables are internal CI validators under scripts/, whose invocation (inputs: the repository tree; outputs: pass/fail with diagnostics) is documented in AGENTS.md section 4, so no separate interface reference applies.
- **sites_https** (MUST) — **Met.** All project sites support HTTPS with TLS: the repository at https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition, downloads via HTTPS GitHub Releases, and the GitHub Pages site at https://irsoctierdt.github.io/EAODS-v3-Enterprise-Edition/ (verified returning HTTP/2 200 over TLS). [Evidence](https://irsoctierdt.github.io/EAODS-v3-Enterprise-Edition/)
- **discussion** (MUST) — **Met.** GitHub Issues (enabled, with bug and feature templates) and pull requests provide searchable discussion where every message and topic is URL-addressable, new participants can join with a free account, and no proprietary client-side software installation is required. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/issues)
- **english** (SHOULD) — **Met.** All documentation (README, portal, governance, framework volumes) is written in English, and issues, pull requests, and vulnerability reports are accepted in English through GitHub. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/README.md)
- **maintained** (MUST) — **Met.** The project is actively maintained: the latest push is 2026-08-10 (today), six merged PRs have landed since the v1.0.0 release on 2026-08-03, CI/CodeQL/Scorecard/Dependabot run continuously, and SECURITY.md commits to 7-day acknowledgement and 90-day resolution of vulnerability reports. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/commits/main)

## Change control

- **repo_public** (MUST) — **Met.** The source repository is a publicly readable Git repository on GitHub at a stable URL (verified via the GitHub API: visibility public, not archived). [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition)
- **repo_track** (MUST) — **Met.** Git records what changed, who changed it, and when for every commit; all changes land through pull requests with Conventional Commit messages under branch protection (linear history, no force pushes), so the change record is complete and attributable. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/commits/main)
- **repo_interim** (MUST) — **Met.** The repository contains the full development history, not just release snapshots: interim commits and reviewable pull requests land on main continuously between releases (six merged PRs since v1.0.0 alone, including #64-#68). [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/pulls?q=is%3Apr+is%3Amerged)
- **repo_distributed** (SUGGESTED) — **Met.** The project uses Git, a common distributed version control system, hosted on GitHub. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition)
- **version_unique** (MUST) — **Met.** Each release intended for users carries a unique version identifier: v1.0.0 exists as both a git tag and a GitHub Release (published 2026-08-03) with versioned artifacts (EAODS-v1.0.0.tar.gz, SBOM, PDF library). [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/releases/tag/v1.0.0)
- **version_semver** (SUGGESTED) — **Met.** Releases use Semantic Versioning (v1.0.0 with MAJOR.MINOR.PATCH), and the site's 'Releases & Versions' page explicitly documents the repository-release version axis alongside the framework-line and document-version axes. [Evidence](https://irsoctierdt.github.io/EAODS-v3-Enterprise-Edition/overview/releases-and-versions/)
- **version_tags** (SUGGESTED) — **Met.** Each release is identified in version control with a git tag; v1.0.0 is tagged and matches the GitHub Release. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/tags)
- **release_notes** (MUST) — **Met.** CHANGELOG.md provides a human-readable, curated summary of major changes for the 1.0.0 release (historical migration completion, the six delivery epics, security hardening) — not a raw version-control log — and is maintained with an Unreleased section for the next release. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/CHANGELOG.md)
- **release_notes_vulns** (MUST) — **N/A.** There have been no publicly known vulnerabilities with CVE or similar assignments in the project's own results, so no release has had such fixes to identify; the criterion permits N/A in that case. (The pymdown-extensions GHSA-9xwg-3r6f-jcx2 fix is a build-toolchain dependency update recorded in the Unreleased CHANGELOG section, not a run-time vulnerability in EAODS results.) [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/security/advisories)

## Reporting

- **report_process** (MUST) — **Met.** We use the GitHub issue tracker with structured bug-report and feature-request forms (.github/ISSUE_TEMPLATE/bug_report.yml and feature_request.yml, with blank issues disabled) as the process for submitting bug reports; issues are enabled on the public repository. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/issues/new/choose)
- **report_tracker** (SHOULD) — **Met.** Individual work items and defects are tracked as GitHub issues (e.g., release-workflow defects #60, #61, #62 tracked and closed individually; epics #23-#32), and repository policy routes all work through the roadmap and issue tracker. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/issues?q=is%3Aissue)
- **report_responses** (MUST) — **Met.** The repository was created 2026-07-21, so no bug reports fall inside the 2-12 month window; every bug report and issue filed to date (including defects #60-#62) received a substantive maintainer response, typically same-day, as visible in the public issue history. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/issues?q=is%3Aissue)
- **enhancement_responses** (SHOULD) — **Met.** All enhancement requests to date (epics #23-#31 and the GA request #32) have maintainer responses documenting delivery status and remaining gates, a 100% response rate; no external enhancement requests are outstanding without a reply. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/issues?q=is%3Aissue)
- **report_archive** (MUST) — **Met.** All reports and responses are permanently archived and searchable in the public GitHub issue and pull-request history of the repository, which requires no login to read or search. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/issues?q=is%3Aissue)
- **vulnerability_report_process** (MUST) — **Met.** SECURITY.md publishes the vulnerability reporting process: report privately via GitHub private vulnerability reporting (verified enabled via the repository API), do not use public issues, with a 7-day acknowledgement and 90-day fix-or-risk-decision commitment; GitHub also surfaces it on the repository Security tab. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/SECURITY.md)
- **vulnerability_report_private** (MUST) — **Met.** SECURITY.md gives the exact private channel — the GitHub private security advisory form at https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/security/advisories/new — and private vulnerability reporting is confirmed enabled (repos/.../private-vulnerability-reporting returns enabled: true), so reports are kept confidential end to end. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/SECURITY.md)
- **vulnerability_report_response** (MUST) — **N/A.** No vulnerability reports have been received in the last 6 months (the security-advisories API returns zero advisories and the repository is under a month old), so there is no response time to measure; the published commitment is 7-day acknowledgement, well inside the 14-day requirement.

## Quality

- **build** (MUST) — **Met.** The delivered artifact (the documentation portal) is rebuilt automatically from source with `mkdocs build --strict` using the hash-locked toolchain in requirements-docs.txt; the build runs on every PR/push in .github/workflows/docs-quality.yml and deploys via pages.yml, and local build steps are documented in README.md and AGENTS.md. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/.github/workflows/docs-quality.yml)
- **build_common_tools** (SUGGESTED) — **Met.** The build uses only common, widely adopted tools: Python 3.12, pip (with --require-hashes), and MkDocs with the Material theme — the standard toolchain for documentation sites of this kind.
- **build_floss_tools** (SHOULD) — **Met.** The entire build chain is FLOSS: Python (PSF license), pip (MIT), MkDocs (BSD-2-Clause), and mkdocs-material (MIT); no proprietary tool is needed to rebuild the site from source.
- **test** (MUST) — **Unmet.** An automated test suite exists and runs on every PR/push (mkdocs build --strict plus scripts/validate_front_matter.py, validate_traceability.py, validate_links.py and secret-file detection, documented in AGENTS.md §4), but the custom validators are covered by the repository's proprietary LICENSE (LicenseRef-EAODS-Proprietary), so the suite is not 'publicly released as FLOSS' as the criterion requires; relicensing is a pending owner decision.
- **test_invocation** (SHOULD) — **Met.** The suite is invoked in the standard way for Python projects — `mkdocs build --strict` and `python scripts/validate_<check>.py` from the repository root — with the exact commands documented in AGENTS.md §4 and executed identically in CI (docs-quality.yml), so local and CI invocation match.
- **test_most** (SUGGESTED) — **Met.** The gate covers essentially all of the delivered functionality: a strict build over every page, required front-matter fields on all governed documents, cross-artifact traceability over the full identifier graph, resolution of all internal links and navigation entries (99 targets), and secret-file detection over the whole tree.
- **test_continuous_integration** (SUGGESTED) — **Met.** CI runs the full gate on every pull request and every push to main (docs-quality.yml, job `validate`), and branch protection makes `validate` a required status check with a strict up-to-date requirement, so all changes are continuously integrated and tested. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/actions/workflows/docs-quality.yml)
- **test_policy** (MUST) — **Met.** Repository policy (AGENTS.md §4, mirrored in CONTRIBUTING.md's requirement that PRs pass documentation validation) requires every increment to pass the automated gate, and the working policy is that new functionality ships with its enforcement: STD-0002 was introduced together with its CI-enforced validator (#17) and the link/navigation capability with validate_links.py (#57).
- **tests_are_added** (MUST) — **Met.** Recent major changes demonstrably added tests: PR #57 (commit d193b9a) added scripts/validate_links.py and wired it into the required CI gate when the site navigation/link surface expanded, PR #17 shipped the STD-0002 traceability validator alongside the standard itself, and the release-workflow defect #61 was fixed by adding an artifact-completeness gate to the release pipeline.
- **tests_documented_added** (SUGGESTED) — **Met.** The change-proposal instructions require validator extensions to ship with the change: CONTRIBUTING.md's "Extending the validators" section and the pull-request template QA checklist both instruct contributors to extend the CI validators under `scripts/` in the same pull request when new document types, identifiers, or structural rules are introduced. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/CONTRIBUTING.md)
- **warnings** (MUST) — **Met.** Multiple FLOSS analysis tools are enabled: `mkdocs build --strict` promotes every build warning to a hard failure, three custom validators lint front matter, traceability, and links on every PR, and CodeQL runs the security-and-quality query pack over Python and GitHub Actions on PR/push/weekly. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/.github/workflows/codeql1.yml)
- **warnings_fixed** (MUST) — **Met.** Warnings cannot be ignored: strict mode fails the required `validate` check on any warning, branch protection blocks merges until it is green, and the project's track record shows findings being fixed rather than suppressed (CodeQL green on first run; OpenSSF Scorecard findings remediated across all five workflows in commit 38f4b56).
- **warnings_strict** (SUGGESTED) — **Met.** The project is maximally strict where practical: mkdocs runs with --strict (all warnings are errors), CodeQL uses the extended security-and-quality query suite rather than the default, pip installs enforce --require-hashes, and CI additionally fails on any secret-like file.

## Security

- **know_secure_design** (MUST) — **Met.** The primary developer authored and maintains the repository's own secure-design corpus — secure SDLC, zero-trust architecture, supply-chain security, and identity/secrets management framework volumes plus a STRIDE-style threat model library — and applied those principles to this project (least-privilege workflow permissions, hash-locked dependencies, protected main). This demonstrates working knowledge of designing software that meets security requirements and resists attack. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/docs/security/secure-sdlc.md)
- **know_common_errors** (MUST) — **Met.** For this kind of software (a CI-built documentation portal), the common error classes are supply-chain compromise, CI credential/permission abuse, secret leakage, and injection into the build pipeline; the primary developer documents each with mitigations in docs/security/ (supply-chain-security, identity-and-secrets-management, MITRE ATT&CK mappings) and threat models THR-0001..0003, and the mitigations are implemented in the workflows (pinned actions, --require-hashes, read-only tokens, secret-file gate). [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/docs/security/supply-chain-security.md)
- **crypto_published** (MUST) — **N/A.** The software produced by the project (a static MkDocs site and three Python CI validators) neither implements nor uses cryptographic protocols or algorithms; the only cryptography touching the project is platform-provided (GitHub TLS) or toolchain-provided SHA-256 hash pinning, which is in any case a publicly published, expert-reviewed NIST algorithm. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/tree/main/scripts)
- **crypto_call** (SHOULD) — **N/A.** The produced software implements no cryptography of its own and calls no cryptographic functions; where hashing is needed (dependency pinning), it relies on pip's built-in SHA-256 hash verification rather than any re-implementation.
- **crypto_floss** (MUST) — **N/A.** No functionality in the produced software depends on cryptography; the only algorithm referenced anywhere in the project's supply chain (SHA-256) is implementable with FLOSS libraries in any case.
- **crypto_keylength** (MUST) — **N/A.** The produced software contains no security mechanisms that use cryptographic keys, so there are no default keylengths to configure.
- **crypto_working** (MUST) — **N/A.** The produced software has no default security mechanisms depending on cryptographic algorithms; no MD4/MD5/DES/RC4 or similar broken algorithms appear anywhere in the scripts or toolchain configuration (SHA-256 is the only hash used, for pip pinning and archival checksums).
- **crypto_weaknesses** (SHOULD) — **N/A.** No cryptographic security mechanisms exist in the produced software; the only hash algorithm in use anywhere (SHA-256 for dependency and archival integrity) has no known serious weaknesses.
- **crypto_pfs** (SHOULD) — **N/A.** The produced software implements no key agreement protocols; transport security is delegated entirely to GitHub's TLS endpoints.
- **crypto_password_storage** (MUST) — **N/A.** The produced software does not authenticate external users and stores no passwords; the security policy additionally prohibits committing any credential material and CI enforces this.
- **crypto_random** (MUST) — **N/A.** The produced software generates no cryptographic keys or nonces, so no random number generation is involved.
- **delivery_mitm** (MUST) — **Met.** All delivery channels counter MITM attacks: source is cloned from GitHub over HTTPS/SSH, release artifacts (source archive, SPDX SBOM, PDF library for v1.0.0) are served from GitHub Releases over HTTPS, and the documentation site is served over HTTPS via GitHub Pages at https://irsoctierdt.github.io/EAODS-v3-Enterprise-Edition/. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/releases/tag/v1.0.0)
- **delivery_unsigned** (MUST) — **Met.** No cryptographic hash is ever retrieved over plain http: dependency hashes are pinned in-repo in requirements-docs.txt (pip-compile --generate-hashes) and verified by pip install --require-hashes against packages fetched over TLS from PyPI, and archival SHA-256 checksums are version-controlled in history/migration/ rather than fetched. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/requirements-docs.txt)
- **vulnerabilities_fixed_60_days** (MUST) — **Met.** There are zero open Dependabot alerts and zero open security-severity code-scanning alerts (verified via the GitHub API on 2026-08-10; the single open alert is a low-severity Scorecard note that the project lacks an OpenSSF badge). Dependencies are hash-locked and refreshed monthly by Dependabot, and no publicly known vulnerability affecting the project has remained unpatched. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/security/dependabot)
- **vulnerabilities_critical_fixed** (SHOULD) — **Met.** No critical vulnerability has ever been reported against the project; SECURITY.md commits to acknowledging private reports within 7 days and resolving confirmed vulnerabilities (or issuing a documented risk decision) within 90 days, with private vulnerability reporting enabled on the repository. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/SECURITY.md)
- **no_leaked_credentials** (MUST) — **Met.** No private credentials are present in the public repository: GitHub secret scanning with push protection is enabled, the required CI check fails the build if any .env/.pem/.key/.p12/.pfx file is present, and a pattern scan of the tracked tree (private keys, cloud/API token formats) found nothing. The security policy explicitly forbids committing credential material. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/.github/workflows/docs-quality.yml)

## Analysis

- **static_analysis** (MUST) — **Met.** CodeQL (a FLOSS-queried static analyzer) runs on the Python validators and GitHub Actions workflows with the security-and-quality query suite on every push and pull request to main plus a weekly schedule, so it was applied before the v1.0.0 release; OpenSSF Scorecard additionally analyzes the repository's security posture weekly and on push. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/.github/workflows/codeql1.yml)
- **static_analysis_common_vulnerabilities** (SUGGESTED) — **Met.** CodeQL is configured with the security-and-quality query suite for both the python and actions languages, which explicitly includes rules for common vulnerability classes (injection, unsafe deserialization, workflow permission abuse) in the analyzed languages. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/.github/workflows/codeql1.yml)
- **static_analysis_fixed** (MUST) — **Met.** All CodeQL code findings have been remediated (only style-level py/unused-import findings were ever raised, all now in state fixed) and 26 medium/high Scorecard findings (token permissions, unpinned dependencies, security policy) were fixed via dedicated remediation PRs (#68 and predecessors); no open medium-or-higher exploitable finding remains. The handful of dismissed alerts are Scorecard repository-posture heuristics (e.g. CodeReview, Maintained for a single-maintainer project), not exploitable code vulnerabilities. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/security/code-scanning?query=is%3Aopen)
- **static_analysis_often** (SUGGESTED) — **Met.** Static analysis runs on every commit: CodeQL triggers on every push and pull request to main (plus weekly cron 22 22 * * 0), and OpenSSF Scorecard runs on every push to main plus weekly. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/.github/workflows/codeql1.yml)
- **dynamic_analysis** (SUGGESTED) — **Met.** The produced software is a generated documentation site, and on every push/PR and before release the full deliverable is actually built and exercised: mkdocs build --strict executes the complete generation pipeline failing on any warning, and validate_links.py verifies that every internal link, image and nav target in the generated portal resolves. This runtime validation of the built artifact is the applicable dynamic analysis for this class of software. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/.github/workflows/docs-quality.yml)
- **dynamic_analysis_unsafe** (SUGGESTED) — **N/A.** The project produces no software in a memory-unsafe language: the deliverables are Markdown/HTML documentation and three Python validator scripts, so fuzzing for memory-safety defects is not applicable.
- **dynamic_analysis_enable_assertions** (SUGGESTED) — **Met.** CI runs the build in its maximally assertive configuration — mkdocs build --strict promotes every warning to a hard failure, and the three validators (front matter, traceability, links) assert repository invariants and exit non-zero on any violation — a stricter configuration than a casual local preview build. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/.github/workflows/docs-quality.yml)
- **dynamic_analysis_fixed** (MUST) — **Met.** No medium-or-higher vulnerability has ever been discovered by dynamic analysis, and the process guarantees timely fixing: the validate check that runs the strict build and validators is a required status check on protected main, so any failure it surfaces must be fixed before the change can merge. [Evidence](https://github.com/IRsoctierDT/EAODS-v3-Enterprise-Edition/blob/main/.github/workflows/docs-quality.yml)

## Method and maintenance

The assessment was produced by a parallel multi-agent audit: the criteria
were fetched from the canonical machine-readable registry, and three
independent auditors verified each group against the live repository and
GitHub API rather than against prior claims. Re-assess when the licensing
decision lands, when a release changes delivery mechanics, or when CI gates
change; update the entry at bestpractices.dev in the same increment.

Revision 2027-01-01: CodeQL evidence links and the weekly schedule now refer
to `.github/workflows/codeql1.yml`, the repository's CodeQL configuration
since PR #109. It analyzes `python` and `actions` with the
security-and-quality suite and uploads results to code scanning. The
superseded `.github/workflows/codeql.yml` was removed afterwards. Only these
references were updated. The criteria were not re-audited.
