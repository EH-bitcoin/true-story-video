"""Historical RC.3 private screening only. Supply that release and its original inputs."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evals/blind"))
from make_reader import build as build_reader

RELEASE = "true-story-video-open-2.0.0-rc.3.zip"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() or destination.is_symlink():
        raise ValueError("Choose a fresh screening folder, file exists: " + str(destination))
    with source.open("rb") as f, destination.open("xb") as out:
        shutil.copyfileobj(f, out)
    if sha(source) != sha(destination):
        raise ValueError("Copy differs: " + destination.name)


def caption_json(archive):
    """Preserve the original soft track in offline browsers without MP4 text support."""
    def seconds(value):
        h, m, s, ms = (int(n) for n in re.split("[:,]", value))
        return 3600 * h + 60 * m + s + ms / 1000

    with zipfile.ZipFile(archive) as z:
        manifest = json.loads(z.read("edit-pack.json"))
        track = manifest["captions"][manifest["caption_languages"].index("zho")]
        content = z.read(track).decode("utf-8-sig").replace("\r\n", "\n")
    cues = []
    for block in content.strip().split("\n\n"):
        _, times, words = block.split("\n", 2)
        start, end = map(seconds, times.split(" --> "))
        if not 0 <= start < end <= 15:
            raise ValueError("Expected the original 15 s launch track.")
        cues.append([start, end, words])
    if len(cues) != 11 or cues[-1][:2] != [12.5, 15]:
        raise ValueError("Review cue placement for the new launch edit.")
    return json.dumps(cues, ensure_ascii=False).replace("<", "\\u003c")


# The accompanying observations identify these exact three performances, in this order.
TAKES = (
    "59cf27870a36a98498838e214786ac75043af8b93ca3b858aa7970d0f22a0786",
    "a7a8fb58ae793d2fa7789894e1d5f411cc64df141eb75bdd25841e8b65ce1984",
    "bf2b335ab70a121bb81444ce09f4a9fc1e0c3a4584e82b8255bb130193781221",
)


def build(args):
    destination = args.release_folder
    media = destination / "screening"
    if media.exists() or media.is_symlink():
        raise ValueError("The screening folder must be new.")
    if any(sha(args.takes / f"{i}.wav") != digest for i, digest in enumerate(TAKES, 1)):
        raise ValueError("Use the three original takes or update the listening notes and hashes together.")
    packages = (
        ("radio", "地球这头", args.radio, "radio.mp4", "地球这头.mp4", 1.04, "CREDITS.md"),
        ("logbook", "还真找着一只", args.logbook, "logbook.mp4", "logbook.mp4", 1.20, "assets/logbook/CREDITS.md"),
        ("apollo", "倒数到零的时候", args.apollo, "liftoff.mp4", "liftoff.mp4", 3.50, "CREDITS.md"),
    )
    for key, title, folder, master, film, pos, credit in packages:
        report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
        with zipfile.ZipFile(folder / "edit.zip") as z:
            spec = json.loads(z.read("edit-pack.json"))
            if z.testzip() or sha(folder / master) != spec["master_sha256"]:
                raise ValueError("Wrong master and edit pack: " + key)
        if report["status"] != "passed" or report["content"]["status"] != "passed":
            raise ValueError("Check package before screening.")
        if sha(folder / "edit.zip") != report["zip_sha256"]:
            raise ValueError("This report is for another ZIP.")
        if film != master and sha(folder / film) != report["open_captions_sha256"]:
            raise ValueError("Different open-caption rendering.")
        for src, dst in ((master, master), ("edit.zip", title + "-剪辑包.zip"), ("source/" + credit, "CREDITS.md")):
            copy(folder / src, media / key / dst)
        if film != master:
            copy(folder / film, media / key / film)
        subprocess.run([args.ffmpeg, "-v", "error", "-nostdin", "-n", "-ss", str(pos),
                        "-i", str(folder / film), "-vf", "scale=540:960:flags=lanczos",
                        "-frames:v", "1", "-q:v", "2", "-threads", "1",
                        str(media / key / "poster.jpg")], check=True)
    for i in range(1, 4):
        copy(args.takes / f"{i}.wav", media / "takes" / f"{i}.wav")
    copy(ROOT / "skills/true-story-video-open/assets/listen.html", media / "listen.html")
    copy(ROOT / "tools/screening-notes.zh-CN.txt", media / "试听与盲审.txt")
    build_reader(destination / "五题盲读.html")
    source = ROOT / "tools/screening.html"
    text = source.read_text(encoding="utf-8")
    text = text.replace("/*@@CAPTIONS@@*/[]", caption_json(media / "apollo/倒数到零的时候-剪辑包.zip"))
    with (destination / "打开试映.html").open("xb") as file:
        file.write(text.replace("@@RELEASE@@", RELEASE).encode("utf-8"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("release_folder", "radio", "logbook", "apollo", "takes"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--ffmpeg", default="ffmpeg")
    build(cli.parse_args())
