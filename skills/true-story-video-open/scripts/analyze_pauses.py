"""Audit one speaker's phrase times, explicit silence edits and action/caption leads."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import Parser, check_version, frame_rate, integer, is_number, rate, read_json, run_report
from review_voice import decoded, db


def interval(c, left, right, limit):
    a, b = integer(c.get(left), left), integer(c.get(right), right)
    if not a < b <= limit:
        raise ValueError(f"Invalid {left}/{right} interval for {c['id']}.")
    return a, b


def validate(data):
    if not isinstance(data, dict):
        raise ValueError("Supply one timeline object.")
    check_version(data, "timeline")
    fps = frame_rate(data.get("fps"))
    frames = integer(data.get("frames"), "frames", 1)
    cues = data.get("subs")
    if not isinstance(cues, list) or not cues or not all(isinstance(c, dict) for c in cues):
        raise ValueError("Expected at least one phrase in subs.")
    source = any(k in c for k in ("source_in", "source_out") for c in cues)
    used = set()
    end, raw_end = 0, 0
    for c in cues:
        name = c.get("id")
        if not isinstance(name, str) or not name.strip() or name in used:
            raise ValueError("Each phrase needs a unique text id.")
        used.add(name)
        a, b = interval(c, "onset", "offset", frames)
        if a < end:
            raise ValueError(f"Overlapping or unordered narration at {name}. Audit one speaker at a time.")
        end = b
        if "a" in c or "b" in c:
            interval(c, "a", "b", frames)
        if source:
            lo, hi = c.get("source_in"), c.get("source_out")
            if not (is_number(lo) and is_number(hi) and raw_end <= lo < hi):
                raise ValueError(f"Check the ordered source seconds for {name}.")
            raw_end = hi
    edits = data.get("extra_silence", [])
    if not isinstance(edits, list) or ("extra_silence" in data and not source):
        raise ValueError("extra_silence requires source times and a list of [raw_second, frames].")
    prev = -1
    for pair in edits:
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("Expected [raw_second, added_frames].")
        time, count = pair
        if not is_number(time) or time < 0 or time <= prev:
            raise ValueError("Splice times must be unique, increasing and nonnegative.")
        integer(count, "inserted frames", 1)
        prev = time
    beats = data.get("beats", [])
    if not isinstance(beats, list):
        raise ValueError("beats must be a list.")
    by_id = {}
    for b in beats:
        name = b.get("after") if isinstance(b, dict) else None
        if not isinstance(name, str) or name not in used or name == cues[-1]["id"] or name in by_id:
            raise ValueError("Each beat must identify one unique existing internal gap by after.")
        if "event_frame" in b and integer(b["event_frame"], "event_frame") >= frames:
            raise ValueError("Event outside the film.")
        for k in ("purpose", "note"):
            if k in b and (not isinstance(b[k], str) or not b[k].strip()):
                raise ValueError(f"{name} requires a nonempty {k}.")
        by_id[name] = b
    return fps, frames, cues, source, edits, by_id


def locate(cues, fps, edits):
    """Map an insertion-only edit. Never infer inserted silence by subtracting rounded times."""
    added, splices = [], []
    j = cumulative = 0
    for i, c in enumerate(cues):
        count = 0
        for src, dst in (("source_in", "onset"), ("source_out", "offset")):
            # Onset is inclusive. An insert right at the offset belongs in the following gap.
            inside = src == "source_out"
            while j < len(edits):
                at, n = edits[j]
                if at > c[src] or (inside and at == c[src]):
                    break
                splices.append(
                    {
                        "after": cues[i - 1]["id"] if i and not inside else None,
                        "inside": c["id"] if inside else None,
                        "source_s": at,
                        "frames": n,
                        "edit_start_frame": round(at * fps) + cumulative,
                        "review": True if inside else None,
                    }
                )
                cumulative += n
                if not inside:
                    count += n
                j += 1
            if abs(c[src] * fps + cumulative - c[dst]) > 1.000001:
                raise ValueError(
                    f"{c['id']} {dst} disagrees with the source plus recorded inserts. "
                    "For trims, pickups or retiming, omit extra_silence and audit the final clock."
                )
        added.append(count)
    if j < len(edits):
        raise ValueError("An insert follows the last phrase. Track the end hold separately.")
    return added, splices


def verify_inserts(pcm, splices, fps, ceiling=-60):
    """Test the interior of exact inserts. A normal speech gap can contain breaths."""
    if not is_number(ceiling) or ceiling >= 0:
        raise ValueError("Use a negative silence threshold in dBFS.")
    cumulative = 0
    for row in splices:
        anchor = round(row["source_s"] * pcm.hz)
        a = anchor + round(cumulative * pcm.hz / fps)
        cumulative += row["frames"]
        b = anchor + round(cumulative * pcm.hz / fps)
        if b > pcm.count or b <= a:
            raise ValueError("The recorded insertion falls outside the narration stem.")
        edge = min(round(0.005 * pcm.hz), (b - a) // 4)
        peak = pcm.peak(a + edge, b - edge)
        row["stem_peak_dbfs"] = db(peak)
        if peak > 10 ** (ceiling / 20):
            raise ValueError(
                f"Expected inserted silence at {a / pcm.hz:.5f}–{b / pcm.hz:.5f}s in the narration stem, measured {db(peak)} dBFS. Check the export and the edit record."
            )


def compare_event(g, name, b, caption, event, warnings):
    if event is not None:
        g["event_frame"] = event
        g["voice_after_event_frames"] = b - event
        g["caption_after_event_frames"] = caption - event if caption is not None else None
        if b < event:
            warnings.append(
                f"{name} · Speech at frame {b} precedes the action at {event}. Check the reveal."
            )
        if caption is not None and caption < event:
            warnings.append(
                f"{name} · Next caption at frame {caption} precedes the action at {event}. Check the reveal."
            )


def partial(args):
    if args.timeline or args.source or args.stem or args.focus:
        raise ValueError("Use --gap alone or supply a full timeline, not both.")
    fps = frame_rate(args.fps)
    a, b = [integer(v, "frame") for v in args.gap]
    if b < a:
        raise ValueError("The next speech starts before the previous exclusive end.")
    src = args.source_gap
    if src is not None and (not is_number(src) or src < 0):
        raise ValueError("Use a non-negative source interval in seconds.")
    for v in (args.event_frame, args.caption_frame):
        if v is not None:
            integer(v, "frame")
    g = dict(
        previous_out=a,
        next_onset=b,
        gap_frames=b - a,
        gap_s=round((b - a) / fps, 6),
        source_gap_s=src,
        added_frames=None,
        caption_frame=args.caption_frame,
    )
    warnings = []
    compare_event(g, "Gap", b, args.caption_frame, args.event_frame, warnings)
    return dict(
        status="passed",
        scope="partial",
        fps=fps,
        gaps=[g],
        inserted_frames=None,
        listening="required",
        warnings=warnings,
        source_checked=False,
        stem_checked=False,
    )


def inspect(args):
    if getattr(args, "gap", None):
        return partial(args)
    if any(
        getattr(args, k, None) is not None for k in ("fps", "source_gap", "caption_frame", "event_frame")
    ):
        raise ValueError("The standalone frame options require --gap.")
    data = read_json(args.timeline)
    fps, frames, cues, source, edits, beats = validate(data)
    if not is_number(args.cut_db) or args.cut_db >= 0:
        raise ValueError("cut-db must be a finite negative level.")
    mapped = "extra_silence" in data
    added, splices = locate(cues, fps, edits) if mapped else (None, [])
    internal = sum(s["frames"] for s in splices if s["inside"])
    warnings = [
        f"{s['inside']} · source {s['source_s']:.3f}s · added {s['frames']} frames inside speech. Listen across the splice."
        for s in splices
        if s["inside"]
    ]
    if args.source:
        if not source:
            raise ValueError("Need source_in and source_out to audit raw audio.")
        with decoded(args.source, args.ffmpeg) as pcm:
            if cues[-1]["source_out"] > pcm.seconds + 1 / fps:
                raise ValueError("The phrase data extend beyond the supplied source.")
            for splice in splices:
                if splice["source_s"] == 0:
                    continue  # Pre-roll is not a cut in the source.
                mid, radius = round(splice["source_s"] * pcm.hz), max(1, round(pcm.hz * 0.005))
                if mid >= pcm.count:
                    raise ValueError(
                        "Insertion point is at or beyond the end of this recording. Use an end hold."
                    )
                peak = pcm.peak(mid - radius, mid + radius)
                splice["peak_dbfs"] = db(peak)
                active = peak > 10 ** (args.cut_db / 20)
                splice["review"] = bool(splice["inside"]) or active
                if active:
                    label = splice["inside"] or splice["after"] or "Head"
                    warnings.append(
                        f"{label} · source {splice['source_s']:.3f}s. Active audio near the splice. Listen to breaths and word endings."
                    )
    stem = getattr(args, "stem", None)
    if stem:
        with decoded(stem, args.ffmpeg) as pcm:
            if abs(pcm.seconds - frames / fps) > 1 / fps + 1e-6:
                raise ValueError("The narration stem duration differs from this timeline.")
            verify_inserts(pcm, splices, rate(data["fps"]), getattr(args, "silence_db", -60))
        if not mapped:
            warnings.append("No insertion map. Only the narration duration was checked.")
    gaps = []
    for i, (left, right) in enumerate(zip(cues, cues[1:]), 1):
        name = left["id"]
        beat = beats.get(name, {})
        event = beat.get("event_frame")
        a, b = left["offset"], right["onset"]
        g = dict(
            after=name,
            before=right["id"],
            gap_frames=b - a,
            gap_s=round((b - a) / fps, 6),
            source_gap_s=round(right["source_in"] - left["source_out"], 6) if source else None,
            added_frames=added[i] if mapped else None,
            purpose=beat.get("purpose"),
            note=beat.get("note"),
            listen_from_s=round(left["onset"] / fps, 6),
            listen_to_s=round(right["offset"] / fps, 6),
        )
        compare_event(g, name, b, right.get("a"), event, warnings)
        if g["added_frames"] and not beat.get("purpose"):
            warnings.append(f"{name} · Explain the inserted time after {a / fps:.3f}s on the final clock.")
        gaps.append(g)
    if args.focus:
        gaps = [g for g in gaps if g["after"] in args.focus]
        if len(gaps) != len(set(args.focus)):
            raise ValueError("Each --focus must name a phrase followed by another phrase.")
        splices = [p for p in splices if (p["after"] or p["inside"]) in args.focus]
    return dict(
        status="passed",
        listening="required",
        fps=fps,
        frames=frames,
        cues=len(cues),
        seconds=round(frames / fps, 6),
        inserted_frames=sum(added) + internal if mapped else None,
        inside_phrase_frames=internal if mapped else None,
        added_head_frames=added[0] if mapped else None,
        gaps=gaps,
        splices=splices,
        source_checked=bool(args.source),
        stem_checked=bool(stem),
        inserts_verified=len(edits) if stem and mapped else None,
        warnings=warnings,
    )


if __name__ == "__main__":
    p = Parser(description=__doc__)
    p.add_argument(
        "timeline", type=Path, nargs="?", help="Single-speaker timeline JSON with speech frame bounds"
    )
    p.add_argument(
        "--gap",
        nargs=2,
        metavar=("PREVIOUS_OUT", "NEXT_ONSET"),
        type=int,
        help="Partial brief: exclusive end and next onset, in frames",
    )
    p.add_argument("--fps", help="Frame rate for --gap, e.g. 30 or 30000/1001")
    p.add_argument("--event-frame", type=int, help="Action or reveal frame for --gap")
    p.add_argument("--caption-frame", type=int, help="Next caption onset for --gap")
    p.add_argument(
        "--source-gap", type=float, help="Known original gap in seconds, without inferring extra silence"
    )
    p.add_argument("--focus", action="append", help="Only list intervals after this cue ID. Repeatable.")
    p.add_argument("--source", type=Path, help="Check ±5 ms at each insert against the unedited take")
    p.add_argument(
        "--stem", type=Path, help="Check actual quiet inserts on the isolated final narration stem"
    )
    p.add_argument(
        "--silence-db",
        type=float,
        default=-60,
        help="Peak ceiling inside explicitly inserted silence (dBFS)",
    )
    p.add_argument("--cut-db", type=float, default=-36, help="Review splice windows above this peak dBFS")
    p.add_argument("--ffmpeg", help="Path to FFmpeg for --source")
    args = p.parse_args()
    if not args.timeline and not args.gap:
        p.error("Provide a timeline or --gap PREVIOUS_OUT NEXT_ONSET --fps RATE.")
    if args.gap and not args.fps:
        p.error("--gap requires --fps.")
    sys.exit(run_report(inspect, args))
