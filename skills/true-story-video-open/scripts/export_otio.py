"""Export hard cuts and aligned stems to an OTIO JSON timeline beside a pack manifest."""

from pathlib import Path
import sys
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import Parser, check_version, dumps, frame_rate, member, read_json, run_report, write_new
from check_evidence import inspect


def span(start, duration, fps):
    def t(n):
        return {"OTIO_SCHEMA": "RationalTime.1", "rate": fps, "value": float(n)}

    return {"OTIO_SCHEMA": "TimeRange.1", "start_time": t(start), "duration": t(duration)}


def item(schema, name, **fields):
    return dict(
        OTIO_SCHEMA=schema,
        name=name,
        source_range=None,
        metadata={},
        effects=[],
        markers=[],
        enabled=True,
        color=None,
        **fields,
    )


def timeline(manifest):
    spec = check_version(read_json(manifest), "edit-pack")
    folder = manifest.parent
    data = read_json(member(folder, spec.get("evidence")))
    proof = inspect(data)
    fps = frame_rate(data["fps"])
    full = data["frames"]

    def clip(name, target, start, end, claims=None):
        member(folder, target)
        ref = dict(
            OTIO_SCHEMA="ExternalReference.1",
            name="",
            metadata={},
            target_url=quote(target, safe="/"),
            available_range=span(0, full, fps),
            available_image_bounds=None,
        )
        c = item(
            "Clip.2",
            name,
            media_references={"DEFAULT_MEDIA": ref},
            active_media_reference_key="DEFAULT_MEDIA",
        )
        c["source_range"] = span(start, end - start, fps)
        if claims:
            c["metadata"]["true_story"] = {"claims": claims}
        return c

    picture = []
    cursor = 0
    for row in data["shots"]:
        a, b = row["in_frame"], row["out_frame"]
        if a > cursor:
            picture.append(clip("Unindexed", spec["picture"], cursor, a))
        picture.append(clip(row["id"], spec["picture"], a, b, row["claims"]))
        cursor = b
    if cursor < full:
        picture.append(clip("Unindexed", spec["picture"], cursor, full))
    tracks = [item("Track.1", "Picture", kind="Video", children=picture)]
    sound = spec["audio"]
    roles = [k for k in sound if k != "mix"] or list(sound)
    for role in roles:
        tracks.append(item("Track.1", role, kind="Audio", children=[clip(role, sound[role], 0, full)]))
    result = dict(
        OTIO_SCHEMA="Timeline.1",
        name=spec.get("title", "True Story Video"),
        global_start_time=None,
        metadata={"true_story": {"evidence": spec["evidence"], "captions": spec["captions"]}},
        tracks=item("Stack.1", "tracks", children=tracks),
    )
    return result, dict(
        frames=full,
        fps=fps,
        video_clips=len(picture),
        audio_tracks=roles,
        warnings=proof["warnings"],
        scope="clean plate cut points and aligned sound layers; SRT sidecars; no native effects",
    )


def export(manifest, output):
    if output.suffix.lower() != ".otio" or output.parent.resolve() != manifest.parent.resolve():
        raise ValueError("Save a new .otio beside the manifest for portable relative media links.")
    body, report = timeline(manifest)
    write_new(output, dumps(body))
    report["output"] = output.name
    return report


if __name__ == "__main__":
    p = Parser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("output", type=Path)
    sys.exit(run_report(lambda a: export(a.manifest, a.output), p.parse_args()))
