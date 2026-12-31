"""Prepare two local voice excerpts for anonymous, offline A/B playback."""

import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import LOCAL, ROOT, Parser, digest, executable, is_number, run_report, write_new

HZ = 44100
STRIDE = 4  # Stereo signed 16-bit PCM. Keep opposite-phase channels separate.
LIMIT = 20 * HZ
SLOT = '<script id="prepared" type="application/json">'


def bounds(interval, pad):
    if interval is None:
        # One extra sample distinguishes a complete short take from a silent truncation.
        return 0, LIMIT + 1, 0, None
    if not all(is_number(t) for t in interval) or not 0 <= interval[0] < interval[1]:
        raise ValueError("Use finite, ordered, nonnegative start and end seconds.")
    a, b = (round(t * HZ) for t in interval)
    start, end = max(a - pad, 0), b + pad
    if a == b or end - start > LIMIT:
        raise ValueError("Use a nonempty excerpt of at most 20 seconds including context.")
    return start, end, a - start, b - start


def excerpt(ffmpeg, path, index, window):
    start, end, left, right = window
    if str(path).startswith(("\\\\", "//")) or not path.is_file():
        raise FileNotFoundError(f"Input {index} requires a local recording.")
    before = path.stat()
    if before.st_size > 512 * 1024 * 1024:
        raise ValueError(f"Input {index} exceeds 512 MiB. Supply a shorter recording.")
    # Count decoded samples from zero, independent of timestamp offsets or container tags.
    cmd = [
        ffmpeg, "-nostdin", "-hide_banner", "-v", "error", "-xerror", "-err_detect", "explode",
        *LOCAL, "-i", str(path.resolve()), "-map", "0:a:0", "-vn",
        "-af", f"aresample={HZ},atrim=start_sample={start}:end_sample={end}",
        "-ar", str(HZ), "-ac", "2", "-c:a", "pcm_s16le", "-f", "s16le", "pipe:1",
    ]
    try:
        run = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=45)
    except subprocess.TimeoutExpired:
        raise OSError(f"Input {index} timed out. Supply a shorter recording.") from None
    pcm = run.stdout
    if run.returncode or len(pcm) % STRIDE:
        raise ValueError(f"Cannot decode input {index}. Supply local audio supported by FFmpeg.")
    frames = len(pcm) // STRIDE
    if frames > LIMIT:
        raise ValueError("Takes over 20 seconds require --first and --second excerpt ranges.")
    if right is None:
        right = frames
    if not frames or not left < right <= frames:
        raise ValueError(f"Requested line outside input {index}. Check both source times.")
    if not any(pcm[left * STRIDE : right * STRIDE]):
        raise ValueError(f"The selected line in input {index} is silent.")
    source_hash = digest(path)
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError(f"Input {index} changed during preparation.")
    return dict(
        input_index=index,
        source_sha256=source_hash,
        pcm_sha256=hashlib.sha256(pcm).hexdigest(),
        sample_rate=HZ,
        source_start_sample=start,
        frames=frames,
        line_start_sample=left,
        line_end_sample=right,
        pcm=base64.b64encode(pcm).decode("ascii"),
    )


def prepare(args):
    if args.out.suffix.lower() != ".html" or args.out.exists() or args.out.is_symlink():
        raise ValueError("Use a new .html output path.")
    if (args.first is None) != (args.second is None):
        raise ValueError("Supply both --first and --second ranges or omit both for complete samples.")
    if not is_number(args.context) or not 0 <= args.context <= 10:
        raise ValueError("Use 0 to 10 seconds of context per side.")
    pad = round(args.context * HZ)
    windows = [bounds(interval, pad) for interval in (args.first, args.second)]
    template = (ROOT / "assets" / "listen.html").read_text(encoding="utf-8")
    if template.count(SLOT + "</script>") != 1:
        raise ValueError("Expected one empty audio slot in assets/listen.html.")
    ffmpeg = executable(args.ffmpeg)
    clips = [excerpt(ffmpeg, path, i, windows[i - 1]) for i, path in enumerate(args.takes, 1)]
    # Embed only PCM, numeric bounds, digests and a fixed comparison enum. No path or media tags.
    payload = dict(schema="quick-listen/1", comparison=args.comparison, clips=clips)
    data = json.dumps(payload, ensure_ascii=True, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
    html = template.replace(SLOT + "</script>", SLOT + data + "</script>").encode("utf-8")
    if len(html) > 10 * 1024 * 1024:
        raise ValueError("Prepared review exceeds 10 MiB. Shorten both excerpts.")
    write_new(args.out, html)
    for clip in clips:
        del clip["pcm"]
    return dict(
        listening="required",
        comparison_context=args.comparison,
        inputs=clips,
        html_bytes=len(html),
        html_sha256=hashlib.sha256(html).hexdigest(),
        warnings=["The two excerpts have identical PCM. Check both inputs."]
        if clips[0]["pcm_sha256"] == clips[1]["pcm_sha256"] else [],
    )


if __name__ == "__main__":
    p = Parser(description=__doc__)
    p.add_argument("takes", type=Path, nargs=2, metavar="TAKE", help="Two local recordings in input order")
    for option in ("--first", "--second"):
        p.add_argument(option, nargs=2, type=float, metavar=("START", "END"), help="Line in source seconds")
    p.add_argument("--context", type=float, default=2, help="Seconds on each side, default 2 (20 s total limit)")
    p.add_argument("--comparison", choices=("unknown", "same_copy", "rewritten"), default="unknown")
    p.add_argument("--out", type=Path, required=True, help="New offline .html file")
    p.add_argument("--ffmpeg", help="Path to a trusted FFmpeg executable")
    sys.exit(run_report(prepare, p.parse_args()))
