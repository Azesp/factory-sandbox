# R01 live candidate reporting evidence

Codex, user-directed Sandbox #36 integration, run ID unavailable. Scope is synthetic reporting in the existing Factory Sandbox. Base [Sandbox main `c91e31663df4973df5dc646df8a2cbc72cb78d24`](https://github.com/Azesp/factory-sandbox/commit/c91e31663df4973df5dc646df8a2cbc72cb78d24). Prerequisite [DevOps fixture #70](https://github.com/Azesp/devops/pull/70) was accepted and merged at `9ff96d61a96a824e002f8f15e06a2111946b681b`. The trusted [default-branch listener](https://github.com/Azesp/factory-sandbox/blob/c91e31663df4973df5dc646df8a2cbc72cb78d24/.github/workflows/publish-sandbox-quality.yml) remained unchanged.

## Exact-head live readback

[Validation-only PR #37](https://github.com/Azesp/factory-sandbox/pull/37) temporarily used the existing Engineering quality workflow name and path on a same-repository test branch. The producer and consolidator had read-only permissions and used exact candidate upload/download revisions against synthetic reports. The trusted publisher acquired its normal write permission from the default-branch listener.

| Scenario | Source head | Source run | Live overall / test row | Linked artifacts | Bot update UTC |
| --- | --- | --- | --- | ---: | --- |
| positive | [`06e933dc4165`](https://github.com/Azesp/factory-sandbox/commit/06e933dc416581ff8b27a994b77a851dc0bc3688) | [48865815861](https://github.com/Azesp/factory-sandbox/actions/runs/48865815861) | PASS / PASS | 9 | 2026-12-11T20:10:15Z |
| failed | [`4e6817d07c06`](https://github.com/Azesp/factory-sandbox/commit/4e6817d07c06b1d128ab671fa21e50e5b04e0593) | [48866118799](https://github.com/Azesp/factory-sandbox/actions/runs/48866118799) | FAIL / FAIL | 9 | 2026-12-11T20:11:51Z |
| missing | [`74dc36aa8f95`](https://github.com/Azesp/factory-sandbox/commit/74dc36aa8f953ab9783e27876dce95646ea2efca) | [48866295477](https://github.com/Azesp/factory-sandbox/actions/runs/48866295477) | FAIL / MISSING | 8 | 2026-12-11T20:13:10Z |
| recovery | [`d016a14b03a9`](https://github.com/Azesp/factory-sandbox/commit/d016a14b03a9847e3d163d9ea3e5a7814c874809) | [48866528513](https://github.com/Azesp/factory-sandbox/actions/runs/48866528513) | PASS / PASS | 9 | 2026-12-11T20:14:18Z |

The [single bot-owned comment](https://github.com/Azesp/factory-sandbox/pull/37#issuecomment-7633182483) was created at the positive head and updated in place at the failed, missing and recovery heads. Each observation matched the exact source head, run ID, expected test-category row and current artifact links. The final comment reflects recovery. Both negative source runs intentionally concluded failure and still supplied current-head evidence. The missing run omitted only the test category. No production workflow change was merged.

## Artifacts and boundary

The source consolidator verified the report run IDs, expected categories, gate results and entry names and contents of the synthetic evidence bundle before upload. Direct Actions inventory readback matched every linked unexpired artifact. The GitHub connector successfully fetched both archives for each phase.

| Scenario | Consolidated summary artifact | Engineering evidence artifact |
| --- | --- | --- |
| positive | [16565228454](https://github.com/Azesp/factory-sandbox/actions/runs/48865815861/artifacts/16565228454) | [16565288253](https://github.com/Azesp/factory-sandbox/actions/runs/48865815861/artifacts/16565288253) |
| failed | [16562974793](https://github.com/Azesp/factory-sandbox/actions/runs/48866118799/artifacts/16562974793) | [16564742739](https://github.com/Azesp/factory-sandbox/actions/runs/48866118799/artifacts/16564742739) |
| missing | [16564923639](https://github.com/Azesp/factory-sandbox/actions/runs/48866295477/artifacts/16564923639) | [16564843675](https://github.com/Azesp/factory-sandbox/actions/runs/48866295477/artifacts/16564843675) |
| recovery | [16565189523](https://github.com/Azesp/factory-sandbox/actions/runs/48866528513/artifacts/16565189523) | [16565299132](https://github.com/Azesp/factory-sandbox/actions/runs/48866528513/artifacts/16565299132) |

The historical artifact URLs may expire under the one-day fixture retention. Verification of uploaded summary content is also evidenced by the trusted publisher's rendered category rows and counts. The fixture did not independently reparse the connector-downloaded evidence archive after upload.

Review and record disposition in [Sandbox #36](https://github.com/Azesp/factory-sandbox/issues/36). Live fixture evidence does not authorize candidate pin adoption. Governance #42/#52 suitability and owner acceptance remain open.
