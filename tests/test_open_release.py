"""Build twice, isolate the actual ZIP and trace, render, reopen and revise a real story."""

import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from package_open import build, SOURCE, NAME, FILES, BINARY

try:
    import jsonschema
except ImportError:
    jsonschema = None
try:
    import opentimelineio as otio
except ImportError:
    otio = None


def check_links(test, root):
    for doc in root.rglob("*.md"):
        test.assertNotIn(("\\`") * 3, doc.read_text(encoding="utf-8"), str(doc))
        for link in re.findall(r"\[[^\]\n]*\]\(([^)\s]+)\)", doc.read_text(encoding="utf-8")):
            url = urlsplit(link)
            if not url.scheme and url.path:
                p = (doc.parent / unquote(url.path)).resolve()
                test.assertIn(root.resolve(), p.parents, link)
                test.assertTrue(p.is_file(), f"Broken reference in {doc.name}: {link}")


class Release(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="True story 独立 ")
        cls.addClassCleanup(tmp.cleanup)
        cls.base = Path(tmp.name)
        cls.package = cls.base / "open.zip"
        cls.sha = build(cls.package)
        cls.ff = shutil.which("ffmpeg")
        if not cls.ff:
            import imageio_ffmpeg

            cls.ff = imageio_ffmpeg.get_ffmpeg_exe()
        cls.skill = cls.base / NAME
        with zipfile.ZipFile(cls.package) as z:
            assert all(
                n.startswith(NAME + "/") and ".." not in n.split("/") and "\\" not in n
                for n in z.namelist()
            )
            z.extractall(cls.base)
        cls.film = cls.base / "我的 demo"
        cls.summary = cls.cli("render_demo", cls.film, "--language", "zh", "--ffmpeg", cls.ff)

    @classmethod
    def cli(cls, tool, *args, code=0):
        r = subprocess.run(
            [
                sys.executable,
                "-B",
                "-I",
                "-S",
                str(cls.skill / "scripts" / (tool + ".py")),
                *map(str, args),
            ],
            cwd=cls.base,
            capture_output=True,
        )
        if r.returncode != code:
            raise AssertionError(
                f"{tool} {r.returncode} {r.stdout.decode('utf8', 'replace')} {r.stderr.decode('utf8', 'replace')}"
            )
        return json.loads(r.stdout.decode("utf-8"))

    def test_reproducible_archive_and_local_links(self):
        self.assertEqual(build(self.base / "copy.zip"), self.sha)
        with self.assertRaises(ValueError):
            build(self.package)
        self.assertEqual(self.sha, hashlib.sha256(self.package.read_bytes()).hexdigest())
        with zipfile.ZipFile(self.package) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(len(FILES), len(z.namelist()))
            self.assertEqual(
                set(FILES),
                {
                    p.relative_to(SOURCE).as_posix()
                    for p in SOURCE.rglob("*")
                    if p.is_file() and "__pycache__" not in p.parts and p.suffix not in (".pyc", ".pyo")
                },
            )
            for n in FILES:
                path = NAME + "/" + n
                body = z.read(path)
                self.assertEqual(z.getinfo(path).date_time, (1980, 1, 1, 0, 0, 0))
                if n in BINARY:
                    self.assertEqual(hashlib.sha256(body).hexdigest(), BINARY[n])
                    self.assertEqual(body, (SOURCE / n).read_bytes())
                else:
                    self.assertNotIn(b"\r", body)
                    self.assertEqual(body, (SOURCE / n).read_text(encoding="utf-8").encode())
                    self.assertNotRegex(
                        body.decode("utf8"),
                        r"(?i)(?:[A-Z]:[\\/](?:users|dream)[\\/]|/users/[^ /]+/\.codex|sk-[a-z0-9_-]{24,})",
                    )
        check_links(self, self.skill)
        meta = (self.skill / "SKILL.md").read_text(encoding="utf8")
        self.assertIn("name: " + NAME + "\n", meta)
        self.assertIn("$" + NAME, (self.skill / "agents/openai.yaml").read_text(encoding="utf8"))
        version = self.cli("doctor", "--require", "demo", "--ffmpeg", self.ff)["version"]
        self.assertIn('version: "' + version + '"', meta)

    def test_stable_install_name_and_entry(self):
        self.assertEqual(NAME, "true-story-video")
        self.assertEqual(list((ROOT / "skills").rglob("SKILL.md")), [SOURCE / "SKILL.md"])
        info = self.cli("doctor", "--require", "text")
        self.assertEqual(info["skill"], NAME)
        self.assertRegex(info["version"], r"^\d+\.\d+\.\d+$")
        stable = self.base / "true-story-video.zip"
        subprocess.run([sys.executable, "-I", "-S", str(ROOT / "tools/package_skill.py"), str(stable)],
                       cwd=self.base, check=True, capture_output=True)
        self.assertEqual(stable.read_bytes(), self.package.read_bytes())
        guide = "references/motionharness.md"
        self.assertIn("](" + guide + ")", (self.skill / "SKILL.md").read_text(encoding="utf8"))
        self.assertEqual((self.skill / guide).read_text(encoding="utf8"), (SOURCE / guide).read_text(encoding="utf8"))
        for item in ("START-HERE.md", "START-HERE.zh-CN.md", "agents/openai.yaml"):
            body = (self.skill / item).read_text(encoding="utf8")
            self.assertRegex(body, r"\$true-story-video(?![-\w])")
            self.assertNotIn("$true-story-video-open", body)

    def test_paired_output_and_actual_recipe(self):
        r = self.summary
        self.assertEqual((r["frames"], r["seconds"], r["caption_files"]), (360, 15, 2))
        self.assertEqual(r["measured"]["audio_time_jumps"], [])
        self.assertEqual(r["warnings"], [])
        self.assertEqual(r["voice_review"]["recipe_verified"]["samples"], 661500)
        self.assertTrue(r["asset_hashes_checked"])
        self.assertTrue(r["review_required"])
        log = subprocess.run(
            [
                self.ff,
                "-hide_banner",
                "-i",
                str(self.film / "liftoff.mp4"),
                "-frames:v",
                "1",
                "-f",
                "null",
                "-",
            ],
            capture_output=True,
            encoding="utf8",
            errors="replace",
        ).stderr
        self.assertRegex(log, r"\(zho\).*Subtitle:")
        self.assertRegex(log, r"\(eng\).*Audio:")
        self.assertEqual(r["voice_review"]["listening"], "required")
        self.cli("render_demo", self.film, "--ffmpeg", self.ff, code=1)
        self.cli("check_edit_pack", self.film / "liftoff.mp4", self.film / "edit.zip", "--ffmpeg", self.ff)

    def test_caption_change_and_silent_rebuild_from_zip_alone(self):
        other = self.base / "another machine"
        other.mkdir()
        pair = other / "edit.zip"
        shutil.copyfile(self.film / "edit.zip", pair)
        with zipfile.ZipFile(pair) as z:
            text = z.read("captions/zh.srt").decode("utf8")
        self.assertIn("升空！", text)
        replacement = other / "changed.srt"
        replacement.write_bytes(text.replace("升空！", "已经升空。").encode())
        movie = other / "watch.mp4"
        self.cli("rebuild_cut", pair, movie, "--srt", replacement, "--ffmpeg", self.ff)
        subs = subprocess.check_output(
            [self.ff, "-v", "error", "-i", str(movie), "-map", "0:s:0", "-f", "srt", "pipe:1"]
        ).decode()
        self.assertIn("已经升空。", subs)
        self.assertNotIn("升空！", subs)
        result = self.cli(
            "rebuild_cut", pair, other / "mute.mp4", "--silent", "--no-captions", "--ffmpeg", self.ff
        )
        self.assertIsNone(result["audio_role"])
        info = self.cli("review_cut", other / "mute.mp4", "--ffmpeg", self.ff)["measured"]
        self.assertFalse(info["audio_stream"])
        self.assertEqual(info["frames"], 360)

    def test_modified_assets_and_false_recipe_fail_independently(self):
        clean = self.film / "edit.zip"
        for update_hash in (False, True):
            changed = self.base / ("wrong-" + str(update_hash) + ".zip")
            with zipfile.ZipFile(clean) as src, zipfile.ZipFile(changed, "w") as dst:
                doc = json.loads(src.read("edit-pack.json"))
                target = "voice/voice-edit.json"
                recipe = json.loads(src.read(target))
                recipe["clips"][0]["out_sample"] -= 22050
                data = json.dumps(recipe).encode()
                if update_hash:
                    doc["asset_sha256"][target] = hashlib.sha256(data).hexdigest()
                dst.writestr(target, data)
                dst.writestr("edit-pack.json", json.dumps(doc))
                for n in src.namelist():
                    if n not in (target, "edit-pack.json"):
                        dst.writestr(n, src.read(n))
            result = self.cli(
                "check_edit_pack", self.film / "liftoff.mp4", changed, "--ffmpeg", self.ff, code=1
            )
            self.assertIn("voice recipe" if update_hash else "SHA-256", result["reason"])

    @unittest.skipUnless(jsonschema, "Optional draft 2020-12 validator missing")
    def test_schema_examples(self):
        for f in sorted((self.skill / "schemas").glob("*.schema.json")):
            spec = json.loads(f.read_bytes())
            cls = jsonschema.Draft202012Validator
            cls.check_schema(spec)
            validator = cls(spec)
            p = f.name.replace(".schema", "")
            contents = (
                self.film / "source" / p if p == "edit-pack.json" else self.skill / "assets" / "apollo" / p
            )
            example = json.loads(contents.read_bytes())
            validator.validate(example)
            if p == "edit-pack.json":
                with zipfile.ZipFile(self.film / "edit.zip") as z:
                    validator.validate(json.loads(z.read("edit-pack.json")))
            with self.assertRaises(jsonschema.ValidationError):
                validator.validate({**example, "schema": "unknown/9"})

    @unittest.skipUnless(otio, "Optional OTIO reader missing")
    def test_unpack_and_read_in_otio(self):
        other = self.base / "OTIO"
        with zipfile.ZipFile(self.film / "edit.zip") as z:
            z.extractall(other)
        timeline = otio.adapters.read_from_string(
            (other / "timeline.otio").read_text(encoding="utf-8"), adapter_name="otio_json"
        )
        self.assertEqual([t.kind for t in timeline.tracks], ["Video", "Audio"])
        self.assertEqual([len(t) for t in timeline.tracks], [5, 1])
        self.assertEqual(timeline.duration().to_frames(), 360)
        self.assertEqual(
            [c.source_range.start_time.to_frames() for c in timeline.tracks[0]], [0, 64, 206, 274, 300]
        )
        for track in timeline.tracks:
            for clip in track:
                ref = clip.media_reference.target_url
                self.assertFalse(urlsplit(ref).scheme)
                self.assertTrue((other / unquote(ref)).is_file(), ref)
        self.assertIn("liftoff", timeline.tracks[0][-1].metadata["true_story"]["claims"])
