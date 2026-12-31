"""RC.3 contracts shared by offline authoring, the public ZIP and the handoff."""

import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
SK = REPO / "skills" / "true-story-video-open"
sys.path.insert(0, str(SK / "scripts"))
from check_edit_pack import check_sources, comparison_options
from runtime import VERSION, executable, rate

try:
    import jsonschema
except ImportError:
    jsonschema = None


def doc(relative):
    return json.loads((SK / relative).read_text(encoding="utf-8"))


class ReleaseContracts(unittest.TestCase):
    def test_one_rate_vocabulary(self):
        rules = [
            doc("schemas/" + key + ".schema.json")["properties"]["fps"]
            for key in ("timeline", "evidence")
        ]
        rules.append(doc("schemas/cut.schema.json")["properties"]["expected"]["properties"]["fps"])
        for rule in rules:
            self.assertEqual(rule, rules[0])
            choices = rule["oneOf"]
            strings = next(c for c in choices if c["type"] == "string")
            good = ("30000/1001", "1/120", "24", "0.75", "1.0", "0002/5", 24, 23.976)
            bad = ("24/01", "24/0", "0/7", "0.0", " 24 ", "24\n", "２４", "3e1", "9" * 49, 0, -1, False)
            for fps in good + bad:
                wanted = fps in good
                with self.subTest(fps=fps):
                    try:
                        value = rate(fps)
                    except ValueError:
                        value = 0
                    self.assertEqual(bool(value), wanted)
                    if isinstance(fps, str):
                        ok = len(fps) <= strings["maxLength"] and bool(re.match(strings["pattern"], fps))
                        self.assertEqual(ok, wanted)
                    if jsonschema:
                        self.assertEqual(jsonschema.Draft202012Validator(rule).is_valid(fps), wanted)

    def test_offline_choice_and_progressive_guides(self):
        root = (SK / "SKILL.md").read_text(encoding="utf8")
        self.assertIn(f'version: "{VERSION}"', root)
        self.assertIn("references/direction.zh-CN.md", root)
        self.assertIn("references/story.md", root)
        self.assertIn("references/craft.md", root)
        self.assertNotIn("https://", root)
        self.assertNotIn("](narration.md) on the isolated", (SK / "references/edit-room.md").read_text("utf8"))
        # An optional referral is never executed, requested on load or placed in a demo.
        for item in SK.rglob("*"):
            if not item.is_file() or item.suffix in (".mp3", ".jpg", ".png", ".pyc"):
                continue
            data = item.read_text(encoding="utf8")
            if "try.elevenlabs.io" in data:
                self.assertEqual(item.relative_to(SK).as_posix(), "references/hosted-voice.md")
                for paragraph in data.split("\n\n"):
                    if "try.elevenlabs.io" in paragraph:
                        disclosure = paragraph.split("https://", 1)[0]
                        self.assertTrue("commission" in disclosure or "佣金" in disclosure)

    def test_vocabulary_not_guessed(self):
        self.assertEqual(comparison_options({}), {})
        roles = {"take": "voice", "alignment": "raw", "text": "sent"}
        for opt in (None, {}, "whispering", {"provider": "unknown"}, {"control_tags": []},
                    {"control_tags": [42]}, {"control_tags": ["pause", "pause"]},
                    {"control_tags": ["1947"]}, {"control_tags": ["[everything]"]}):
            with self.subTest(opt=opt), self.assertRaises(ValueError):
                comparison_options(dict(voice_sources=roles, alignment_controls=opt))
        with self.assertRaises(ValueError):
            comparison_options(dict(alignment_controls={"provider": "elevenlabs"}))

    def test_voice_handoff_keeps_opt_in_and_catches_omissions(self):
        opts = {"provider": "elevenlabs", "control_tags": ["half smile"]}
        paths = {"take": "countdown.mp3", "alignment": "alignment.json", "text": "sent.txt"}
        controls = comparison_options(dict(voice_sources=paths, alignment_controls=opts))
        self.assertEqual(controls, opts)
        root = SK / "assets" / "apollo"
        with tempfile.TemporaryDirectory() as directory:
            send = Path(directory) / "sent.txt"
            text = (root / "transcript.txt").read_text(encoding="utf8")
            send.write_text("[whispering] [half smile] " + text, encoding="utf-8")

            def review(options):
                return check_sources(
                    paths, lambda x: x, lambda x, _: send if x == "sent.txt" else root / x,
                    executable(), {"nominal_fps": 24}, controls=options,
                )

            with self.assertRaisesRegex(ValueError, "Alignment text differs"):
                review({})
            result = review(controls)
            self.assertEqual(result["alignment_controls"], opts)
            self.assertEqual(result["alignment"]["text_match"], "normalized")
            self.assertEqual(result["alignment"]["control_tags"]["sent"], ["[whispering]", "[half smile]"])
            self.assertTrue(result["warnings"])
            send.write_text("[whispering] [1947] " + text, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Alignment text differs"):
                review(controls)


if __name__ == "__main__":
    unittest.main()
