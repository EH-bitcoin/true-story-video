"""Exercise the same files and example an external skill user downloads."""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples" / "logbook"
NAME = "true-story-video"


def assert_links(test, docs, root):
    links = re.compile(r"\[[^\]\n]*\]\(([^)\s]+)\)")
    for doc in docs:
        for match in links.finditer(doc.read_text(encoding="utf-8")):
            parsed = urlsplit(match.group(1))
            if parsed.scheme or not parsed.path:
                continue
            local = (doc.parent / unquote(parsed.path)).resolve()
            test.assertIn(root.resolve(), (local, *local.parents), f"Out-of-package link in {doc.name}: {parsed.path}")
            test.assertTrue(local.is_file(), f"Missing link target in {doc.name}: {parsed.path}")


class PublicPackage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="new skill user ")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.work = Path(cls.temp.name)
        cls.zip = cls.work / "true-story-video.zip"
        subprocess.run([sys.executable, str(ROOT / "tools/package_skill.py"), str(cls.zip)], check=True, capture_output=True)
        with zipfile.ZipFile(cls.zip) as z:
            z.extractall(cls.work / "fresh install")
        cls.skill = cls.work / "fresh install" / NAME
        cls.checker = cls.skill / "scripts" / "review_cut.py"
        cls.ff = shutil.which("ffmpeg")
        if not cls.ff:
            try:
                import imageio_ffmpeg
                cls.ff = imageio_ffmpeg.get_ffmpeg_exe()
            except (ImportError, RuntimeError, OSError):
                raise RuntimeError("Install FFmpeg or imageio-ffmpeg to run the media tests.")

    def call(self, video, *args, expected=0):
        cmd = [sys.executable, "-I", "-S", str(self.checker), str(video), "--ffmpeg", self.ff, *map(str, args)]
        result = subprocess.run(cmd, capture_output=True, encoding="utf-8", cwd=self.work)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def contract(self, name, data):
        file = self.work / (name + ".json")
        file.write_text(json.dumps(data), encoding="utf-8")
        return file

    def test_archive_integrity_links_and_reproducibility(self):
        with zipfile.ZipFile(self.zip) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(len(set(z.namelist())), len(z.namelist()))
            self.assertTrue(all(x.startswith(NAME + "/") and ".." not in x.split("/") for x in z.namelist()))
            self.assertEqual(z.read(NAME + "/LICENSE").decode("utf-8"), (ROOT / "LICENSE").read_text(encoding="utf-8"))
        assert_links(self, self.skill.rglob("*.md"), self.skill)
        assert_links(self, [ROOT / "README.md", ROOT / "README.zh-CN.md", ROOT / "CONTRIBUTING.md", DEMO / "SOURCE.md"], ROOT)
        again = self.work / "second.zip"
        subprocess.run([sys.executable, str(ROOT / "tools/package_skill.py"), str(again)], check=True, capture_output=True)
        self.assertEqual(hashlib.sha256(again.read_bytes()).digest(), hashlib.sha256(self.zip.read_bytes()).digest())

    def test_reference_doc_and_two_caption_languages(self):
        frames = self.work / "frames from museum film"
        report = self.call(DEMO / "film.mp4", "--contract", DEMO / "cut.json", "--frames", frames,
                           "--srt", DEMO / "en.srt", "--srt", DEMO / "zh.srt")
        self.assertEqual((report["measured"]["frames"], report["measured"]["picture_seconds"]), (288, 12))
        self.assertFalse(report["measured"]["audio_stream"])
        self.assertEqual([s["cues"] for s in report["subtitles"]], [4, 4])
        self.assertEqual(len(list(frames.glob("*.png"))), 4)
        self.assertEqual(report["notes"], [])

    def test_external_project_settings(self):
        strict = self.contract("strict boundary", {"expected": {"duration_s": 12.05}, "tolerances": {"boundary_frames": 0}})
        loose = self.contract("loose boundary", {"expected": {"duration_s": 12.05}, "tolerances": {"boundary_frames": 2}})
        self.assertTrue(self.call(DEMO / "film.mp4", "--contract", strict, expected=1)["problems"])
        self.assertEqual(self.call(DEMO / "film.mp4", "--contract", loose)["status"], "passed")
        self.assertEqual(self.call(DEMO / "film.mp4")["status"], "passed")

    def test_detect_caption_overrun_and_wrong_audio_requirement(self):
        other = self.work / "subtítulos.srt"
        other.write_text("1\n00:00:11,800 --> 00:00:14,000\nUna polilla.\n", encoding="utf-8")
        spoken = self.contract("spoken", {"expected": {"audio": "required"}})
        report = self.call(DEMO / "film.mp4", "--srt", other, "--contract", spoken, expected=1)
        self.assertEqual(len(report["problems"]), 2)

    def test_alternative_format_and_configurable_audio_jump(self):
        video = self.work / "other film.mkv"
        cmd = [self.ff, "-hide_banner", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=160x96:rate=15:duration=1",
               "-f", "lavfi", "-i", "sine=frequency=380:sample_rate=48000:duration=1",
               "-af", "aselect='not(between(t,0.24,0.42))'", "-c:v", "ffv1", "-c:a", "pcm_s16le", str(video)]
        subprocess.run(cmd, check=True)
        expected = {"audio": "required", "continuous_audio": True, "width": 160, "height": 96, "fps": 15}
        strict = self.contract("continuous", {"expected": expected})
        report = self.call(video, "--contract", strict, expected=1)
        self.assertTrue(any(x["delta_s"] > .1 for x in report["measured"]["audio_time_jumps"]))
        relaxed = self.contract("intentional gap", {"expected": expected, "tolerances": {"audio_gap_ms": 300}})
        self.assertEqual(self.call(video, "--contract", relaxed)["status"], "passed")


if __name__ == "__main__":
    unittest.main()
