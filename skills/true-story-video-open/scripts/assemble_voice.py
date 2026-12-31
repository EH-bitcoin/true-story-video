"""Make a new float32 WAV from insertion-only timing or an explicit sample edit list."""

import array
from contextlib import ExitStack
import shutil
import struct
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_pauses import locate, validate
from review_voice import decoded
from runtime import Parser, check_version, integer, is_number, member, rate, read_json, run_report


def insertion_plan(plan, pcm):
    _, frames, cues, _, edits, _ = validate(plan)
    fps = rate(plan["fps"])
    if "extra_silence" not in plan:
        raise ValueError("Record extra_silence explicitly, or use a voice-edit/1 recipe for cuts.")
    locate(cues, fps, edits)
    if cues[-1]["source_out"] > pcm.seconds + 1 / float(fps):
        raise ValueError("The last phrase extends beyond the original take.")
    end = round(frames * pcm.hz / fps)
    clips = []
    cumulative = previous = 0
    inserts = []
    for when, n in edits:
        cut = round(when * pcm.hz)
        if cut >= pcm.count or (cut <= previous and (inserts or when != 0)):
            raise ValueError("Insertions must land on distinct samples before the end.")
        before = round(cumulative * pcm.hz / fps)
        if cut > previous:
            clips.append((pcm, previous, cut, previous + before, previous > 0, True))
        cumulative += n
        # Round cumulative time once, including on fractional frame rates.
        after = round(cumulative * pcm.hz / fps)
        if after == before:
            raise ValueError("Inserted duration is shorter than one sample.")
        inserts.append(dict(source_sample=cut, at_sample=cut + before, samples=after - before))
        previous = cut
    clips.append(
        (pcm, previous, pcm.count, previous + round(cumulative * pcm.hz / fps), previous > 0, False)
    )
    return end, clips, inserts


def recipe_plan(plan, folder, ff, stack):
    check_version(plan, "voice-edit")
    if set(plan) - {"schema", "sample_rate", "samples", "clips", "fade_ms"}:
        raise ValueError("Unknown voice-edit field.")
    sr = integer(plan.get("sample_rate"), "sample_rate", 1)
    end = integer(plan.get("samples"), "samples", 1)
    rows = plan.get("clips")
    if not isinstance(rows, list) or not rows:
        raise ValueError("List clips in playback order.")
    sources = {}
    clips = []
    for c in rows:
        if not isinstance(c, dict) or set(c) - {
            "source",
            "in_sample",
            "out_sample",
            "at_sample",
            "fade_in",
            "fade_out",
        }:
            raise ValueError("Check clip keys against voice-edit/1.")
        path = member(folder, c.get("source"))
        if path not in sources:
            sources[path] = stack.enter_context(decoded(path, ff))
        pcm = sources[path]
        if pcm.hz != sr or (clips and pcm.channels != clips[0][0].channels):
            raise ValueError("Conform all recordings to one sample rate and channel layout before cutting.")
        a, b, t = [integer(c.get(key), key) for key in ("in_sample", "out_sample", "at_sample")]
        fade_in = c.get("fade_in", True)
        fade_out = c.get("fade_out", True)
        if type(fade_in) is not bool or type(fade_out) is not bool:
            raise ValueError("fade_in and fade_out are booleans.")
        clips.append((pcm, a, b, t, fade_in, fade_out))
    return end, clips, []


def write_audio(out, end, clips, fade):
    base = clips[0][0]
    stride, channels = base.stride, base.channels
    size = end * stride
    if not 0 < size <= 0xFFFFFFFF - 50 or channels not in (1, 2):
        raise ValueError("Use a mono or stereo recording fitting a standard RIFF WAV file.")
    # WAVE_FORMAT_IEEE_FLOAT. No downmix, peak normalization or extra lossy encode.
    out.write(
        struct.pack(
            "<4sI4s4sIHHIIHHH4sII4sI",
            b"RIFF",
            50 + size,
            b"WAVE",
            b"fmt ",
            18,
            3,
            channels,
            base.hz,
            base.hz * stride,
            stride,
            32,
            0,
            b"fact",
            4,
            end,
            b"data",
            size,
        )
    )
    cursor = 0

    def zeros(count):
        while count:
            n = min(count, 65536)
            out.write(bytes(n * stride))
            count -= n

    for pcm, a, b, t, head, tail in clips:
        if not 0 <= a < b <= pcm.count or t < cursor or t + b - a > end:
            raise ValueError(
                "Overlapping or out-of-bounds clip. No implicit trimming. Check source samples and output duration."
            )
        zeros(t - cursor)
        nfade = min(round(fade * pcm.hz / 1000), (b - a) // 2)
        pcm.file.seek(pcm.start + a * stride)
        for first in range(a, b, 65536):
            last = min(first + 65536, b)
            raw = pcm.file.read((last - first) * stride)
            if nfade and ((head and first < a + nfade) or (tail and last > b - nfade)):
                samples = array.array("f", raw)
                if sys.byteorder == "big":
                    samples.byteswap()
                for left, right, rising in ((a, a + nfade, True), (b - nfade, b, False)):
                    if (rising and not head) or (not rising and not tail):
                        continue
                    for i in range(max(first, left), min(last, right)):
                        gain = (i - a if rising else b - 1 - i) / max(1, nfade - 1)
                        for ch in range(channels):
                            samples[(i - first) * channels + ch] *= gain
                if sys.byteorder == "big":
                    samples.byteswap()
                raw = samples.tobytes()
            out.write(raw)
        cursor = t + b - a
    zeros(end - cursor)
    return end - cursor


def assemble(plan_path, output, source=None, ff=None, fade=None):
    if output.suffix.lower() != ".wav" or output.is_symlink() or output.exists():
        raise ValueError("Choose a new .wav output.")
    plan = read_json(plan_path)
    if fade is None:
        fade = plan.get("fade_ms", 5) if isinstance(plan, dict) else 5
    if not is_number(fade) or not 0 <= fade <= 100:
        raise ValueError("Use 0–100 milliseconds of edge fade.")
    if not isinstance(plan, dict):
        raise ValueError("Expected a timing object.")
    with ExitStack() as stack:
        if plan.get("schema") == "voice-edit/1":
            if source:
                raise ValueError("A voice-edit recipe already names its sources.")
            end, clips, edits = recipe_plan(plan, plan_path.parent, ff, stack)
        else:
            if not source:
                raise ValueError("Use --source with an insertion-only timeline.")
            pcm = stack.enter_context(decoded(source, ff))
            end, clips, edits = insertion_plan(plan, pcm)
        base = clips[0][0]
        with tempfile.TemporaryFile() as tmp:
            pad = write_audio(tmp, end, clips, fade)
            tmp.seek(0)
            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open("xb") as destination:
                shutil.copyfileobj(tmp, destination)
        return dict(
            output=output.name,
            sample_rate=base.hz,
            channels=base.channels,
            samples=end,
            seconds=round(end / base.hz, 8),
            inserts=edits,
            end_hold_samples=pad,
            clips=len(clips),
            fade_ms=fade,
            listening="required",
        )


if __name__ == "__main__":
    p = Parser(description=__doc__)
    p.add_argument("plan", type=Path, help="timeline/1 or voice-edit/1")
    p.add_argument("output", type=Path, help="New float32 WAV")
    p.add_argument("--source", type=Path, help="Uncut take for an insertion-only plan")
    p.add_argument("--fade-ms", type=float, help="Small linear fade at cut edges, 0 disables")
    p.add_argument("--ffmpeg")
    sys.exit(
        run_report(lambda a: assemble(a.plan, a.output, a.source, a.ffmpeg, a.fade_ms), p.parse_args())
    )
