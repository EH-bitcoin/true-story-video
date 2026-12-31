"""Inspect one local dry take or isolated voice stem. Never modifies or uploads audio."""

import array
import math
import struct
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import LOCAL, Parser, executable, frame_rate, is_number, run_report
from normalize_alignment import control_options, crosscheck
from measure_loudness import NoMeasurement, attach_loudness


def db(peak):
    return round(20 * math.log10(peak), 3) if peak else None


class PCM:
    """Seek on the native sample clock. Keep channels separate, including antiphase stereo."""

    def __init__(self, file):
        self.file = file
        file.seek(0)
        header = file.read(12)
        if header[:4] != b"RIFF" or header[8:] != b"WAVE":
            raise ValueError("FFmpeg did not return a WAV stream.")
        fmt = None
        while True:
            chunk = file.read(8)
            if len(chunk) != 8:
                raise ValueError("Missing PCM data.")
            tag, size = struct.unpack("<4sI", chunk)
            if tag == b"data":
                break
            pos = file.tell()
            if tag == b"fmt " and size >= 16:
                fmt = struct.unpack("<HHIIHH", file.read(16))
            file.seek(pos + size + size % 2)
        if not fmt or fmt[0] not in (3, 65534) or fmt[5] != 32 or min(fmt[1:3]) <= 0:
            raise ValueError("Expected decoded float32 PCM.")
        self.channels, self.hz = fmt[1:3]
        self.stride = 4 * self.channels
        self.start = file.tell()
        available = file.seek(0, 2) - self.start
        nbytes = available if size == 0xFFFFFFFF else size
        if not nbytes:
            raise NoMeasurement("empty_audio", "The audio stream has no decoded samples.")
        if nbytes > available or nbytes % self.stride:
            raise ValueError("Empty or truncated PCM.")
        self.count = nbytes // self.stride
        self.seconds = self.count / self.hz

    def peak(self, first, end):
        a, b = max(0, first), min(end, self.count)
        if b <= a:
            raise ValueError("Window falls outside this recording.")
        self.file.seek(self.start + a * self.stride)
        samples = array.array("f", self.file.read((b - a) * self.stride))
        if sys.byteorder == "big":
            samples.byteswap()
        peak = max(abs(min(samples)), abs(max(samples)))
        if not math.isfinite(peak):
            raise ValueError("Non-finite audio samples.")
        return peak


@contextmanager
def decoded(path, ffmpeg):
    if not path.is_file():
        raise FileNotFoundError(f"Missing local audio file: {path.name}")
    # The short-lived spool bounds memory and allows exact local seek for each splice.
    with tempfile.TemporaryFile() as file:
        cmd = [
            executable(ffmpeg),
            "-nostdin",
            "-hide_banner",
            "-v",
            "error",
            "-xerror",
            "-err_detect",
            "explode",
            *LOCAL,
            "-i",
            str(path.resolve()),
            "-map",
            "0:a:0",
            "-vn",
            "-c:a",
            "pcm_f32le",
            "-f",
            "wav",
            "pipe:1",
        ]
        run = subprocess.run(cmd, stdout=file, stderr=subprocess.PIPE)
        if run.returncode:
            if b"matches no streams" in run.stderr.lower():
                raise NoMeasurement("no_audio", "There is no audio stream.")
            raise ValueError("Audio decode failed. " + run.stderr.decode("utf-8", "replace")[-320:])
        yield PCM(file)


def inspect(args):
    fps = frame_rate(args.fps)
    for name in ("min_ms", "long_ms", "expected_seconds"):
        n = getattr(args, name)
        if n is not None and (not is_number(n) or n <= 0):
            raise ValueError(name + " must be finite and positive.")
    if not is_number(args.quiet_db) or args.quiet_db >= 0:
        raise ValueError("quiet-db must be a finite negative sample peak level.")
    if args.text and not args.alignment:
        raise ValueError("Use --text with --alignment on the unedited take.")
    floor = 10 ** (args.quiet_db / 20)
    with decoded(args.audio, args.ffmpeg) as track:
        hz = track.hz
        n = track.count
        width = max(1, round(hz / 100))
        peak = 0
        spans = []
        start = None
        for first in range(0, n, width):
            level = track.peak(first, first + width)
            peak = max(peak, level)
            if level <= floor and start is None:
                start = first
            if level > floor and start is not None:
                spans.append((start, first))
                start = None
        if start is not None:
            spans.append((start, n))
    if not peak and not getattr(args, "loudness", False):
        raise ValueError("The supplied track is digitally silent.")
    head = tail = 0
    pauses, warnings, problems = [], [], []
    if not peak:
        problems.append("The supplied track is digitally silent.")
    for a, b in spans:
        if a == 0:
            head = b / hz
        elif b == n:
            tail = (n - a) / hz
        elif (b - a) * 1000 >= args.min_ms * hz:
            pauses.append(
                dict(
                    start_s=round(a / hz, 6),
                    end_s=round(b / hz, 6),
                    duration_s=round((b - a) / hz, 6),
                    long=(b - a) * 1000 >= args.long_ms * hz,
                )
            )
    if peak >= 0.999:
        warnings.append(
            "Near full scale. Inspect for distortion. Sample peaks alone do not prove clipping."
        )
    if peak <= floor:
        warnings.append("Entire take below the quiet threshold. Recheck the file, gain and threshold.")
    if any(p["long"] for p in pauses):
        warnings.append("Review long low-level spans in context. They can be intentional.")
    if args.expected_seconds and abs(args.expected_seconds - track.seconds) > 1 / fps + 1e-8:
        problems.append("Measured duration differs from expected duration by more than one frame.")
    result = dict(
        status="failed" if problems else "passed",
        listening="required",
        file=args.audio.name,
        seconds=round(track.seconds, 6),
        sample_rate=hz,
        channels=track.channels,
        sample_peak_dbfs=db(peak),
        quiet_db=args.quiet_db,
        window_ms=round(width * 1000 / hz, 5),
        head_s=round(head, 6),
        tail_s=round(tail, 6),
        pauses=pauses,
        warnings=warnings,
        problems=problems,
    )
    if args.alignment:
        result["alignment"] = crosscheck(
            args.alignment, args.text, track.seconds, 1 / fps,
            getattr(args, "provider", None), getattr(args, "control_tag", ()),
        )
        if result["alignment"]["punctuation_overhang_s"]:
            warnings.append("Only the final punctuation extends past the audio. Listen to the final word.")
        warnings.extend(result["alignment"]["warnings"])
    if getattr(args, "loudness", False):
        attach_loudness(result, args.ffmpeg, args.audio, True, track.seconds, bool(peak))
    return result


def main(args):
    try:
        return inspect(args)
    except NoMeasurement as exc:
        result = dict(
            status="failed", kind=exc.kind, reason=str(exc), file=args.audio.name,
            problems=[str(exc)], warnings=[], listening="required",
        )
        if args.loudness:
            attach_loudness(result, args.ffmpeg, args.audio, exc.kind != "no_audio", 0, False)
        return result


if __name__ == "__main__":
    p = Parser(description=__doc__)
    p.add_argument("audio", type=Path)
    p.add_argument("--ffmpeg", help="Local FFmpeg executable")
    p.add_argument(
        "--quiet-db", type=float, default=-42, help="Window sample peak threshold, dBFS (default -42)"
    )
    p.add_argument(
        "--min-ms", type=float, default=200, help="Report internal spans at least this long (200)"
    )
    p.add_argument("--long-ms", type=float, default=900, help="Flag for listening, never auto-cut (900)")
    p.add_argument("--expected-seconds", type=float, help="Expected duration on this clock")
    p.add_argument("--fps", default="24", help="One-frame tolerance, accepts fractions (default 24)")
    p.add_argument(
        "--alignment", type=Path, help="Character, word or phrase alignment JSON for an unedited take"
    )
    p.add_argument("--text", type=Path, help="Compare literal sent text with the alignment")
    control_options(p)
    p.add_argument("--loudness", action="store_true", help="Also measure integrated LUFS and true peak")
    sys.exit(run_report(main, p.parse_args()))
