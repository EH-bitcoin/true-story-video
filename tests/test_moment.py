"""A comparison never makes an aesthetic decision or claims someone watched."""
import base64
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

SCRIPT = Path(__file__).resolve().parents[1] / "skills/true-story-video-open/scripts"
sys.path.insert(0, str(SCRIPT))
from runtime import executable, digest


class Moment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="试看片 ")
        cls.addClassCleanup(tmp.cleanup)
        cls.d = Path(tmp.name)
        cls.a, cls.b = cls.d / "答案.mp4", cls.d / "无声.mp4"
        cls.ff = executable()
        for source, extra in [(cls.a, ["-f", "lavfi", "-i", "sine=frequency=780:d=2"]), (cls.b, [])]:
            subprocess.run([cls.ff, "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=120x160:r=25:d=2",
                            *extra, "-c:v", "libx264", "-pix_fmt", "yuv420p", str(source)], check=True)

    def setUp(self):
        self.path = self.d / (self._testMethodName + ".html")

    def run_cli(self, *args, status=0):
        run = subprocess.run([sys.executable, "-B", "-I", "-S", str(SCRIPT / "review_moment.py"),
                              *map(str, args), "--out", str(self.path), "--ffmpeg", self.ff], capture_output=True)
        record = json.loads(run.stdout.decode())
        self.assertEqual(run.returncode, status, record)
        self.assertFalse(run.stderr)
        return record

    def pair(self):
        return self.run_cli(self.a, "--window", 4, 40, "--visible", 6, "--contact", 10,
                            "--shown", 14, "--cut", 11, "--caption", 13, "--spoken", 24,
                            "--alternate", self.b, "--alt-window", 12, 50)

    def test_pair(self):
        doc = self.pair()
        self.assertEqual(doc["clips"][0]["marks"]["shown"]["relative"], .4)
        self.assertEqual(doc["listening"], "required")
        self.assertEqual(doc["editorial_review"], "required")
        self.assertEqual(doc["investigate"], ["cut_near_action", "little_setup_time",
                                               "early_written_answer", "possible_renarration"])
        self.assertEqual(doc["html_sha256"], digest(self.path))
        text = self.path.read_text(encoding="utf8")
        self.assertNotIn(self.a.name, text)
        self.assertNotIn(str(self.d), text)
        self.assertEqual(text.count('"mp4":"'), 2)
        self.run_cli(self.a, "--window", 4, 40, status=1)
        self.assertEqual(doc["html_sha256"], digest(self.path))

    def embedded(self):
        data = self.path.read_text(encoding="utf8").split("const payload=", 1)[1]
        return json.JSONDecoder().raw_decode(data)[0]

    def samples(self, clip, key):
        dest = self.d / "probe.mp4"
        dest.write_bytes(base64.b64decode(clip[key]))
        cmd = [self.ff, "-loglevel", "error", "-i", str(dest)]
        # One byte per frame. The preview must end even when the viewer seeks.
        frames = subprocess.check_output(cmd + ["-map", "0:v", "-vf", "scale=1:1,format=gray", "-f", "rawvideo", "-"])
        sound = subprocess.check_output(cmd + ["-map", "0:a", "-f", "s16le", "-"]) if clip["audio"] else b""
        return len(frames), sound

    def test_reuse_audio_keeps_source_frame_ranges_and_hides_end(self):
        result = self.run_cli(self.a, "--window", 5, 45, "--alternate", self.b, "--alt-window", 1, 41,
                              "--sound", "first", "--before", 26, 22)
        self.assertEqual(result["sound"], "first")
        self.assertEqual([c["before"] for c in result["clips"]], [26, 22])
        self.assertNotIn("lead_mp4", json.dumps(result))
        a, b = self.embedded()["clips"]
        self.assertTrue(a["audio"] and b["audio"])
        self.assertEqual(b["frames"], [1, 41])
        self.assertEqual(b["source_sha256"], digest(self.b))
        for key, count in [("lead_mp4", 21), ("mp4", 40)]:
            first, second = self.samples(a, key), self.samples(b, key)
            self.assertEqual(first[0], count)
            self.assertTrue(first[1])
            self.assertEqual(first, second)

    def test_different_clocks_can_each_stop_before_their_own_answer(self):
        self.run_cli(self.a, "--window", 0, 43, "--alternate", self.b, "--alt-window", 10, 47,
                     "--sound", "silent", "--before", 9, 33)
        for c, n in zip(self.embedded()["clips"], [9, 23]):
            self.assertFalse(c["audio"])
            self.assertEqual(self.samples(c, "lead_mp4"), (n, b""))
            dest = self.d / "probe.mp4"
            log = subprocess.run([self.ff, "-i", str(dest)], capture_output=True)
            self.assertNotIn(b"Audio:", log.stderr)

    def test_ambiguous_comparisons_leave_no_file(self):
        for options in [("--sound", "first"), ("--before", 3), ("--before", 40),
                        ("--before", 20, 20), ("--alternate", self.b, "--before", 20),
                        ("--alternate", self.b, "--sound", "first", "--alt-window", 2, 30),
                        ("--alternate", self.b, "--sound", "first", "--before", 18, 20)]:
            self.run_cli(self.a, "--window", 3, 40, *options, status=1)
            self.assertFalse(self.path.exists())
        self.run_cli(self.b, "--window", 2, 47, "--alternate", self.a, "--sound", "first", status=1)
        self.assertFalse(self.path.exists())

    def test_solo_prefix(self):
        self.run_cli(self.b, "--window", 11, 41, "--before", 12)
        self.assertEqual(self.samples(self.embedded()["clips"][0], "lead_mp4"), (1, b""))

    def test_silent_and_invalid(self):
        for opts in [(-1, 12), (3, 51), (15, 15), (20, 35, "--caption", 35), (0, 3, "--alt-window", 1, 2)]:
            self.run_cli(self.b, "--window", *opts, status=1)
            self.assertFalse(self.path.exists())
        result = self.run_cli(self.b, "--window", 1, 50)
        self.assertEqual(result["listening"], "not_applicable")
        self.assertEqual(result["investigate"], [])

    @unittest.skipUnless(sync_playwright, "Needs Playwright and a Chromium browser.")
    def test_offline(self):
        self.pair()
        with sync_playwright() as pw:
            paths = (os.environ.get("TEST_CHROME"), shutil.which("google-chrome"),
                     r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                     shutil.which("chromium"), pw.chromium.executable_path)
            exe = next((p for p in paths if p and Path(p).is_file()), None)
            if not exe:
                self.skipTest("No browser found.")
            browser = pw.chromium.launch(executable_path=exe, headless=True)
            page = browser.new_page(locale="zh-CN", offline=True, viewport={"width": 360, "height": 740})
            issues = []
            page.on("pageerror", lambda exc: issues.append(str(exc)))
            page.on("console", lambda m: issues.append(m.text) if m.type == "error" else None)
            page.goto(self.path.as_uri())
            self.assertTrue(page.locator("#report").is_hidden())
            self.assertTrue(page.locator("#reveal").is_disabled())
            self.assertTrue(page.evaluate("document.body.scrollWidth<=innerWidth"))
            def confirm(expr):
                # CSP blocks eval used by wait_for_function. Do not weaken the page to run a test.
                for _ in range(100):
                    if page.evaluate(expr):
                        return
                    page.wait_for_timeout(50)
                self.fail(str(issues) + " failed " + expr)
            if page.evaluate("!!document.querySelector('video').canPlayType('video/mp4; codecs=\"avc1.42E01E\"')"):
                for i in (0, 1):
                    page.locator("#queue button").nth(i).click()
                    confirm("v.readyState>=2 && v.currentTime>0.05")
            else:
                self.skipTest("Target browser has no H.264 decoder.")
            page.locator("#votes button").nth(3).click()
            page.fill("#note", "0.2 秒，手还没碰到")
            page.click("#reveal")
            self.assertTrue(page.locator("#votes button").first.is_disabled())
            self.assertIn("14", page.locator("#report").inner_text())
            page.click("#lang")
            self.assertIn("input", page.locator("#report").inner_text())
            page.locator("#report button").nth(4).click()
            confirm("Math.abs(v.currentTime-.4)<.02")
            with page.expect_download() as dl:
                page.click("#save")
            result = json.loads(dl.value.path().read_bytes())
            self.assertEqual(result["choice"], "neither")
            self.assertEqual(result["note"], "0.2 秒，手还没碰到")
            self.assertEqual(result["coverage"], "unverified")
            self.assertNotIn("mp4", result["inputs"][0])
            self.path = self.d / "withhold.html"
            self.run_cli(self.a, "--window", 5, 40, "--alternate", self.b, "--before", 20, 20, "--sound", "first")
            page.goto(self.path.as_uri())
            self.assertTrue(page.locator("#votes").is_hidden())
            self.assertTrue(page.locator("#report").is_hidden())
            confirm("v.duration<0.7")
            page.locator("#note").fill("A 还没决定")
            page.locator("#queue button").nth(1).click()
            self.assertEqual(page.locator("#note").input_value(), "")
            page.fill("#note", "B 看不清")
            page.click("#lang")
            page.locator("#queue button").nth(0).click()
            self.assertEqual(page.locator("#note").input_value(), "A 还没决定")
            page.click("#continue")
            confirm("v.duration>1.3")
            self.assertFalse(page.locator("#votes").is_hidden())
            self.assertTrue(page.locator("#report").is_hidden())
            self.assertEqual(page.locator("#note").input_value(), "")
            page.locator("#votes button").nth(0).click()
            page.click("#reveal")
            with page.expect_download() as dl:
                page.click("#save")
            result = json.loads(dl.value.path().read_bytes())
            self.assertEqual(result["first_look"]["notes"], ["A 还没决定", "B 看不清"])
            self.assertEqual(result["sound"], "first")
            self.assertEqual(result["order"][0], result["first_look"]["order"][0])
            self.assertNotIn("mp4", json.dumps(result))
            self.assertFalse(issues)
            browser.close()


if __name__ == "__main__":
    unittest.main()
