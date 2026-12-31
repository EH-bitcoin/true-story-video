"""Test the separately installable and portable V2 build from a clean directory."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

from test_public_package import assert_links, local_targets, ROOT, DEMO

NAME = "true-story-video-v2"
SOURCE = ROOT/"skills"/NAME


class V2Package(unittest.TestCase):
    def test_v2_bundle(self):
        with tempfile.TemporaryDirectory(prefix="new install V2 中文 ") as temp:
            home = Path(temp)
            hashes = []
            for n in ["release.zip","second.zip"]:
                fn = home/n
                subprocess.run([sys.executable,"-I","-S",str(ROOT/"tools/package_v2.py"),str(fn)],cwd=home,check=True)
                hashes.append(hashlib.sha256(fn.read_bytes()).digest())
            self.assertEqual(*hashes)
            with zipfile.ZipFile(fn) as z:
                self.assertIsNone(z.testzip())
                names = z.namelist()
                self.assertTrue(all(p.startswith(NAME+"/") and ".." not in p.split("/") and "\\" not in p for p in names))
                self.assertEqual(len(names),len(set(p.casefold() for p in names)))
                self.assertFalse(any(p.endswith((".mp3",".wav",".pyc",".env")) for p in names))
                z.extractall(home)
            skill = home/NAME
            assert_links(self,skill.rglob("*.md"),skill)
            self.assertEqual((skill/"LICENSE").read_text(encoding="utf8"),(ROOT/"LICENSE").read_text(encoding="utf8"))
            # Follow only paths the installed entry point exposes.
            seen=set()
            todo=[skill/"SKILL.md"]
            while todo:
                p=todo.pop().resolve()
                if p in seen: continue
                seen.add(p)
                if p.suffix==".md": todo.extend(local_targets(p))
            for f in (skill/"references").glob("*.md"):
                self.assertIn(f.resolve(),seen)
            for f in (SOURCE/"references").glob("*.md"):
                self.assertTrue((skill/"references"/f.name).is_file())
            def call(name,*args):
                p=subprocess.run([sys.executable,"-I","-S","-B",str(skill/"scripts"/(name+".py")),*map(str,args)],
                                 cwd=home,capture_output=True)
                self.assertEqual(p.returncode,0,p.stdout+p.stderr)
                return json.loads(p.stdout)
            case = skill/"assets/gallop-natural/timeline.json"
            self.assertEqual(call("analyze_pauses",case)["cues"],42)
            ff=shutil.which("ffmpeg")
            if not ff:
                import imageio_ffmpeg
                ff=imageio_ffmpeg.get_ffmpeg_exe()
            sample=home/"声音.wav"
            subprocess.run([ff,"-v","error","-f","lavfi","-i","sine=frequency=440:duration=1",str(sample)],check=True)
            self.assertEqual(call("review_voice",sample,"--ffmpeg",ff)["seconds"],1)
            self.assertEqual(call("review_cut",DEMO/"film.mp4","--ffmpeg",ff,
                                  "--contract",DEMO/"cut.json")["measured"]["frames"],288)
