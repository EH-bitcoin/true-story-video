"""Keep the v1.2.1 archive and historical reader reproducible alongside current public docs."""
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


def local_targets(doc):
    for match in re.finditer(r"\[[^\]\n]*\]\(([^)\s]+)\)", doc.read_text(encoding="utf-8")):
        parsed = urlsplit(match.group(1))
        if not parsed.scheme and parsed.path:
            yield (doc.parent / unquote(parsed.path)).resolve()


def assert_links(test, docs, root):
    for doc in docs:
        for local in local_targets(doc):
            test.assertIn(root.resolve(), (local, *local.parents), f"Out-of-package link in {doc.name}: {local}")
            test.assertTrue(local.is_file(), f"Missing link target in {doc.name}: {local}")


class PublicPackage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="new skill user ")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.work = Path(cls.temp.name)
        cls.zip = cls.work / "true-story-video.zip"
        subprocess.run([sys.executable, str(ROOT / "tests/fixtures/v1.2.1/build.py"), str(cls.zip)], check=True, capture_output=True)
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
        subprocess.run([sys.executable, str(ROOT / "tests/fixtures/v1.2.1/build.py"), str(again)], check=True, capture_output=True)
        self.assertEqual(hashlib.sha256(again.read_bytes()).digest(), hashlib.sha256(self.zip.read_bytes()).digest())

    def test_optional_project_guide_is_reachable_after_install(self):
        guide = Path("references/motionharness.md")
        installed = (self.skill / guide).resolve()
        source = ROOT / "skills" / NAME / guide
        legacy = ROOT / "tests/fixtures/v1.2.1" / guide
        self.assertTrue(installed.is_file(), "The release ZIP must contain the optional editor guide.")
        self.assertEqual(installed.read_text(encoding="utf-8"), legacy.read_text(encoding="utf-8"))
        for entry in (self.skill / "SKILL.md", self.skill / "START-HERE.zh-CN.md"):
            self.assertIn(installed, local_targets(entry), entry.name)
        for readme in (ROOT / "README.md", ROOT / "README.zh-CN.md"):
            self.assertIn(source, local_targets(readme), readme.name)

    def test_reference_doc_and_two_caption_languages(self):
        frames = self.work / "frames from museum film"
        report = self.call(DEMO / "film.mp4", "--contract", DEMO / "cut.json", "--frames", frames,
                           "--srt", DEMO / "en.srt", "--srt", DEMO / "zh.srt")
        # The frozen V1 reader only sees FFmpeg's decimal pts_time (4 decimals in 4.2).
        self.assertEqual(report["measured"]["frames"], 288)
        self.assertAlmostEqual(report["measured"]["picture_seconds"], 12, delta=.0002)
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

    def test_finished_film_requires_an_independently_usable_archive(self):
        master = DEMO / "film.mp4"
        digest = hashlib.sha256(master.read_bytes()).hexdigest()
        spec = {"master_sha256": digest, "picture": "clean.mp4", "guide": "read.md",
                "shots": "shots.csv", "credits": "source.md", "cover": "image.jpg",
                "visuals": ["image.jpg"], "captions": ["en.srt"], "audio": {}}
        files = {"clean.mp4": master.read_bytes(), "read.md": b"Open at zero.", "shots.csv": b"in,out,shot\n0,12,logbook",
                 "source.md": b"Museum collection record", "image.jpg": (ROOT / "docs/media/film-poster.jpg").read_bytes(),
                 "en.srt": (DEMO / "en.srt").read_bytes()}
        zip_path = self.work / "editor handoff.zip"

        def write_pack(meta, members):
            with zipfile.ZipFile(zip_path, "w") as z:
                z.writestr("my edit/edit-pack.json", json.dumps(meta))
                for name, data in members.items():
                    z.writestr("my edit/" + name, data)

        def check(movie, expected):
            result = subprocess.run([sys.executable, "-I", "-S", str(self.skill / "scripts/check_edit_pack.py"),
                                     str(movie), str(zip_path), "--ffmpeg", self.ff],
                                    cwd=self.work, capture_output=True, encoding="utf8", errors="replace")
            self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
            return json.loads(result.stdout)

        write_pack(spec, files)
        self.assertEqual(check(master, 0)["frames"], 288)
        write_pack(dict(spec, master_sha256="0" * 64), files)
        self.assertIn("SHA-256", check(master, 1)["reason"])
        write_pack(spec, {k: v for k, v in files.items() if k != "clean.mp4"})
        self.assertIn("clean.mp4", check(master, 1)["reason"])

        tone = self.work / "single voice.wav"
        spoken = self.work / "with sound.mp4"
        subprocess.run([self.ff, "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=12", str(tone)], check=True)
        subprocess.run([self.ff, "-v", "error", "-i", str(master), "-i", str(tone), "-map", "0:v:0",
                        "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", str(spoken)], check=True)
        spec["master_sha256"] = hashlib.sha256(spoken.read_bytes()).hexdigest()
        write_pack(spec, files)
        self.assertIn("audio", check(spoken, 1)["reason"].lower())
        spec["audio"] = {"mix": "voice.wav", "narration": "voice.wav"}
        files["voice.wav"] = tone.read_bytes()
        write_pack(spec, files)
        self.assertEqual(check(spoken, 0)["audio_roles"], ["mix", "narration"])
        short = self.work / "short track.wav"
        subprocess.run([self.ff, "-v", "error", "-i", str(tone), "-t", "1", str(short)], check=True)
        files["voice.wav"] = short.read_bytes()
        write_pack(spec, files)
        self.assertIn("duration", check(spoken, 1)["reason"].lower())


if __name__ == "__main__":
    unittest.main()
