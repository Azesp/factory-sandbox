# Handover
Read AGENTS.md and central governance. Continue issue #6: validate merged factory fixtures, then verify actual publisher on a subsequent PR after listener is on main. No new repository creation without explicit approved target. Private access remains unverified.

## R01-integration handover

Review [the live evidence](docs/R01-CANDIDATE-REPORTING-EVIDENCE.md) for #36. After independent review and the applicable acceptance, record the Sandbox checkpoint in governance. Keep Templates #33 gated on R01 suitability and integration acceptance. No candidate action pin adoption is included.

## Solution rollout (#49)
Codex interactive, owner-directed via Azesp/azesp-governance#184 and #90 comment 7666668245. Validate both formats alongside the existing platform-specific integrations. Keep #45 untouched and never merge it. Coordinate any future main advance with the #174 writer first. Verify exact-head CI, both formats and configuration parity before independent acceptance. IDE verification remains pending. No publication or production pin change.

## Independent review follow-up (SOL-01 and SOL-02)

Inventory every C#, F# and VB project below the solution root, including generated source trees. Only .git, bin and obj directories are ignored. A nested project missing from both files must fail validation. Symlinks are unsupported.

Public same-repository PRs and main pushes only. Fork, unavailable head, private source, incomplete tree, submodule and mismatched archive inputs fail closed. The contents-read token is used only to request the immutable Git tree. The job checks each public archive file against its Git blob ID before running repository code. No privileged target event or fallback to a different revision.

The owner-directed Governance #184/#185 compatibility run reuses the existing pinned DevOps build-test workflow and its existing dependency graph for SLNX. The quality workflow retains canonical SLN restore, build and test. R01D authorizes only isolated dependency-free probes. It does not authorize external package adoption. No separate SDK download or external-feed restore is performed by the inventory job. Keep existing audit, SBOM, provider, licensing and independent review gates. Separate suitability approval remains mandatory for new dependencies or production adoption. IDE compatibility is unverified.

The database projects remain blocked by the license and native MTP checks. Keep the entire graph in both solutions. See #50 comment 7666898394. Never merge #45.

## SOL-05/06/07 review corrections

Codex interactive, issue #49. Reject unsupported SLNX attributes, nested projects, folder nesting and configuration overrides. Retain explicit Debug and Release Any CPU mappings in SLN and SDK defaults in SLNX. Validate tar inventory, Git object IDs, entry types and executable flags before executing any repository code. Reject unexpected or missing paths and compare the materialized tree. Canonical sources live in Azesp/azesp-governance under scripts/library-solutions. Run python3 scripts/check-solution-copies.py /path/to/sibling-checkouts from governance to detect drift.

## #49 Native MTP follow-up

Codex interactive, PR #50 under Governance #90 comment 7667691630. Both database projects use the non-packable xunit.v3 4.0.4 and TRX 2.5.3 pair from Sandbox.Tests. The two project-specific callers now use the same existing sandbox test workflow revision as sandbox-quality because the older revision passed a positional project path without native MTP reporting. No production reference changed.

After restoring and building Azesp.FactorySandbox.sln in Release, run `python3 -I tests/check-native-mtp.py`. The probe clears live integration opt-ins. It requires discovery, a successful offline connection-string round trip and the specific pre-container refusal with exit 2 and failed TRX. It never substitutes for unfiltered platform or solution tests.

Under [owner scope](https://github.com/Azesp/azesp-governance/issues/90#issuecomment-7653991676), leave AZESP_POSTGRESQL_INTEGRATION and AZESP_SQLSERVER_INTEGRATION unset pending provider suitability. Unfiltered tests fail visibly until cleared. After recorded decisions, wire only the approved provider's opt-in value "approved" into authorized integration jobs and recheck the real schema and rollback tests. Do not set opt-ins on untrusted forks. Preserve all license checks, coordinate main with #174 and never merge #45.

#49 retains both providers pending independent licensing, patch and runner review. See docs/SOLUTION-DEPENDENCIES.md. Offline evidence checks grant no execution rights.

#49 / #50 review follow-up adds real restored-file mutation tests and exact-version notice checks. See docs/SOLUTION-DEPENDENCIES.md. Await independent clearance before live integration.

#49 rerun tests/check-provider-suitability.py and tests/test-provider-evidence.py after reviewed restore. Eleven local tests passed on cached packages. Require audited CI restore and independent terms, image and runner evidence before execution.
