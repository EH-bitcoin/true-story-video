"""Find possible off-by-one native renders against a synchronized reference. Source checkout only."""
import math
import operator
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/true-story-video-open/scripts"))
from runtime import LOCAL, Parser, digest, executable, run_report

W, H, LIMIT = 108, 192, 7200
SIZE = W * H


def decode(ff, path):
    if not path.is_file() or path.is_symlink():
        raise ValueError("Supply a regular media file.")
    cmd = [
        ff, "-nostdin", "-hide_banner", "-nostats", "-loglevel", "info", "-xerror",
        "-threads", "1", "-filter_threads", "1", *LOCAL, "-i", str(path.resolve()),
        "-map", "0:v:0", "-vf", f"showinfo,scale={W}:{H}:flags=area,format=gray",
        "-fps_mode", "passthrough", "-threads", "1", "-frames:v", str(LIMIT + 1),
        "-pix_fmt", "gray", "-f", "rawvideo", "pipe:1",
    ]
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=900)
        if p.returncode and b"Unrecognized option 'fps_mode'" in p.stderr:
            pos = cmd.index("-fps_mode")
            cmd[pos:pos+2] = ["-vsync", "0"]
            p = subprocess.run(cmd, capture_output=True, timeout=900)
    except subprocess.TimeoutExpired as error:
        raise ValueError("Decode timed out. Use a shorter matched section.") from error
    if p.returncode or not 0 < len(p.stdout) <= LIMIT * SIZE or len(p.stdout) % SIZE:
        raise ValueError("Cannot decode this picture or over 7200 frames. Try matched shorter exports.")
    log = p.stderr.decode("utf8", "replace")
    stamps = re.findall(r"\bn:\s*(\d+)\s+pts:\s*-?\d+\s+pts_time:([.eE\d+-]+).*?\bs:(\d+x\d+)", log)
    if len(stamps) != len(p.stdout) // SIZE or len(set(s[2] for s in stamps)) != 1:
        raise ValueError("Cannot verify clock or constant dimensions.")
    times = [float(s[1]) for s in stamps]
    if any(int(s[0]) != i or not math.isfinite(times[i]) or (i and times[i] <= times[i-1])
           for i, s in enumerate(stamps)):
        raise ValueError("Unexpected picture timestamps.")
    return memoryview(p.stdout), times, stamps[0][2]


def compare(ref, actual, times, masks):
    n = len(times)
    if not n or len(actual) != n * SIZE or len(ref) != len(actual):
        raise ValueError("Decoded lengths differ.")
    for a, b, y, z in masks:
        if not 0 <= a < b <= n or not 0 <= y < z <= H:
            raise ValueError("Band limits must be ordered, inside the frames and the 192-row grid.")
    events, flat, errors = [], [], []
    for i, t in enumerate(times):
        ignored = [(y, z) for a, b, y, z in masks if a <= i < b]
        keep = [row for row in range(H) if not any(y <= row < z for y, z in ignored)]
        if not keep:
            raise ValueError("No comparable rows left.")
        spans = []
        for row in keep:
            if spans and row == spans[-1][1]:
                spans[-1][1] += 1
            else:
                spans.append([row, row + 1])

        def view(data, j):
            return b"".join(data[j*SIZE+lo*W:j*SIZE+hi*W] for lo, hi in spans)

        target = view(actual, i)

        def error(j):
            return sum(map(abs, map(operator.sub, view(ref, j), target))) / len(target)

        same = error(i)
        errors.append(same)
        if max(target) - min(target) < 12:
            flat.append(i)
        if same > 1.8:
            alternatives = [(error(j), j - i) for j in range(max(0, i-2), min(n, i+3)) if j != i]
            best, offset = min([(same, 0)] + alternatives)
            if best < same * .55:
                events.append(dict(frame=i, second=t, reference_offset=offset,
                                   expected_mae=round(same, 4), best_mae=round(best, 4)))
    return dict(frames=n, mean_mae=round(sum(errors)/n, 5), max_mae=round(max(errors), 5),
                worst_frame=errors.index(max(errors)), possible_temporal_offsets=events,
                low_range_frames=flat, editorial_review="required",
                warnings=["Investigate alternate matches or nearly uniform images."] if events or flat else [])


def review(args):
    ff = executable(args.ffmpeg)
    ref, times, size = decode(ff, args.reference)
    actual, other, shape = decode(ff, args.export)
    if shape != size or len(other) != len(times) or any(abs(x-y) > .0016 for x, y in zip(times, other)):
        raise ValueError("Dimensions, frame counts or presentation timestamps differ.")
    result = compare(ref, actual, times, args.skip_band)
    result.update(reference_sha256=digest(args.reference), export_sha256=digest(args.export),
                  source_size=size, grid=[W, H], ignored_bands=args.skip_band)
    return result


if __name__ == "__main__":
    p = Parser(description=__doc__)
    p.add_argument("reference", type=Path)
    p.add_argument("export", type=Path)
    p.add_argument("--ffmpeg")
    p.add_argument("--skip-band", type=int, nargs=4, action="append", default=[],
                   metavar=("FIRST", "END", "TOP", "BOTTOM"))
    sys.exit(run_report(review, p.parse_args()))
