# TestOps #13 isolated tooling review

Codex interactive, owner-directed, agent run ID unavailable. Sandbox #6 on ci/6-testops13-suitability, based on 867b632d0dec6c3df7b60fbe6f65aa3b98e02f1f. Responds to [ChatGPT findings](https://github.com/Azesp/factory-sandbox/issues/6#issuecomment-8031087774) under [Governance #90](https://github.com/Azesp/azesp-governance/issues/90#issuecomment-8031098572). All six IDs use prefix R01-51570255940. This is a proposed disposition only. No authority to adopt, renew, publish, merge or release.

## 01 · CycloneDX runtime

The net9.0 tool in 5.2.0 requests major roll-forward. For both fixture paths on ubuntu-24.04 linux-x64, the extracted SDK 10.0.405 provided Microsoft.NETCore.App 10.0.16. The startup hook captured an exit snapshot before inspecting file version metadata. Inspect *-host.log for host selection and probing, *-assemblies.json for actual paths, informational versions and hashes, and *-framework.json for framework file hashes. These observations apply only to these invocations. Do not extend to other runtime installations or inputs.

* [GHSA-8g4q-xg66-9fp4](https://github.com/advisories/GHSA-8g4q-xg66-9fp4) matches the legacy System.Text.Json 6.0.2 manifest entry. [Microsoft](https://github.com/dotnet/announcements/issues/329) describes denial of service on extension-data deserialization. Local fixture analysis and JSON SBOM output loaded System.Text.Json 10.0.16, outside the affected range. JSON output alone does not demonstrate the vulnerable deserialization path.
* [GHSA-447r-wph3-92pm](https://github.com/advisories/GHSA-447r-wph3-92pm) matches System.Formats.Asn1 6.0.0. [Microsoft](https://github.com/dotnet/announcements/issues/312) describes malicious certificate parsing. No corresponding DLL appeared in either CLI exit snapshot. The host selected the 10.0.16 shared framework file in the trusted platform assembly list. Neither manifest supplied a runtime asset for this entry. No crafted certificates were used. Absence from a snapshot cannot rule out earlier unloaded code, other processes, or other certificate paths.
* Preserve both manifest matches pending independent applicability review. 5.2.0 uses older framework targets. Do not assume ongoing upstream support. [6.3.2](https://github.com/CycloneDX/cyclonedx-dotnet/tree/v6.3.2) targets net10.0 directly. Run 51575486412 verified both SBOM graphs and no NuGet matches in its assessed dependency closure. It executed in isolation before the transitive binary terms were reconciled. Three JsonEverything packages reference OSMFEULA.txt. The [binary agreement](https://github.com/json-everything/json-everything/blob/519ad0e0d6bebd440580d497b2137c7ea730a5ef/OSMFEULA.txt) has revenue-dependent fee terms. Source MIT licensing does not establish free commercial use of prebuilt binaries. Exclude the candidate from further execution under this assignment. No payment or fee exemption assumed.

## 02 · Actions

Run 51575636835 rebuilt all twelve entry points in isolated build trees. Git object content, lock integrity, chunk membership, imports and original output digests are separate checks. npm ci ran with lifecycle scripts disabled. Only locked compilers ran, never the action payloads. The audit uses Node v22.23.5 and npm 10.9.9 on that run. E03, E07 and E08 match after CRLF conversion and E11 additionally requires a final newline. Those comparisons are corroborative only. The other eight are exact. Rebuild provenance is observational, not a signed upstream attestation.

See advisory-matrix.json for each package/version/advisory and emitted IDs. Empty entry lists remain subject to build or non-emitted dependency review. A lockfile dev flag does not prove use during compilation. Preserve unresolved dynamic loading as a blocker. The negative tests reject unknown external imports, missing modules, changed bytes and absent advisory files. E12 alone supports excluding cross-spawn and package-json-from-dist from its emitted scope. Keep build records. No general exclusion. Severity counts in build.log count package-version/advisory combinations, whereas the Governance snapshot uses distinct advisory IDs.

As of 2026-12-24, upload 7.0.2 and download 8.0.2 upstream main match the assessed candidates. Checkout main f548e57e544e1ff5a4c46bf1e1b8685f8e4a348a shares the E02 lock and distribution blob IDs. Setup v6.1.0 resolves to 0f4a354dd5547a28c70b7853dbd95d5b67886e73. E05/E06 showed no emitted high/critical matches but the full lock still had high/critical findings. Main fca1a45dfec8618dd8dd5824f34c59ab9353d9f4 differs and is not an accepted replacement. Existing isolated setup authorization remains restricted. No combined upgrade is suitable.

## 03 · Distribution and rights

The credential-free fixture fetch and runner-log ZIP transport avoid both artifact actions for this disposable scope. They do not fulfill the production artifact contract. Reject all E07–E12 bundles while buffers 0.1.1 lacks a verified grant. No tested upstream artifact candidate removes it. Require an upstream distribution with a replacement and rerun all checks before production consideration.

Use rights-matrix.json, per-lock rights gaps, actual package metadata and license/notice hashes alongside Governance R01-S05. Preserve MIT/X11, MIT, ISC and BSD copyright, conditions and disclaimers. Apply Apache-2.0 license, modification and applicable NOTICE terms, Blue Oak terms/link, and retain both Apache-2.0 and BSD-3-Clause including embedded attribution for @protobuf-ts/runtime. Keep 0BSD distinct. Missing grant, composite text, omitted platform packages, archive-only terms and chainsaw/tr46 require explicit reconciliation. Retain xUnit's adapted MIT notice. Metadata and notice hashes alone do not confer distribution permission. Native fixture packs exclude test tool DLLs and NuGet dependencies. Injecting a real test DLL into a copied archive must fail. This covers the disposable pack, not TestOps distribution.

## 04 · Coverlet choice

Recommend 10.1.1 for the next authorized qualification. It is the latest listed stable version in the checked NuGet feed, published 2026-11-15, MIT, compatible with MTP 2.5.3. The [integration documentation](https://github.com/coverlet-coverage/coverlet/blob/b16eec8ebb861b1356a25ef7547ed40bdbbd2254/Documentation/Coverlet.MTP.Integration.md) describes native integration. The additional five packages and fourteen edges expand review scope. Version 8.0.0, published 2026-03-12, MIT, remains the unchanged TestOps baseline. Neither has a verified fixed support horizon. Both pass separate native runs. A modified test suite still passes but covers one of two branches. Both the fixed fixture threshold and baseline comparison reject it. These fixture rates are not consumer thresholds.

Do not change the consumer until cleared. Then Kiro must exercise the selected version on the exact current PR head and tested merge, retain the 56-test baseline, reject stale pins, missing production modules and regressed rates, and reconcile detailed reports.

## 05 · Strict reporting

See [the category plan](strict.md). Consumer execution remains gated by independent approvals and writer coordination.

## 06 · Reproduction

Both workflows are path-scoped on the isolated branch. Do not use tag-based checkouts or execute an action distribution. Recover the timestamped job log with existing read access. Copy the digest from the same log and compare against Governance #90 before opening the ZIP.

```sh
sed -n 's/^.*Z R01ZIP //p' job.log | tr -d '\r\n' | base64 -d > runner.zip
sha256sum runner.zip
unzip -t runner.zip
```

Review run, attempt and commit first. Inspect native TRX, XML, package signature records, target-specific manifests and per-file hashes. The outer ZIP covers the report and index. Reacquire the SDK by its recorded Microsoft URL and SHA-512, and each package by lowercased NuGet flat-container ID and version. Check both package digests and dotnet nuget verify --all output, owners and signatures. Exit status alone proved insufficient for a truncated package. Clean replays bind the original 64 digest/owner tuples. Binary archives are intentionally omitted to avoid redistribution. Native TRX here is limited to public disposable fixtures. Do not publish consumer diagnostics.

Development-only proposed scope is Linux x64 hosted verification. Responsible owner is Azesp, independent reviewer requested from ChatGPT. Approval is absent and no validity window has begun. Require a scoped owner record with expiry before any use outside the authorized fixture. Reassess on release, advisory, changed bytes, license, SDK/OS or support change. The .NET 10 channel is LTS through 2028-11-14 per [release metadata](https://github.com/dotnet/core/blob/3e3ae8f925f839e60c74295b871de8b95b5b5baf/release-notes/10.0/releases.json). Package listing and recent releases do not establish contractual support. No indefinite approval.

## Follow-up screening

Run 51575982016 compared 14 CycloneDX releases without executing the newly screened binaries. The 5.3–5.5 manifests retain the ASN.1 match. The 6.1–6.3 releases refer to the conditional binary terms. Run 51706774344 evaluated the remaining 6.0.0 against a verified NuGet SHA-512. It failed before installation. NuGet.Packaging and NuGet.Protocol 7.0.1 both match GHSA-g4vj-cjjj-v7hg. System.Security.Cryptography.Pkcs 9.0.6 matches GHSA-846f-f764-76mx and GHSA-2fmv-rv2c-59x7. No runtime suitability claim is made for this rejected version. Recheck the current release records on each review.

Node 22 on the initial hosted image triggered engine warnings for the candidate actions. Repeat with preinstalled Node 24.22.3 from the same image, enforce declared engine constraints, and record the host binary digests and npm version. Preserve prior runs for comparison. Candidate assessment is independent of the existing isolated setup pilot.
