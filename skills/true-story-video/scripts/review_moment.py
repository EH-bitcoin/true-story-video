"""Put one disputed interval (optionally two edits) on an offline review page."""
import base64
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from review_cut import decode
from runtime import LOCAL, ROOT, Parser, digest, executable, run_report, write_new


def prep(ff, source, window, marks, before, sound, donor=None):
    if not source.is_file() or source.is_symlink():
        raise ValueError("Use a regular local movie file.")
    measured, times, tail = decode(ff, source, 2)
    times.append(times[-1] + tail)
    a, b = window
    if not 0 <= a < b < len(times) or times[b]-times[a] > 20.00001:
        raise ValueError("Use a nonempty [start, end) inside the clip, at most 20 seconds.")
    if any(not a <= n < b for n in marks.values()):
        raise ValueError("All supplied marks must be in the first interval.")
    # Do not hide timing defects by flattening a VFR or disjoint track for review.
    fps = measured["nominal_fps"]
    if not fps or fps > 120 or any(abs(t - i/fps) > .0016 for i, t in enumerate(times[:-1])):
        raise ValueError("Supply a constant-rate working copy with its own marked frames.")
    if before is not None and not a < before < b:
        raise ValueError("A withheld frame must be strictly inside its window.")
    if donor:
        first_movie, first = donor
        for end, d in [(b, first["end_s"])] + ([(before, first["before_s"])] if before else []):
            if abs((times[end] - times[a]) - (d - first["start_s"])) > .0001:
                raise ValueError("Match the elapsed lengths of both excerpts and leads to reuse sound.")
    voiced = sound != "silent" and (donor is not None or measured["audio_stream"])
    if sound == "first" and not voiced:
        raise ValueError("The first picture must have a usable soundtrack.")
    if voiced and donor is None and (measured["audio_time_jumps"] or measured["audio_start_s"] is None
                   or abs(measured["audio_start_s"]) > .002 or measured["audio_end_s"] is None
                   or times[b]-measured["audio_end_s"] > .025):
        raise ValueError("Resolve the audio offset, gap or short track before a timing comparison.")

    def excerpt(end):
        # Encode a separate lead so a normal seek, pause or stalled tab cannot flash the answer.
        cmd = [ff, "-v", "error", "-nostdin", "-xerror", "-threads", "2", *LOCAL, "-i", str(source.resolve())]
        if donor:
            cmd += ["-threads", "2", *LOCAL, "-i", str(first_movie.resolve())]
        cmd += ["-map", "0:v:0", "-vf", f"trim=start_frame={a}:end_frame={end},setpts=PTS-STARTPTS,"
                "scale=w='min(960,iw)':h='min(960,ih)':force_original_aspect_ratio=decrease,"
                "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-threads", "2",
                "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "fast", "-map_metadata", "-1", "-map_chapters", "-1"]
        if voiced:
            start_s = first["start_s"] if donor else times[a]
            end_s = first["end_s" if end == b else "before_s"] if donor else times[end]
            cmd += ["-map", "1:a:0" if donor else "0:a:0", "-af",
                    f"atrim=start={start_s:.9f}:end={end_s:.9f},asetpts=PTS-STARTPTS", "-c:a", "aac", "-b:a", "160k"]
        else:
            cmd += ["-an"]
        with tempfile.TemporaryDirectory() as td:
            file = Path(td) / "excerpt.mp4"
            proc = subprocess.run(cmd + [str(file)], capture_output=True)
            if proc.returncode:
                raise ValueError("Cannot encode a local review copy. Check FFmpeg and the first streams.")
            if file.stat().st_size > 16*1024*1024:
                raise ValueError("Excerpt exceeds 16 MiB. Select a shorter window.")
            decoded, clocks, _ = decode(ff, file, 2)
            if decoded["frames"] != end-a or decoded["audio_stream"] != voiced or any(
                abs(t - (times[a+i]-times[a])) > .0016 for i, t in enumerate(clocks)
            ):
                raise ValueError("Review export changed the frame clock or dropped a track.")
            return base64.b64encode(file.read_bytes()).decode("ascii")

    data = excerpt(b)
    lead = (dict(before=before, before_s=times[before], lead_mp4=excerpt(before))
            if before is not None else {})
    return dict(source_sha256=digest(source), fps=fps, frames=[a,b], audio=voiced,
                start_s=times[a], end_s=times[b], marks={
                    k: dict(frame=f, second=round(times[f],6), relative=round(times[f]-times[a],6))
                    for k,f in marks.items()
                }, mp4=data, **lead)


def prompts(m, fps):
    questions = []
    if "contact" in m and "shown" in m and m["shown"] < m["contact"]:
        questions.append("effect_before_contact")
    if "cut" in m and "contact" in m and abs(m["cut"]-m["contact"]) <= math.ceil(.12*fps):
        questions.append("cut_near_action")
    if "visible" in m and "contact" in m and m["contact"]-m["visible"] < .3*fps:
        questions.append("little_setup_time")
    if "shown" in m:
        if "caption" in m and m["caption"] < m["shown"]:
            questions.append("early_written_answer")
        if "spoken" in m and 0 <= m["spoken"]-m["shown"] <= 3*fps:
            questions.append("possible_renarration")
    return questions


def review(args):
    if args.out.suffix.lower() != ".html" or args.out.exists() or args.out.is_symlink():
        raise ValueError("Choose a new HTML file.")
    if args.alt_window and not args.alternate:
        raise ValueError("--alt-window needs --alternate.")
    ff = executable(args.ffmpeg)
    m = {k: getattr(args,k) for k in ("visible","contact","shown","spoken","caption","cut")
         if getattr(args,k) is not None}
    if args.sound == "first" and not args.alternate:
        raise ValueError("--sound first compares two pictures.")
    count = 2 if args.alternate else 1
    stops = args.before or [None] * count
    if len(stops) != count:
        raise ValueError("Supply one --before frame for each picture, in input order.")
    clips = [prep(ff, args.movie, args.window, m, stops[0], args.sound)]
    if args.alternate:
        donor = (args.movie, clips[0]) if args.sound == "first" else None
        clips.append(prep(ff, args.alternate, args.alt_window or args.window, {}, stops[1], args.sound, donor))
    checks = prompts(m, clips[0]["fps"])
    page = (ROOT / "assets/moment.html").read_text(encoding="utf8")
    slot = '"__LOCAL_REVIEW__"'
    if page.count(slot) != 1:
        raise ValueError("Unexpected review template.")
    data = json.dumps(dict(clips=clips, cues=checks, sound=args.sound), allow_nan=False, separators=(",",":"))
    write_new(args.out, page.replace(slot, data.replace("<", "\\u003c")))
    for c in clips:
        del c["mp4"]
        c.pop("lead_mp4", None)
    return dict(clips=clips, sound=args.sound, investigate=checks, editorial_review="required", marks_origin="supplied",
                listening="required" if any(e["audio"] for e in clips) else "not_applicable",
                html_sha256=digest(args.out))


if __name__ == "__main__":
    p = Parser(description=__doc__)
    p.add_argument("movie", type=Path)
    p.add_argument("--window", nargs=2, type=int, required=True, metavar=("FIRST", "END"))
    for name in ("visible","contact","shown","spoken","caption","cut"):
        p.add_argument("--"+name, type=int, help="Observed frame in the first movie, zero based")
    p.add_argument("--alternate", type=Path)
    p.add_argument("--alt-window", nargs=2, type=int, metavar=("FIRST","END"))
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--before", type=int, nargs="+", metavar="FRAME",
                   help="Hide the outcome until notes are locked. First withheld absolute frame per input.")
    p.add_argument("--sound", choices=("original", "silent", "first"), default="original",
                   help="Keep each source, remove audio, or reuse input 1 audio for matching durations.")
    p.add_argument("--ffmpeg")
    sys.exit(run_report(review, p.parse_args()))
