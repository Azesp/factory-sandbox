"""Offline evidence check only. Never grants a license exception or starts Docker."""
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
IMAGES = {
    "PostgreSql": "postgres:17.6",
    "SqlServer": "mcr.microsoft.com/mssql/server:2022-CU20-ubuntu-22.04",
}
# Project, archive SHA256, NuGet license type and value, notice SHA256 if required.
EVIDENCE = {
    "Npgsql/9.0.4": (
        "PostgreSql", "607d9060b7b9e9d1fa34d1a04b02c868779f8e42902e1d127f8bcc5a825c8b25",
        "expression", "PostgreSQL", "2e1d9cc6ed4eb7fe6fa82091846c06b4f58571a2c3b54777db6baeca10dd2d74"),
    "Microsoft.Data.SqlClient/6.1.3": (
        "SqlServer", "abeca28ac203e360ee9bcfa9053abd15c61a33034a933ae164864f76deda877f",
        "expression", "MIT", None),
    "Microsoft.Data.SqlClient.SNI.runtime/6.0.2": (
        "SqlServer", "090b897e3658a11c5f734edc4b350d08e39dce6509bb4a75d09f96a5c1b6049d",
        "file", "LICENSE.txt", "9335e8bad875dd7be4eebd55d2335eb6433d1cea61aadb3817af7807bef8932a"),
}


def require(actual, expected, label):
    if actual != expected:
        raise ValueError(f"Provider evidence changed: {label}")


def verify(identity, record):
    require(record, EVIDENCE[identity], identity)


def read_evidence(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate evidence key")
            result[key] = value
        return result

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def check(provider, image):
    project = Path("tests") / f"Azesp.{provider}.Tests"
    source = (ROOT / project / "DatabaseTests.cs").read_text()
    require(source.count('.WithImage('), 1, provider)
    require(f'.WithImage("{image}")' in source, True, image)
    assets = read_evidence(ROOT / project / "obj/project.assets.json")
    require(set(assets["targets"]), {"net10.0"}, "target set")
    names = {key.split("/")[0].lower() for key in EVIDENCE}
    actual = {key for key in assets["targets"]["net10.0"] if key.split("/")[0].lower() in names}
    require(actual, {key for key, row in EVIDENCE.items() if row[0] == provider}, provider)
    libraries = {key for key in assets["libraries"] if key.split("/")[0].lower() in names}
    require(libraries, actual, "provider libraries")
    for key in sorted(actual):
        require(assets["libraries"][key]["type"], "package", "library type")
        require(assets["targets"]["net10.0"][key]["type"], "package", "target type")
        name, version = key.split("/")
        relative = Path(key.lower()) / f"{name.lower()}.{version}.nupkg"
        archive = next(Path(p) / relative for p in assets["packageFolders"] if (Path(p) / relative).is_file())
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        require(digest, EVIDENCE[key][1], key)
        with ZipFile(archive) as package:
            manifest, = [p for p in package.namelist() if p.endswith(".nuspec")]
            metadata = ElementTree.fromstring(package.read(manifest)).find("{*}metadata")
            require(metadata.findtext("{*}id"), name, key)
            require(metadata.findtext("{*}version"), version, key)
            license_node = metadata.find("{*}license")
            notice = None
            if name == "Npgsql":
                notice = hashlib.sha256((ROOT / "docs/licenses/Npgsql-9.0.4.txt").read_bytes()).hexdigest()
            elif license_node.get("type") == "file":
                notice = hashlib.sha256(package.read("LICENSE.txt")).hexdigest()
            verify(key, (provider, digest, license_node.get("type"), license_node.text, notice))
            print(key, digest, license_node.text, notice)


SCOPE = {
    "repository": "Azesp/factory-sandbox",
    "use": "internal-development-and-test-ci/linux-x64/net10.0",
    "status": "pending-independent-review",
    "candidates": ["Npgsql/9.0.4", "Microsoft.Data.SqlClient.SNI.runtime/6.0.2"],
    "execution": "denied",
    "redistribution": "denied",
}


def validate_scope(scope):
    require(scope, SCOPE, "review scope")


def negative_tests():
    for change in ({"repository": "*"}, {"use": "production"}, {"execution": "allowed"},
                   {"status": "approved"}, {"redistribution": "allowed"}, {"waiver": True},
                   {"candidates": ["Npgsql/9.0.5"]}, {"candidates": SCOPE["candidates"] + ["*"]}):
        try:
            validate_scope(SCOPE | change)
        except ValueError:
            continue
        raise AssertionError(f"Accepted scope change {change}")
    for key, row in EVIDENCE.items():
        for index in range(len(row)):
            try:
                verify(key, row[:index] + ("*",) + row[index + 1:])
            except ValueError:
                continue
            raise AssertionError(f"Accepted altered evidence for {key} at {index}")


if __name__ == "__main__":
    validate_scope(read_evidence(ROOT / "tests/provider-review.json"))
    negative_tests()
    for provider, image in IMAGES.items():
        check(provider, image)
    print("Evidence matched. Independent approval pending. No execution authorization.")
