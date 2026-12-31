"""Exercise real MP4 timestamp failures and non-silent substitutions, not just JSON fields."""

from pathlib import Path
from types import SimpleNamespace
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SK = ROOT / "skills/true-story-video-open"
sys.path.insert(0, str(SK / "scripts"))
from runtime import dumps, executable
from assemble_voice import assemble
from review_voice import decoded
from review_cut import review
from analyze_pauses import inspect as pauses
from build_edit_pack import build
from measure_loudness import measure


class Media(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="Audio test 音轨 ")
        cls.addClassCleanup(tmp.cleanup)
        cls.dir = d = Path(tmp.name)
        cls.ff = executable()

        def generate(*args):
            subprocess.run([cls.ff, "-nostdin", "-v", "error", *map(str, args)], check=True)

        generate(
            "-f",
            "lavfi",
            "-i",
            "color=navy:s=160x90:r=25:d=2",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            d / "clean.mp4",
        )
        generate(
            "-f",
            "lavfi",
            "-i",
            "color=red:s=160x90:r=30000/1001:d=1",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            d / "fraction.mp4",
        )
        for label, dur in [("raw", 1.8), ("tone", 2), ("jump", 1.92), ("short", 1.7)]:
            generate(
                "-f",
                "lavfi",
                "-i",
                f"sine=frequency=440:sample_rate=48000:duration={dur}",
                d / (label + ".wav"),
            )
        for label in ("tone", "jump", "short"):
            filters = ["-af", r"asetpts=PTS+0.08/TB*gte(T\,0.95)"] if label == "jump" else []
            generate(
                "-i",
                d / "clean.mp4",
                "-i",
                d / (label + ".wav"),
                "-map",
                "0:v",
                "-map",
                "1:a",
                "-c:v",
                "copy",
                *filters,
                "-c:a",
                "aac",
                d / (label + ".mp4"),
            )
        for name in ("shots.csv", "credits.md", "guide.md"):
            (d / name).write_bytes(b"test")
        (d / "cover.jpg").write_bytes((ROOT / "docs/media/logbook-poster.jpg").read_bytes())
        (d / "zh.srt").write_bytes(
            "1\n00:00:00,100 --> 00:00:01,200\n第一条\n\n2\n00:00:01,000 --> 00:00:01,800\n第二条\n".encode()
        )
        cls.base = dict(
            guide="guide.md",
            picture="clean.mp4",
            shots="shots.csv",
            credits="credits.md",
            visuals=["cover.jpg"],
            cover="cover.jpg",
            captions=["zh.srt"],
            audio={"narration": "tone.wav", "mix": "tone.wav"},
        )
        cls.timeline = dict(
            fps=25,
            frames=50,
            subs=[
                dict(id="A", source_in=0.05, source_out=0.8, onset=1, offset=20),
                dict(id="B", source_in=1, source_out=1.75, onset=30, offset=49),
            ],
            extra_silence=[[0.9, 5]],
        )
        (d / "timeline.json").write_bytes(dumps(cls.timeline).encode())

    def test_master_gap_and_truncated_track_fail_pair(self):
        d = self.dir
        manifest = d / "pair.json"
        manifest.write_bytes(dumps(self.base).encode())
        for name in ("jump", "short"):
            with self.subTest(name=name):
                report = build(d / (name + ".mp4"), manifest, d / (name + ".zip"), self.ff)
                self.assertEqual(report["status"], "failed", report)
                self.assertFalse((d / (name + ".zip")).exists())
                if name == "jump":
                    self.assertAlmostEqual(
                        report["measured"]["audio_time_jumps"][0]["delta_s"], 0.08, delta=0.002
                    )
                else:
                    self.assertLess(report["measured"]["audio_end_s"], 1.74)
        ok = build(d / "tone.mp4", manifest, d / "tone.zip", self.ff)
        self.assertTrue(any("overlapping" in warning for warning in ok["warnings"]))
        self.assertTrue(ok["asset_hashes_checked"])

    def test_promised_pause_must_exist_on_real_stem(self):
        d = self.dir
        manifest = d / "pause.json"
        spec = {**self.base, "voice_sources": {"take": "raw.wav", "timeline": "timeline.json"}}
        manifest.write_bytes(dumps(spec).encode())
        with self.assertRaisesRegex(ValueError, "Expected inserted silence"):
            build(d / "tone.mp4", manifest, d / "wrong.zip", self.ff)
        self.assertFalse((d / "wrong.zip").exists())
        track = d / "valid.wav"
        report = assemble(d / "timeline.json", track, d / "raw.wav", self.ff)
        self.assertEqual((report["samples"], report["inserts"][0]["samples"]), (96000, 9600))
        with decoded(track, self.ff) as pcm:
            self.assertEqual(pcm.peak(43200, 52800), 0)
            self.assertGreater(pcm.peak(43000, 43200), 0)
            self.assertGreater(pcm.peak(52800, 53100), 0)
        spec["audio"] = {"narration": "valid.wav", "mix": "valid.wav"}
        manifest.write_bytes(dumps(spec).encode())
        subprocess.run(
            [
                self.ff,
                "-v",
                "error",
                "-i",
                str(d / "clean.mp4"),
                "-i",
                str(track),
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                str(d / "voiced.mp4"),
            ],
            check=True,
        )
        ok = build(d / "voiced.mp4", manifest, d / "valid.zip", self.ff)
        self.assertEqual(ok["voice_review"]["inserts_verified"], 1)
        with self.assertRaises(ValueError):
            assemble(d / "timeline.json", track, d / "raw.wav", self.ff)

    def test_splice_end_bounds_are_explicit(self):
        d = self.dir
        p = d / "end.json"
        p.write_bytes(
            dumps(
                dict(
                    fps=25,
                    frames=50,
                    subs=[dict(id="A", source_in=0.0, source_out=1.83, onset=0, offset=47)],
                    extra_silence=[[1.82, 1]],
                )
            ).encode()
        )
        with self.assertRaisesRegex(ValueError, "at or beyond"):
            pauses(
                SimpleNamespace(timeline=p, source=d / "raw.wav", ffmpeg=self.ff, cut_db=-36, focus=None)
            )

    def test_rate_review_frame_extraction_on_failure(self):
        d = self.dir
        contract = d / "cut.json"
        cfg = dict(expected=dict(fps="30000/1001", audio="absent"))
        contract.write_bytes(dumps(cfg).encode())
        args = SimpleNamespace(
            video=d / "fraction.mp4", contract=contract, ffmpeg=self.ff, frames=None, srt=[]
        )
        self.assertEqual(review(args)["status"], "passed")
        cfg["expected"]["duration_s"] = 2
        cfg["markers"] = [dict(at_s=0, look_for="红色"), dict(at_s=0.4), dict(at_s=5)]
        contract.write_bytes(dumps(cfg).encode())
        args.frames = d / "审查"
        result = review(args)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(len(list(args.frames.glob("*.png"))), 2)
        self.assertEqual(result["skipped_markers"], [5])
        self.assertEqual(result["review_frames"][0]["look_for"], "红色")

    def test_multiple_recordings_preserve_sample_placements(self):
        d = self.dir
        p = d / "voice-edit.json"
        recipe = dict(
            schema="voice-edit/1",
            sample_rate=48000,
            samples=48000,
            clips=[
                dict(source="tone.wav", in_sample=777, out_sample=12345, at_sample=0),
                dict(source="raw.wav", in_sample=1234, out_sample=13000, at_sample=23872),
            ],
        )
        p.write_bytes(dumps(recipe).encode())
        report = assemble(p, d / "picks.wav", ff=self.ff)
        self.assertEqual(report["end_hold_samples"], 48000 - 23872 - (13000 - 1234))
        with decoded(d / "picks.wav", self.ff) as pcm:
            self.assertEqual(pcm.peak(11568, 23872), 0)
            self.assertGreater(pcm.peak(23872, 26000), 0.05)
        recipe["clips"][1]["at_sample"] = 10
        p.write_bytes(dumps(recipe).encode())
        with self.assertRaises(ValueError):
            assemble(p, d / "overlap.wav", ff=self.ff)
        self.assertFalse((d / "overlap.wav").exists())

    def test_reading_metrics_are_optional_warnings(self):
        p = self.dir / "mixed.srt"
        p.write_bytes("1\n00:00:00,200 --> 00:00:01,200\n<i>看钟</i>\nCafe\u0301\n".encode())
        args = SimpleNamespace(
            video=self.dir / "clean.mp4", contract=None, ffmpeg=self.ff, frames=None, srt=[p]
        )
        ok = review(args)
        self.assertFalse(ok["warnings"])
        self.assertEqual(ok["subtitles"][0]["peak_reading"], dict(cps=6, lines=2, line_chars=4))
        args.max_cps = 5
        args.max_lines = 1
        report = review(args)
        self.assertEqual(report["status"], "passed")
        self.assertEqual(report["subtitles"][0]["reading_review_cues"], [1])
        self.assertTrue(report["warnings"])
        p.write_bytes("1\n00:00:00,000 --> 00:00:00,700\n上\n2\n00:00:01,000 --> 00:00:01,700\n下".encode())
        self.assertEqual(review(args)["status"], "failed")

    def test_true_peak_and_integrated_loudness(self):
        values = measure(self.ff, self.dir / "tone.wav")
        self.assertAlmostEqual(values["true_peak_dbtp"], -18.1, delta=0.3)
        self.assertTrue(-24 < values["integrated_lufs"] < -18)
