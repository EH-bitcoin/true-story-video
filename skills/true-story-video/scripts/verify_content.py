"""Compare an independently rebuilt viewing copy against the primary streams of the master."""

import array
import html
import math
import re
import struct
import subprocess
import sys
import tempfile
import unicodedata
from contextlib import contextmanager
from itertools import zip_longest

from review_cut import CUE_RANGE, to_seconds, visible_chars
from review_voice import PCM
from runtime import LOCAL

HZ = 48000
WINDOW = HZ // 2
# Han text can wrap between characters without introducing a word space.
HAN_OR_PUNCT = r"[\u3400-\u9fff\uf900-\ufaff\U00020000-\U000323af、。，！？：；（）《》「」『』“”‘’…—]"
HAN_WRAP = re.compile(rf"(?<={HAN_OR_PUNCT})[ \t]*\n[ \t]*(?={HAN_OR_PUNCT})")


def ff_run(ff, args, output=subprocess.PIPE):
    cmd = [ff, "-hide_banner", "-nostdin", "-nostats", "-v", "info", "-xerror"]
    result = subprocess.run(cmd + args, stdout=output, stderr=subprocess.PIPE)
    if result.returncode:
        raise ValueError(result.stderr.decode("utf-8", "replace")[-450:])
    return result


def picture_check(ff, master, rebuilt, original, times, info, rebuilt_times):
    if any(original[k] != info[k] for k in ("frames", "width", "height")):
        return dict(status="failed", reason="Picture size or frame count changed after rebuild.")
    before, after = original["sample_aspect_ratio"], info["sample_aspect_ratio"]
    if not before or not after:
        raise ValueError("Missing or changing sample aspect ratio. Inspect the display shape.")
    if before != after:
        return dict(
            status="failed",
            reason=f"Sample aspect ratio changed from {before} to {after}. Check the plate's display shape.",
        )
    drifts = [abs(a - b) for a, b in zip(times, rebuilt_times)]
    drifts.append(abs(original["picture_seconds"] - info["picture_seconds"]))
    if max(drifts) > 0.002:
        i = drifts.index(max(drifts))
        return dict(
            status="failed", reason="Picture timing differs by over 2 ms at frame boundary %d." % i,
            boundary=i, drift_s=round(drifts[i], 6),
        )
    # Use a common synthetic index only after comparing real presentation times.
    # This avoids frame repeats by the filter's timestamp synchronizer on VFR clips.
    graph = (
        "[0:V:0]settb=1/25,setpts=N[a];[1:V:0]settb=1/25,setpts=N[b];"
        "[a][b]psnr=stats_file=-"
    )
    run = ff_run(ff, [
        *LOCAL, "-i", str(master), *LOCAL, "-i", str(rebuilt),
        "-filter_complex", graph, "-an", "-f", "null", "-",
    ])
    rows = re.findall(rb"(?m)^n:\s*(\d+)\s+.*?\bpsnr_avg:(\S+)", run.stdout)
    if len(rows) != len(times) or any(int(row[0]) != i + 1 for i, row in enumerate(rows)):
        raise ValueError("Missing frame comparisons. Check FFmpeg's psnr filter.")
    scores = [float(value) for _, value in rows]
    if any(math.isnan(value) or value < 0 for value in scores):
        raise ValueError("Unexpected PSNR measurement.")
    changed = [i for i, value in enumerate(scores) if math.isfinite(value)]
    result = dict(
        method="decoded_frame_psnr", frames_checked=len(scores), different_frames=len(changed),
        max_timing_error_s=round(max(drifts), 6),
    )
    if not changed:
        return dict(status="passed", **result)
    worst = scores.index(min(scores))
    result.update(
        first_frame=changed[0], worst_frame=worst, worst_s=round(times[worst], 6),
        lowest_psnr_db=scores[worst],
    )
    # A full black replacement can still score well against a dark or title-led cut.
    run = ff_run(ff, [
        *LOCAL, "-i", str(rebuilt), "-map", "0:V:0", "-an",
        "-vf", "blackframe=amount=99:threshold=24", "-f", "null", "-",
    ])
    black = set(re.findall(rb"blackframe_\d+ @ [^\]]+\]\s+frame:\s*(\d+)\s+pblack:", run.stderr))
    result["near_black_frames"] = len(black)
    severe = sum(value < 13 for value in scores)
    pos = f"frame {worst} ({times[worst]:.3f} s)"
    if len(black) == len(times) or severe >= 0.1 * len(times):
        problem = "near-black throughout" if len(black) == len(times) else "large sustained differences"
        return dict(
            status="failed", reason=f"Rebuilt picture has {problem}. Check the plate at {pos}.", **result
        )
    return dict(
        status="review_required", can_stage=True,
        reason=f"Picture differs at {pos}. Inspect both exports for burned captions, encoding or a recut.",
        **result,
    )


@contextmanager
def pcm(ff, path):
    # Preserve channels. Mono downmix could conceal swapped or inverted stereo.
    with tempfile.TemporaryFile() as stream:
        ff_run(ff, [
            *LOCAL, "-i", str(path), "-map", "0:a:0", "-vn",
            "-ar", str(HZ), "-c:a", "pcm_f32le", "-f", "wav", "pipe:1",
        ], stream)
        audio = PCM(stream)
        stream.seek(audio.start)
        yield audio


def samples(track, count):
    values = array.array("f", track.file.read(count * track.stride))
    if sys.byteorder == "big":
        values.byteswap()
    if len(values) != count * track.channels:
        raise ValueError("Incomplete decoded mix.")
    return values


def mix_check(ff, master, rebuilt, original, info):
    if not original["nonzero_audio"] and not info["nonzero_audio"]:
        return dict(status="not_applicable", method="silent")
    if not original["nonzero_audio"] or not info["nonzero_audio"]:
        return dict(status="failed", reason="Mixed sound is missing from one export.")
    if abs(original["audio_start_s"] - info["audio_start_s"]) > 0.002:
        return dict(status="failed", reason="Audio start times differ by over 2 ms.")
    with pcm(ff, master) as left, pcm(ff, rebuilt) as right:
        if left.channels != right.channels:
            return dict(status="failed", reason="Audio channel counts differ. Verify the chosen mix.")
        frames = round(original["picture_seconds"] * HZ)
        # Ignore decoder padding beyond picture end. A short common tail is not a free pass.
        length = min(frames, left.count, right.count)
        if length < 1 or frames - length > HZ * 0.002:
            raise ValueError("Audio does not cover the complete picture. Check the last frame.")
        worst = at = error = energy = 0
        for start in range(0, length, WINDOW):
            count = min(WINDOW, length - start)
            a, b = samples(left, count), samples(right, count)
            diff = sum((x - y) ** 2 for x, y in zip(a, b))
            peak = max(sum(x * x for x in a), sum(y * y for y in b))
            if not math.isfinite(diff + peak):
                raise ValueError("Invalid PCM values.")
            energy += peak
            error += diff
            # Bound relative error in very quiet windows at a -60 dBFS reference.
            local = math.sqrt(diff / max(peak, len(a) * 1e-6))
            if local > worst:
                worst, at = local, start
        if not energy:
            raise ValueError("No usable signal inside the picture boundaries.")
        total = math.sqrt(error / energy)
        result = dict(
            method="pcm_relative_rms_error", channels=left.channels, sample_rate=HZ,
            samples_per_channel=length, window_s=WINDOW / HZ, worst_s=at / HZ,
            max_error=round(worst, 6), overall_error=round(total, 6),
        )
        if total > 0.5 or worst > 0.75:
            return dict(
                status="failed", reason=f"Mix differs near {at / HZ:.3f} s. Check the take and sync.",
                **result,
            )
        if total > 0.08 or worst > 0.24:
            return dict(
                status="review_required", can_stage=True,
                reason=f"Compare audio near {at / HZ:.3f} s for compression, gain or a changed edit.",
                **result,
            )
        return dict(status="passed", **result)


def subtitle_cues(ff, path):
    run = ff_run(ff, [*LOCAL, "-i", str(path), "-map", "0:s:0", "-f", "srt", "pipe:1"])
    body = run.stdout.decode("utf-8-sig").replace("\r\n", "\n").strip()
    if not body:
        raise ValueError("The first subtitle track yielded no cues.")
    cues = []
    for i, block in enumerate(re.split(r"\n[ \t]*\n", body), 1):
        lines = block.split("\n")
        if lines[0].strip().isdigit():
            lines = lines[1:]
        match = CUE_RANGE.match(lines[0]) if len(lines) >= 2 else None
        text = "\n".join(lines[1:])
        if not match or not visible_chars(text):
            raise ValueError(f"Unreadable decoded subtitle cue {i}.")
        # Compare the displayed wording independently of simple SRT styling and wrapping.
        text = re.sub(r"(?i)</?(?:i|u|b|font|s)(?:\s[^>]*)?>|\{\\[^}]*\}", "", text)
        text = HAN_WRAP.sub("", unicodedata.normalize("NFC", html.unescape(text)))
        text = " ".join(text.split())
        start = round(to_seconds(match.groups()[:4]) * 1000)
        end = round(to_seconds(match.groups()[4:]) * 1000)
        if end <= start:
            raise ValueError(f"Invalid duration of decoded subtitle cue {i}.")
        cues.append((start, end, text))
    return cues


def caption_check(ff, master, rebuilt, original, info):
    if not original["subtitle_stream"]:
        return dict(status="not_applicable", method="no_master_subtitles")
    left = subtitle_cues(ff, master)
    right = subtitle_cues(ff, rebuilt) if info["subtitle_stream"] else []
    result = dict(method="first_subtitle_srt", master_cues=len(left), rebuilt_cues=len(right))
    for i, (a, b) in enumerate(zip_longest(left, right), 1):
        differences = []
        if not a or not b:
            differences.append("extra" if b else "missing")
        else:
            if a[2] != b[2]:
                differences.append("text")
            if max(abs(a[0] - b[0]), abs(a[1] - b[1])) > 2:
                differences.append("timing")
        if differences:
            at = (a or b)[0] / 1000
            return dict(
                status="review_required", can_stage=bool(right), first_cue=i, first_s=at,
                differences=differences,
                master_range_s=[v / 1000 for v in a[:2]] if a else None,
                rebuilt_range_s=[v / 1000 for v in b[:2]] if b else None,
                reason=f"Check soft caption cue {i} at {at:.3f} s ({', '.join(differences)}). "
                       "Compare the first embedded track and the first listed SRT.",
                **result,
            )
    return dict(status="passed", **result)


def compare(ff, master, rebuilt, original, times, info, rebuilt_times):
    def measure(layer, fn, *args):
        try:
            return fn(ff, master, rebuilt, *args)
        except (ValueError, OSError, ArithmeticError, struct.error) as exc:
            return dict(status="review_required", reason=f"Could not compare {layer}. {exc}")

    picture = measure("picture", picture_check, original, times, info, rebuilt_times)
    mix = measure("mix", mix_check, original, info)
    captions = measure("soft captions", caption_check, original, info)
    pending = [
        part for part in (picture, mix, captions) if part["status"] not in ("passed", "not_applicable")
    ]
    status = "passed"
    if pending:
        status = "failed" if any(p["status"] == "failed" for p in pending) else "review_required"
    return dict(
        status=status, picture=picture, mix=mix, soft_captions=captions,
        can_stage_for_review=bool(pending) and all(p.get("can_stage", False) for p in pending),
    )
