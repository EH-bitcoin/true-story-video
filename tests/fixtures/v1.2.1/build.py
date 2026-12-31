"""Build the standalone skill ZIP with a fixed file manifest and portable entry names."""
import argparse
import hashlib
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILL_NAME = "true-story-video"
MANIFEST = (
    "LICENSE", "SKILL.md", "START-HERE.zh-CN.md", "agents/openai.yaml", "assets/parkes.cut.json",
    "references/audience.md", "references/edit-room.md", "references/edit-pack.md", "references/motionharness.md",
    "scripts/review_cut.py", "scripts/check_edit_pack.py",
)


def build(output):
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    skill_root = ROOT
    sources = {name: skill_root / ("SKILL.md.in" if name == "SKILL.md" else name) for name in MANIFEST}
    if output in (f.resolve() for f in sources.values()):
        raise ValueError("Choose a ZIP output distinct from the source files.")
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp) / "release.zip"
        with zipfile.ZipFile(staged, "w") as archive:
            for name, file in sorted(sources.items()):
                # Normalized text, permissions, timestamp and storage method give independent builds the same bytes.
                data = file.read_text(encoding="utf-8").encode("utf-8")
                entry = zipfile.ZipInfo(SKILL_NAME + "/" + name, date_time=(1980, 1, 1, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, data, compress_type=zipfile.ZIP_STORED)
        digest = hashlib.sha256(staged.read_bytes()).hexdigest()
        staged.replace(output)
    return digest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Destination for the release archive.")
    args = parser.parse_args()
    print(f"{build(args.output)}  {args.output.name}")
