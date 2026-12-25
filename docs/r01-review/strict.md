# R01-51570255940-05 · TestOps strict reporting plan

Codex interactive, isolated verification only. This is a plan for Kiro after independent approval of R01, the Sandbox evidence and Templates #33, and explicit writer coordination under Governance #90. No consumer edits or activation now.

## Reproduction and release conditions

The reviewer reproduced the failure at TestOps fbfa3ea1ddcefd2d2801c60472b38e5d1f63fa31, run 51558970709 attempt 1, artifact 17755633722, SHA-256 5a012fb1b9e1d475f6828a17a34bd3ce616948ad358d43c3d4212ea8d1af7098. The reference DevOps revision is 44fbddb97002e3aad54cefe83259c98af3bde94f. It is not an approved adoption pin. The previous offline replay used jsonschema 4.26.0 and did not establish the tested merge commit. Retain this archive as a negative control. Rerun the approved workflow with the required jsonschema 4.25.1 and its reviewed dependency closure. Require legacy success and strict rejection for that control, then strict success for fresh corrected evidence.

Use only the authorized existing PR #13 branch. Preserve Kiro and Codex history, tests, coverage policy and exclusions. Recheck ownership, current head, base and trusted workflow manifest. Update matched producers, SBOM contract and strict consolidator together. Record the actual PR head, base and tested merge SHA independently, workflow revision, repository, run ID and attempt. Use only quality-report-*-${{ github.run_attempt }} from that run. Reject mismatched identities before reading payloads.

| Category | Required producer change | Failure to reproduce |
|---|---|---|
| Build | Emit sanitized restore and build logs, real project phase records, timing, command options, outcome, metrics and detailed report sidecars. | Remove restore output or change an exit code. |
| Test | Use native MTP, reconcile original TRX identities, counts and outcomes to summary.json and detailed records, and declare the native summary role. Retain restricted originals privately. | Duplicate a result, drop the summary role, contradict pass counts or mix attempts. |
| Coverage | Supply reviewed production/test assembly scopes, exclusions and unchanged line, branch and regression policy. Recompute rates from original XML and match metrics and sidecars. | Remove a production assembly or lower covered branches against the trusted baseline. |
| Code quality | Derive analyzer and format outcomes and envelope from actual native reports and exit status. | Insert a failure beneath a passing envelope. |
| Knowledge | Bind validator revision, rule results, duration and identity to approved sidecar roles. | Omit an artifact, substitute a validator or invalidate a required document. |
| SBOM | Use the approved generator and matching contract revision. Reconcile exact component and edge sets, SPDX, license policy and inventory roles. | Substitute an inventory, remove an edge or introduce an unidentified grant. |
| Dependency security | Retain the passing transitive audit contract and fail closed on source errors. | Remove the feed, introduce a finding or use an earlier attempt. |

Require exactly seven categories, require-details true, rejection of each missing sidecar, duplicates, upstream failures and stale identity. Preserve 56 native tests or independently reconcile any change. Repeat after recovery, compare each downloaded HTML, JSON and allowed raw file with its producer and verify the outer archive digest. Keep secrets, raw consumer TRX and binlogs outside public reports.

Activate the matched publisher only through an independently authorized trusted default branch. A PR cannot activate its own writer. Check one managed authenticated comment for create and update, no checkout, same-repository source validation and no publish from failed or foreign evidence. Roll back all matched revisions together with forward commits, preserve evidence, and stop publication on inconsistent provenance. Require independent review of the new exact head. No merge authority.
