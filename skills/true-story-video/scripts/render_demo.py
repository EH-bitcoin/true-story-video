"""Build a 15-second offline documentary, its source kit and an independently checked edit ZIP."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apollo_art import Plate
from assemble_voice import assemble
from build_edit_pack import build
from export_otio import export
from rebuild_cut import mux
from review_voice import decoded
from runtime import LOCAL, ROOT, Parser, digest, dumps, executable, read_json, run_report, write_new

ASSETS = ROOT / "assets" / "apollo"
GUIDE = """# Liftoff at zero? · Edit notes / 剪辑说明

720 × 1280, 24 fps, 360 frames. Frames begin at 0. Out points are exclusive.
First play the master with selectable captions enabled. All times in the film refer to the recording except the final mission record. The original broadcast and the official time column are different clocks.

1. Start picture/clean.mp4 at frame zero. Titles, dial and illustration are baked into this plate. To rerender the template use the same release of True Story Video Open, scripts/render_demo.py and assets/apollo. Lettering artwork and its notices are included.
2. Align audio/narration.wav at zero, unity gain. It IS the approved mix. Do not layer it twice. voice/countdown.mp3 is the longer historical recording. voice/voice-edit.json selects the first 12.49 s, with 40 ms fades at clip edges and a silent end hold. The source text covers only the excerpt. Use scripts/assemble_voice.py voice/voice-edit.json NEW.wav --fade-ms 40.
3. Choose one UTF-8 SRT in captions. Use scripts/rebuild_cut.py with the ZIP and --srt to change it. Rebuild into a new filename. Soft subtitles depend on player settings. The frame labels are not SRTs.
4. timeline.otio references this folder, with cuts in the prepared plate plus one narration track. No native effects, fonts or editor-specific controls. If an editor cannot read OTIO, import the clean plate, one WAV and one SRT directly.
5. See evidence.json, shots.csv and CREDITS.md for scope, timing and rights. Keep this ZIP and its matching master together. A changed master requires a new pack.

中文　主片用可关闭的软字幕。新建 24 fps 时间线，将干净画面和单独人声从零对齐。混音就是人声，勿叠放两次。用 captions/ 中的任一 SRT 换字。OTIO 包含底片切点及一条音轨，标题和示意图已烘焙。片尾任务时间取自独立档案，不能由口令间隔推算。原始录音及署名见 CREDITS.md。
"""


def picture(ff, folder, voice):
    with decoded(voice, ff) as pcm:
        step = round(12.49 * pcm.hz / 152)
        envelope = [
            max(1, min(44, round(50 * pcm.peak(i * step, (i + 1) * step) ** 0.46))) for i in range(152)
        ]
    labels = read_json(ASSETS / "lettering.json")
    plate = Plate(labels, read_json(ASSETS / "timeline.json")["subs"], envelope)
    dst = folder / "picture" / "clean.mp4"
    dst.parent.mkdir()
    cmd = [
        ff,
        "-hide_banner",
        "-nostdin",
        "-v",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "720x1280",
        "-r",
        "24",
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "veryfast",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(dst),
    ]
    with tempfile.TemporaryFile() as log:
        with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log) as proc:
            try:
                for i in range(360):
                    proc.stdin.write(plate.frame(i))
                proc.stdin.close()
            except BrokenPipeError:
                pass
            finally:
                if not proc.stdin.closed:
                    proc.stdin.close()
        if proc.returncode:
            log.seek(0)
            raise ValueError(
                "Picture encode failed. Check libx264. " + log.read().decode("utf-8", "replace")[-350:]
            )
    result = subprocess.run(
        [
            ff,
            "-v",
            "error",
            "-nostdin",
            "-n",
            *LOCAL,
            "-i",
            str(dst),
            "-ss",
            "3.85",
            "-frames:v",
            "1",
            "-threads",
            "1",
            "-update",
            "1",
            str(folder / "cover.png"),
        ],
        capture_output=True,
    )
    if result.returncode:
        raise ValueError("Cover extraction failed. " + result.stderr.decode("utf-8", "replace")[-300:])
    return dst


def produce(run, ff, language):
    cfg = read_json(ASSETS / "demo.json")
    if digest(ASSETS / "countdown.mp3") != cfg["source_sha256"]:
        raise ValueError("The demo recording changed. Restore the original example before building.")
    folder = run / "source"
    folder.mkdir()
    for name in ("voice", "captions", "audio"):
        (folder / name).mkdir()
    for name in ("countdown.mp3", "alignment.json", "timeline.json", "voice-edit.json", "transcript.txt"):
        shutil.copyfile(ASSETS / name, folder / "voice" / name)
    for name in (
        "cut.json",
        "demo.json",
        "evidence.json",
        "lettering.json",
        "CREDITS.md",
        "OFL-Mono.txt",
        "OFL-Serif.txt",
        "log-extract.csv",
    ):
        shutil.copyfile(ASSETS / name, folder / name)
    subs = ["captions/" + lang + ".srt" for lang in (language, "zh" if language == "en" else "en")]
    for sub in subs:
        shutil.copyfile(ASSETS / Path(sub).name, folder / sub)
    write_new(folder / "EDIT.md", GUIDE)
    evidence = read_json(folder / "evidence.json")
    rows = ["id,in_frame,out_frame,visual,claims"]
    for s in evidence["shots"]:
        rows.append(f"{s['id']},{s['in_frame']},{s['out_frame']},{s['visual']},{' '.join(s['claims'])}")
    write_new(folder / "shots.csv", "\n".join(rows) + "\n")
    track = "audio/narration.wav"
    assembly = assemble(folder / "voice/voice-edit.json", folder / track, ff=ff)
    plate = picture(ff, folder, folder / track)
    master = run / "liftoff.mp4"
    languages = ["zho", "eng"] if language == "zh" else ["eng", "zho"]
    mux(ff, plate, folder / track, folder / subs[0], master, languages[0], "eng")
    spec = dict(
        schema="edit-pack/1",
        title=cfg["title"],
        guide="EDIT.md",
        picture="picture/clean.mp4",
        cover="cover.png",
        shots="shots.csv",
        credits="CREDITS.md",
        evidence="evidence.json",
        visuals=["lettering.json", "demo.json"],
        audio={"narration": track, "mix": track},
        captions=subs,
        caption_languages=languages,
        audio_language="eng",
        voice_sources={
            "take": "voice/countdown.mp3",
            "text": "voice/transcript.txt",
            "alignment": "voice/alignment.json",
            "timeline": "voice/timeline.json",
            "recipe": "voice/voice-edit.json",
        },
        extras=["timeline.otio", "cut.json", "OFL-Mono.txt", "OFL-Serif.txt", "log-extract.csv"],
    )
    manifest = folder / "edit-pack.json"
    write_new(manifest, dumps(spec))
    otio = export(manifest, folder / "timeline.otio")
    report = build(master, manifest, run / "edit.zip", ff)
    report.update(
        otio=otio,
        voice_assembly=assembly,
        caption=language,
        listening="required",
        master=master.name,
        editorial_review="required",
    )
    write_new(run / "report.json", dumps(report))
    return report


def render(args):
    output = args.output
    if output.exists() or output.is_symlink():
        raise ValueError("Choose a new demo directory. Existing work was left untouched.")
    ff = executable(args.ffmpeg)
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        report = produce(Path(tmp), ff, args.language)
        if report["status"] == "passed":
            shutil.copytree(tmp, output)
            report["directory"] = str(output)
        return report


if __name__ == "__main__":
    p = Parser(description=__doc__)
    p.add_argument("output", type=Path, help="New directory for MP4, ZIP, report and unpacked source")
    p.add_argument(
        "--language",
        choices=("en", "zh"),
        default="en",
        help="Selectable subtitle in MP4. Both SRTs remain editable.",
    )
    p.add_argument("--ffmpeg")
    sys.exit(run_report(render, p.parse_args()))
