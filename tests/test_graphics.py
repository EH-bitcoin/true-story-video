"""Only the bundled timing lesson has this layout. No limits on other films."""
import json
from pathlib import Path
import sys
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills" / "true-story-video-open"
sys.path.insert(0, str(SKILL / "scripts"))
from apollo_art import INK, W, Plate


class ApolloGraphics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = SKILL / "assets" / "apollo"
        labels = json.loads((folder / "lettering.json").read_text(encoding="utf8"))
        cues = json.loads((folder / "timeline.json").read_text(encoding="utf8"))["subs"]
        cls.first_count = cues[1]["onset"]
        cls.picture = Plate(labels, cues, [1] * 152)

    def test_opening_credit_releases_the_frame_when_the_count_starts(self):
        def top(n):
            return self.picture.frame(n)[:150 * W * 3]

        unmarked = INK * (150 * W)
        self.assertNotEqual(top(0), unmarked)
        self.assertEqual(top(0), top(self.first_count - 1))
        for n in (self.first_count, 206, 274, 300, 359):
            with self.subTest(frame=n):
                self.assertTrue(top(n) == unmarked, "Opening graphics carried over into another beat")

    def test_count_and_measured_result_remain_readable_as_distinct_graphics(self):
        def region(n, a, b):
            return self.picture.frame(n)[a * W * 3:b * W * 3]
        self.assertTrue(region(66, 420, 722) != region(89, 420, 722))
        self.assertTrue(region(320, 436, 616) != INK * (180 * W))
        self.assertTrue(region(320, 1038, 1080) != INK * (42 * W))


if __name__ == "__main__":
    unittest.main()
