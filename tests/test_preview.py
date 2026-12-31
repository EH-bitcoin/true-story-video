"""The parallel build is opt-in, named separately and cannot replace existing files."""

import json
import os
import subprocess
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from install_preview import ALIAS, VERSION, install
from package_open import build, NAME
from package_preview import package


class SideBySide(unittest.TestCase):
    def test_explicit_name_and_payloads(self):
        with tempfile.TemporaryDirectory() as temp:
            parent = Path(temp)
            (parent / NAME).mkdir()
            mark = parent / NAME / "old"
            mark.write_bytes(b"keep")
            original = parent / "original.zip"
            build(original)
            preview = install(original, parent)
            modified = set()
            with zipfile.ZipFile(original) as archive:
                for member in archive.namelist():
                    rel = member.split("/", 1)[1]
                    if archive.read(member) != (preview / rel).read_bytes():
                        modified.add(rel)
            self.assertEqual(modified, {"SKILL.md", "agents/openai.yaml", "START-HERE.md", "START-HERE.zh-CN.md"})
            self.assertEqual(preview.name, ALIAS)
            self.assertIn("name: " + ALIAS + "\n", (preview / "SKILL.md").read_text(encoding="utf8"))
            data = (preview / "agents/openai.yaml").read_text(encoding="utf8")
            self.assertIn("$" + ALIAS, data)
            self.assertIn("allow_implicit_invocation: false", data)
            info = json.loads(subprocess.check_output(
                [sys.executable, "-I", "-S", "-B", str(preview / "scripts/doctor.py")], cwd=parent
            ))
            self.assertEqual((info["skill"], info["version"]), (ALIAS, VERSION))
            for guide in ("START-HERE.md", "START-HERE.zh-CN.md"):
                self.assertIn("**" + VERSION + "**", (preview / guide).read_text(encoding="utf8"))
            self.assertEqual(mark.read_bytes(), b"keep")
            with self.assertRaises(ValueError):
                install(original, parent)

    def test_alias_archive_matches_install(self):
        with tempfile.TemporaryDirectory(prefix="并行 包 ") as tmp:
            folder = Path(tmp)
            build(folder / "canonical.zip")
            target = install(folder / "canonical.zip", folder)
            archive = folder / "alias.zip"
            self.assertEqual(package(archive), package(folder / "other.zip"))
            with self.assertRaises(ValueError):
                package(archive)
            with zipfile.ZipFile(archive) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(set(z.namelist()), {
                    p.relative_to(folder).as_posix() for p in target.rglob("*") if p.is_file()
                })
                for path in z.namelist():
                    self.assertEqual(z.read(path), (folder / path).read_bytes())
                    if "/START-HERE" in path:
                        self.assertNotIn("$" + NAME + "`", z.read(path).decode())
                        self.assertIn("$" + ALIAS, z.read(path).decode())

    def test_rejects_changed_payload_before_install(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            build(folder / "original.zip")
            with zipfile.ZipFile(folder / "original.zip") as old, zipfile.ZipFile(folder / "copy.zip", "x") as new:
                for name in old.namelist():
                    data = old.read(name)
                    if name.endswith("/SKILL.md"):
                        data = data.replace(b"short", b"never", 1)
                    new.writestr(name, data)
            with self.assertRaises(ValueError):
                install(folder / "copy.zip", folder)
            self.assertFalse(os.path.lexists(folder / ALIAS))


if __name__ == "__main__":
    unittest.main()
