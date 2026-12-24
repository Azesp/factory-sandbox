"""Use the candidate's parser. Never submit mutated evidence to the publisher."""
import json
import os
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

import details


class Evidence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "test-results"
        self.folder.mkdir()
        self.path = self.folder / "case.trx"
        self.source = Path(os.environ["NATIVE_TRX"])
        self.tree = ET.parse(self.source)
        self.result = self.tree.find(".//{*}UnitTestResult")
        self.counters = self.tree.find(".//{*}Counters")
        self.meta = dict(sdk="fixture", run=os.environ["GITHUB_RUN_ID"])

    def reject(self, write=True):
        if write:
            self.tree.write(self.path)
        self.assertTrue(details.tests(self.root, self.meta, 0, True))
        folder = self.root / "test-envelope"
        self.assertFalse(json.loads((folder / "report.json").read_text())["qualityGate"]["passed"])
        self.assertTrue((folder / "test-report.html").exists())

    def test_missing(self):
        self.reject(False)

    def test_malformed(self):
        self.path.write_text("<bad")
        self.reject(False)

    def test_zero(self):
        self.tree.find("{*}Results").clear()
        for key in list(self.counters.attrib):
            self.counters.set(key,"0")
        self.reject()

    def test_counters(self):
        self.counters.set("passed", "999999")
        self.reject()

    def test_unmatched(self):
        self.result.set("testId", "orphan")
        self.reject()

    def test_outcomes(self):
        for outcome in ("Cancelled", "Aborted", "Unknown", "Future", "Failed"):
            with self.subTest(outcome=outcome):
                self.result.set("outcome", outcome)
                self.reject()

    def test_failure_payload(self):
        self.result.set("outcome", "Failed")
        self.result.set("testName", "<script>alert(1)</script>&")
        output = ET.SubElement(self.result, "Output")
        error = ET.SubElement(output, "ErrorInfo")
        ET.SubElement(error,"Message").text = "Authorization: Bearer never-emit-this"
        ET.SubElement(error,"StackTrace").text = "at Example.Check()"
        self.reject()
        for file in (self.root/"test-envelope").iterdir():
            self.assertNotIn("never-emit-this", file.read_text())
        page = (self.root/"test-envelope/test-report.html").read_text()
        self.assertNotIn("<script>alert", page)
        self.assertIn("&lt;script&gt;", page)

    def test_multiple_files(self):
        sources = list(self.source.parent.glob("*.trx"))
        self.assertGreaterEqual(len(sources), 2)
        for i, source in enumerate(sources):
            (self.folder / f"{i}.trx").write_bytes(source.read_bytes())
        self.assertFalse(details.tests(self.root, self.meta, 0, True))
        rows = json.loads((self.root/"test-envelope/test-details.json").read_text())["records"]
        self.assertEqual(sum(int(ET.parse(s).find(".//{*}Counters").get("total")) for s in sources), len({r["id"] for r in rows}))

    def test_repeated_file_is_rejected(self):
        self.tree.write(self.folder / "duplicate.trx")
        self.reject()

    def test_execution_failure(self):
        self.tree.write(self.path)
        self.assertTrue(details.tests(self.root, self.meta, 0, False))

    def test_malformed_events(self):
        self.path.write_text("[]")
        with self.assertRaises(ValueError):
            details.build_events(self.path, True)

    def test_missing_logs(self):
        self.assertTrue(details.builds(self.root, dict(self.meta, commands={})))
        self.assertTrue((self.root/"build-report/restore.log").exists())

    def test_test_only_coverage(self):
        with self.assertRaises(ValueError):
            details.coverage_rows(ET.fromstring('<coverage><packages><package name="Tests"/></packages></coverage>'), {"Production"})

    def test_sensitive_output(self):
        for marker in ("Password=", "https://", "Authorization:", "Data Source=", "TOKEN=", "a@"):
            self.assertNotIn("never-emit-this", details.clean(marker+"never-emit-this"))


if __name__ == "__main__":
    unittest.main()
