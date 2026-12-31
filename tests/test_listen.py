"""Extra browser contract. Uses a clean headless Chromium with local test signals only."""

import json
import math
import os
from pathlib import Path
import shutil
import struct
import tempfile
import unittest
import wave

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

HTML = Path(__file__).resolve().parents[1] / "skills/true-story-video-open/assets/listen.html"


@unittest.skipUnless(sync_playwright, "Optional browser test needs Playwright")
class Listening(unittest.TestCase):
    def download_record(self, page):
        with page.expect_download() as download:
            page.locator("#save").click()
        return json.loads(download.value.path().read_text(encoding="utf-8-sig"))

    def assert_layout(self, page):
        for width in (360, 390, 768, 1180):
            page.set_viewport_size({"width": width, "height": 830})
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width)
            self.assertTrue(page.locator(".cue button:visible").evaluate_all("""buttons =>
                buttons.every(b => {
                    const box = b.getBoundingClientRect(), deck = b.closest('#console').getBoundingClientRect();
                    return box.width > 0 && box.left >= deck.left && box.right <= deck.right;
                })"""), width)

    def test_offline_comparison(self):
        with tempfile.TemporaryDirectory(prefix="AB 试听 ") as d, sync_playwright() as p:
            candidates = [
                os.environ.get("TEST_CHROME"),
                p.chromium.executable_path,
                shutil.which("chromium"),
                shutil.which("google-chrome"),
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            ]
            exe = next((x for x in candidates if x and Path(x).is_file()), None)
            if not exe:
                self.skipTest("Install Chromium for the optional browser smoke test.")
            browser = p.chromium.launch(executable_path=exe, headless=True)
            page = browser.new_page(
                accept_downloads=True, locale="zh-CN", viewport={"width": 1180, "height": 860}
            )
            page.set_default_timeout(6000)
            issues = []
            page.on("pageerror", lambda e: issues.append(str(e)))
            page.on("console", lambda m: issues.append(m.text) if m.type == "error" else None)
            page.on("websocket", lambda ws: issues.append(ws.url))
            page.on(
                "request",
                lambda r: issues.append(r.url) if r.url != HTML.as_uri() and not r.url.startswith("blob:") else None,
            )
            page.goto(HTML.as_uri())
            # Invalid SVG syntax can leave a truncated path without throwing a pageerror.
            self.assertGreater(page.locator("#drop path").evaluate("p => p.getTotalLength()"), 70)
            self.assertIn("default-src 'none'", page.locator("meta[http-equiv]").get_attribute("content"))
            sounds = []
            for k, amp in enumerate((12300, 3100)):
                f = Path(d) / ("保密声样%d.wav" % k)
                with wave.open(str(f), "wb") as wav:
                    wav.setparams((1, 2, 24000, 0, "NONE", "PCM"))
                    wav.writeframes(
                        b"".join(
                            struct.pack("<h", round(amp * math.sin(2 * math.pi * i / 100)))
                            for i in range(72000)
                        )
                    )
                sounds.append(str(f))
            page.locator("#pair").set_input_files(sounds)
            page.wait_for_selector("#decks:visible")
            self.assertTrue(page.locator("svg path").evaluate_all("paths => paths.every(p => p.getTotalLength() > 0)"))
            self.assertNotIn("保密声样", page.locator("body").inner_text())
            page.locator("#playA").click()
            page.wait_for_selector('#playA[aria-pressed="true"]')
            page.keyboard.press("b")
            page.wait_for_selector('#playB[aria-pressed="true"]')
            self.assertEqual(page.locator("#playA").get_attribute("aria-pressed"), "false")
            page.keyboard.press("Space")
            self.assertEqual(page.locator('.play[aria-pressed="true"]').count(), 0)
            page.keyboard.press("Space")
            self.assertEqual(page.locator('#playB[aria-pressed="true"]').count(), 1)
            page.keyboard.press("Space")
            page.locator("#context").select_option("same_copy")
            self.assertIn("音色", page.locator("#scope").inner_text())
            page.locator("#note").fill("A 的第二句有重复换气。")
            page.locator("#voteB").click()
            page.locator("#reveal").click()
            self.assertIn("保密声样0.wav", page.locator("body").inner_text())
            self.assertTrue(page.locator("#voteA").is_disabled())
            page.locator("#match").uncheck()
            page.locator("#note").fill("换气问题已记录，补充听后笔记")
            record = self.download_record(page)
            self.assertEqual(record["comparison_context"], "same_copy")
            self.assertEqual(record["choice"], "B")
            self.assertEqual(record["chosen_name"], record["tracks"][1]["name"])
            self.assertTrue(record["matched"])
            self.assertIn("第二句", record["decision_note"])
            self.assertLessEqual(record["revealed_at"], record["exported_at"])
            self.assertIn("换气", record["note"])
            self.assertEqual({r["name"] for r in record["tracks"]}, {Path(n).name for n in sounds})
            self.assertAlmostEqual(min(x["gain_db"] for x in record["tracks"]), -11.97, delta=0.2)
            self.assertAlmostEqual(max(x["gain_db"] for x in record["tracks"]), 0, delta=0.1)
            self.assertNotIn(d, json.dumps(record, ensure_ascii=False))
            self.assert_layout(page)
            page.locator("#shuffle").click()
            self.assertNotIn("保密声样", page.locator("body").inner_text())
            self.assertEqual(page.locator("#note").input_value(), "")
            self.assertTrue(page.locator("#voteA").is_enabled())
            self.check_pinned_review(page)
            self.check_denied_playback(page, sounds)
            self.assertFalse(issues, issues)
            browser.close()

    def check_pinned_review(self, page):
        self.assertEqual(page.locator("#context").input_value(), "unknown")
        page.locator("#context").select_option("rewritten")
        self.assertIn("整体偏好", page.locator("#scope").inner_text())
        page.set_viewport_size({"width": 360, "height": 830})
        for key, pos in (("A", "2.4"), ("B", "2.7")):
            page.locator("#seek" + key).fill(pos)
            page.locator("#pin" + key).click()
            self.assertIn(f"00:0{float(pos):.2f}", page.locator("#replay" + key).inner_text())
        page.locator("#back").click()
        self.assertEqual(page.locator("#seekA").input_value(), "0")
        self.assert_layout(page)
        page.locator("#lang").click()
        self.assertEqual(page.locator("html").get_attribute("lang"), "en")
        self.assertIn("Repin", page.locator("#pinB").inner_text())
        self.assert_layout(page)
        # Let the audio reach its real end twice. Only the unique tail counts.
        for key in "AAB":
            page.locator("#replay" + key).click()
            page.locator("#time" + key).get_by_text("00:03.00 / 00:03.00").wait_for()
            page.wait_for_selector(f'#play{key}[aria-pressed="false"]')
        page.locator("#voteX").click()
        page.locator("#reveal").click()
        self.assertIn("cannot verify listening", page.locator("#identity").inner_text())
        self.assertTrue(page.locator("#context").is_disabled())
        page.locator("#clearA").click()
        self.assertTrue(page.locator("#replayA").is_hidden())
        self.assertTrue(page.locator("#replayB").is_visible())
        page.locator("#seekB").fill("0.75")
        page.locator("#pinB").click()
        page.locator("#replayB").click()
        page.wait_for_selector('#playB[aria-pressed="true"]')
        page.keyboard.press("Space")
        self.assertEqual(page.locator('.play[aria-pressed="true"]').count(), 0)
        record = self.download_record(page)
        self.assertIsNone(record["chosen_name"])
        self.assertEqual(record["comparison_context"], "rewritten")
        self.assertEqual([t["pin_seconds"] for t in record["tracks"]], [2.4, 2.7])
        self.assertEqual([t["played_seconds_before_reveal"] for t in record["tracks"]], [0.6, 0.3])
        page.keyboard.press("a")
        page.wait_for_selector('#playA[aria-pressed="true"]')
        self.assertLess(float(page.locator("#seekA").input_value()), 2.4)
        page.locator("#shuffle").click()
        self.assertTrue(page.locator("#replayB").is_hidden())
        self.assertTrue(page.locator("#save").is_disabled())
        self.assertEqual(page.locator("#context").input_value(), "unknown")
        self.assertNotIn("保密声样", page.locator("body").inner_text())

    def check_denied_playback(self, page, sounds):
        page.locator("#pair").set_input_files(sounds[:1])
        self.assertIn("exactly two", page.locator("#status").inner_text())
        page.evaluate("""() => {
            Object.defineProperty(AudioContext.prototype, 'state', {get:()=> 'suspended'});
            AudioContext.prototype.resume = async ()=>{throw new Error('Playback denied')};
        }""")
        page.locator("#seekA").fill("1.5")
        page.locator("#playA").click()
        page.locator("#status").get_by_text("Allow sound").wait_for()
        self.assertEqual(page.locator('.play[aria-pressed="true"]').count(), 0)
        page.locator("#voteX").click()
        page.locator("#reveal").click()
        record = self.download_record(page)
        self.assertEqual(record["comparison_context"], "unknown")
        for track in record["tracks"]:
            self.assertIsNone(track["pin_seconds"])
            self.assertEqual(track["played_seconds_before_reveal"], 0)
