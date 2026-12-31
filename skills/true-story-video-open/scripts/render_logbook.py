"""Render the silent logbook short, alternate-language source kit and paired ZIP."""

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_edit_pack import build
from check_evidence import inspect
from export_otio import export
from rebuild_cut import mux
from runtime import (
    ROOT, LOCAL, Parser, digest, dumps, executable, integer, member, read_json,
    run_report, write_new,
)

ASSETS = ROOT / "assets" / "logbook"
PHOTO = "be9101e17f9346224f427a207f2f53368ce4bf97b5874d01f2917a5cd06cd430"
PANELS = ("moth", "edison", "relay", "tape", "punchline")
LANGUAGES = {"en": "eng", "zh": "zho"}
FPS = 24
GUIDE = """# The moth · 飞蛾

720 × 1280, 24 fps. No sound. Frame zero is inclusive, out frames exclusive.
The mark-up is contemporary. See assets/logbook/CREDITS.md before reusing the image.

- picture/clean.mp4 includes the editorial type. timeline.otio cuts this plate and carries claims.
- picture/camera.mp4 contains the same moves with no added type. Original handwriting stays.
- The two SRTs add optional observations. Choose one at a time. They do not replace the design.
- For camera or timing changes edit assets/logbook/scene.json in a working copy. Run the same
  release of scripts/render_logbook.py NEW --assets PATH_TO_THIS_assets/logbook --language zh.
  See the credits file for crop units, timing, title controls and limitations.

无声。picture/clean.mp4 保留版式，picture/camera.mp4 仅保留镜头运动和原件。
OTIO 的切点指向前者。两份 SRT 是可开关的补充信息。取景与时长可改，请看
assets/logbook/CREDITS.md。检查过改动后保留新生成的一对 MP4 和 ZIP。
"""


def layout(data, sources):
    """Derive all clocks from a single integer frame count per shot."""
    if data["fps"] != FPS or [s["id"] for s in data["shots"]] != list(PANELS):
        raise ValueError("Keep the five logbook panels in order at 24 fps.")
    timeline, end = [], 0
    for s in data["shots"]:
        n = integer(s["frames"], "shot length", 24)
        if n > 720:
            raise ValueError("Limit each shot to 30 seconds.")
        top, h = [integer(v, "window") for v in s["window"]]
        if top % 2 or h % 2 or h < 128 or top + h > 1280:
            raise ValueError("Use even, in-frame window coordinates.")
        if not re.fullmatch("[0-9a-fA-F]{6}", s["matte"]):
            raise ValueError("Expected a six-digit RGB matte.")
        for key in ("from", "to"):
            x, y, w = [integer(v, "camera") for v in s[key]]
            if (w < 160 or x * 2 < w or x * 2 + w > 5778
                    or y * 1440 < w * h or y * 1440 + w * h > 2285 * 1440):
                raise ValueError("Camera leaves the log page in " + s["id"])
        for lang in LANGUAGES:
            line = s[lang]
            if not isinstance(line, str) or not line.strip() or len(line.splitlines()) != 1:
                raise ValueError("Use one subtitle line per shot.")
        timeline.append(dict(id=s["id"], in_frame=end, out_frame=end + n,
                             claims=s["claims"], visual="archive"))
        end += n
    evidence = dict(schema="evidence/1", fps=FPS, frames=end, shots=timeline,
                    sources=sources["sources"], claims=sources["claims"])
    inspect(evidence)
    return evidence


def timestamp(n):
    seconds, ms = divmod(round(n * 1000 / FPS), 1000)
    return f"00:{seconds // 60:02}:{seconds % 60:02},{ms:03}"


def captions(data, proof, lang):
    cues = []
    for i, (scene, row) in enumerate(zip(data["shots"], proof["shots"]), 1):
        start = row["in_frame"] + min(18, scene["frames"] // 5)
        stop = row["out_frame"] - 3
        cues.append(f"{i}\n{timestamp(start)} --> {timestamp(stop)}\n{scene[lang]}\n")
    return "\n".join(cues)


def camera(s):
    """Pre-crop once, then interpolate subpixel source corners with an eased lens move."""
    top, h = s["window"]
    n = s["frames"]
    boxes = []
    for key in ("from", "to"):
        x, y, w = s[key]
        boxes.append((x - w / 2, y - w * h / 1440, x + w / 2, y + w * h / 1440))
    a, b = boxes
    x, y = int(min(a[0], b[0])), int(min(a[1], b[1]))
    width = int(max(a[2], b[2]) - x + .99999)
    height = int(max(a[3], b[3]) - y + .99999)
    # A larger working area keeps very tight crops sharp through the perspective filter.
    sw, sh = max(900, width), max(h, height)
    corners = []
    for i, (u, v) in enumerate(((0, 1), (2, 1), (0, 3), (2, 3))):
        for k, axis, offset, ratio in ((u, "x", x, sw / width), (v, "y", y, sh / height)):
            p = (a[k] - offset) * ratio
            d = (b[k] - a[k]) * ratio
            corners.append(f"{axis}{i}={p:.6f}+({d:.6f})*(1-cos(PI*in/{n-1}))/2")
    return (
        f"crop={width}:{height}:{x}:{y},scale={sw}:{sh}:flags=lanczos,setsar=1,"
        f"loop=loop={n-1}:size=1:start=0,settb=1/24,setpts=N,"
        "perspective=eval=frame:interpolation=cubic:" + ":".join(corners) +
        f",scale=720:{h}:flags=lanczos,setsar=1,pad=720:1280:0:{top}:0x{s['matte']}"
    )


def run_ffmpeg(ff, args):
    p = subprocess.run([ff, "-v", "error", "-nostdin", "-hide_banner", "-n", *args],
                       capture_output=True)
    if p.returncode:
        raise ValueError("Logbook encode failed. " + p.stderr.decode("utf8", "replace")[-800:])


def picture(ff, folder, data, titles):
    assets = folder / "assets" / "logbook"
    (folder / "picture").mkdir()
    plate = folder / "picture" / "clean.mp4"
    bare = folder / "picture" / "camera.mp4"
    total = len(PANELS)
    inputs = []
    for name in ("logbook.jpg", "marks.png"):
        inputs += ["-protocol_whitelist", "file", "-f", "image2", "-pattern_type", "none",
                   "-framerate", "24", "-i", str(assets / name)]
    graph = [
        f"[0:v]format=yuv444p,split={total}" + "".join(f"[p{i}]" for i in range(total)),
        f"[1:v]format=rgba,split={total}" + "".join(f"[t{i}]" for i in range(total)),
    ]
    column = 0 if titles == "zh" else 720
    for i, s in enumerate(data["shots"]):
        graph.append(f"[p{i}]" + camera(s) + f"[v{i}]")
        graph.append(f"[t{i}]crop=720:1280:{column}:{i * 1280},format=yuva420p,"
                     f"loop=loop={s['frames']-1}:size=1:start=0,settb=1/24,setpts=N[m{i}]")
    for prefix in ("m", "v"):
        refs = "".join(f"[{prefix}{i}]" for i in range(total))
        graph.append(refs + f"concat=n={total}:v=1:a=0[{prefix}]")
    # Reuse the exact frame pixels under each piece of type. Painting the matte
    # again in the output color space can leave a visible darker strip on paper.
    if titles == "zh":
        graph += ["[v]format=yuv420p,split=4[bare][base][paper0][paper1]",
                  "[base][m]overlay=shortest=1[composed]"]
        hold = sum(s["frames"] for s in data["shots"][:-1])
        for i, (left, width, fraction) in enumerate(((0, 264, .28), (264, 456, .40))):
            at = hold + round(data["shots"][-1]["frames"] * fraction)
            before, after = (("composed", "first"), ("first", "plate"))[i]
            graph.append(f"[paper{i}]crop={width}:142:{left}:920[patch{i}]")
            graph.append(f"[{before}][patch{i}]overlay=x={left}:y=920:shortest=1:"
                         f"enable='gte(n,{hold})*lt(n,{at})'[{after}]")
    else:
        graph += ["[v]format=yuv420p,split=2[bare][base]",
                  "[base][m]overlay=shortest=1[plate]"]
    args = [*inputs, "-filter_complex_threads", "3", "-filter_complex", ";".join(graph)]
    for name, path in (("[bare]", bare), ("[plate]", plate)):
        args += ["-map", name, "-an", "-r", "24", "-c:v", "libx264", "-threads", "2",
                 "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
                 "-movflags", "+faststart", str(path)]
    run_ffmpeg(ff, args)
    run_ffmpeg(ff, [*LOCAL, "-i", str(plate), "-ss", "0.92", "-frames:v", "1",
                    "-threads", "1", "-update", "1", str(folder / "cover.png")])
    return plate


def produce(run, ff, args):
    folder = run / "source"
    assets = folder / "assets" / "logbook"
    assets.mkdir(parents=True)
    names = ["logbook.jpg", "marks.png", "CREDITS.md", "scene.json"]
    for name in names:
        shutil.copyfile(member(args.assets, name), assets / name)
    if digest(assets / "logbook.jpg") != PHOTO:
        raise ValueError("Restore the attributed logbook photograph.")
    data = read_json(assets / "scene.json")
    proof = layout(data, read_json(member(args.assets, "evidence.json")))
    write_new(assets / "evidence.json", dumps(proof))
    write_new(folder / "evidence.json", dumps(proof))
    rows = ["id,in_frame,out_frame,visual,claims"]
    markers = []
    for s in proof["shots"]:
        rows.append(f"{s['id']},{s['in_frame']},{s['out_frame']},archive,{' '.join(s['claims'])}")
        markers.append(dict(at_s=(s["in_frame"] + s["out_frame"]) / (2 * FPS), look_for=s["id"]))
    write_new(folder / "shots.csv", "\n".join(rows) + "\n")
    expected = dict(width=720, height=1280, fps=FPS, duration_s=proof["frames"] / FPS, audio="absent")
    write_new(folder / "cut.json", dumps(dict(schema="cut/1", expected=expected, markers=markers)))
    write_new(folder / "EDIT.md", GUIDE + f"\nPicture type · {args.titles or args.language}\n"
              + f"Soft captions · {'off' if args.no_captions else args.language}\n")
    languages = [args.language, "zh" if args.language == "en" else "en"]
    subs = []
    for lang in languages:
        subs.append("captions/" + lang + ".srt")
        write_new(folder / subs[-1], captions(data, proof, lang))
    titles = args.titles or args.language
    plate = picture(ff, folder, data, titles)
    master = run / "logbook.mp4"
    mux(ff, plate, None, None if args.no_captions else folder / subs[0], master,
        LANGUAGES[args.language])
    spec = dict(
        schema="edit-pack/1", title="The moth in the logbook", guide="EDIT.md",
        picture="picture/clean.mp4", cover="cover.png", shots="shots.csv",
        credits="assets/logbook/CREDITS.md", evidence="evidence.json",
        visuals=["picture/camera.mp4", "assets/logbook/logbook.jpg", "assets/logbook/marks.png"],
        audio={}, captions=subs, caption_languages=[LANGUAGES[x] for x in languages],
        extras=["timeline.otio", "cut.json", "assets/logbook/scene.json", "assets/logbook/evidence.json"],
    )
    manifest = folder / "edit-pack.json"
    write_new(manifest, dumps(spec))
    otio = export(manifest, folder / "timeline.otio")
    report = build(master, manifest, run / "edit.zip", ff)
    report.update(otio=otio, caption=None if args.no_captions else args.language,
                  titles=titles, master=master.name, editorial_review="required")
    write_new(run / "report.json", dumps(report))
    return report


def render(args):
    output = args.output
    if output.exists() or output.is_symlink():
        raise ValueError("Choose a new directory. Existing work was left untouched.")
    ff = executable(args.ffmpeg)
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        report = produce(Path(tmp), ff, args)
        if report["status"] == "passed":
            shutil.copytree(tmp, output)
            report["directory"] = str(output)
        return report


if __name__ == "__main__":
    p = Parser(description=__doc__)
    p.add_argument("output", type=Path, help="New directory for the master, source kit, ZIP and report")
    p.add_argument("--assets", type=Path, default=ASSETS, help="Working copy of assets/logbook")
    p.add_argument("--language", choices=LANGUAGES, default="zh", help="Default captions and type")
    p.add_argument("--titles", choices=LANGUAGES, help="Override the picture language independently")
    p.add_argument("--no-captions", action="store_true", help="Omit the soft track from the MP4 only")
    p.add_argument("--ffmpeg")
    sys.exit(run_report(render, p.parse_args()))
