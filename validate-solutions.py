"""Check the Azesp Debug/Release Any CPU solution profile before restore."""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def validate(solution):
    root = solution.parent
    if solution.suffix != ".sln" or solution.is_symlink():
        raise ValueError("Specify the canonical .sln")
    classic = solution.read_text(encoding="utf-8-sig")
    xml = ET.parse(solution.with_suffix(".slnx")).getroot()
    if xml.tag != "Solution" or any(node.tag not in {"Solution", "Folder", "Project"} for node in xml.iter()):
        raise ValueError("Expected implicit Debug and Release configurations in SLNX")
    modern = [node.attrib["Path"] for node in xml.iter("Project")]
    entries = re.findall(r'^Project\("[^"]+"\) = "[^"]+", "([^"]+\.(?:cs|fs|vb)proj)", "([^"]+)"', classic, re.M)
    paths = [path.replace(chr(92), "/") for path, _ in entries]
    ids = {guid for _, guid in entries}
    if not paths or len(ids) != len(paths) or sorted(paths) != sorted(modern) or len(set(paths)) != len(paths):
        raise ValueError("Empty, duplicate or divergent solution membership")
    for path in paths:
        if not (root / path).is_file() or not (root / path).resolve().is_relative_to(root.resolve()):
            raise ValueError("Missing or external project " + path)
    for folder in ("src", "tests"):
        for project in (root / folder).rglob("*.*proj"):
            if project.suffix in {".csproj", ".fsproj", ".vbproj"} and project.relative_to(root).as_posix() not in paths:
                raise ValueError("Omitted project " + str(project))

    def section(name):
        match, = re.findall(r"GlobalSection\(" + name + r"\) = \w+\s+(.*?)EndGlobalSection", classic, re.S)
        return sorted(line.strip() for line in match.strip().splitlines())

    configs = ["Debug|Any CPU", "Release|Any CPU"]
    if section("SolutionConfigurationPlatforms") != sorted(f"{c} = {c}" for c in configs):
        raise ValueError("Unexpected solution configurations")
    expected = [f"{guid}.{c}.{action} = {c}" for guid in ids for c in configs for action in ("ActiveCfg", "Build.0")]
    if section("ProjectConfigurationPlatforms") != sorted(expected):
        raise ValueError("Missing or remapped project build configuration")


if __name__ == "__main__":
    validate(Path(sys.argv[1]))
