"""Offline tests for interchange boundaries, written to be run from an arbitrary cwd."""

import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/true-story-video-open"
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))
from analyze_pauses import validate
from check_edit_pack import archive_index
from check_evidence import inspect as evidence
from normalize_alignment import normalize, compare
from review_voice import PCM
from runtime import read_json, relative_name, rate, loads, dumps
from review_cut import read_contract


class Portable(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="TSV 测试 ")
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def cli(self, name, *args, code=0):
        result = subprocess.run(
            [sys.executable, "-I", "-S", "-B", str(SCRIPTS / (name + ".py")), *map(str, args)],
            cwd=self.folder,
            capture_output=True,
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)
        report = json.loads(result.stdout.decode("utf-8"))
        self.assertEqual(report["status"], {0: "passed", 1: "failed", 2: "unavailable"}[code])
        return report

    def test_no_media_or_account_required(self):
        report = self.cli("doctor", "--ffmpeg", self.folder / "missing", "--require", "voice", code=2)
        self.assertFalse(report["capabilities"]["voice"])
        self.assertTrue(report["capabilities"]["evidence"])
        for tool in (
            "assemble_voice",
            "review_voice",
            "review_cut",
            "analyze_pauses",
            "render_demo",
            "build_edit_pack",
            "check_edit_pack",
            "check_evidence",
            "export_otio",
            "normalize_alignment",
            "measure_loudness",
            "rebuild_cut",
        ):
            with self.subTest(tool=tool):
                self.assertEqual(self.cli(tool, code=2)["kind"], "usage")

    def test_normalize_three_dialects_without_credential_or_audio(self):
        docs = [
            (
                "character",
                dict(
                    alignment=dict(
                        characters=["大", "门"],
                        character_start_times_seconds=[0, 0.2],
                        character_end_times_seconds=[0.2, 0.4],
                    )
                ),
            ),
            (
                "word",
                dict(words=[dict(word="Come", start=0, end=0.4), dict(word="in", start=0.45, end=0.6)]),
            ),
            ("phrase", dict(segments=[dict(text="一枚の写真。", start=0.2, end=2)])),
        ]
        for unit, doc in docs:
            normalized = normalize(doc)
            self.assertEqual(normalized["unit"], unit)
            self.assertEqual(normalize(normalized), normalized)
        path = self.folder / "输入.json"
        path.write_bytes(dumps(docs[2][1]).encode())
        output = self.folder / "时间.json"
        self.cli("normalize_alignment", path, "--output", output)
        old = output.read_bytes()
        self.assertEqual(read_json(output)["segments"][0]["text"], "一枚の写真。")
        self.cli("normalize_alignment", path, "--output", output, code=1)
        self.assertEqual(output.read_bytes(), old)

    def test_bracketed_facts_and_removed_words_cannot_disappear(self):
        rows = [{"text": "一张纸。"}]
        self.assertEqual(compare(rows, "[conversational]\n\n一张纸。", "phrase")[0], "normalized")
        for text in ("一纸。", "[1947]一张纸。", "两张纸。", "一张纸。不是。", "[not verified]一张纸。"):
            with self.assertRaises(ValueError):
                compare(rows, text, "phrase")
        with self.assertRaises(ValueError):
            compare([{"text": "a part"}], "apart", "phrase")
        for obj in (
            {"time_unit": "milliseconds", "segments": [dict(text="A", start=0, end=300)]},
            {"segments": [dict(text="x", start=True, end=1)]},
            {"segments": [dict(text="x", start=2, end=1)]},
            {"schema": "alignment/2", "segments": []},
        ):
            with self.assertRaises(ValueError):
                normalize(obj)

    def test_fps_json_and_legacy_cut(self):
        self.assertAlmostEqual(float(rate("30000/1001")), 29.97002997)
        for bad in ("0/1", "not fps", False, float("nan"), "1/0", [], 0):
            with self.assertRaises(ValueError):
                rate(bad)
        for raw in ('{"x":1,"x":2}', '{"v":Infinity}', '{"n":1e309}'):
            with self.assertRaises(ValueError):
                loads(raw)
        read_contract(SKILL / "assets/parkes.cut.json")
        with self.assertRaises(ValueError):
            validate({"schema": "timeline/2", "frames": 20, "fps": 24})

    def test_pcm_chunk_length_and_trailing_metadata(self):
        def pcm(size):
            fmt = struct.pack("<HHIIHH", 3, 1, 8000, 32000, 4, 32)
            payload = (
                b"fmt "
                + struct.pack("<I", len(fmt))
                + fmt
                + b"data"
                + struct.pack("<I", size)
                + struct.pack("<ff", 0.25, 0.5)
            )
            if size != 0xFFFFFFFF:
                payload += b"JUNK" + struct.pack("<I", 4) + b"abcd"
            return PCM(io.BytesIO(b"RIFF" + struct.pack("<I", len(payload) + 4) + b"WAVE" + payload))

        for size in (8, 0xFFFFFFFF):
            decoded = pcm(size)
            self.assertEqual(decoded.count, 2)
            self.assertAlmostEqual(decoded.peak(0, 2), 0.5)
        with self.assertRaises(ValueError):
            pcm(128)

    def test_trace_source_and_reject_orphans(self):
        p = SKILL / "assets/apollo/evidence.json"
        result = self.cli("check_evidence", p, "--frame", 324)
        self.assertEqual(result["trace"]["sources"][0]["id"], "B")
        self.assertEqual(evidence(read_json(p), 299)["trace"]["shot"]["id"], "call")
        self.assertEqual(evidence(read_json(p), 300)["trace"]["shot"]["id"], "record")
        for key, change in (
            ("sources", {"locator": " "}),
            ("claims", {"sources": ["nonexistent"]}),
            ("shots", {"out_frame": 361}),
            ("shots", {"visual": "reconstruction"}),
        ):
            case = read_json(p)
            case[key][0].update(change)
            with self.assertRaises(ValueError):
                evidence(case)
        with self.assertRaises(ValueError):
            evidence(read_json(p), 360)

    def test_canonical_paths_and_ambiguous_zip(self):
        for bad in (
            "../x",
            "/x",
            "C:secret",
            "path\\file",
            "foo//file",
            "foo/NUL.txt",
            "a/COM1",
            "a./b",
            "  ./file",
            "a/../b",
        ):
            with self.assertRaises(ValueError):
                relative_name(bad)
        for names in (
            ("data/File", "data/file"),
            ("é.txt", "e\u0301.txt"),
            ("a", "a/file"),
            ("A/file", "a/two"),
        ):
            with zipfile.ZipFile(io.BytesIO(), "w") as z:
                z.writestr("edit-pack.json", "{}")
                for name in names:
                    z.writestr(name, b"x")
                with self.assertRaises(ValueError):
                    archive_index(z)

    def test_partial_brief_has_no_invented_edges(self):
        args = ("--gap", "162", "202", "--fps", "30", "--event-frame", "185", "--source-gap", ".6")
        report = self.cli("analyze_pauses", *args, "--caption-frame", 177)
        self.assertTrue(report["review_required"])
        self.assertEqual(report["warning_count"], 1)
        gap = report["gaps"][0]
        self.assertEqual(
            (gap["gap_frames"], gap["caption_after_event_frames"], gap["voice_after_event_frames"]),
            (40, -8, 17),
        )
        self.assertIsNone(gap["added_frames"])
        self.assertIsNone(report["inserted_frames"])
        self.assertEqual(self.cli("analyze_pauses", *args, "--caption-frame", 202)["warning_count"], 0)
        self.cli("analyze_pauses", "--gap", 162, 202, code=2)

    def test_deflate_corruption_always_returns_json(self):
        archive = self.folder / "损坏.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("edit-pack.json", '{"master_sha256":"' + "b" * 64 + '"}')
        buf = bytearray(archive.read_bytes())
        pos = 30 + sum(struct.unpack_from("<HH", buf, 26))
        buf[pos] = (buf[pos] & 0xF8) | 7
        archive.write_bytes(buf)
        result = self.cli("check_edit_pack", ROOT / "examples/logbook/film.mp4", archive, code=1)
        self.assertTrue(result["reason"])
