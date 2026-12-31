"""Consent, series overrides, disable, clearing and refusal to touch unrelated files."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CODE = Path(__file__).resolve().parents[1] / "skills/true-story-video-open/scripts/preferences.py"


class Taste(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="我的偏好 ")
        self.addCleanup(temp.cleanup)
        self.d = Path(temp.name).resolve()
        self.path = self.d / "taste.json"

    def cli(self, *args, expected=0):
        run = subprocess.run([sys.executable, "-B", "-I", "-S", str(CODE), "--path", str(self.path), *args],
                             capture_output=True)
        info = json.loads(run.stdout.decode("utf8"))
        self.assertEqual(expected, run.returncode, info)
        self.assertEqual(run.stderr, b"")
        return info

    def test_opt_in(self):
        self.assertFalse(self.cli("show")["present"])
        self.cli("init", expected=1)
        self.assertFalse(self.path.exists())
        self.cli("init", "--consent")
        self.cli("set", "--field", "voice", "--value", "轻声")
        self.cli("init", "--consent", expected=1)
        arg = ["--series", "远航"]
        self.assertEqual(self.cli("set", *arg, "--field", "voice", "--value", "明亮")["effective"]["voice"], "明亮")
        self.assertEqual(self.cli("show", "--series", "归来")["effective"]["voice"], "轻声")
        self.cli("disable")
        self.assertEqual(self.cli("show", *arg)["effective"], {})
        self.assertNotIn("stored", self.cli("show"))
        self.assertIn("远航", self.cli("show", "--list")["stored"]["series"])
        self.cli("set", "--field", "language", "--value", "普通话", expected=1)
        self.cli("enable", expected=1)
        self.cli("enable", "--consent")
        self.assertEqual(self.cli("unset", *arg, "--field", "voice")["effective"]["voice"], "轻声")
        self.cli("clear", expected=1)
        self.assertTrue(self.path.exists())
        self.cli("clear", "--confirm")
        self.assertFalse(self.path.exists())

    def test_boundaries(self):
        self.cli("init", "--consent")
        original = self.path.read_bytes()
        self.cli("set", "--field", "budget", "--value", "999", expected=2)
        self.cli("set", "--field", "image", "--value", "https://example.org", expected=1)
        self.assertEqual(original, self.path.read_bytes())
        self.path.write_bytes(b'{"other":true}')
        self.cli("clear", "--confirm", expected=1)
        self.cli("disable", expected=1)
        self.assertEqual(self.path.read_bytes(), b'{"other":true}')
        self.path = CODE.parent.parent / "outside-required.json"
        self.cli("show", expected=1)

    def test_links(self):
        self.cli("init", "--consent")
        new = self.d / "hardlink.json"
        try:
            os.link(self.path, new)
        except OSError as e:
            self.skipTest(str(e))
        self.cli("clear", "--confirm", expected=1)
        self.assertTrue(self.path.exists())


if __name__ == "__main__":
    unittest.main()
