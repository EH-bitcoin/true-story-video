"""Inspect one local dry take or isolated voice stem. Never modifies or uploads audio."""
import argparse
import array
import json
import math
import struct
import subprocess
import sys
import tempfile
import unicodedata
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from review_cut import executable, is_number


def frame_rate(value):
    if isinstance(value, str):
        try:
            value = float(Fraction(value))
        except (ValueError, ZeroDivisionError, OverflowError):
            raise ValueError("Use a positive fps or rate such as 30000/1001.") from None
    if not is_number(value) or value <= 0:
        raise ValueError("fps must be finite and positive.")
    return value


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
        nbytes = file.seek(0, 2) - self.start
        if nbytes <= 0 or nbytes % self.stride:
            raise ValueError("Empty or truncated PCM.")
        self.count = nbytes // self.stride
        self.seconds = self.count / self.hz

    def peak(self, first, end):
        a, b = max(0, first), min(end, self.count)
        if b <= a:
            raise ValueError("Window falls outside this recording.")
        self.file.seek(self.start + a * self.stride)
        samples = array.array("f", self.file.read((b-a) * self.stride))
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
        cmd = [executable(ffmpeg), "-nostdin", "-hide_banner", "-v", "error", "-xerror",
               "-err_detect", "explode", "-i", str(path.resolve()), "-map", "0:a:0",
               "-vn", "-c:a", "pcm_f32le", "-f", "wav", "pipe:1"]
        run = subprocess.run(cmd, stdout=file, stderr=subprocess.PIPE)
        if run.returncode:
            raise ValueError("Audio decode failed. " + run.stderr.decode("utf-8", "replace")[-320:])
        yield PCM(file)


def crosscheck(path, text, seconds, tolerance):
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    data = raw.get("alignment", raw) if isinstance(raw, dict) else None
    if not isinstance(data, dict):
        raise ValueError("Expected a character alignment object.")
    chars, starts, ends = (data.get(k) for k in
                          ("characters", "character_start_times_seconds", "character_end_times_seconds"))
    if (not all(isinstance(x, list) and x for x in (chars, starts, ends))
            or len(chars) != len(starts) or len(chars) != len(ends)
            or not all(isinstance(c, str) and c for c in chars)):
        raise ValueError("Character, start and end arrays must have the same nonzero length.")
    prev_a = prev_b = overhang = 0
    for i, (a, b) in enumerate(zip(starts, ends)):
        if not (is_number(a) and is_number(b) and prev_a <= a <= b and b >= prev_b):
            raise ValueError(f"Invalid character times at index {i}. Check the take and the source clock.")
        if b > seconds + tolerance:
            # Some aligners time the terminal stop through a discarded pad.
            if (i != len(chars)-1 or a > seconds or b > seconds+.100001
                    or not all(unicodedata.category(c).startswith("P") for c in chars[i])):
                raise ValueError(f"Character {i} runs beyond the recording.")
            overhang = round(b - seconds, 6)
        prev_a, prev_b = a, b
    if text:
        sent = text.read_text(encoding="utf-8-sig").strip()
        if "".join(chars).replace("\r\n", "\n").strip() != sent:
            raise ValueError("Alignment differs from supplied send text, including control tags.")
    return {"characters": len(chars), "last_s": prev_b, "text_checked": bool(text),
            "punctuation_overhang_s": overhang}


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
            level = track.peak(first, first+width)
            peak = max(peak, level)
            if level <= floor and start is None:
                start = first
            if level > floor and start is not None:
                spans.append((start, first))
                start = None
        if start is not None:
            spans.append((start, n))
    if not peak:
        raise ValueError("The supplied track is digitally silent.")
    head = tail = 0
    pauses, warnings, problems = [], [], []
    for a, b in spans:
        if a == 0:
            head = b / hz
        elif b == n:
            tail = (n-a) / hz
        elif (b-a)*1000 >= args.min_ms*hz:
            pauses.append(dict(start_s=round(a/hz, 6), end_s=round(b/hz, 6),
                               duration_s=round((b-a)/hz, 6), long=(b-a)*1000 >= args.long_ms*hz))
    if peak >= .999:
        warnings.append("Near full scale. Inspect for distortion. Sample peaks alone do not prove clipping.")
    if peak <= floor:
        warnings.append("Entire take below the quiet threshold. Recheck the file, gain and threshold.")
    if any(p["long"] for p in pauses):
        warnings.append("Review long low-level spans in context. They can be intentional.")
    if args.expected_seconds and abs(args.expected_seconds-track.seconds) > 1/fps + 1e-8:
        problems.append("Measured duration differs from expected duration by more than one frame.")
    result = dict(status="failed" if problems else "passed", listening="required", file=args.audio.name,
                  seconds=round(track.seconds, 6), sample_rate=hz, channels=track.channels,
                  sample_peak_dbfs=db(peak), quiet_db=args.quiet_db, window_ms=round(width*1000/hz, 5),
                  head_s=round(head, 6), tail_s=round(tail, 6), pauses=pauses,
                  warnings=warnings, problems=problems)
    if args.alignment:
        result["alignment"] = crosscheck(args.alignment, args.text, track.seconds, 1/fps)
        if result["alignment"]["punctuation_overhang_s"]:
            warnings.append("Only the final punctuation extends past the audio. Listen to the final word.")
    return result


def run_report(fn, args):
    try:
        result = fn(args)
        code = 0 if result["status"] == "passed" else 1
    except OSError as exc:
        result, code = {"status": "unavailable", "reason": str(exc)}, 2
    except (ValueError, OverflowError, struct.error) as exc:
        result, code = {"status": "failed", "reason": str(exc)}, 1
    # Emit UTF-8 even when Windows pipes or an isolated interpreter use the system locale.
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return code


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("audio", type=Path)
    p.add_argument("--ffmpeg", help="Local FFmpeg executable")
    p.add_argument("--quiet-db", type=float, default=-42, help="Window sample peak threshold, dBFS (default -42)")
    p.add_argument("--min-ms", type=float, default=200, help="Report internal spans at least this long (200)")
    p.add_argument("--long-ms", type=float, default=900, help="Flag for listening, never auto-cut (900)")
    p.add_argument("--expected-seconds", type=float, help="Expected duration on this clock")
    p.add_argument("--fps", default="24", help="One-frame tolerance, accepts fractions (default 24)")
    p.add_argument("--alignment", type=Path, help="Character alignment JSON for an unedited take")
    p.add_argument("--text", type=Path, help="Compare literal sent text with the alignment")
    sys.exit(run_report(inspect, p.parse_args()))
