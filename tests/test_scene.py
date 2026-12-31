"""Render and modify an actual shot. Prove the output moves when an edit is made."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "skills/true-story-video-open"
sys.path.insert(0, str(BASE / "scripts"))
from runtime import executable
from review_cut import decode


class Scenes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.ff = executable()
        except OSError as e:
            raise unittest.SkipTest(str(e))

    def setUp(self):
        scratch = tempfile.TemporaryDirectory(prefix="拍摄 验证 ")
        self.addCleanup(scratch.cleanup)
        self.d = Path(scratch.name)
        self.plan = self.d / "design.json"
        self.out = self.d / "clip.mp4"
        self.encoder("-f", "lavfi", "-i", "color=red:s=64x64:d=1", "-frames:v", "1", "陶.png")
        self.encoder("-f", "lavfi", "-i", "sine=frequency=400:sample_rate=48000:duration=2", "音.wav")
        self.spec = dict(schema="shot/1", size=[320, 180], fps="30000/1001", frames=30, background="#050708",
                         layers=[dict(file="陶.png", start=3, end=24, width=60,
                                      xy=[0, 20], to=[240, 20])],
                         audio=dict(file="音.wav", in_sample=4800),
                         marks={"contact": 15, "shown": 21})

    def encoder(self, *args):
        return subprocess.check_output([self.ff, "-v", "error", *args], cwd=self.d, stderr=subprocess.PIPE)

    def call(self, expected=0):
        self.plan.write_text(json.dumps(self.spec, ensure_ascii=False), encoding="utf-8")
        p = subprocess.run([sys.executable, "-I", "-S", "-B", str(BASE / "scripts/stage_scene.py"),
                            str(self.plan), str(self.out), "--ffmpeg", self.ff], capture_output=True)
        result = json.loads(p.stdout.decode())
        self.assertEqual(p.returncode, expected, result)
        self.assertEqual(p.stderr, b"")
        return result

    def test_motion_and_recut(self):
        first = self.call()
        self.assertEqual(first["marks"]["contact"]["sample"], 24024)
        m, _, _ = decode(self.ff, self.out, 2)
        self.assertEqual(m["frames"], 30)
        self.assertTrue(m["nonzero_audio"])
        def red(clip, f, x, y=49):
            raw = self.encoder("-i", clip, "-vf", "select=eq(n\\,%d)" % f, "-frames:v", "1",
                               "-pix_fmt", "rgb24", "-f", "rawvideo", "-")
            return raw[(320*y+x)*3]
        self.assertLess(red("clip.mp4", 2, 25), 35)
        self.assertGreater(red("clip.mp4", 3, 25), 180)
        self.assertGreater(red("clip.mp4", 23, 268), 180)
        self.assertLess(red("clip.mp4", 24, 268), 35)
        keep = self.out.read_bytes()
        self.call(1)
        self.assertEqual(keep, self.out.read_bytes())
        self.out = self.d / "revised.mp4"
        self.spec.pop("audio")
        self.spec["layers"][0].update(xy=[250, 110], to=[0, 110], ease="linear")
        self.call()
        self.assertGreater(red("revised.mp4", 3, 280, 140), 180)
        self.assertFalse(decode(self.ff, self.out, 2)[0]["audio_stream"])

    def test_clip_and_timing(self):
        self.encoder("-f", "lavfi", "-i", "testsrc2=s=120x160:r=25:d=1", "-c:v", "libx264", "part.mp4")
        self.spec.update(fps=25, frames=25, layers=[dict(file="part.mp4", width=120, xy=[3, 1])])
        self.call()
        self.out = self.d / "short.mp4"
        self.spec["layers"][0]["in_frame"] = 8
        self.call(1)
        self.assertFalse(self.out.exists())

    def test_bad_inputs(self):
        for field, value in [("frames", 0), ("size",[22,21]), ("marks",{"test":30}),
                             ("layers",[dict(file="../outside.png")]), ("fps","0/0"),
                             ("layers",[dict(file="陶.png", xy=["1+42", 0])]),
                             ("audio",dict(file="音.wav", in_sample=90000)),
                             ("audio",dict(file="音.wav", in_sample=47953)), ("layerz", [])]:
            with self.subTest(field=field):
                original = self.spec
                self.spec = dict(original, **{field:value})
                self.call(1)
                self.assertFalse(self.out.exists())
                self.spec = original


if __name__ == "__main__":
    unittest.main()
