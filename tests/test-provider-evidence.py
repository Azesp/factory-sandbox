"""Exercise the real offline checker against isolated copies of restored inputs."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

script = Path(__file__).with_name("check-provider-suitability.py")
spec = importlib.util.spec_from_file_location("provider_checker", script)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.notice = Path("docs/licenses/Npgsql-9.0.4.txt")
        (root / self.notice.parent).mkdir(parents=True)
        shutil.copyfile(checker.ROOT / self.notice, root / self.notice)
        self.notice = root / self.notice
        self.archives = {}
        self.sources = {}
        self.assets = {}
        for provider in checker.IMAGES:
            project = Path("tests") / f"Azesp.{provider}.Tests"
            target = root / project
            (target / "obj").mkdir(parents=True)
            self.sources[provider] = target / "DatabaseTests.cs"
            shutil.copyfile(checker.ROOT / project / "DatabaseTests.cs", self.sources[provider])
            assets = json.loads((project / "obj/project.assets.json").read_text())
            for key, record in checker.EVIDENCE.items():
                if record[0] != provider:
                    continue
                relative = Path(key.lower()) / (key.lower().replace("/", ".") + ".nupkg")
                original = next(Path(p) / relative for p in assets["packageFolders"]
                                if (Path(p) / relative).is_file())
                dest = root / "cache" / relative
                dest.parent.mkdir(parents=True)
                shutil.copyfile(original, dest)
                self.archives[key] = dest
            assets["packageFolders"] = {str(root / "cache"): {}}
            self.assets[provider] = target / "obj/project.assets.json"
            self.assets[provider].write_text(json.dumps(assets))
        override = patch.object(checker, "ROOT", root)
        override.start()
        self.addCleanup(override.stop)

    def check(self, provider):
        checker.check(provider, checker.IMAGES[provider])

    def test_clean_copy(self):
        for provider in checker.IMAGES:
            self.check(provider)

    def test_image_drift(self):
        for provider, image in checker.IMAGES.items():
            source = self.sources[provider]
            source.write_text(source.read_text().replace(image, "unapproved:latest"))
            with self.assertRaisesRegex(ValueError, "Provider evidence changed: " + image):
                self.check(provider)

    def test_assets_drift(self):
        path = self.assets["PostgreSql"]
        path.write_text(path.read_text().replace("Npgsql/9.0.4", "Npgsql/9.0.5"))
        with self.assertRaisesRegex(ValueError, "changed: PostgreSql"):
            self.check("PostgreSql")

    def test_archive_drift(self):
        with self.archives["Npgsql/9.0.4"].open("ab") as archive:
            archive.write(b"drift")
        with self.assertRaisesRegex(ValueError, "changed: Npgsql/9.0.4"):
            self.check("PostgreSql")

    def test_notice_drift(self):
        self.notice.write_text("missing attribution")
        with self.assertRaisesRegex(ValueError, "changed: Npgsql/9.0.4"):
            self.check("PostgreSql")

    def check_repacked(self, key, suffix, before, after):
        path = self.archives[key]
        with ZipFile(path) as package:
            files = {name: package.read(name) for name in package.namelist()}
        member, = [name for name in files if name.endswith(suffix)]
        self.assertIn(before, files[member])
        files[member] = files[member].replace(before, after)
        with ZipFile(path, "w") as package:
            for name, data in files.items():
                package.writestr(name, data)
        # Only this fixture trusts the new outer digest to reach the inner checks.
        provider, _, *terms = checker.EVIDENCE[key]
        record = (provider, hashlib.sha256(path.read_bytes()).hexdigest(), *terms)
        with patch.dict(checker.EVIDENCE, {key: record}):
            with self.assertRaisesRegex(ValueError, "changed: " + key):
                self.check(provider)

    def test_manifest_drift(self):
        self.check_repacked("Npgsql/9.0.4", ".nuspec", b">PostgreSQL<", b">MIT<")

    def test_embedded_license_drift(self):
        self.check_repacked("Microsoft.Data.SqlClient.SNI.runtime/6.0.2",
                            "LICENSE.txt", b"MICROSOFT", b"CHANGED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
