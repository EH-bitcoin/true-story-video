"""Use a moving shape with one duplicated frame and one independent caption."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from native_compare import compare, executable, W, H


class NativeTrial(unittest.TestCase):
    def pictures(self):
        return [bytes((20 if j < n or j >= n + 40 else 220) for j in range(W)) * H for n in (1, 11, 21, 31, 41, 51)]

    def test_known_duplicate(self):
        ref = self.pictures()
        other = ref[:]
        other[3] = ref[2]
        test = compare(b"".join(ref), b"".join(other), list(range(6)), [])
        self.assertEqual([(d["frame"], d["reference_offset"]) for d in test["possible_temporal_offsets"]], [(3, -1)])
        self.assertEqual(test["worst_frame"], 3)
        self.assertEqual(test["editorial_review"], "required")

    def test_unexposed_band_and_flat_frame(self):
        ref = self.pictures()
        other = ref[:]
        other[2] = other[2][:-W*35] + b"\xff" * (35*W)
        mask = [(2, 3, H-35, H)]
        test = compare(b"".join(ref), b"".join(other), list(range(6)), mask)
        self.assertEqual(test["max_mae"], 0)
        other[1] = b"\0" * (W*H)
        flat = compare(b"".join(ref), b"".join(other), list(range(6)), mask)
        self.assertEqual(flat["low_range_frames"], [1])
        for m in [[(2, 3, 0, H)], [(2, 7, 0, H)], [(2, 3, -1, 15)]]:
            with self.assertRaises(ValueError):
                compare(b"".join(ref), b"".join(other), list(range(6)), m)

    def test_cli_from_two_encodes(self):
        ff = executable()
        with tempfile.TemporaryDirectory(prefix="逐帧 对照 ") as tmp:
            test = self.pictures()
            for label, data in [("plate", test), ("repeat", [*test[:3], test[2], *test[4:]])]:
                subprocess.run([ff, "-v", "error", "-f", "rawvideo", "-video_size", f"{W}x{H}",
                                "-pixel_format", "gray", "-framerate", "25", "-i", "pipe:0",
                                "-c:v", "libx264", "-pix_fmt", "yuv420p", label+".mp4"],
                               input=b"".join(data), cwd=tmp, check=True)
            output = subprocess.check_output([sys.executable, "-B", "-I", "-S",
                                              str(Path(__file__).resolve().with_name("native_compare.py")),
                                              "plate.mp4", "repeat.mp4", "--ffmpeg", ff], cwd=tmp)
            r = json.loads(output)
            self.assertEqual(r["frames"], 6)
            self.assertEqual(r["possible_temporal_offsets"][0]["frame"], 3)
            self.assertEqual(r["possible_temporal_offsets"][0]["reference_offset"], -1)


if __name__ == "__main__":
    unittest.main()
