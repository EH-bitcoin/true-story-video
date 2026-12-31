"""Packaging regressions. Never contacts a service or touches an installed skill."""

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples/logbook"
CHECK = ROOT / "skills/true-story-video-open/scripts/check_edit_pack.py"


class Handoff(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory(prefix="真事交接 ")
        cls.addClassCleanup(folder.cleanup)
        cls.work = Path(folder.name)
        cls.ff = shutil.which("ffmpeg")
        if not cls.ff:
            import imageio_ffmpeg

            cls.ff = imageio_ffmpeg.get_ffmpeg_exe()
        cls.movie = cls.work / "master.mp4"
        cls.pro = cls.work / "cut.vmg"
        # Only the identity of the external file is this checker's responsibility.
        cls.pro.write_bytes(b"identity fixture; no editor import test")
        cls.archive = cls.work / "剪辑.zip"
        raw, stem = cls.work / "raw.wav", cls.work / "stem.wav"
        for dst, n in ((raw, 2), (stem, 12)):
            subprocess.run(
                [cls.ff, "-v", "error", "-f", "lavfi", "-i", f"sine=frequency=880:duration={n}", str(dst)],
                check=True,
            )
        subprocess.run(
            [
                cls.ff,
                "-v",
                "error",
                "-i",
                str(DEMO / "film.mp4"),
                "-i",
                str(stem),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                str(cls.movie),
            ],
            check=True,
        )
        cls.files = {
            "plate.mp4": (DEMO / "film.mp4").read_bytes(),
            "stem.wav": stem.read_bytes(),
            "raw.wav": raw.read_bytes(),
            "guide.md": b"Edit guide",
            "credits.md": b"Museum",
            "cover.jpg": (ROOT / "docs/media/film-poster.jpg").read_bytes(),
            "shots.csv": b"in,out\n0,12",
            "spoken.txt": "门开了",
            "send.txt": "门开了",
            "notes.md": "请保留气口",
            "align.json": json.dumps(
                {
                    "characters": ["门", "开", "了"],
                    "character_start_times_seconds": [0, 0.5, 1],
                    "character_end_times_seconds": [0.4, 0.7, 1.2],
                }
            ),
            "timing.json": json.dumps(
                {
                    "fps": 24,
                    "frames": 288,
                    "subs": [{"id": "line", "onset": 0, "offset": 29, "source_in": 0, "source_out": 1.2}],
                }
            ),
        }
        cls.spec = {
            "master_sha256": hashlib.sha256(cls.movie.read_bytes()).hexdigest(),
            "pro_sha256": hashlib.sha256(cls.pro.read_bytes()).hexdigest(),
            "guide": "guide.md",
            "shots": "shots.csv",
            "cover": "cover.jpg",
            "picture": "plate.mp4",
            "credits": "credits.md",
            "visuals": ["cover.jpg"],
            "captions": [],
            "audio": {"narration": "stem.wav", "mix": "stem.wav"},
        }
        cls.voice = {
            "take": "raw.wav",
            "text": "send.txt",
            "spoken": "spoken.txt",
            "notes": "notes.md",
            "alignment": "align.json",
            "timeline": "timing.json",
        }

    def verify(self, changes, members=None, *args, status=0):
        with zipfile.ZipFile(self.archive, "w") as z:
            z.writestr("edit-pack.json", json.dumps({**self.spec, **changes}))
            for k, v in {**self.files, **(members or {})}.items():
                z.writestr(k, v)
        p = subprocess.run(
            [
                sys.executable,
                "-B",
                "-I",
                "-S",
                str(CHECK),
                str(self.movie),
                str(self.archive),
                "--ffmpeg",
                self.ff,
                *map(str, args),
            ],
            cwd=self.work,
            capture_output=True,
        )
        self.assertEqual(p.returncode, status, p.stdout + p.stderr)
        return json.loads(p.stdout)

    def test_pro_is_optional_and_an_exact_byte_match(self):
        self.assertEqual(self.verify({})["status"], "passed")
        self.assertTrue(self.verify({}, None, "--pro", self.pro)["pro_digest_matched"])
        for value in ("0" * 64, None):
            bad = self.verify({"pro_sha256": value}, None, "--pro", self.pro, status=1)
            self.assertIn("pro_sha256", bad["reason"])

    def test_raw_is_short_and_separate_from_full_length_stem(self):
        result = self.verify({"voice_sources": self.voice})
        self.assertEqual(result["voice_review"]["source_seconds"], 2)
        self.assertEqual(result["voice_review"]["cues"], 1)
        self.assertEqual(result["voice_review"]["listening"], "required")

    def test_stale_voice_files_do_not_pass(self):
        for change, members in [
            ({"notes": "missing.md"}, {}),
            ({}, {"send.txt": "门关了"}),
            ({}, {"timing.json": self.files["timing.json"].replace("288", "240")}),
            ({}, {"timing.json": self.files["timing.json"].replace("1.2", "9.5")}),
            ({"take": "../file.wav"}, {}),
            ({}, {"spoken.txt": "   "}),
        ]:
            with self.subTest(change=change, keys=list(members)):
                self.verify({"voice_sources": {**self.voice, **change}}, members, status=1)
