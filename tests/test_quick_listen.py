"""Prepared reviews use local signals only. Browser checks need Playwright and Chromium."""

import base64
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/true-story-video-open/scripts"
sys.path.insert(0, str(SCRIPTS))
from runtime import executable

HZ = 44100
RANGES = ("--first", 0.5, 0.9, "--second", 1, 1.4, "--context", 0.25, "--comparison", "same_copy")


def signal(path, amp):
    # Opposite-phase stereo detects unintended mono fold-down.
    block = bytearray()
    for i in range(2 * HZ):
        v = round(amp * math.sin(2 * math.pi * i / 449))
        block.extend(struct.pack("<hh", v, -v))
    with wave.open(str(path), "wb") as stream:
        stream.setparams((2, 2, HZ, 0, "NONE", "PCM"))
        stream.writeframes(block)
    return block


class QuickListen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ffmpeg = executable()
        tmp = tempfile.TemporaryDirectory(prefix="两份 音频 ")
        cls.addClassCleanup(tmp.cleanup)
        cls.base = Path(tmp.name)
        cls.takes = [cls.base / ("私密 & ' %d.wav" % i) for i in (1, 2)]
        cls.signals = [signal(f, amp) for f, amp in zip(cls.takes, (6000, 1500))]

    def setUp(self):
        self.out = self.base / (self._testMethodName + ".html")

    def cli(self, *args, code=0, takes=None, ffmpeg=None):
        run = subprocess.run(
            [
                sys.executable, "-B", "-I", "-S", str(SCRIPTS / "quick_listen.py"),
                *map(str, takes or self.takes), "--out", str(self.out),
                "--ffmpeg", ffmpeg or self.ffmpeg, *map(str, args),
            ],
            capture_output=True,
            cwd=self.base,
        )
        self.assertEqual(run.returncode, code, (run.stdout, run.stderr))
        self.assertEqual(run.stderr, b"")
        result = json.loads(run.stdout)
        self.assertEqual(result["status"], ("passed", "failed", "unavailable")[code])
        self.assertTrue(result["review_required"])
        return result

    def test_exact_excerpts_and_privacy(self):
        result = self.cli(*RANGES)
        self.assertEqual(result["listening"], "required")
        self.assertEqual(result["comparison_context"], "same_copy")
        body = self.out.read_bytes()
        self.assertEqual(hashlib.sha256(body).hexdigest(), result["html_sha256"])
        self.assertLess(len(body), 10 * 1024 * 1024)
        page = body.decode()
        for private in ("私密", str(self.base), *[f.name for f in self.takes]):
            self.assertNotIn(private, page + json.dumps(result, ensure_ascii=False))
        embedded = json.loads(re.search(r'<script id="prepared" type="application/json">(.*?)</script>', page)[1])
        self.assertIn("connect-src 'none'", page)
        self.assertEqual(len(embedded["clips"]), 2)
        for i, clip in enumerate(embedded["clips"]):
            raw = base64.b64decode(clip.pop("pcm"), validate=True)
            self.assertEqual(clip, result["inputs"][i])
            self.assertEqual(clip["source_sha256"], hashlib.sha256(self.takes[i].read_bytes()).hexdigest())
            self.assertEqual(clip["pcm_sha256"], hashlib.sha256(raw).hexdigest())
            expected = round((0.25 + i * 0.5) * HZ)
            self.assertEqual(clip["source_start_sample"], expected)
            self.assertEqual(clip["line_start_sample"], HZ // 4)
            self.assertEqual(clip["line_end_sample"], round(0.65 * HZ))
            self.assertEqual(clip["frames"], round(0.9 * HZ))
            self.assertEqual(raw, self.signals[i][4 * expected : 4 * (expected + round(0.9 * HZ))])
        self.cli(*RANGES, code=1)
        self.assertEqual(self.out.read_bytes(), body)

    def test_complete_samples(self):
        result = self.cli()
        self.assertEqual(result["comparison_context"], "unknown")
        for t in result["inputs"]:
            self.assertEqual(t["source_start_sample"], 0)
            self.assertEqual(t["line_start_sample"], 0)
            self.assertEqual(t["line_end_sample"], 2 * HZ)
            self.assertEqual(t["frames"], 2 * HZ)

    def test_context_clips_at_edges_without_moving_line(self):
        a, b = self.cli("--first", 0.1, 0.4, "--second", 1.6, 1.9, "--context", 0.5)["inputs"]
        self.assertEqual(a["line_start_sample"], round(0.1 * HZ))
        self.assertEqual(b["source_start_sample"], round(1.1 * HZ))
        self.assertEqual(b["line_end_sample"], round(0.8 * HZ))
        self.assertEqual([t["frames"] for t in (a, b)], [round(0.9 * HZ)] * 2)

    def test_invalid_intervals_and_local_media(self):
        for extra in (
            ("--first", 0, 1), ("--context", "nan"), ("--context", -0.1),
            ("--first", "NaN", 2, "--second", 0, 1), ("--first", 1, 0, "--second", 0, 1),
            ("--first", 0, 24, "--second", 0, 1), ("--first", 0, 1, "--second", 1, 2.1),
        ):
            with self.subTest(extra=extra):
                self.cli(*extra, code=1)
                self.assertFalse(self.out.exists())
        self.cli("--comparison", "</script>", code=2)
        self.cli(ffmpeg=str(self.base / "missing"), code=2)
        self.cli(takes=["https://example.invalid/audio.wav", self.takes[1]], code=2)
        bad = self.base / "bad.wav"
        bad.write_bytes(b"#EXTM3U\nhttps://example.invalid/audio.wav")
        self.cli(takes=[bad, self.takes[1]], code=1)
        # A silent target must fail even if its surrounding context contains sound.
        with wave.open(str(bad), "wb") as stream:
            stream.setparams((2, 2, HZ, 0, "NONE", "PCM"))
            stream.writeframes(b"\0" * (4 * HZ) + self.signals[0])
        self.cli(*RANGES, takes=[bad, self.takes[1]], code=1)
        with wave.open(str(bad), "wb") as stream:
            stream.setparams((2, 2, HZ, 0, "NONE", "PCM"))
            stream.writeframes(self.signals[0] * 10 + b"\0" * 4)
        self.cli(takes=[bad, self.takes[1]], code=1)
        self.assertFalse(self.out.exists())

    @unittest.skipUnless(sync_playwright, "Optional browser test needs Playwright")
    def test_real_prepared_player(self):
        result = self.cli(*RANGES)
        with sync_playwright() as p:
            options = [
                os.environ.get("TEST_CHROME"), p.chromium.executable_path, shutil.which("chromium"),
                shutil.which("google-chrome"), r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            ]
            exe = next((x for x in options if x and Path(x).is_file()), None)
            if not exe:
                self.skipTest("Optional browser test needs Chromium")
            browser = p.chromium.launch(executable_path=exe, headless=True)
            page = browser.new_page(locale="zh-CN", accept_downloads=True)
            page.set_default_timeout(6000)
            issues = []
            page.on("pageerror", lambda err: issues.append(str(err)))
            page.on("console", lambda m: issues.append(m.text) if m.type == "error" else None)
            page.on("websocket", lambda socket: issues.append(socket.url))
            page.on("request", lambda r: issues.append(r.url) if r.url != self.out.as_uri()
                    and not r.url.startswith("blob:") else None)
            page.goto(self.out.as_uri())
            page.wait_for_selector("#decks:visible")
            self.assertTrue(page.locator("#drop").is_hidden())
            self.assertTrue(page.locator("#reveal").is_disabled())
            self.assertEqual(page.locator("#context").input_value(), "same_copy")
            self.assertEqual(page.locator(".choice:visible").count(), 4)
            self.assertNotIn("输入 1", page.locator("body").inner_text())
            self.assertEqual(page.locator('.play[aria-pressed="true"]').count(), 0)
            for width in (320, 390, 768, 1180):
                page.set_viewport_size({"width": width, "height": 840})
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            self.check_ranges(page)
            page.locator("#voteA").click()
            page.locator("#reveal").click()
            self.assertTrue(page.locator("#voteNeither").is_disabled())
            self.assertTrue(page.locator("#context").is_disabled())
            self.assertIn("输入 1", page.locator("#identity").inner_text())
            page.locator("#withContext").click()
            page.locator("#clearB").click()
            page.locator("#match").uncheck()
            record = self.download(page)
            self.assertEqual(record["choice"], "A")
            self.assertEqual(record["chosen_input"], record["tracks"][0]["input_index"])
            self.assertTrue(record["matched"])
            self.assertNotIn("私密", json.dumps(record, ensure_ascii=False))
            a, b = record["tracks"]
            self.assertEqual({a["input_index"], b["input_index"]}, {1, 2})
            self.assertEqual(a["played_seconds_before_reveal"], 0.9)
            self.assertEqual(a["played_ranges_seconds_before_reveal"], [[0, 0.9]])
            self.assertEqual(a["line_played_seconds_before_reveal"], 0.4)
            self.assertEqual(b["played_seconds_before_reveal"], 0.2)
            self.assertEqual(b["played_ranges_seconds_before_reveal"], [[0.45, 0.65]])
            self.assertEqual(b["line_played_seconds_before_reveal"], 0.2)
            self.assertEqual(b["pin_seconds"], 0.45)
            for t in (a, b):
                self.assertEqual(t["source_sha256"], result["inputs"][t["input_index"] - 1]["source_sha256"])
            page.locator("#lang").click()
            for key, value in (("AI", "ai"), ("Neither", "neither"), ("B", "B")):
                page.locator("#shuffle").click()
                self.assertTrue(page.locator("#save").is_disabled())
                self.assertTrue(page.locator("#identity").is_hidden())
                page.locator("#vote" + key).click()
                if key == "AI":
                    self.assertIn("cannot contact", page.locator("#decisionHelp").inner_text())
                page.locator("#reveal").click()
                record = self.download(page)
                self.assertEqual(record["choice"], value)
                self.assertEqual(record["listening"], "unverified")
                self.assertEqual(record["chosen_input"], None if key != "B" else record["tracks"][1]["input_index"])
                self.assertTrue(all(t["played_seconds_before_reveal"] == 0 for t in record["tracks"]))
            page.locator("#pair").set_input_files([str(f) for f in self.takes])
            page.wait_for_selector("#modes", state="hidden")
            self.assertEqual(page.locator("#context").input_value(), "unknown")
            self.assertTrue(page.locator("#voteX").is_visible())
            self.assertNotIn("私密", page.locator("body").inner_text())
            self.assertFalse(issues)
            browser.close()

    def check_ranges(self, page):
        # Replay the target, then play the same interval inside its context. Count it once.
        for _ in range(2):
            page.keyboard.press("a")
            page.wait_for_selector('#playA[aria-pressed="true"]')
            page.wait_for_selector('#playA[aria-pressed="false"]')
            self.assertIn("00:00.40 / 00:00.40", page.locator("#timeA").inner_text())
        page.locator("#seekB").fill("0.2")
        page.locator("#pinB").click()
        page.locator("#withContext").click()
        self.assertIn("00:00.45", page.locator("#replayB").inner_text())
        page.locator("#playA").click()
        page.wait_for_selector('#playA[aria-pressed="false"]')
        self.assertIn("00:00.90 / 00:00.90", page.locator("#timeA").inner_text())
        page.locator("#lineOnly").click()
        page.locator("#replayB").click()
        page.wait_for_selector('#playB[aria-pressed="false"]')
        self.assertIn("00:00.40 / 00:00.40", page.locator("#timeB").inner_text())

    @staticmethod
    def download(page):
        with page.expect_download() as download:
            page.locator("#save").click()
        return json.loads(download.value.path().read_bytes())
