"""Check the Azesp Debug/Release Any CPU solution profile before restore."""
import os
import re
import tempfile
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def slnx_projects(xml):
    # Canonical source: Azesp/azesp-governance scripts/library-solutions/validate-solutions.py
    # No explicit configuration overrides. SDK defaults are Debug/Release on Any CPU.
    if xml.tag != "Solution" or xml.attrib:
        raise ValueError("Expected an unadorned Solution root")
    projects = []
    folders = set()
    for node in xml.iter():
        if (node.text or "").strip() or (node.tail or "").strip():
            raise ValueError("Unexpected SLNX content")
    for child in xml:
        if child.tag == "Folder":
            name = child.get("Name", "")
            if (set(child.attrib) != {"Name"} or not re.fullmatch(r"/(?:[^/]+/)+", name)
                    or name in folders or not len(child)):
                raise ValueError("Invalid solution folder")
            folders.add(name)
            entries = list(child)
        else:
            entries = [child]
        for entry in entries:
            if (entry.tag != "Project" or set(entry.attrib) != {"Path"}
                    or not entry.get("Path", "").strip() or len(entry)):
                raise ValueError("Expected a leaf Project with only Path")
            projects.append(entry.attrib["Path"])
    if not projects:
        raise ValueError("Empty solution")
    return projects


def test_profile():
    for invalid in (
        '<Solution Extra="1"><Project Path="a.csproj"/></Solution>',
        '<Solution><Project Path="a.csproj" Build="false"/></Solution>',
        '<Solution><Folder Name="/a/" Extra="1"><Project Path="a.csproj"/></Folder></Solution>',
        '<Solution><Project Path="a.csproj"><Project Path="b.csproj"/></Project></Solution>',
        '<Solution><Folder Name="/a/"><Folder Name="/b/"><Project Path="a.csproj"/></Folder></Folder></Solution>',
        '<Solution><Solution><Project Path="a.csproj"/></Solution></Solution>',
        '<Solution><Project Path="a.csproj"><Build Solution="Debug" Project="false"/></Project></Solution>',
    ):
        try:
            slnx_projects(ET.fromstring(invalid))
        except ValueError:
            continue
        raise AssertionError("Unexpected SLNX structure accepted")
    print("Invalid attributes, nesting and configuration overrides rejected")


def validate(solution):
    root = solution.parent
    if solution.suffix != ".sln" or solution.is_symlink():
        raise ValueError("Specify the canonical .sln")
    classic = solution.read_text(encoding="utf-8-sig")
    xml = ET.parse(solution.with_suffix(".slnx")).getroot()
    modern = slnx_projects(xml)
    entries = re.findall(r'^Project\("[^"]+"\) = "[^"]+", "([^"]+\.(?:cs|fs|vb)proj)", "([^"]+)"', classic, re.M)
    paths = [path.replace(chr(92), "/") for path, _ in entries]
    ids = {guid for _, guid in entries}
    if not paths or len(ids) != len(paths) or sorted(paths) != sorted(modern) or len(set(paths)) != len(paths):
        raise ValueError("Empty, duplicate or divergent solution membership")
    for path in paths:
        if not (root / path).is_file() or not (root / path).resolve().is_relative_to(root.resolve()):
            raise ValueError("Missing or external project " + path)
    # Ignore only build outputs and VCS metadata. Generated source trees count.
    excluded = set()
    if os.environ.get("GITHUB_REPOSITORY") == "Azesp/devops":
        # Deliberate compiler and test failures have separate negative gates.
        excluded = {"build-failure/Failure.csproj", "test-report-failure/Failure.csproj"}
    inventory = set()
    for file in root.rglob("*"):
        relative = file.relative_to(root)
        if set(relative.parts) & {".git", "bin", "obj"}:
            continue
        if file.is_symlink():
            raise ValueError("Unsupported linked path " + str(relative))
        if file.is_file() and file.suffix.lower() in {".csproj", ".fsproj", ".vbproj"}:
            inventory.add(relative.as_posix())
    applicable = inventory - excluded
    if applicable != set(paths):
        raise ValueError("Project inventory mismatch: " + str(sorted(applicable ^ set(paths))))

    def section(name):
        match, = re.findall(r"GlobalSection\(" + name + r"\) = \w+\s+(.*?)EndGlobalSection", classic, re.S)
        return sorted(line.strip() for line in match.strip().splitlines())

    configs = ["Debug|Any CPU", "Release|Any CPU"]
    if section("SolutionConfigurationPlatforms") != sorted(f"{c} = {c}" for c in configs):
        raise ValueError("Unexpected solution configurations")
    expected = [f"{guid}.{c}.{action} = {c}" for guid in ids for c in configs for action in ("ActiveCfg", "Build.0")]
    if section("ProjectConfigurationPlatforms") != sorted(expected):
        raise ValueError("Missing or remapped project build configuration")


def test_omission(solution):
    # A project absent from BOTH formats must still be discovered.
    with tempfile.TemporaryDirectory(dir=solution.parent) as directory:
        project = Path(directory) / "generated-library/src/Omitted/Omitted.csproj"
        project.parent.mkdir(parents=True)
        project.write_text('<Project Sdk="Microsoft.NET.Sdk" />')
        try:
            validate(solution)
        except ValueError as error:
            if "Project inventory mismatch" not in str(error) or "Omitted.csproj" not in str(error):
                raise
        else:
            raise AssertionError("Omitted nested project was accepted")
    print("Nested omission rejected")


if __name__ == "__main__":
    target = Path(sys.argv[1])
    validate(target)
    if sys.argv[2:] == ["--test-omission"]:
        test_profile()
        test_omission(target)
