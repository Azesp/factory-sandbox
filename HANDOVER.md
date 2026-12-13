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
