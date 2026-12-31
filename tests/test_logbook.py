"""The editable camera, timing and source contract for the silent short."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "true-story-video-open" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import render_logbook as film


class Logbook(unittest.TestCase):
    def setUp(self):
        self.scene = film.read_json(film.ASSETS / "scene.json")
        self.records = film.read_json(film.ASSETS / "evidence.json")

    def test_camera_and_timing_follow_working_copy(self):
        proof = film.layout(self.scene, self.records)
        self.assertEqual(proof, self.records)
        self.assertEqual(proof["frames"], 456)
        detail = film.inspect(proof, at=72)["trace"]
        self.assertEqual(detail["shot"]["id"], "edison")
        self.assertEqual({s["id"] for s in detail["sources"]}, {"photo", "museum"})
        shot = self.scene["shots"][0]
        previous = film.camera(shot)
        shot["to"][0] += 40
        self.assertNotEqual(previous, film.camera(shot))
        shot["frames"] += 24
        proof = film.layout(self.scene, self.records)
        self.assertEqual(proof["frames"], 480)
        self.assertEqual(film.inspect(proof, at=72)["trace"]["shot"]["id"], "moth")
        for lang in ("zh", "en"):
            self.assertIn("00:00:19,875", film.captions(self.scene, proof, lang))

    def test_invalid_camera_never_reaches_ffmpeg(self):
        shot = self.scene["shots"][0]
        for k, v in (("frames", 0), ("from", [20, 200, 600]), ("to", [0, 0, 300]),
                     ("window", [2, 1280]), ("matte", "red,scale=1:1"), ("en", " \n")):
            with self.subTest(k=k):
                original = shot[k]
                shot[k] = v
                with self.assertRaises(ValueError):
                    film.layout(self.scene, self.records)
                shot[k] = original

    def test_chinese_reveal_keeps_the_actual_paper(self):
        ff = film.executable()
        with tempfile.TemporaryDirectory(prefix="Read the page ") as tmp:
            root = Path(tmp)
            art = root / "assets" / "logbook"
            art.mkdir(parents=True)
            for name in ("marks.png", "logbook.jpg"):
                shutil.copyfile(film.ASSETS / name, art / name)
            for shot in self.scene["shots"]:
                shot["frames"] = 24
            self.scene["shots"][-1]["matte"] = "eae2cc"
            final = film.picture(ff, root, self.scene, "zh")
            # Frames 96, 104 and 110 show blank, first words, and full translation.
            data = subprocess.check_output([
                ff, "-v", "error", "-nostdin", "-i", str(final), "-vf",
                "select='eq(n,96)+eq(n,104)+eq(n,110)',crop=720:200:0:920,settb=1/24,setpts=N",
                "-frames:v", "3", "-pix_fmt", "gray", "-f", "rawvideo", "-",
            ])
            self.assertEqual(len(data), 3 * 200 * 720)

            def area(i, x0, x1, y0, y1):
                return b"".join(data[(200*i+y)*720+x0:(200*i+y)*720+x1] for y in range(y0, y1))

            for i, left, right in ((0, 10, 704), (1, 284, 704)):
                patch = area(i, left, right, 26, 110)
                paper = area(i, left, right, 155, 195)
                self.assertLess(abs(sum(patch)/len(patch) - sum(paper)/len(paper)), 2.)
                self.assertGreater(min(patch), 180)
            self.assertLess(min(area(1, 48, 255, 26, 110)), 90)
            self.assertLess(min(area(2, 285, 648, 26, 110)), 90)

    def test_short_recut_in_isolated_python(self):
        # This counterfactual recut tests the controls, not the original pacing.
        ff = film.executable()
        with tempfile.TemporaryDirectory(prefix="logbook 复剪 ") as tmp:
            root = Path(tmp)
            work = root / "assets"
            out = root / "film"
            work.mkdir()
            for name in ("marks.png", "logbook.jpg", "CREDITS.md", "evidence.json"):
                shutil.copyfile(film.ASSETS / name, work / name)
            for shot in self.scene["shots"]:
                shot.update(frames=24, zh="日志", en="Log")
            self.scene["shots"][0]["to"] = [840, 1420, 510]
            film.write_new(work / "scene.json", film.dumps(self.scene))
            cmd = [sys.executable, "-B", "-I", "-S", str(SCRIPTS / "render_logbook.py"),
                   str(out), "--assets", str(work), "--ffmpeg", ff, "--titles", "en"]
            r = subprocess.run(cmd, cwd=tmp, capture_output=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            report = json.loads(r.stdout)
            self.assertEqual((report["titles"], report["caption"]), ("en", "zh"))
            self.assertEqual(report["frames"], 120)
            self.assertEqual(report["otio"]["video_clips"], 5)
            self.assertFalse(report["measured"]["audio_stream"])
            self.assertEqual(report["content"]["picture"]["different_frames"], 0)
            with zipfile.ZipFile(out / "edit.zip") as z:
                self.assertEqual(json.loads(z.read("assets/logbook/scene.json")), self.scene)
                self.assertIn("日志", z.read("captions/zh.srt").decode("utf-8"))
                self.assertNotEqual(z.read("picture/clean.mp4"), z.read("picture/camera.mp4"))
                self.assertEqual(json.loads(z.read("evidence.json"))["frames"], 120)
                self.assertEqual(z.read("evidence.json"), z.read("assets/logbook/evidence.json"))
            r = subprocess.run(cmd, cwd=tmp, capture_output=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("Existing work", json.loads(r.stdout)["reason"])


if __name__ == "__main__":
    unittest.main()
