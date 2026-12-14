# Sandbox solution dependency preflight (#49)

Codex, 2026-12-13. Isolated candidate only. No production adoption, distribution, provider approval or release. Independent review and full graph validation required before acceptance. Recheck on each dependency change or advisory.

[Full solution restore](https://github.com/Azesp/factory-sandbox/actions/runs/49072195462/job/150948100017) surfaced SSH.NET 2024.2.0 in both container fixtures and System.Security.Cryptography.Pkcs 9.0.4 in SQL Server. GitHub advisories [mggc](https://github.com/advisories/GHSA-mggc-4xg6-vcxf) and [q939](https://github.com/advisories/GHSA-q939-rpr3-3284) require SSH.NET 2026.0.0 or later. [2fmv](https://github.com/advisories/GHSA-2fmv-rv2c-59x7) and [846f](https://github.com/advisories/GHSA-846f-f764-76mx) require PKCS 10.0.13 or later on .NET 10.

Use the maintained [SSH.NET hardening release](https://github.com/sshnet/SSH.NET/releases/tag/2026.0.1) over 2026.0.0. Upstream reports no known breaking changes from 2026.0.0. Compatibility across the older major version still needs platform tests. Prefer the [supported .NET 10 servicing line](https://dotnet.microsoft.com/platform/support/policy/dotnet-core) through 2028-11-14 over 9 or a major jump to 11. Use current Logging and DI instead of the SSH.NET minimum 8.x. BouncyCastle has a compatible net6.0 asset with no further dependencies in this group. No guaranteed SSH.NET or BouncyCastle support horizon assumed.

Downloaded exact NuGet.org artifacts and inspected registration, MIT nuspec licenses and applicable dependency groups. Listed stable releases, no deprecation or vulnerability entry observed for these candidates. [MIT](https://licenses.nuget.org/MIT) permits commercial CI and redistribution with copyright and license notices retained. These are test-only, non-packable fixtures. Keep the complete audited graph and SBOM checks. No blanket approval.

| NuGet package | Published UTC | SHA-256 |
|---|---|---|
| [SSH.NET 2026.0.1](https://www.nuget.org/packages/SSH.NET/2026.0.1) | 2026-11-14 | c933c4e0163cd7d78960796fcf27b5908cf2feb05fd95ccfd9d3cc37334a5b2b |
| [System.Security.Cryptography.Pkcs 10.0.16](https://www.nuget.org/packages/System.Security.Cryptography.Pkcs/10.0.16) | 2026-12-08 | 15845e58c1766648db963dd130b023026887e5baa214bc7bdf51d28e32f39305 |
| [BouncyCastle.Cryptography 2.7.0](https://www.nuget.org/packages/BouncyCastle.Cryptography/2.7.0) | 2026-07-30 | f091ffccab4d03993e660bace277659a79dee0972f54d7f1f4bd46d680966241 |
| [Microsoft.Extensions.Logging.Abstractions 10.0.16](https://www.nuget.org/packages/Microsoft.Extensions.Logging.Abstractions/10.0.16) | 2026-12-08 | 9723ec98158c42bdaded0c849fd3549e8aad48333ec001c46b0d133f8b06f4e4 |
| [Microsoft.Extensions.DependencyInjection.Abstractions 10.0.16](https://www.nuget.org/packages/Microsoft.Extensions.DependencyInjection.Abstractions/10.0.16) | 2026-12-08 | 21dad509c3aadc685fbc2582c0025cd47b8e8aac3e22298c427b6a88e8713b9a |

## Native MTP candidate preflight (#49)

2026-12-13, Codex. Reuse the current Sandbox.Tests runner pair, limited to non-packable sandbox tests. [xunit.v3 4.0.4](https://www.nuget.org/packages/xunit.v3/4.0.4) was published 2026-12-04 and references xunit.v3.mtp-v2 4.0.4 for net8.0 and later. [TRX 2.5.3](https://www.nuget.org/packages/Microsoft.Testing.Extensions.TrxReport/2.5.3) was published 2026-11-11 with net8.0 and net9.0 assets and MTP >=2.5.3 and <3. Both versions are stable, with no deprecation or vulnerability entry observed in NuGet registration. The [same MTP pairing in DevOps](https://github.com/Azesp/devops/actions/runs/49077546194) passed on .NET 10. Retain it over the incompatible xUnit 2 adapter and avoid introducing a different runner line. Recheck advisories and support before any adoption outside the fixture.

| Package | Source commit | NuGet SHA-256 | Terms |
|---|---|---|---|
| xunit.v3 4.0.4 | [xunit](https://github.com/xunit/xunit/commit/bc682a75656bb3858e8726ac8e219c256943d5ea) | 19e551a190017d82e0d5868b812d2740c4720a0fa2e10c43eb76c242bc36055b | [Apache-2.0](https://licenses.nuget.org/Apache-2.0) |
| Microsoft.Testing.Extensions.TrxReport 2.5.3 | [testfx](https://github.com/microsoft/testfx/commit/0b1d8b5f7b2186835e2cf26292f3478f7cca087e) | 63f9b193edf91c51423805ea8447140f4a52e6f20c58f7359dccbc570b643562 | [MIT](https://licenses.nuget.org/MIT) |

Both permit internal commercial testing. Retain notices, copyright, license text and applicable Apache change notices for any distribution. No distribution authorized. The full graph remains subject to the existing audit and SBOM gates.

At 5ef040414866ce969934b72d38998a174cd4e0cc, [license artifact 16660552320](https://github.com/Azesp/factory-sandbox/actions/runs/49076709109/artifacts/16660552320) failed the existing unknown and unlisted deny rules. Remove xunit.abstractions 2.0.3 through native MTP migration. Microsoft.Data.SqlClient.SNI.runtime 6.0.2 embeds Microsoft file terms (LICENSE.txt SHA-256 9335e8bad875dd7be4eebd55d2335eb6433d1cea61aadb3817af7807bef8932a). Development and test use is covered by section 1, redistribution has separate conditions. Npgsql 9.0.4 declares [PostgreSQL](https://licenses.nuget.org/PostgreSQL), absent from the policy. Obtain exact-scope terms and provider decisions before database execution. Never suppress either finding.

## #49 provider review proposal (pending)

Owner [retention decision](https://github.com/Azesp/factory-sandbox/pull/50#issuecomment-7671007612)
keeps both projects. Only the two records in tests/provider-review.json are
candidates for internal development and test CI here. No approval, general
SPDX exception, publication, redistribution, production or container execution
follows from matching evidence. Existing SBOM enforcement remains binding.

After solution restore, run `python3 -I tests/check-provider-suitability.py`.
Compare the printed archive and notice SHA-256 values with the constants
and independently downloaded NuGet.org packages. The check also covers
the parent SqlClient archive and rejects 23 altered evidence/scope cases.

* [Npgsql 9.0.4](https://www.nuget.org/packages/Npgsql/9.0.4) declares PostgreSQL.
  Retain the [complete notice](licenses/Npgsql-9.0.4.txt) from the
  [package source revision](https://github.com/npgsql/npgsql/blob/3b6c74c505c4dbc68a39b05e7440153b3bf511f4/LICENSE)
  in every copy, including both disclaimer paragraphs. The permission covers
  use and modification without fee. No maintenance commitment follows.
* [SqlClient 6.1.3](https://www.nuget.org/packages/Microsoft.Data.SqlClient/6.1.3)
  declares MIT. Its [SNI runtime 6.0.2](https://www.nuget.org/packages/Microsoft.Data.SqlClient.SNI.runtime/6.0.2)
  has separate Microsoft terms in LICENSE.txt, not MIT. Section 1 allows
  development and testing. Check third-party notices (§2), data and use
  limits. Distribution under §3 entails object code, application integration,
  downstream terms, indemnity and trademark restrictions. Exclude all transfers
  from this proposal, including public caches and bundled artifacts. Windows
  native assets remain in the restore graph even on Linux.
* Reassess patch suitability before adoption. NuGet lists 9.0.5 and 6.1.8
  beyond these versions. Verify Npgsql maintenance and the supported patch
  on the [6.1 LTS line](https://learn.microsoft.com/sql/connect/ado-net/sqlclient-driver-support-lifecycle).
  Require fresh all-transitive audit and advisory review. Package identity
  alone says nothing about outstanding vulnerabilities.

### Separate image and runner gate

| Requested tag | Observed reference only | Unresolved |
| --- | --- | --- |
| postgres:17.6 | [Historical Linux amd64](https://github.com/docker-library/repo-info/blob/ca0fb499b20ed1e8ace32588f201ddee1fb70f7d/repos/postgres/remote/17.6.md) sha256:8259ff12af407097391726fc01ee4b6aefad91777849d51e491d95c46f8ccc63 | Community PostgreSQL 17, newer 17.12 listed. Recheck [minor support](https://www.postgresql.org/support/versioning/), current manifest, OS packages and notices separately. |
| mcr.microsoft.com/mssql/server:2022-CU20-ubuntu-22.04 | [MCR manifest](https://mcr.microsoft.com/v2/mssql/server/manifests/2022-CU20-ubuntu-22.04) sha256:7c29dfbac885ad7519e219c7fe4aee0e67283e21a10e9c252d13b0fbde1866f8 | CU27 listed. Verify [2022 servicing](https://learn.microsoft.com/lifecycle/products/sql-server-2022), Ubuntu support and current security updates. Require explicit Developer edition for nonproduction and authorized EULA acceptance. The tag does not prove edition. |

Neither tag is immutable. Kiro and the licensing reviewer must independently
verify the package evidence and record a scoped decision with Governance #174
coordination. Separately require current vendor provenance, pinned platform
digests, image SBOM, CVE disposition, edition and base-layer terms before
execution. Require a protected trusted workflow at a reviewed revision,
disposable isolated x64 Linux host, no fork code or shared Docker socket,
minimal read token, no deployment secrets, isolated networking, ephemeral
credentials and teardown. An environment variable cannot establish trust.
Do not set integration flags or start containers pending those controls.

### #50 review follow-up

After restore run `python3 -I -B tests/test-provider-evidence.py`. A clean
copy must pass. Mutations cover the restored graph, archive bytes, license
expression inside the nuspec, both notices and both image references. Only
temporary copies are changed. The two repacked cases substitute the fixture
digest in memory so a rejection requires checking the archive contents.

The [upstream v9.0.4 notice](https://github.com/npgsql/npgsql/blob/v9.0.4/LICENSE)
matched the checked-in bytes. A fresh [NuGet SNI archive](https://api.nuget.org/v3-flatcontainer/microsoft.data.sqlclient.sni.runtime/6.0.2/microsoft.data.sqlclient.sni.runtime.6.0.2.nupkg)
and its LICENSE.txt matched both recorded hashes. These are author checks.
Independent licensing verification remains outstanding.

The MCR schema 1 response for CU20 reported Linux amd64. Its nonempty
layers matched the ordered layer digests of the schema 2 manifest above
after reversing schema 1 order. This corroborates platform only. Docker Hub
tag and MCR config requests returned HTTP 403. No current PostgreSQL tag
binding, vendor signature, current CVE clearance or SQL edition acceptance
is claimed. Do not execute the images.

### Restored graph consistency (#49)
This fixture accepts a single net10.0 target. It rejects duplicate JSON
keys, additional target graphs, inconsistent provider entries in libraries
and targets, and non-package substitutions. A new RID or target framework
requires its own evidence before expanding this scope.

On 2026-12-14 the GitHub reviewed advisory API (ecosystem=nuget, affects
set to each exact package@version) returned no entries for Npgsql@9.0.4,
Microsoft.Data.SqlClient@6.1.3 and Microsoft.Data.SqlClient.SNI.runtime@6.0.2.
The Npgsql@8.0.2 control returned GHSA-x9vc-6hfv-hg8c. This point-in-time
lookup cannot clear transitive packages, patch support, image CVEs, license
terms, execution or redistribution. Recheck current evidence before adoption.
