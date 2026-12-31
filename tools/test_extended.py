"""Require actual browser and interchange checks in the designated test environment."""

import sys
from pathlib import Path
import unittest

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    tests = unittest.TestSuite()
    for pattern in ("test_listen.py", "test_quick_listen.py", "test_moment.py", "test_scene.py", "test_open_release.py"):
        tests.addTests(unittest.defaultTestLoader.discover(str(root / "tests"), pattern=pattern))
    result = unittest.TextTestRunner(verbosity=2).run(tests)
    sys.exit(0 if result.wasSuccessful() and not result.skipped and result.testsRun >= 18 else 1)
