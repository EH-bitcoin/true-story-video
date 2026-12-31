"""Use real production-like pairs, including substitutions with valid asset digests."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/true-story-video-open"
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))
from build_edit_pack import build
from check_edit_pack import run_check
from rebuild_cut import mux
from runtime import digest, dumps, executable


class Content(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="Pair tests 独立重建 ")
        cls.addClassCleanup(tmp.cleanup)
        cls.work = d = Path(tmp.name)
        cls.ff = executable()

        def generate(*args):
            subprocess.run([cls.ff, "-nostdin", "-v", "error", *map(str, args)], check=True)

        for source, name, duration in (
            ("testsrc2", "plate", 15), ("color=black", "black", 15),
            ("color=red", "other", 15), ("testsrc2", "short", 14),
        ):
            sep = ":" if source.startswith("color") else "="
            generate(
                "-f", "lavfi", "-i", f"{source}{sep}s=160x90:r=12:d={duration}",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", d / (name + ".mp4"),
            )
        generate(
            "-i", SKILL / "assets/apollo/countdown.mp3", "-af", "apad", "-t", "15",
            "-ar", "48000", "-ac", "1", d / "mix.wav",
        )
        generate("-f", "lavfi", "-i", "sine=frequency=523:sample_rate=48000:duration=15", d / "tone.wav")
        (d / "note.md").write_text("Guide to the demo", encoding="utf-8")
        (d / "zh.srt").write_bytes((SKILL / "assets/apollo/zh.srt").read_bytes())
        (d / "cover.jpg").write_bytes((ROOT / "docs/media/logbook-poster.jpg").read_bytes())
        cls.master = d / "master.mp4"
        mux(cls.ff, d / "plate.mp4", d / "mix.wav", d / "zh.srt", cls.master, "zho", "eng")
        cls.spec = dict(
            picture="plate.mp4", guide="note.md", shots="note.md", credits="note.md",
            cover="cover.jpg", visuals=["cover.jpg"], captions=["zh.srt"],
            caption_languages=["zho"], audio_language="eng", audio={"mix": "mix.wav", "voice": "mix.wav"},
        )
        cls.manifest = d / "source.json"
        cls.manifest.write_bytes(dumps(cls.spec).encode())
        cls.good = d / "edit.zip"
        cls.report = build(cls.master, cls.manifest, cls.good, cls.ff)
        if cls.report["status"] != "passed":
            raise AssertionError(cls.report)

    def cli(self, name, *args, code=1):
        run = subprocess.run(
            [sys.executable, "-I", "-S", "-B", str(SCRIPTS / (name + ".py")),
             *map(str, args), "--ffmpeg", self.ff],
            cwd=self.work, capture_output=True,
        )
        self.assertEqual(run.returncode, code, run.stdout + run.stderr)
        return json.loads(run.stdout.decode("utf-8"))

    def repack(self, name, replacement=None, **changes):
        archive = self.work / name
        with zipfile.ZipFile(self.good) as src, zipfile.ZipFile(archive, "w") as out:
            doc = json.loads(src.read("edit-pack.json"))
            doc.update(changes)
            for item in src.namelist():
                if item == "edit-pack.json":
                    continue
                if replacement and item == replacement[0]:
                    new = self.work / replacement[1]
                    doc["asset_sha256"][item] = digest(new)
                    out.write(new, item)
                else:
                    out.writestr(item, src.read(item))
            out.writestr("edit-pack.json", dumps(doc))
        return archive

    def test_same_content_and_compression(self):
        for stage in ("integrity", "rebuild", "content"):
            self.assertEqual(self.report[stage]["status"], "passed")
        self.assertEqual(self.report["content"]["picture"]["frames_checked"], 180)
        self.assertEqual(self.report["content"]["mix"]["status"], "passed")
        captions = self.report["content"]["soft_captions"]
        self.assertEqual(captions["status"], "passed")
        self.assertEqual(captions["master_cues"], 11)
        with zipfile.ZipFile(self.good) as z:
            for item in ("mix.wav", "note.md", "zh.srt", "edit-pack.json"):
                self.assertEqual(z.getinfo(item).compress_type, zipfile.ZIP_DEFLATED)
            for item in ("plate.mp4", "cover.jpg"):
                self.assertEqual(z.getinfo(item).compress_type, zipfile.ZIP_STORED)

    def test_display_shape_survives_rebuild(self):
        d = self.work
        master = d / "four-three.mp4"
        subprocess.run(
            [self.ff, "-nostdin", "-v", "error", "-i", str(d / "plate.mp4"),
             "-c:v", "copy", "-aspect", "4:3", str(master)], check=True,
        )
        for name, expected in (("wide", "failed"), ("matching", "passed")):
            with self.subTest(name=name):
                plate = d / (name + "-plate.mp4")
                plate.write_bytes((master if name == "matching" else d / "plate.mp4").read_bytes())
                source = d / (name + ".json")
                source.write_bytes(dumps({**self.spec, "picture": plate.name, "audio": {},
                                          "captions": [], "caption_languages": []}).encode())
                dest = d / (name + ".zip")
                report = build(master, source, dest, self.ff, review_note="Inspect display shape")
                self.assertEqual(report["status"], expected, report)
                self.assertEqual(report["measured"]["sample_aspect_ratio"], "3/4")
                self.assertEqual(report["content"]["picture"]["status"], expected)
                self.assertEqual(dest.exists(), expected == "passed")
                if expected == "failed":
                    self.assertIn("aspect ratio", report["reason"])

    def test_caption_wrapping_preserves_word_boundaries(self):
        from verify_content import caption_check

        def subtitled(name, text):
            srt = self.work / (name + ".srt")
            srt.write_bytes(("1\n00:00:00,500 --> 00:00:02,700\n" + text + "\n").encode())
            path = self.work / (name + ".mp4")
            mux(self.ff, self.work / "plate.mp4", None, srt, path)
            return path

        info = {"subtitle_stream": True}
        for i, (wrapped, single, expected) in enumerate((
            ("那天晚上\n下起了大雪", "那天晚上下起了大雪", "passed"),
            ("那天晚上，\n下起了大雪", "那天晚上，下起了大雪", "passed"),
            ("那天晚上\n下起了大雪", "那天晚上下起了大雨", "review_required"),
            ("a\npart", "a part", "passed"),
            ("a\npart", "apart", "review_required"),
        )):
            with self.subTest(wrapped=wrapped, single=single):
                left = subtitled("wrapped%d" % i, wrapped)
                right = subtitled("single%d" % i, single)
                result = caption_check(self.ff, left, right, info, info)
                self.assertEqual(result["status"], expected, result)

    def test_edited_soft_captions_with_correct_hashes_need_review(self):
        original = (self.work / "zh.srt").read_text(encoding="utf-8")
        for change, edited, cue, at in (
            ("text", original.replace("升空！", "坠毁！"), 10, 11.44),
            ("timing", original.replace("03,340", "02,940"), 2, 2.69),
            ("missing", original.split("\n\n11\n")[0], 11, 12.5),
        ):
            with self.subTest(change=change):
                name = change + ".srt"
                (self.work / name).write_bytes(edited.encode())
                archive = self.repack(change + ".zip", ("zh.srt", name))
                result = self.cli("check_edit_pack", self.master, archive)
                self.assertEqual(result["integrity"]["status"], "passed")
                self.assertEqual(result["rebuild"]["status"], "passed")
                content = result["content"]
                self.assertEqual(content["picture"]["status"], "passed")
                self.assertEqual(content["mix"]["status"], "passed")
                self.assertEqual(content["status"], "review_required")
                sub = content["soft_captions"]
                self.assertEqual(sub["status"], "review_required")
                self.assertEqual((sub["first_cue"], sub["first_s"]), (cue, at))
                self.assertIn(change, sub["differences"])
                self.assertIn(f"cue {cue}", result["reason"])
                self.assertIn(f"{at:.3f} s", result["reason"])

    def test_optional_and_multiple_soft_captions(self):
        d = self.work
        (d / "en.srt").write_bytes((SKILL / "assets/apollo/en.srt").read_bytes())
        source = d / "multiple.json"
        source.write_bytes(dumps({**self.spec, "captions": ["en.srt", "zh.srt"],
                                  "caption_languages": ["eng", "zho"]}).encode())
        for name, srt, expected in (("english", d / "en.srt", "passed"),
                                    ("external", None, "not_applicable")):
            master = d / (name + ".mp4")
            mux(self.ff, d / "plate.mp4", d / "mix.wav", srt, master, "eng", "eng")
            report = build(master, source, d / (name + ".zip"), self.ff)
            self.assertEqual(report["status"], "passed", report)
            self.assertEqual(report["content"]["soft_captions"]["status"], expected)
        missing = self.repack("omitted.zip", captions=[], caption_languages=[])
        result = self.cli("check_edit_pack", self.master, missing)
        self.assertEqual(result["content"]["soft_captions"]["status"], "review_required")
        self.assertFalse(result["content"]["can_stage_for_review"])

    def test_empty_or_unreadable_subtitles_are_not_verified(self):
        from verify_content import ff_run

        def simulate(*args, **kwargs):
            if "0:s:0" in args[1]:
                if empty:
                    return subprocess.CompletedProcess([], 0, b"", b"")
                raise ValueError("Unavailable subtitle decoder")
            return ff_run(*args, **kwargs)

        for empty in (True, False):
            with self.subTest(empty=empty), patch("verify_content.ff_run", side_effect=simulate):
                report = run_check(self.master, self.good, self.ff)
                self.assertEqual(report["status"], "failed")
                self.assertEqual(report["content"]["soft_captions"]["status"], "review_required")
                self.assertFalse(report["content"]["can_stage_for_review"])
                self.assertIn("caption", report["reason"])

    def test_wrong_versions_pass_hash_and_rebuild_but_fail_content(self):
        for target, version, part in (
            ("plate.mp4", "black.mp4", "picture"), ("plate.mp4", "other.mp4", "picture"),
            ("mix.wav", "tone.wav", "mix"),
        ):
            with self.subTest(version=version):
                archive = self.repack(version + ".zip", (target, version), review_note="Test only")
                result = self.cli("check_edit_pack", self.master, archive)
                self.assertEqual(result["integrity"]["status"], "passed")
                self.assertEqual(result["rebuild"]["status"], "passed")
                self.assertTrue(result["asset_hashes_checked"])
                self.assertEqual(result["content"]["status"], "failed", result)
                self.assertFalse(result["content"]["can_stage_for_review"])
                self.assertIn("worst_s", result["content"][part])
                if version == "black.mp4":
                    self.assertEqual(result["content"][part]["near_black_frames"], 180)

    def test_no_review_note_can_publish_wrong_assets(self):
        for label, change in (
            ("black", dict(picture="black.mp4")),
            ("tone", dict(audio={"mix": "tone.wav", "voice": "mix.wav"})),
        ):
            with self.subTest(label=label):
                manifest = self.work / (label + ".json")
                manifest.write_bytes(dumps({**self.spec, **change}).encode())
                dest = self.work / (label + "-blocked.zip")
                result = self.cli(
                    "build_edit_pack", self.master, manifest, dest, "--review-note", "Expected subtitle."
                )
                self.assertEqual(result["content"]["status"], "failed")
                self.assertFalse(dest.exists())

    def test_unavailable_measurements_and_rebuild_failure_are_distinct(self):
        with patch("check_edit_pack.rebuild", side_effect=ValueError("Mux unavailable")):
            result = run_check(self.master, self.good, self.ff)
        self.assertEqual(result["integrity"]["status"], "passed")
        self.assertEqual(result["rebuild"]["status"], "failed")
        self.assertEqual(result["content"]["status"], "not_run")
        with patch("verify_content.picture_check", side_effect=ValueError("Missing psnr filter")):
            out = self.work / "no-metrics.zip"
            result = build(self.master, self.manifest, out, self.ff, review_note="Pending")
        self.assertEqual(result["rebuild"]["status"], "passed")
        self.assertEqual(result["content"]["status"], "review_required")
        self.assertIn("Missing psnr filter", result["reason"])
        self.assertFalse(out.exists())

    def test_bad_timing_and_bad_languages_stop_early(self):
        bad = self.repack("short.zip", ("plate.mp4", "short.mp4"))
        result = self.cli("check_edit_pack", self.master, bad)
        self.assertIn("timing", result["reason"])
        self.assertEqual(result["integrity"]["status"], "failed")
        self.assertEqual(result["rebuild"]["status"], "not_run")
        self.assertEqual(result["content"]["status"], "not_run")
        for i, langs in enumerate(([], ["en"], "eng", None)):
            with self.subTest(langs=langs):
                bad = self.repack("langs%d.zip" % i, caption_languages=langs)
                for tool, args in (
                    ("check_edit_pack", (self.master, bad)),
                    ("rebuild_cut", (bad, self.work / "invalid.mp4", "--no-captions")),
                ):
                    self.assertIn("caption_languages", self.cli(tool, *args)["reason"])

    def test_silent_clean_plate_and_visible_overlay(self):
        d = self.work
        silent = d / "silent.mp4"
        # The same picture in an independent master. No captions or declared sound.
        silent.write_bytes((d / "plate.mp4").read_bytes())
        spec = {**self.spec, "audio": {}, "captions": [], "caption_languages": []}
        source = d / "silent.json"
        source.write_bytes(dumps(spec).encode())
        ok = build(silent, source, d / "silent.zip", self.ff)
        self.assertEqual(ok["content"]["mix"]["status"], "not_applicable")
        self.assertEqual(ok["status"], "passed")
        burned = d / "burned.mp4"
        subprocess.run(
            [self.ff, "-nostdin", "-v", "error", "-i", str(silent), "-vf",
             "drawbox=x=30:y=75:w=65:h=4:color=white:t=fill", "-c:v", "libx264", str(burned)],
            check=True,
        )
        out = d / "review.zip"
        blocked = self.cli("build_edit_pack", burned, source, out)
        self.assertEqual(blocked["content"]["status"], "review_required")
        self.assertFalse(out.exists())
        note = "Inspect the white title bar on the master."
        pending = self.cli("build_edit_pack", burned, source, out, "--review-note", note)
        self.assertTrue(pending["staged_for_review"])
        self.assertTrue(out.exists())
        checked = self.cli("check_edit_pack", burned, out)
        self.assertEqual(checked["review_note"], note)
        self.assertTrue(checked["review_required"])
        self.assertEqual(checked["content"]["status"], "review_required")


if __name__ == "__main__":
    unittest.main()
