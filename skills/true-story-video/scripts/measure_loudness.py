"""Measure one local audio stream using FFmpeg's EBU R128 filter. No gain changes."""

from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import LOCAL, Parser, executable, run_report


class NoMeasurement(ValueError):
    def __init__(self, kind, message):
        super().__init__(message)
        self.kind = kind


def check_audio(has_audio, seconds, nonzero):
    if not has_audio:
        raise NoMeasurement("no_audio", "There is no audio stream.")
    if seconds <= 0:
        raise NoMeasurement("empty_audio", "The audio stream has no decoded samples.")
    if not nonzero:
        raise NoMeasurement("silent", "The decoded audio is digitally silent.")
    if seconds < 0.4:
        raise NoMeasurement("too_short", "Integrated loudness needs a 400 ms audio block.")


def measure(ff, path):
    target = path.resolve(strict=True)
    cmd = [
        ff,
        "-hide_banner",
        "-nostdin",
        "-nostats",
        "-v",
        "info",
        "-xerror",
        *LOCAL,
        "-i",
        str(target),
        "-map",
        "0:a:0",
        "-vn",
        "-af",
        "ebur128=peak=true:framelog=verbose",
        "-f",
        "null",
        "-",
    ]
    run = subprocess.run(
        cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, encoding="utf-8", errors="replace"
    )
    if run.returncode:
        if "matches no streams" in run.stderr.lower():
            raise NoMeasurement("no_audio", "There is no audio stream.")
        if "invalid data found when processing input" in run.stderr.lower():
            raise NoMeasurement("invalid_media", "Invalid media. Check the file and decoder.")
    log = run.stderr.rsplit("Summary:", 1)[-1]

    def value(label, unit):
        m = re.search(
            r"(?m)^\s*" + label + r":\s*([+-]?(?:\d+\.?\d*|inf))\s+" + "(?:" + unit + ")" + r"\b", log
        )
        if run.returncode or "Summary:" not in run.stderr or not m:
            raise ValueError(
                "EBU R128 measurement unavailable. Check the audio and FFmpeg ebur128 filter. " + log[-240:]
            )
        return None if "inf" in m[1] else float(m[1])

    peak = value("Peak", "dBFS|dBTP")
    lufs = value("I", "LUFS")
    spread = value("LRA", "LU")
    if peak is None or lufs is None or lufs <= -70:
        # FFmpeg can report the same gate floor for short, quiet and silent media.
        # Use the decoded sample clock, never the container's picture duration.
        from review_voice import decoded

        with decoded(target, ff) as track:
            nonzero = any(track.peak(i, i + track.hz) for i in range(0, track.count, track.hz))
            check_audio(True, track.seconds, nonzero)
        raise NoMeasurement("below_gate", "No gated integrated loudness for this nonzero audio.")
    return dict(
        integrated_lufs=lufs,
        true_peak_dbtp=peak,
        range_lu=spread,
        method="ffmpeg ebur128 peak=true",
    )


def loudness_report(ff, path, audio=None):
    try:
        if audio is not None:
            check_audio(*audio)
        return dict(status="passed", **measure(executable(ff), path))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        kind = getattr(exc, "kind", "tool_error")
        status = "failed" if audio is None and kind == "invalid_media" else "unavailable"
        return dict(status=status, kind=kind, reason=str(exc))


def attach_loudness(report, ff, path, has_audio, seconds, nonzero):
    """Keep all existing evidence and give technical failures precedence."""
    result = loudness_report(ff, path, (has_audio, seconds, nonzero))
    report["loudness"] = result
    if result["status"] == "unavailable":
        reason = "Loudness unavailable: " + result["reason"]
        report["warnings"].append(reason)
        if report["status"] == "passed":
            report.update(status="unavailable", reason=reason)


if __name__ == "__main__":
    p = Parser(description=__doc__)
    p.add_argument("media", type=Path)
    p.add_argument("--ffmpeg")
    sys.exit(run_report(lambda a: loudness_report(a.ffmpeg, a.media), p.parse_args()))
