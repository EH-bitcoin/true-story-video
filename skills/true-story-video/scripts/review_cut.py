"""Review a local short's primary picture, first audio stream and optional SRTs."""

from bisect import bisect_right
import re
import html
import unicodedata
import shutil
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import LOCAL, Parser, check_version, executable, frame_rate, is_number, read_json, run_report

NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
TIMECODE = r"(\d{2,}):([0-5]\d):([0-5]\d)[,.](\d{3})"
CUE_RANGE = re.compile(r"^\s*" + TIMECODE + r"\s*-->\s*" + TIMECODE + r"(?:\s+.*)?$")
AUDIO_CLOCK_HZ = 48_000
DEFAULT_TOLERANCES = {
    "audio_gap_ms": 2.0,
    "boundary_frames": 1.0,
    "cadence_ms": 1.0,
    "cadence_fraction": 0.02,
    "nominal_fps": 0.01,
}


def read_contract(path):
    spec = {}
    if path:
        spec = check_version(read_json(path), "cut")
    if not isinstance(spec, dict):
        raise ValueError("The contract must be a JSON object.")
    expected, markers = spec.get("expected", {}), spec.get("markers", [])
    if not isinstance(expected, dict) or not isinstance(markers, list):
        raise ValueError("expected must be an object and markers an array.")
    allowed = {"width", "height", "fps", "duration_s", "audio", "continuous_audio"}
    unknown = set(expected) - allowed
    if unknown:
        raise ValueError("Unknown expected field(s): " + ", ".join(sorted(unknown)))
    for key, value in expected.items():
        if key == "audio":
            if value not in ("required", "optional", "absent"):
                raise ValueError("audio must be required, optional or absent.")
        elif key == "fps":
            expected[key] = frame_rate(value)
        elif key == "continuous_audio":
            if not isinstance(value, bool) or (value and expected.get("audio") == "absent"):
                raise ValueError("continuous_audio must be boolean and requires an audio stream when true.")
        elif not is_number(value) or value <= 0 or (key in ("width", "height") and int(value) != value):
            raise ValueError("Invalid expected " + key)
    for marker in markers:
        if not isinstance(marker, dict) or not is_number(marker.get("at_s")) or marker["at_s"] < 0:
            raise ValueError("Each marker needs a finite, nonnegative at_s.")
    overrides = spec.get("tolerances", {})
    if not isinstance(overrides, dict):
        raise ValueError("tolerances must be an object.")
    for key, value in overrides.items():
        if key not in DEFAULT_TOLERANCES:
            raise ValueError("Unknown tolerance: " + key)
        if not is_number(value) or value < 0:
            raise ValueError("Tolerance must be a finite, nonnegative number: " + key)
    return expected, markers, {**DEFAULT_TOLERANCES, **overrides}


def decode_log(ff, video, filters):
    cmd = [
        ff,
        "-hide_banner",
        "-nostdin",
        "-loglevel",
        "info",
        "-nostats",
        "-xerror",
        "-err_detect",
        "explode",
        *LOCAL,
        "-i",
        str(video),
        *filters,
        "-f",
        "null",
        "-",
    ]
    run = subprocess.run(
        cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, encoding="utf-8", errors="replace"
    )
    log = run.stderr
    if run.returncode:
        errors = [
            s
            for s in log.splitlines()
            if any(t in s.lower() for t in ("error", "invalid", "not found", "matches no", "corrupt"))
        ]
        detail = (errors or log.splitlines() or ["no diagnostic"])[-3:]
        raise ValueError("Full decode failed. " + " ".join(detail)[:650])
    return log


def decode(ff, video, audio_gap_ms):
    # Separate decodes keep mutable audio and picture filter log lines from interleaving.
    log = decode_log(ff, video, ["-map", "0:V:0", "-an", "-vf", "showinfo=checksum=0"])
    frames = [s for s in log.splitlines() if "showinfo" in s and re.search(r"\bn:\s*\d+\s+pts:", s)]
    if not frames:
        raise ValueError("The primary video stream yielded zero frames.")
    # Older FFmpeg versions print only four decimal places in pts_time.
    # Read integer ticks on the filter time base whenever it is reported.
    bases = set(re.findall(r"config in time_base:\s*([1-9]\d*/[1-9]\d*)", log))
    if len(bases) > 1:
        raise ValueError("The primary picture changes time base. Inspect segments individually.")
    base = Fraction(next(iter(bases))) if bases else None
    times = []
    sizes = set()
    aspect_ratios = set()
    for frame in frames:
        pts = re.search(r"\bpts_time:\s*(" + NUMBER + ")", frame)
        size = re.search(r"\bs:\s*(\d+)x(\d+)", frame)
        if not pts or not size:
            raise ValueError("FFmpeg did not report readable frame timestamps or dimensions.")
        ticks = re.search(r"\bpts:\s*(-?\d+)", frame)
        times.append(float(int(ticks[1]) * base) if base and ticks else float(pts.group(1)))
        sizes.add(tuple(int(x) for x in size.groups()))
        # The decoded SAR includes container overrides. FFmpeg uses 0/1 for unspecified pixels.
        sar = re.search(r"\bsar:\s*(\d+/[1-9]\d*)", frame)
        if sar:
            ratio = Fraction(sar[1]) or Fraction(1)
            aspect_ratios.add(f"{ratio.numerator}/{ratio.denominator}")
        else:
            aspect_ratios.add(None)
    if len(sizes) != 1:
        raise ValueError("The decoded picture changes dimensions during the film.")
    steps = [b - a for a, b in zip(times, times[1:])]
    if any(delta <= 0 for delta in steps):
        raise ValueError("The decoded picture has repeated or unordered presentation timestamps.")
    rate = re.search(r"config in time_base:.*?frame_rate:\s*(\d+)/([1-9]\d*)", log)
    fps = float(Fraction(int(rate.group(1)), int(rate.group(2)))) if rate else 0
    last = re.search(r"\bduration_time:\s*(" + NUMBER + ")", frames[-1])
    duration = re.search(r"\bduration:\s*(\d+)", frames[-1])
    tail = float(int(duration[1]) * base) if base and duration else (float(last.group(1)) if last else 0)
    if tail <= 0:
        tail = steps[-1] if steps else (1 / fps if fps else 0)
    seconds = times[-1] - times[0] + tail
    if seconds <= 0:
        raise ValueError("The duration of the decoded picture could not be measured.")
    audio_stream = bool(re.search(r"^\s*Stream #0:\d+[^\n]*?: Audio:", log, re.MULTILINE))
    audio_log = ""
    if audio_stream:
        audio_log = decode_log(
            ff,
            video,
            [
                "-map",
                "0:a:0",
                "-vn",
                "-af",
                f"aresample={AUDIO_CLOCK_HZ},asettb=expr=1/{AUDIO_CLOCK_HZ},ashowinfo,astats=metadata=0:reset=0",
            ],
        )
    overall = audio_log.split("] Overall")[-1] if "] Overall" in audio_log else ""
    count = re.search(r"Number of samples:\s*(\d+)", overall)
    peak = re.search(r"Peak level dB:\s*(" + NUMBER + r"|-inf)\b", overall)
    samples = int(count.group(1)) if count else 0
    peak_db = float(peak.group(1)) if peak and peak.group(1) != "-inf" else None
    if audio_stream and samples and peak is None:
        raise ValueError("FFmpeg decoded audio but did not report its peak level.")
    audio_blocks = []
    for line in audio_log.splitlines():
        if "ashowinfo" in line and "nb_samples:" in line:
            block = re.search(r"\bpts:\s*(-?\d+).*?nb_samples:\s*(\d+)", line)
            if not block:
                raise ValueError("Could not read an audio presentation timestamp.")
            audio_blocks.append(tuple(int(x) for x in block.groups()))
    jumps = []
    for (start, count), (following, _) in zip(audio_blocks, audio_blocks[1:]):
        end = start + count
        # Millisecond container time bases can round otherwise continuous PCM boundaries.
        if abs(following - end) * 1000 / AUDIO_CLOCK_HZ > audio_gap_ms:
            jumps.append(
                {
                    "from_s": round(end / AUDIO_CLOCK_HZ - times[0], 6),
                    "to_s": round(following / AUDIO_CLOCK_HZ - times[0], 6),
                    "delta_s": round((following - end) / AUDIO_CLOCK_HZ, 6),
                }
            )
    start_s = round(audio_blocks[0][0] / AUDIO_CLOCK_HZ - times[0], 6) if audio_blocks else None
    end_s = round(sum(audio_blocks[-1]) / AUDIO_CLOCK_HZ - times[0], 6) if audio_blocks else None
    width, height = sizes.pop()
    measured = {
        "width": width,
        "height": height,
        "sample_aspect_ratio": aspect_ratios.pop() if len(aspect_ratios) == 1 else None,
        "frames": len(times),
        "time_base": str(base) if base else None,
        "nominal_fps": round(fps, 5) if fps else None,
        "picture_seconds": round(seconds, 6),
        "audio_stream": audio_stream,
        "subtitle_stream": bool(re.search(r"^\s*Stream #0:\d+[^\n]*?: Subtitle:", log, re.MULTILINE)),
        "decoded_audio_seconds": round(samples / AUDIO_CLOCK_HZ, 5),
        "sample_peak_dbfs": peak_db,
        "nonzero_audio": bool(samples and peak_db is not None),
        "audio_start_s": start_s,
        "audio_end_s": end_s,
        "audio_time_jumps": jumps,
    }
    return measured, [t - times[0] for t in times], tail


def to_seconds(groups):
    h, m, s, ms = map(int, groups)
    return 3600 * h + 60 * m + s + ms / 1000


def visible_chars(text):
    """CPS proxy only. Ignore simple subtitle markup, spaces and combining marks."""
    line = html.unescape(re.sub(r"(?i)</?(?:i|u|b|font|s)(?:\s[^>]*)?>|\{\\[^}]*\}", "", text))
    return sum(
        1
        for c in unicodedata.normalize("NFC", line)
        if not (c.isspace() or unicodedata.category(c) in ("Cf", "Mn", "Me"))
    )


def review_srt(path, seconds, tolerance, problems, notes, limits=None):
    body = path.read_text(encoding="utf-8-sig").strip()
    cues = re.split(r"\n[ \t]*\n", body) if body else []
    previous_start = previous_end = -1
    overlaps = 0
    limits = limits or {}
    peaks = {"cps": 0.0, "lines": 0, "line_chars": 0}
    flagged = []
    for i, cue in enumerate(cues, start=1):
        lines = cue.splitlines()
        if lines and lines[0].strip().isdigit():
            lines = lines[1:]
        match = CUE_RANGE.match(lines[0]) if len(lines) >= 2 else None
        if not match or not any(line.strip() for line in lines[1:]):
            problems.append(f"{path.name} cue {i} has an invalid time range or empty text.")
            continue
        start = to_seconds(match.groups()[:4])
        end = to_seconds(match.groups()[4:])
        if start < previous_start or end <= start or start >= seconds or end > seconds + tolerance:
            problems.append(
                f"{path.name} cue {i} violates cue order or the picture boundary ({start:.3f}–{end:.3f}s)."
            )
        lengths = [visible_chars(line) for line in lines[1:]]
        if not sum(lengths) or any(CUE_RANGE.match(line) for line in lines[1:]):
            problems.append(
                f"{path.name} cue {i} has no visible text or another timecode without a blank line."
            )
        if end > start:
            values = {
                "cps": sum(lengths) / (end - start),
                "lines": len(lengths),
                "line_chars": max(lengths),
            }
            exceeded = []
            for key, value in values.items():
                peaks[key] = max(peaks[key], round(value, 2))
                if limits.get(key) is not None and value > limits[key] + 1e-8:
                    exceeded.append(f"{key} {value:.2f} > {limits[key]}")
            if exceeded:
                flagged.append(i)
                notes.append(
                    f"{path.name} cue {i} at {start:.3f}s, check readability ({', '.join(exceeded)})."
                )
        if start < previous_end:
            overlaps += 1
        previous_start, previous_end = start, max(end, previous_end)
    if not cues:
        problems.append(f"{path.name} contains no captions.")
    if overlaps:
        notes.append(
            f"{path.name} has {overlaps} overlapping cues. Inspect their placement and speaker lanes."
        )
    return {
        "file": path.name,
        "cues": len(cues),
        "last_end_s": previous_end if previous_end >= 0 else None,
        "overlaps": overlaps,
        "peak_reading": peaks,
        "reading_review_cues": flagged,
    }


def extract_markers(ff, video, markers, target, times):
    if not markers:
        raise ValueError("Frame extraction needs at least one contract marker.")
    if target.exists():
        raise ValueError("The requested frame directory already exists. Choose a new directory.")
    if not target.parent.is_dir():
        raise ValueError("The parent of the frame directory must exist.")
    indices = [max(0, bisect_right(times, marker["at_s"] + 1e-8) - 1) for marker in markers]
    ordered = sorted(set(indices))
    selection = "+".join(f"eq(n\\,{i})" for i in ordered)
    paths = []
    # Select by decoded frame number. An input seek can skip to the next shot or miss the last frame.
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        stage = Path(temp)
        cmd = [
            ff,
            "-hide_banner",
            "-nostdin",
            "-v",
            "error",
            "-n",
            *LOCAL,
            "-i",
            str(video),
            "-map",
            "0:V:0",
            "-an",
            "-vf",
            "select=" + selection + ",settb=expr=1/1,setpts=N",
            "-r",
            "1",
            "-frames:v",
            str(len(ordered)),
            "-start_number",
            "1",
            str(stage / "review-%06d.png"),
        ]
        run = subprocess.run(cmd, capture_output=True, encoding="utf8", errors="replace")
        frames = sorted(stage.glob("review-*.png"))
        if run.returncode or len(frames) != len(ordered) or any(f.stat().st_size == 0 for f in frames):
            raise ValueError("Could not extract all marked frames. " + run.stderr[-350:])
        sources = dict(zip(ordered, frames))
        for i, (marker, index) in enumerate(zip(markers, indices), 1):
            t = marker["at_s"]
            name = f"{i:02d}-{t:09.3f}.png"
            shutil.copyfile(sources[index], stage / name)
            paths.append(
                {
                    "at_s": t,
                    "frame_start_s": times[index],
                    "file": name,
                    "look_for": marker.get("look_for", ""),
                }
            )
        target.mkdir()
        for row in paths:
            (Path(temp) / row["file"]).replace(target / row["file"])
    return paths


def audio_issues_for(measured, seconds, tolerance, continuous):
    audio_issues = []
    if measured["audio_time_jumps"]:
        first = measured["audio_time_jumps"][0]
        audio_issues.append(
            f"Audio timestamp discontinuity from {first['from_s']:.3f}s to {first['to_s']:.3f}s. Inspect audio_time_jumps."
        )
    if measured["audio_start_s"] is not None:
        if abs(measured["audio_start_s"]) > tolerance or abs(measured["audio_end_s"] - seconds) > tolerance:
            audio_issues.append(
                "The audio timeline starts or ends outside the configured picture boundary tolerance."
            )
    elif continuous:
        audio_issues.append("The requested continuous mix contains no timed audio blocks.")
    return audio_issues


def review(args):
    video = args.video.resolve(strict=True)
    if not video.is_file():
        raise ValueError("The video must be a local file.")
    ff = executable(args.ffmpeg)
    expected, markers, limits = read_contract(args.contract)
    measured, times, tail = decode(ff, video, limits["audio_gap_ms"])
    seconds = measured["picture_seconds"]
    nominal = measured["nominal_fps"]
    frame_time = 1 / nominal if nominal else tail
    tolerance = frame_time * limits["boundary_frames"] + 0.000001
    problems, notes = [], []
    for key in ("width", "height"):
        if key in expected and measured[key] != expected[key]:
            problems.append(f"Expected {key} {expected[key]}, decoded {measured[key]}.")
    if "duration_s" in expected and abs(seconds - expected["duration_s"]) > tolerance:
        problems.append(f"Expected {expected['duration_s']} seconds, decoded {seconds}.")
    if "fps" in expected:
        interval = 1 / expected["fps"]
        steps = [b - a for a, b in zip(times, times[1:])]
        max_interval_error = max(limits["cadence_ms"] / 1000, interval * limits["cadence_fraction"])
        if (nominal and abs(nominal - expected["fps"]) > limits["nominal_fps"]) or any(
            abs(d - interval) > max_interval_error for d in steps
        ):
            problems.append(f"Frame cadence differs from the requested {expected['fps']} fps.")
    audio = expected.get("audio", "optional")
    if audio == "required" and not measured["nonzero_audio"]:
        problems.append(
            "The contract requires audible audio. The audio track is missing, empty or digitally silent."
        )
    if audio == "absent" and measured["audio_stream"]:
        problems.append("The contract asks for a video without an audio track.")
    audio_issues = audio_issues_for(measured, seconds, tolerance, expected.get("continuous_audio"))
    (problems if expected.get("continuous_audio") else notes).extend(audio_issues)
    if any(m["at_s"] >= seconds for m in markers):
        problems.append("At least one review marker falls outside the decoded picture.")
    reading = {key: getattr(args, "max_" + key, None) for key in ("cps", "lines", "line_chars")}
    if any(v is not None for v in reading.values()):
        if not args.srt or any(n is not None and (not is_number(n) or n <= 0) for n in reading.values()):
            raise ValueError("Supply --srt and positive reading limits.")
    subtitles = [review_srt(s, seconds, tolerance, problems, notes, reading) for s in args.srt]
    report = {
        "file": video.name,
        "status": "failed" if problems else "passed",
        "measured": measured,
        "subtitles": subtitles,
        "problems": problems,
        "notes": notes,
    }
    report["warnings"] = notes
    if args.frames:
        valid = [m for m in markers if m["at_s"] < seconds]
        report["review_frames"] = []
        report["skipped_markers"] = [m["at_s"] for m in markers if m["at_s"] >= seconds]
        try:
            report["review_frames"] = extract_markers(ff, video, valid, args.frames, times)
        except (OSError, ValueError) as exc:
            problems.append("Frame extraction: " + str(exc))
            report["status"] = "failed"
    if getattr(args, "loudness", False):
        from measure_loudness import attach_loudness

        attach_loudness(
            report, ff, video, measured["audio_stream"], measured["decoded_audio_seconds"],
            measured["nonzero_audio"],
        )
    return report


def main():
    parser = Parser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument(
        "--srt",
        type=Path,
        action="append",
        default=[],
        help="Check a UTF-8 SRT file. Repeat for multiple languages.",
    )
    parser.add_argument(
        "--max-cps", type=float, help="Flag non-space characters per second over this value"
    )
    parser.add_argument("--max-lines", type=int, help="Flag cues over this many lines")
    parser.add_argument(
        "--max-line-chars", type=int, help="Flag individual lines over this character count"
    )
    parser.add_argument("--contract", type=Path, help="JSON with expected and/or markers.")
    parser.add_argument("--frames", type=Path, help="Extract contract markers into a new directory.")
    parser.add_argument("--ffmpeg", help="Path to an FFmpeg executable.")
    parser.add_argument(
        "--loudness", action="store_true", help="Also measure integrated LUFS and true peak on stream 1."
    )
    return run_report(review, parser.parse_args())


if __name__ == "__main__":
    sys.exit(main())
