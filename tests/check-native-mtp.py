"""Check MTP discovery, TRX and exit propagation without starting database services."""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree


def run(project, *args, expected=0):
    env = dict(os.environ)
    for key in ("AZESP_POSTGRESQL_INTEGRATION", "AZESP_SQLSERVER_INTEGRATION"):
        env.pop(key, None)
    result = subprocess.run(
        ["dotnet", "test", "--project", str(project), "-c", "Release", "--no-build", *args],
        env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120)
    print(result.stdout)
    if result.returncode != expected:
        raise SystemExit(f"Expected exit {expected}, received {result.returncode}")
    return result.stdout


def check(provider):
    name = f"Azesp.{provider}.Tests"
    project = Path("tests") / name / (name + ".csproj")
    smoke = "DatabaseTests.ConnectionOptionsRoundTrip"
    live = "DatabaseTests.SchemaAndRollback"
    listing = run(project, "--list-tests")
    if smoke not in listing or live not in listing:
        raise SystemExit("Incomplete native discovery")
    for method, status, code in [(smoke, "Passed", 0), (live, "Failed", 2)]:
        with TemporaryDirectory() as out:
            run(project, "--filter-method", method, "--report-trx", "--results-directory", out,
                expected=code)
            report, = Path(out).rglob("*.trx")
            result, = ElementTree.parse(report).findall(".//{*}UnitTestResult")
            if result.get("testName") != method or result.get("outcome") != status:
                raise SystemExit("Unexpected TRX result")
            if code and f"Provider suitability required for {provider} integration" not in "".join(result.itertext()):
                raise SystemExit("Failure did not come from the provider gate")
    print(f"{provider} native discovery and TRX verified, exit codes 0 and 2")


for database in ("PostgreSql", "SqlServer"):
    check(database)
