"""Render an editable local shot from images and clips on one frame clock."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import LOCAL, Parser, digest, executable, integer, member, rate, read_json, run_report, write_new
from review_cut import decode

STILLS = {".jpg": "mjpeg", ".jpeg": "mjpeg", ".png": "png", ".webp": "webp", ".bmp": "bmp"}


def fields(obj, allowed, label):
    if not isinstance(obj, dict) or set(obj) - set(allowed.split()):
        raise ValueError("Expected " + label + " fields: " + allowed)
    return obj


def pair(coord, label):
    if not isinstance(coord, list) or len(coord) != 2 or any(
        type(n) is not int or abs(n) > 16384 for n in coord
    ):
        raise ValueError("Expected two bounded integers for " + label)
    return coord


def position(a, b, start, end, ease):
    if a == b:
        return str(a)
    if end - start < 2:
        raise ValueError("A move needs at least two frames.")
    # 'n' in the overlay filter starts at one. enable's 'n' starts at zero.
    u = f"clip((n-1-{start})/{end-start-1},0,1)"
    if ease == "smooth":
        u = f"({u}*{u}*(3-2*{u}))"
    return f"{a}+({b-a})*{u}"


def render(args):
    spec = fields(read_json(args.plan), "schema size fps frames background layers audio marks", "shot")
    if spec.get("schema") != "shot/1":
        raise ValueError("Expected shot/1.")
    root = args.plan.resolve().parent
    out = args.output
    if out.suffix.lower() != ".mp4" or out.exists() or out.is_symlink():
        raise ValueError("Supply a new MP4 output path.")
    w, h = pair(spec["size"], "size")
    fps = rate(spec["fps"])
    n = integer(spec["frames"], "frames", 1)
    if min(w, h) < 16 or max(w, h) > 4096 or w % 2 or h % 2 or w*h > 8847360:
        raise ValueError("Use even dimensions through 4K.")
    if not 1 <= fps <= 120 or n / fps > 60:
        raise ValueError("Use 1–120 fps and a shot of at most one minute.")
    colour = spec.get("background", "#101619")
    if not isinstance(colour, str) or not re.fullmatch("#[a-fA-F0-9]{6}", colour):
        raise ValueError("Use a #RRGGBB background.")
    layers = spec["layers"]
    if not isinstance(layers, list) or not 1 <= len(layers) <= 16:
        raise ValueError("Use 1 to 16 layers.")
    marks = spec.get("marks", {})
    if not isinstance(marks, dict) or len(marks) > 100:
        raise ValueError("marks must be a small object of named frames.")
    events = {}
    for name, f in marks.items():
        if not name.strip() or integer(f, "mark frame") >= n:
            raise ValueError("A mark must name a frame in the shot.")
        events[name] = dict(frame=f, second=round(float(f / fps), 8), sample=round(48000 * f / fps))
    ff = executable(args.ffmpeg)
    cmd = [ff, "-nostdin", "-v", "error", "-xerror", "-filter_complex_threads", "1"]
    clock = f"{fps.numerator}/{fps.denominator}"
    filters = [f"color=c=0x{colour[1:]}:s={w}x{h}:r={clock},trim=end_frame={n},format=rgba[bed0]"]
    inputs = []
    for i, obj in enumerate(layers):
        fields(obj, "file xy to width ease start end in_frame", "layer")
        src = member(root, obj["file"])
        ext = src.suffix.lower()
        start = integer(obj.get("start", 0), "start")
        end = integer(obj.get("end", n), "end")
        width = integer(obj.get("width", w), "width", 2)
        offset = integer(obj.get("in_frame", 0), "in_frame")
        ease = obj.get("ease", "smooth")
        if width > 8192 or not start < end <= n or ease not in ("linear", "smooth"):
            raise ValueError("Invalid layer width, range or ease.")
        xy = pair(obj.get("xy", [0, 0]), "xy")
        target = pair(obj.get("to", xy), "to")
        x, y = [position(a, b, start, end, ease) for a, b in zip(xy, target)]
        if ext in STILLS:
            if offset:
                raise ValueError("in_frame only applies to a video.")
            cmd += ["-protocol_whitelist", "file,pipe", "-f", "image2pipe", "-framerate", clock,
                    "-c:v", STILLS[ext], "-i", str(src)]
            prepare = "trim=end_frame=1,loop=loop=-1:size=1:start=0"
        else:
            if ext not in (".mp4", ".mov", ".mkv", ".webm", ".avi"):
                raise ValueError("Use a supported still or a local video plate.")
            _, times, _ = decode(ff, src, 2)
            if offset+end-start > len(times):
                raise ValueError("Short source clip. Trim the shot or supply the missing frames.")
            if any(abs(secs - float(j / fps)) > 0.0015 for j, secs in enumerate(times)):
                raise ValueError("Use a constant-rate video at the plan's fps. Convert a copy explicitly.")
            cmd += ["-threads", "2", *LOCAL, "-i", str(src)]
            prepare = f"trim=start_frame={offset}:end_frame={offset+end-start}"
        inputs.append({"file": obj["file"], "sha256": digest(src)})
        # Pad to the output clock before enabling the overlay, including a mid-shot entry.
        filters.append(
            f"[{i}:v:0]{prepare},trim=end_frame={end-start},setpts=PTS-STARTPTS,"
            f"scale={width}:-1:flags=lanczos,setsar=1,format=rgba,"
            f"tpad=start={start}:start_mode=clone:stop={n-end}:stop_mode=clone,"
            f"trim=end_frame={n},settb=expr={fps.denominator}/{fps.numerator},setpts=N[l{i}]"
        )
        filters.append(
            f"[bed{i}][l{i}]overlay=x='{x}':y='{y}':eval=frame:format=rgb:"
            f"enable='between(n,{start},{end-1})'[bed{i+1}]"
        )
    filters.append(f"[bed{len(layers)}]format=yuv420p[picture]")
    has_audio = "audio" in spec
    if has_audio:
        obj = fields(spec["audio"], "file in_sample", "audio")
        sound = member(root, obj["file"])
        first = integer(obj.get("in_sample", 0), "48 kHz in_sample")
        samples = round(48000 * n / fps)
        # Verify the decoded input window before AAC packet padding can mask a short take.
        trim = f"aresample=48000,atrim=start_sample={first}:end_sample={first+samples}"
        check = subprocess.run([ff, "-v", "error", "-xerror", "-nostdin", *LOCAL, "-i", str(sound),
                                "-map", "0:a:0", "-af", trim, "-ac", "1", "-f", "s16le", "pipe:1"],
                               capture_output=True)
        if check.returncode or len(check.stdout) != 2 * samples:
            raise ValueError("Missing or short guide audio. Supply the full source window in 48 kHz samples.")
        cmd += LOCAL + ["-i", str(sound)]
        filters.append(
            f"[{len(layers)}:a:0]{trim},"
            "asetpts=N/SR/TB[sound]"
        )
        inputs.append({"file": obj["file"], "sha256": digest(sound)})
        for v in events.values():
            v["source_sample"] = first + v["sample"]
    cmd += ["-filter_complex", ";".join(filters), "-map", "[picture]"]
    if has_audio:
        cmd += ["-map", "[sound]", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-map_metadata", "-1", "-r", clock, "-c:v", "libx264", "-threads", "4",
            "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        draft = Path(tmp) / "shot.mp4"
        p = subprocess.run(cmd + [str(draft)], capture_output=True)
        if p.returncode:
            raise ValueError("Render failed: " + p.stderr.decode("utf-8", "replace")[-900:])
        data, times, _ = decode(ff, draft, 2)
        if (data["frames"], data["width"], data["height"]) != (n, w, h) or any(
            abs(secs - float(j / fps)) > 0.0015 for j, secs in enumerate(times)
        ):
            raise ValueError("Rendered frame clock differs from the plan.")
        if has_audio and (not data["audio_stream"] or data["audio_time_jumps"] or data["audio_end_s"] is None
                          or abs(data["audio_end_s"] - float(n / fps)) > .025):
            raise ValueError("Check guide audio length and continuity. Supply the full source window.")
        write_new(out, draft.read_bytes())
    return dict(inputs=inputs, plan_sha256=digest(args.plan), output_sha256=digest(out),
                marks=events, measured=data, editorial_review="required",
                listening="required" if has_audio else "not_applicable")


if __name__ == "__main__":
    parser = Parser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--ffmpeg")
    sys.exit(run_report(render, parser.parse_args()))
