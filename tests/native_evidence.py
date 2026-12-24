"""Actions-only tests using native MSBuild and Coverlet evidence."""
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

import details

TEMP = Path(os.environ["RUNNER_TEMP"])


class NativeEvidence(unittest.TestCase):
    def test_build(self):
        data = json.loads((TEMP/"build-report/build-details.json").read_text())
        self.assertEqual("PASS", data["status"])
        self.assertGreaterEqual(data["metrics"]["uniqueProjects"], 2)
        self.assertGreater(data["metrics"]["compilerWarnings"], 0)
        projects = [p for p in data["records"] if p["kind"] == "project"]
        self.assertTrue(any(p["durationMs"] > 0 for p in projects))
        self.assertTrue({"net10.0","netstandard2.1"} <= {p["framework"] for p in projects})

    def reject(self, phase, project, diagnostic):
        root = TEMP/("rejected-"+phase)
        root.mkdir()
        # Give each case the same logger layout as the action, without
        # overwriting the parallel build's events or command records.
        shutil.copyfile(TEMP/"Logger.dll", root/"Logger.dll")
        with patch.dict(os.environ, {"RUNNER_TEMP": str(root)}):
            restore = details.execute(root, "restore", [
                "dotnet", "restore", project, f"-logger:{root}/Logger.dll;{root}/restore.events"])
            if phase == "build":
                self.assertEqual(0, restore)
                self.assertNotEqual(0, details.execute(root, "build", [
                    "dotnet", "build", project, "-c", "Release", "--no-restore", "--nologo",
                    f"-logger:{root}/Logger.dll;{root}/build.events"]))
            else:
                self.assertNotEqual(0, restore)
            self.assertTrue(details.builds(root, details.metadata(root)))
        folder = root/"build-report"
        report = json.loads((folder/"report.json").read_text())
        self.assertFalse(report["qualityGate"]["passed"])
        self.assertIn(diagnostic, (folder/(phase+".log")).read_text())
        metrics = json.loads((folder/"metrics.json").read_text())
        self.assertEqual({"error:" + diagnostic}, {
            code for code in metrics["diagnosticCounts"] if code.startswith("error:")})
        return metrics

    def test_compile_error(self):
        source = Path("fixture/Client/Bad.cs")
        source.write_text("public class Bad : MissingBase {}")
        try:
            metrics = self.reject("build", "fixture/Client/Client.csproj", "CS0246")
            self.assertEqual("success", metrics["restore"])
            self.assertEqual("failure", metrics["compile"])
        finally:
            source.unlink()

    def test_bad_restore(self):
        folder = Path("fixture/Broken")
        (folder/"empty-feed").mkdir(parents=True)
        path = folder/"Broken.csproj"
        path.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net10.0</TargetFramework></PropertyGroup>'
                        '<PropertyGroup><RestoreSources>$(MSBuildProjectDirectory)/empty-feed</RestoreSources></PropertyGroup>'
                        '<ItemGroup><PackageReference Include="Sandbox.Nonexistent" Version="1.0.0"/></ItemGroup></Project>')
        result = self.reject("restore", str(path), "NU1101")
        self.assertEqual("failure", result["restore"])
        self.assertEqual("skipped", result["compile"])

    def test_missing_coverage(self):
        self.check_coverage("missing")

    def test_malformed_coverage(self):
        self.check_coverage("malformed")

    def test_threshold(self):
        self.check_coverage("threshold")

    def check_coverage(self, scenario):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"LINE_MINIMUM":"100"}):
            root = Path(tmp)
            (root/"coverage").mkdir()
            target = root/"coverage/coverage.cobertura.xml"
            if scenario == "malformed":
                target.write_text("<invalid")
            if scenario == "threshold":
                xml = ET.parse(next((TEMP/"native").rglob("coverage.cobertura*.xml")))
                xml.getroot().set("lines-covered", "0")
                for line in xml.iter("line"):
                    line.set("hits", "0")
                xml.write(target)
            self.assertTrue(details.coverage(root, details.metadata(root)))
            errors = json.loads((root/"coverage-envelope/coverage-summary.json").read_text())["errors"]
            self.assertIn("line threshold violation" if scenario=="threshold" else "Missing coverage", errors)


if __name__ == "__main__":
    unittest.main()
