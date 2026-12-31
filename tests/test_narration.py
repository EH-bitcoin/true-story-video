"""Exercise the new public commands on actual PCM, alignment and edit data."""

import hashlib
import json
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/true-story-video-open"


class Narration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ff = shutil.which("ffmpeg")
        if not cls.ff:
            import imageio_ffmpeg

            cls.ff = imageio_ffmpeg.get_ffmpeg_exe()

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="voice test 中文 ")
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        # At 8 kHz the first block is .10 s, followed by .20 voice, .40
        # silence, .20 voice, .10 silence. Stereo channels cancel in mono.
        self.wav = self.work / "干声 01.wav"
        self.make_wav(self.wav, 15000)

    def make_wav(self, path, amplitude):
        with wave.open(str(path), "wb") as f:
            f.setparams((2, 2, 8000, 0, "NONE", "PCM"))
            signal = (
                [0] * 800
                + [amplitude, -amplitude] * 800
                + [0] * 3200
                + [amplitude, -amplitude] * 800
                + [0] * 800
            )
            f.writeframes(b"".join(struct.pack("<hh", v, -v) for v in signal))

    def run_json(self, tool, *args, status=0):
        cmd = [sys.executable, "-I", "-S", "-B", str(SKILL / "scripts" / (tool + ".py")), *map(str, args)]
        out = subprocess.run(cmd, cwd=self.work, capture_output=True, encoding="utf-8", errors="replace")
        self.assertEqual(out.returncode, status, out.stdout + out.stderr)
        return json.loads(out.stdout)

    def write(self, body, name="timing.json"):
        path = self.work / name
        path.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8-sig")
        return path

    def voice(self, *args, **kw):
        return self.run_json("review_voice", self.wav, "--ffmpeg", self.ff, *args, **kw)

    def test_stereo_is_not_downmixed_and_ends_are_not_internal_pauses(self):
        before = hashlib.sha256(self.wav.read_bytes()).digest()
        report = self.voice("--min-ms", 80, "--long-ms", 350)
        self.assertEqual(hashlib.sha256(self.wav.read_bytes()).digest(), before)
        self.assertEqual(report["seconds"], 1)
        self.assertEqual(report["channels"], 2)
        self.assertAlmostEqual(report["sample_peak_dbfs"], -6.79, delta=0.02)
        self.assertEqual((report["head_s"], report["tail_s"]), (0.1, 0.1))
        self.assertEqual(len(report["pauses"]), 1)
        p = report["pauses"][0]
        self.assertEqual((p["start_s"], p["end_s"], p["duration_s"], p["long"]), (0.3, 0.7, 0.4, True))
        self.assertEqual(report["listening"], "required")
        self.assertFalse(self.voice("--min-ms", 450)["pauses"])

    def test_bad_duration_or_dead_track_fails(self):
        self.assertEqual(self.voice("--expected-seconds", 1.01, "--fps", 60)["status"], "passed")
        self.assertEqual(self.voice("--expected-seconds", 1.03, "--fps", 60, status=1)["status"], "failed")
        self.make_wav(self.wav, 0)
        self.assertEqual(self.voice(status=1)["status"], "failed")

    def test_high_peaks_require_review_but_dont_prove_clipping(self):
        self.make_wav(self.wav, 32767)
        x = self.voice()
        self.assertTrue(x["warnings"])
        self.assertEqual(x["status"], "passed")

    def test_missing_broken_and_invalid_parameters_are_distinct(self):
        self.wav.write_bytes(b"no audio")
        self.assertEqual(self.voice(status=1)["status"], "failed")
        self.wav.unlink()
        self.assertEqual(self.voice(status=2)["status"], "unavailable")
        self.make_wav(self.wav, 1000)
        for option, value in [("--fps", 0), ("--quiet-db", 1), ("--min-ms", -1), ("--long-ms", "NaN")]:
            with self.subTest(option=option):
                self.assertEqual(self.voice(option, value, status=1)["status"], "failed")

    def test_text_alignment_is_a_crosscheck_not_asr(self):
        text = self.work / "中文.txt"
        text.write_text("两张。\n", encoding="utf-8-sig")
        data = {
            "characters": list("两张。"),
            "character_start_times_seconds": [0.1, 0.7, 0.9],
            "character_end_times_seconds": [0.3, 0.9, 0.9],
        }
        file = self.write({"alignment": data})
        ok = self.voice("--alignment", file, "--text", text)
        self.assertEqual(ok["alignment"]["characters"], 3)
        text.write_text("三张。", encoding="utf-8")
        self.voice("--alignment", file, "--text", text, status=1)
        self.voice("--text", text, status=1)
        for key, invalid in [
            ("character_start_times_seconds", [0.2, 0.05, 0.9]),
            ("character_end_times_seconds", [0.3, 0.9, 1.4]),
            ("characters", ["两", "张"]),
        ]:
            with self.subTest(key=key):
                self.voice("--alignment", self.write({**data, key: invalid}), status=1)

    def test_terminal_punctuation_overhang_is_not_a_truncated_word(self):
        # One real take ends 80 ms before the service's terminal full stop.
        data = {
            "characters": ["窗", "。"],
            "character_start_times_seconds": [0.2, 0.91],
            "character_end_times_seconds": [0.91, 1.08],
        }
        report = self.voice("--alignment", self.write(data))
        self.assertTrue(report["warnings"])
        self.assertAlmostEqual(report["alignment"]["punctuation_overhang_s"], 0.08)
        data["characters"] = ["窗", "子"]
        self.voice("--alignment", self.write(data), status=1)

    @staticmethod
    def plan():
        # 0.6 natural + 22/30 edited. The caption reveals the answer 8 frames early.
        return {
            "fps": 30,
            "frames": 155,
            "subs": [
                {"id": "A", "onset": 30, "offset": 60, "a": 29, "b": 70, "source_in": 1, "source_out": 2},
                {
                    "id": "B",
                    "onset": 100,
                    "offset": 130,
                    "a": 75,
                    "b": 137,
                    "source_in": 2.6,
                    "source_out": 3.6,
                },
            ],
            "extra_silence": [[2.2, 22]],
            "beats": [{"after": "A", "event_frame": 83, "purpose": "observe"}],
        }

    def pause(self, data, *args, **kwargs):
        return self.run_json("analyze_pauses", self.write(data), *args, **kwargs)

    def test_three_clocks_and_early_caption(self):
        r = self.pause(self.plan())
        (a,) = r["gaps"]
        self.assertEqual((a["gap_frames"], a["added_frames"], a["source_gap_s"]), (40, 22, 0.6))
        self.assertAlmostEqual(a["gap_s"], 1.333333, places=5)
        self.assertEqual(a["voice_after_event_frames"], 17)
        self.assertEqual(a["caption_after_event_frames"], -8)
        self.assertTrue(r["warnings"])
        self.assertEqual(r["listening"], "required")

    def test_frame_only_data_does_not_fabricate_source_clock(self):
        r = self.pause(
            {
                "fps": "30000/1001",
                "frames": 96,
                "subs": [{"id": "a", "onset": 1, "offset": 30}, {"id": "b", "onset": 60, "offset": 95}],
            }
        )
        self.assertEqual(r["gaps"][0]["gap_s"], 1.001)
        self.assertIsNone(r["gaps"][0]["source_gap_s"])
        self.assertIsNone(r["gaps"][0]["added_frames"])

    def test_ambiguous_time_data_cannot_pass(self):
        for change in [
            dict(frames=129),
            dict(fps=True),
            dict(fps="0/0"),
            dict(subs=[]),
            dict(extra_silence=[[1.3, 22]]),
            dict(extra_silence=[[2.1, 7]]),
            dict(extra_silence=[[2.3, -1]]),
            dict(beats=[{"after": "missing", "event_frame": 100}]),
        ]:
            with self.subTest(change=change):
                self.pause({**self.plan(), **change}, status=1)
        for change in [
            dict(onset=57),
            dict(id="A"),
            dict(source_in=None),
            dict(onset=100.5),
            dict(offset=151),
            dict(a=-4),
            dict(source_in=1.5),
        ]:
            p = self.plan()
            p["subs"][1].update(change)
            with self.subTest(change=change):
                self.pause(p, status=1)

    def test_splice_in_loud_part_is_flagged_even_between_timestamped_words(self):
        p = {
            "fps": 100,
            "frames": 110,
            "subs": [
                {"id": "A", "onset": 10, "offset": 19, "source_in": 0.1, "source_out": 0.19},
                {"id": "B", "onset": 80, "offset": 100, "source_in": 0.7, "source_out": 0.9},
            ],
        }
        for at, noisy in [(0.5, False), (0.24, True)]:
            r = self.pause({**p, "extra_silence": [[at, 10]]}, "--source", self.wav, "--ffmpeg", self.ff)
            self.assertEqual(r["splices"][0]["review"], noisy)
        self.pause({**self.plan()}, "--source", self.wav, "--ffmpeg", self.ff, status=1)

    def test_worked_case_matches_the_recorded_cut(self):
        r = self.run_json("analyze_pauses", SKILL / "assets/gallop-natural/timeline.json")
        self.assertEqual((r["frames"], r["fps"], r["cues"]), (1812, 24, 42))
        self.assertEqual(r["inserted_frames"], 144)
        self.assertEqual(r["added_head_frames"], 3)
        self.assertEqual(r["inside_phrase_frames"], 11)
        self.assertEqual(
            [(s["inside"], s["frames"]) for s in r["splices"] if s["inside"]], [("C19", 5), ("C26", 6)]
        )
        self.assertTrue(all(s["review"] for s in r["splices"] if s["inside"]))
        gaps = {x["after"]: x for x in r["gaps"]}
        self.assertEqual(gaps["C19"]["added_frames"], 0)
        self.assertEqual(sum(g["added_frames"] for g in r["gaps"]), 130)
        self.assertEqual([gaps[k]["added_frames"] for k in ("C06", "C12", "C28", "C38")], [19, 14, 24, 21])
        self.assertEqual(gaps["C12"]["voice_after_event_frames"], 12)
        self.assertEqual(gaps["C38"]["gap_frames"], 42)
        f = self.run_json("analyze_pauses", SKILL / "assets/gallop-natural/timeline.json", "--focus", "C19")
        self.assertEqual((len(f["gaps"]), len(f["splices"]), f["inserted_frames"]), (1, 1, 144))

    def test_focused_report_retains_actionable_offscreen_warnings_and_chinese(self):
        p = subprocess.run(
            [
                sys.executable,
                "-I",
                "-S",
                "-B",
                str(SKILL / "scripts/analyze_pauses.py"),
                str(SKILL / "assets/gallop-natural/timeline.json"),
                "--focus",
                "C12",
            ],
            cwd=self.work,
            capture_output=True,
            check=True,
        )
        output = p.stdout.decode("utf-8")
        report = json.loads(output)
        self.assertIn(report["gaps"][0]["note"], output)
        self.assertEqual(len(report["gaps"]), 1)
        for cue, at in (("C19", "29.154"), ("C26", "40.353")):
            self.assertTrue(any(cue in w and at in w for w in report["warnings"]), cue)
