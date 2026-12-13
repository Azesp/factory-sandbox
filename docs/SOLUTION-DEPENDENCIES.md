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
