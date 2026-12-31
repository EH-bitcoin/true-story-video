"""The optional prompt can perturb a choice without supplying a story, choosing a style or reading private files."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/true-story-video-open/scripts/try_angle.py"


class Angle(unittest.TestCase):
    def draw(self, *options):
        with tempfile.TemporaryDirectory() as d:
            proc = subprocess.run([sys.executable, "-B", "-I", "-S", str(SCRIPT), *options], cwd=d,
                                  capture_output=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(list(Path(d).iterdir()), [])
        return json.loads(proc.stdout)

    def test_can_revisit_an_idea_across_languages(self):
        pick = self.draw("--language", "zh")
        replay = self.draw("--seed", str(pick["seed"]), "--language", "en")
        self.assertEqual(pick["experiment"], replay["experiment"])
        self.assertNotEqual(pick["question"], replay["question"])
        self.assertEqual(pick["question"], self.draw("--seed", str(pick["seed"]), "--language", "zh")["question"])
        self.assertTrue(pick["optional"])

    def test_an_optional_alternative_preserves_the_question_but_changes_the_exercise(self):
        neutral = self.draw("--seed", "13")
        en = self.draw("--seed", "13", "--alternate")
        zh = self.draw("--seed", "13", "--alternate", "--language", "zh")
        self.assertNotIn("rehearsal", neutral)
        self.assertEqual(en["question"], neutral["question"])
        self.assertNotEqual(en["rehearsal"], zh["rehearsal"])
        self.assertEqual(en["rehearsal_id"], zh["rehearsal_id"])
        self.assertTrue(en["optional"])
        self.assertTrue(en["rehearsal"].strip())

    def test_varies_without_a_story_inventory(self):
        self.assertGreater(len({self.draw("--seed", str(i))["question"] for i in range(6)}), 1)
