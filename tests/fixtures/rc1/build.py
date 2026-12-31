"""Create a portable True Story Video V2 release without private voices or test inputs."""
import argparse
import hashlib
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAME = "true-story-video-v2"
SOURCE = ROOT
FILES = (
    "LICENSE", "SKILL.md", "START-HERE.zh-CN.md", "agents/openai.yaml",
    "assets/parkes.cut.json", "assets/listen.html", "assets/gallop-natural/case.md",
    "assets/gallop-natural/before.txt", "assets/gallop-natural/spoken.txt",
    "assets/gallop-natural/send.txt", "assets/gallop-natural/timeline.json",
    "references/audience.md", "references/edit-room.md", "references/edit-pack.md",
    "references/motionharness.md", "references/narration.md",
    "references/chinese-spoken.md", "references/voice-direction.md", "references/yui-profile.md",
    "scripts/review_cut.py", "scripts/check_edit_pack.py", "scripts/analyze_pauses.py",
    "scripts/review_voice.py",
)


def build(destination):
    destination = destination.resolve()
    if destination.suffix.lower() != ".zip" or destination.exists():
        raise ValueError("Choose a new .zip output to preserve existing releases.")
    destination.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
        output = Path(folder) / "build.zip"
        with zipfile.ZipFile(output, "w") as bundle:
            for relative in sorted(FILES):
                path = SOURCE / ("SKILL.md.in" if relative == "SKILL.md" else relative)
                if SOURCE.resolve() not in path.resolve().parents or path.is_symlink():
                    raise ValueError("Unexpected source link " + relative)
                data = path.read_text(encoding="utf-8").replace("](SKILL.md.in)", "](SKILL.md)").encode("utf-8")
                entry = zipfile.ZipInfo(NAME + "/" + relative, (1980, 1, 1, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                bundle.writestr(entry, data, compress_type=zipfile.ZIP_STORED)
        with zipfile.ZipFile(output) as bundle:
            if bundle.testzip() or len(bundle.namelist()) != len(set(FILES)):
                raise ValueError("Invalid package.")
        data = output.read_bytes()
        with destination.open("xb") as handle:
            handle.write(data)
    return hashlib.sha256(data).hexdigest()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    options = cli.parse_args()
    try:
        print(f"{build(options.output)}  {options.output.name}")
    except (ValueError, OSError) as exc:
        cli.error(str(exc))
