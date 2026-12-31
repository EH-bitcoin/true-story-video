"""Offline regression tests for partial reviews and explicit delivery controls."""

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "true-story-video-open" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from normalize_alignment import compare
from review_cut import review
from review_voice import inspect
from runtime import executable


class Offline(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory(prefix="Local review 中文 ")
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name)

    def cli(self, name, *args, code=0):
        out = subprocess.run(
            [sys.executable, "-I", "-S", "-B", str(SCRIPTS / (name + ".py")), *map(str, args)],
            cwd=self.folder,
            capture_output=True,
        )
        self.assertEqual(out.returncode, code, out.stdout + out.stderr)
        result = json.loads(out.stdout.decode("utf-8"))
        self.assertEqual(result["status"], {0: "passed", 1: "failed", 2: "unavailable"}[code])
        return result

    def marks(self, sent, aligned):
        self.text = self.folder / "sent.txt"
        self.data = self.folder / "marks.json"
        self.text.write_text(sent, encoding="utf-8")
        self.data.write_text(json.dumps([dict(text=aligned, start=0, end=0.1)]), encoding="utf-8")
        return [self.data, "--text", self.text]


class Controls(Offline):
    def test_shared_flags_are_registered_once_per_command(self):
        for name in ("normalize_alignment", "review_voice"):
            help_text = subprocess.check_output(
                [sys.executable, "-I", "-S", "-B", str(SCRIPTS / (name + ".py")), "--help"],
                cwd=self.folder,
            ).decode("ascii", errors="replace")
            for flag in ("--provider", "--control-tag"):
                self.assertEqual(len(re.findall(r"(?m)^  " + flag + " ", help_text)), 1)

    def test_control_in_separate_words(self):
        args = self.marks("[Half smile] Look.", "")
        words = [dict(word=s, start=0, end=0.1) for s in ("[Half", "smile]", "Look.")]
        self.data.write_text(json.dumps(dict(words=words)), encoding="utf-8")
        result = self.cli("normalize_alignment", *args, "--control-tag", "half smile")
        self.assertEqual(result["text_match"], "segments")
        self.assertEqual(result["control_tags"]["aligned"], ["[Half smile]"])

    def test_omitted_and_retained_tags_are_auditable(self):
        tags = "[whispering][laughing][sighing][chuckle][chuckling][slowly][warmly]"
        for aligned in ("Look.", "[slowly]Look.", tags + "Look."):
            args = self.marks(tags + "Look.", aligned)
            result = self.cli("normalize_alignment", *args, "--provider", "elevenlabs")
            self.assertEqual(result["text_match"], "exact" if aligned.startswith(tags) else "normalized")
            self.assertEqual(len(result["control_tags"]["sent"]), 7)
            self.assertEqual(result["control_tags"]["aligned"], re.findall(r"\[\w+\]", aligned))
            self.assertTrue(result["review_required"])
            self.assertEqual(result["alignment"]["segments"][0]["text"], aligned)
        with self.assertRaises(ValueError):
            compare([dict(text="Look.")], tags + "Look.", "phrase")

    def test_only_named_controls_can_disappear(self):
        options = ["--provider", "elevenlabs", "--control-tag", "half smile", "--control-tag", "breathy"]
        args = self.marks("[Half smile]读[breathy]完。", "读完。")
        ok = self.cli("normalize_alignment", *args, *options)
        self.assertEqual(ok["text_match"], "normalized")
        for text in ("[1945年]读完。", "[unknown]读完。", "读完！", "读1945年完。"):
            result = self.cli("normalize_alignment", *self.marks(text, "读完。"), *options, code=1)
            self.assertIn("character", result["reason"])
        for bad in ("1945年", ".*", "[whispering]", "pause 2", ""):
            self.cli("normalize_alignment", *args, "--control-tag", bad, code=2)


class Loudness(Offline):
    @classmethod
    def setUpClass(cls):
        cls.ff = executable()

    def film(self, sound=None, seconds=1):
        video = self.folder / "sample.mkv"
        filters = ["-f", "lavfi", "-i", f"color=s=64x64:r=25:d={seconds}"]
        if sound:
            filters += ["-f", "lavfi", "-i", f"{sound},atrim=duration={seconds}", "-c:a", "pcm_s16le"]
        subprocess.run(
            [self.ff, "-v", "error", "-nostdin", "-y", *filters, "-c:v", "ffv1", str(video)], check=True
        )
        return video

    def test_no_audio_silence_short_and_success(self):
        for sound, seconds, kind in (
            (None, 1, "no_audio"),
            ("anullsrc=r=48000", 1, "silent"),
            ("sine=r=48000", 0.2, "too_short"),
        ):
            film = self.film(sound, seconds)
            args = [film, "--ffmpeg", self.ff]
            cut = self.cli("review_cut", *args, "--loudness", code=2)
            self.assertTrue(cut["measured"]["frames"])
            self.assertEqual(cut["loudness"]["kind"], kind)
            self.assertTrue(cut["warning_count"])
            self.assertTrue(cut["review_required"])
            self.assertEqual(self.cli("measure_loudness", *args, code=2)["kind"], kind)
            voice = self.cli("review_voice", *args, "--loudness", code=2 if kind == "too_short" else 1)
            self.assertEqual(voice["loudness"]["kind"], kind)
            if sound:
                self.assertEqual(voice["seconds"], seconds)
        film = self.film("sine=r=48000")
        ok = self.cli("review_voice", film, "--ffmpeg", self.ff, "--loudness")
        self.assertLess(ok["loudness"]["integrated_lufs"], 0)
        self.assertEqual(ok["loudness"]["status"], "passed")

    def test_failed_contract_and_valid_stills_survive(self):
        film = self.film("anullsrc=r=48000")
        contract = self.folder / "contract.json"
        contract.write_text('{"expected":{"audio":"required"},"markers":[{"at_s":0.2}]}')
        srt = self.folder / "sub.srt"
        srt.write_text("1\n00:00:00,000 --> 00:00:00,200\nLook.\n")
        result = self.cli(
            "review_cut", film, "--ffmpeg", self.ff, "--contract", contract,
            "--frames", "frames", "--srt", srt, "--loudness", code=1,
        )
        self.assertTrue(result["problems"])
        self.assertEqual(result["subtitles"][0]["cues"], 1)
        self.assertTrue((self.folder / "frames" / result["review_frames"][0]["file"]).is_file())
        self.assertEqual(result["loudness"]["kind"], "silent")

    def test_tool_failure_preserves_both_reports(self):
        clip = self.film("sine=r=48000")
        self.marks("[warmly]Look.", "Look.")
        args = SimpleNamespace(
            video=clip, contract=None, ffmpeg=self.ff, frames=None, srt=[], loudness=True,
            audio=clip, fps=25, min_ms=200, long_ms=900, expected_seconds=None, quiet_db=-42,
            alignment=self.data, text=self.text, provider="elevenlabs",
        )
        with patch("measure_loudness.measure", side_effect=ValueError("missing filter")):
            voice, cut = inspect(args), review(args)
        self.assertEqual(voice["alignment"]["text_match"], "normalized")
        self.assertEqual(cut["measured"]["frames"], 25)
        for report in (cut, voice):
            self.assertEqual(report["status"], "unavailable")
            self.assertEqual(report["loudness"]["kind"], "tool_error")
            self.assertIn("missing filter", report["loudness"]["reason"])

    def test_voice_alignment_on_a_short_take_and_duration_failure(self):
        clip = self.film("sine=r=48000", 0.2)
        marks = self.marks("[slowly]Look[half smile].", "Look.")
        report = self.cli(
            "review_voice", clip, "--ffmpeg", self.ff, "--alignment", *marks,
            "--provider", "elevenlabs", "--control-tag", "half smile",
            "--loudness", "--expected-seconds", 1, code=1,
        )
        self.assertEqual(report["alignment"]["text_match"], "normalized")
        self.assertEqual(report["loudness"]["kind"], "too_short")
        self.assertIn("duration", report["problems"][0])

    def test_invalid_media_and_unavailable_tool(self):
        bad = self.folder / "bad.wav"
        bad.write_bytes(b"damaged file")
        result = self.cli("measure_loudness", bad, "--ffmpeg", self.ff, code=1)
        self.assertEqual(result["kind"], "invalid_media")
        unavailable = self.cli("measure_loudness", bad, "--ffmpeg", self.folder / "missing", code=2)
        self.assertEqual(unavailable["kind"], "tool_error")


if __name__ == "__main__":
    unittest.main()
