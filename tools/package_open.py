"""Build a standalone Open release from an explicit allowlist, without overwriting any previous build."""

import argparse
import hashlib
from pathlib import Path
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "true-story-video"
SOURCE = ROOT / "skills" / NAME
FILES = (
    "LICENSE",
    "SKILL.md",
    "START-HERE.md",
    "START-HERE.zh-CN.md",
    "agents/openai.yaml",
    "assets/apollo/CREDITS.md",
    "assets/apollo/OFL-Mono.txt",
    "assets/apollo/OFL-Serif.txt",
    "assets/apollo/alignment.json",
    "assets/apollo/countdown.mp3",
    "assets/apollo/cut.json",
    "assets/apollo/demo.json",
    "assets/apollo/en.srt",
    "assets/apollo/evidence.json",
    "assets/apollo/lettering.json",
    "assets/apollo/log-extract.csv",
    "assets/apollo/timeline.json",
    "assets/apollo/transcript.txt",
    "assets/apollo/voice-edit.json",
    "assets/apollo/zh.srt",
    "assets/gallop-natural/before.txt",
    "assets/gallop-natural/case.md",
    "assets/gallop-natural/send.txt",
    "assets/gallop-natural/spoken.txt",
    "assets/gallop-natural/timeline.json",
    "assets/listen.html",
    "assets/moment.html",
    "assets/logbook/CREDITS.md",
    "assets/logbook/evidence.json",
    "assets/logbook/logbook.jpg",
    "assets/logbook/marks.png",
    "assets/logbook/scene.json",
    "assets/logbook/shot.json",
    "assets/parkes.cut.json",
    "references/audience.md",
    "references/chinese-spoken.md",
    "references/craft.md",
    "references/direction.zh-CN.md",
    "references/direct.md",
    "references/discovery.md",
    "references/topics.md",
    "references/edit-pack.md",
    "references/edit-room.md",
    "references/editors.md",
    "references/english-spoken.md",
    "references/evidence.md",
    "references/formats.md",
    "references/hosted-voice.md",
    "references/japanese-spoken.md",
    "references/motionharness.md",
    "references/narration.md",
    "references/production.md",
    "references/register.md",
    "references/quick-listen.md",
    "references/shot-tests.md",
    "references/providers.md",
    "references/visual-routes.md",
    "references/story.md",
    "references/voice-direction.md",
    "references/yui-profile.md",
    "schemas/alignment.schema.json",
    "schemas/cut.schema.json",
    "schemas/edit-pack.schema.json",
    "schemas/evidence.schema.json",
    "schemas/timeline.schema.json",
    "schemas/voice-edit.schema.json",
    "scripts/analyze_pauses.py",
    "scripts/apollo_art.py",
    "scripts/assemble_voice.py",
    "scripts/build_edit_pack.py",
    "scripts/check_edit_pack.py",
    "scripts/check_evidence.py",
    "scripts/doctor.py",
    "scripts/draw_leads.py",
    "scripts/event_match.py",
    "scripts/export_otio.py",
    "scripts/measure_loudness.py",
    "scripts/normalize_alignment.py",
    "scripts/preferences.py",
    "scripts/quick_listen.py",
    "scripts/rebuild_cut.py",
    "scripts/render_demo.py",
    "scripts/render_logbook.py",
    "scripts/review_cut.py",
    "scripts/review_moment.py",
    "scripts/review_voice.py",
    "scripts/runtime.py",
    "scripts/stage_scene.py",
    "scripts/topics.py",
    "scripts/try_angle.py",
    "scripts/verify_content.py",
)
AUDIO = "assets/apollo/countdown.mp3"
AGENCY_SHA256 = "9f14d326e95356e096b181c807136dd460f5a30afae02d55135e84d5e3c0a6f0"
BINARY = {
    AUDIO: AGENCY_SHA256,
    "assets/logbook/logbook.jpg": "be9101e17f9346224f427a207f2f53368ce4bf97b5874d01f2917a5cd06cd430",
    "assets/logbook/marks.png": "4dc053e90c9168502b5a1c351762ac5de1c07bd1aec034cae1aefee80c342436",
}


def build(destination):
    destination = Path(destination).absolute()
    if destination.suffix.lower() != ".zip" or destination.exists() or destination.is_symlink():
        raise ValueError("Supply a new .zip output path.")
    if SOURCE.is_symlink() or len(set(k.casefold() for k in FILES)) != len(FILES):
        raise ValueError("Unexpected link or duplicate in the release manifest.")
    destination.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        staged = Path(tmp) / "artifact.zip"
        with zipfile.ZipFile(staged, "x") as bundle:
            for name in sorted(FILES):
                path = SOURCE / name
                if not path.is_file() or path.resolve() != path.absolute() or path.is_symlink():
                    raise ValueError("Missing file or unexpected link: " + name)
                if name in BINARY:
                    payload = path.read_bytes()
                    if hashlib.sha256(payload).hexdigest() != BINARY[name]:
                        raise ValueError("Unexpected media content. Verify the source and license for " + name)
                else:
                    payload = path.read_text(encoding="utf-8").encode("utf-8")
                    if not payload.strip() or payload.startswith(b"\xef\xbb\xbf") or b"\0" in payload:
                        raise ValueError("Expected non-empty UTF-8 text: " + name)
                info = zipfile.ZipInfo(NAME + "/" + name, (1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                method = zipfile.ZIP_STORED if name in BINARY else zipfile.ZIP_DEFLATED
                bundle.writestr(info, payload, compress_type=method, compresslevel=9)
        with zipfile.ZipFile(staged) as z:
            if z.testzip() or len(z.namelist()) != len(FILES):
                raise ValueError("Failed release verification.")
        payload = staged.read_bytes()
        with destination.open("xb") as file:
            file.write(payload)
        return hashlib.sha256(payload).hexdigest()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    try:
        print(f"{build(args.output)}  {args.output.name}")
    except (ValueError, OSError) as exc:
        cli.error(str(exc))
