"""Check that a final MP4 and an independently delivered edit ZIP belong together."""

import re
import array
import math
import shutil
import subprocess
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path, PurePosixPath
from types import SimpleNamespace

# Resolve the bundled helper even when Python runs with -I and omits the script directory.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from review_cut import DEFAULT_TOLERANCES, audio_issues_for, decode, review_srt
from runtime import (
    LOCAL,
    Parser,
    digest,
    executable,
    read_json,
    relative_name,
    run_report,
)
from check_evidence import inspect as check_evidence
from rebuild_cut import archive_index, rebuild
from verify_content import compare


def check_recipe(path, indexed, require, materialize, ff, stem):
    """An explicit assembly recipe promises a PCM-equivalent, unprocessed voice stem."""
    import review_voice
    from assemble_voice import assemble

    if not stem:
        raise ValueError("Provide audio.narration when indexing a voice recipe.")
    recipe = read_json(path)
    if recipe.get("schema") != "voice-edit/1" or not isinstance(recipe.get("clips"), list):
        raise ValueError("Expected a voice-edit/1 recipe.")
    if len(recipe["clips"]) > 10000:
        raise ValueError("Use shorter edit sections for this reviewer.")
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        # Remap user-supplied paths to private filenames without extracting a directory tree.
        from runtime import dumps, write_new

        table = {}
        for row in recipe["clips"]:
            name = relative_name(row.get("source"))
            absolute = require(str(PurePosixPath(indexed).parent / name))
            if absolute not in table:
                k = len(table)
                local = materialize(absolute, f"take-{k}")
                safe = f"input-{k}.audio"
                shutil.copyfile(local, folder / safe)
                table[absolute] = safe
            row["source"] = table[absolute]
        plan = folder / "check.json"
        write_new(plan, dumps(recipe))
        generated = folder / "reference.wav"
        assemble(plan, generated, ff=ff)
        with review_voice.decoded(generated, ff) as a, review_voice.decoded(stem, ff) as b:
            if (a.hz, a.channels, a.count) != (b.hz, b.channels, b.count):
                raise ValueError("Voice recipe and narration differ in rate, samples or channels.")
            a.file.seek(a.start)
            b.file.seek(b.start)
            error = 0
            for i in range(0, a.count, 16384):
                size = min(16384, a.count - i) * a.stride
                left, right = a.file.read(size), b.file.read(size)
                if left == right:
                    continue
                x, y = array.array("f", left), array.array("f", right)
                if sys.byteorder == "big":
                    x.byteswap()
                    y.byteswap()
                if any(not math.isfinite(v) for q in (x, y) for v in q):
                    raise ValueError("Non-finite samples in assembly check.")
                error = max(error, max(abs(u - v) for u, v in zip(x, y)))
                if error > 0.0001:
                    raise ValueError(
                        f"Narration differs from the voice recipe near sample {i}. Check cuts, fades and source identity."
                    )
            return dict(samples=a.count, sample_rate=a.hz, channels=a.channels, max_abs_error=error)


def comparison_options(spec):
    """Custom speech labels travel with the comparison, outside the file-role map."""
    from normalize_alignment import control_tag

    if "alignment_controls" not in spec:
        return {}
    opt = spec["alignment_controls"]
    files = spec.get("voice_sources")
    if not isinstance(files, dict) or not {"take", "alignment", "text"} <= files.keys():
        raise ValueError("alignment_controls requires the take, alignment and sent text in voice_sources.")
    if not isinstance(opt, dict) or not opt or set(opt) - {"provider", "control_tags"}:
        raise ValueError("Use provider or control_tags in alignment_controls.")
    if "provider" in opt and opt["provider"] != "elevenlabs":
        raise ValueError("Unexpected provider in alignment_controls.")
    if "control_tags" in opt:
        tags = opt["control_tags"]
        if not isinstance(tags, list) or not 1 <= len(tags) <= 32 or not all(isinstance(t, str) for t in tags):
            raise ValueError("Use 1 to 32 explicit text labels in control_tags.")
        if len({control_tag(t) for t in tags}) != len(tags):
            raise ValueError("Duplicate control_tags in alignment_controls.")
    return opt


def check_sources(sources, require, materialize, ff, master, stem=None, controls=None):
    """Check only declared assets. A raw take can be shorter than the final stem."""
    import review_voice
    import analyze_pauses

    keys = {"take", "text", "spoken", "alignment", "timeline", "notes", "recipe"}
    if not isinstance(sources, dict) or not sources or set(sources) - keys:
        raise ValueError("Use a nonempty voice_sources object with known source roles.")
    files = {k: materialize(require(v), "voice-" + k) for k, v in sources.items()}
    for role in ("text", "spoken", "notes"):
        if role in files and not files[role].read_text(encoding="utf-8-sig").strip():
            raise ValueError("Empty voice document: " + role)
    if "alignment" in files and "take" not in files:
        raise ValueError("Source alignment requires its corresponding take.")
    take = files.get("take")
    result = {"listening": "required", "warnings": [], "roles": sorted(files)}
    if take:
        raw = review_voice.inspect(
            SimpleNamespace(
                audio=take,
                ffmpeg=ff,
                alignment=files.get("alignment"),
                provider=(controls or {}).get("provider"),
                control_tag=(controls or {}).get("control_tags", ()),
                text=files.get("text") if "alignment" in files else None,
                fps=master["nominal_fps"] or 24,
                min_ms=200,
                long_ms=900,
                quiet_db=-42,
                expected_seconds=None,
            )
        )
        result["source_seconds"] = raw["seconds"]
        if "alignment" in raw:
            result["alignment"] = raw["alignment"]
        if controls:
            result["alignment_controls"] = controls
            result["warnings"].append("Explicit delivery controls applied. Review the labels against the original.")
        result["warnings"].extend(raw["warnings"])
    if "timeline" in files:
        plan = files["timeline"]
        obj = read_json(plan)
        rows = obj.get("subs") if isinstance(obj, dict) else None
        has_source_clock = isinstance(rows, list) and any(
            isinstance(c, dict) and ("source_in" in c or "source_out" in c) for c in rows
        )
        if isinstance(obj, dict) and obj.get("extra_silence") and stem is None:
            raise ValueError("Index audio.narration to verify inserted silence on the actual stem.")
        timing = analyze_pauses.inspect(
            SimpleNamespace(
                timeline=plan,
                source=take if has_source_clock else None,
                ffmpeg=ff,
                cut_db=-36,
                focus=None,
                stem=stem if ("recipe" not in files or obj.get("extra_silence")) else None,
            )
        )
        if (
            timing["frames"] != master["frames"]
            or abs(timing["seconds"] - master["picture_seconds"]) > 1 / timing["fps"] + 1e-6
            or (master["nominal_fps"] and abs(timing["fps"] - master["nominal_fps"]) > 0.01)
        ):
            raise ValueError("The voice timeline does not match the master frame count or rate.")
        result["cues"] = timing["cues"]
        result["inserts_verified"] = timing["inserts_verified"]
        result["warnings"].extend(timing["warnings"])
    if "recipe" in files:
        result["recipe_verified"] = check_recipe(
            files["recipe"], sources["recipe"], require, materialize, ff, stem
        )
    return result


def check_assets(master, bundle, ffmpeg, pro=None):
    if not master.is_file() or not bundle.is_file():
        raise FileNotFoundError("Provide both files: the final MP4 and its separate edit ZIP.")
    if master.suffix.lower() != ".mp4":
        raise ValueError("The reviewing master must be an MP4 file.")
    with zipfile.ZipFile(bundle) as archive, tempfile.TemporaryDirectory() as work:
        spec, entries = archive_index(archive)
        if digest(master) != str(spec.get("master_sha256", "")).lower():
            raise ValueError("The master SHA-256 differs from the one in edit-pack.json.")
        if pro is not None:
            if not pro.is_file():
                raise FileNotFoundError("Provide the external Pro project to compare.")
            if pro.suffix.lower() != ".vmg" or not pro.stat().st_size:
                raise ValueError("Expected a nonempty .vmg project.")
            if digest(pro) != str(spec.get("pro_sha256", "")).lower():
                raise ValueError("Missing or mismatched pro_sha256 in edit-pack.json.")

        def require(name):
            name = relative_name(name)
            if name not in entries or not entries[name].file_size:
                raise ValueError(f"Missing or empty file in ZIP: {name}")
            return name

        def path_list(key):
            values = spec.get(key)
            if not isinstance(values, list):
                raise ValueError(f"List the files for {key} in edit-pack.json.")
            return [require(v) for v in values]

        def materialize(name, label):
            # Decode only indexed media and use our own temporary filenames.
            target = Path(work) / (label + PurePosixPath(name).suffix)
            with archive.open(entries[name]) as source, target.open("wb") as out:
                shutil.copyfileobj(source, out)
            return target

        for role in ("picture", "guide", "shots", "credits", "cover"):
            if role not in spec:
                raise ValueError(f"Name the {role} file in edit-pack.json.")
            require(spec.get(role))
        if not path_list("visuals"):
            raise ValueError("List at least one editable visual input or project.")
        captions = path_list("captions")
        audio = spec.get("audio")
        if not isinstance(audio, dict) or any(not key.strip() for key in audio):
            raise ValueError("Give the audio roles as an object, or {} for a silent film.")
        for name in audio.values():
            require(name)
        for name in path_list("extras") if "extras" in spec else []:
            require(name)
        hashes = spec.get("asset_sha256")
        if hashes is not None:
            if not isinstance(hashes, dict) or set(hashes) != (set(entries) - {"edit-pack.json"}):
                raise ValueError("asset_sha256 must cover every asset and exclude edit-pack.json.")
            import hashlib

            for name, sha in hashes.items():
                h = hashlib.sha256()
                with archive.open(entries[require(name)]) as fd:
                    for buf in iter(lambda: fd.read(1048576), b""):
                        h.update(buf)
                if sha != h.hexdigest():
                    raise ValueError("Asset SHA-256 mismatch: " + name)
        bad = None if hashes is not None else archive.testzip()
        if bad:
            raise ValueError(f"CRC check failed for {bad}.")
        ff = executable(ffmpeg)
        gap = DEFAULT_TOLERANCES["audio_gap_ms"]
        picture = materialize(spec["picture"], "picture")
        master_info, times, tail = decode(ff, master, gap)
        plate, plate_times, _ = decode(ff, picture, gap)
        nominal = master_info["nominal_fps"]
        tolerance = (1 / nominal if nominal else tail) + 1e-6
        seconds = master_info["picture_seconds"]
        if plate["audio_stream"]:
            raise ValueError("The editable picture must have no audio stream.")
        if (
            any(plate[key] != master_info[key] for key in ("frames", "width", "height"))
            or abs(plate["picture_seconds"] - seconds) > tolerance
            or any(
                abs((t - times[0]) - (p - plate_times[0])) > tolerance for t, p in zip(times, plate_times)
            )
        ):
            raise ValueError("Picture timing, frame count or dimensions differ from the master.")
        if master_info["nonzero_audio"]:
            if "mix" not in audio or len(audio) < 2:
                raise ValueError(
                    "The master has audio. Supply the approved mix and the named sound layers."
                )
            if len(audio) > 2 and len(set(audio.values())) != len(audio):
                raise ValueError("Supply a distinct file for each layer of a multi-layer mix.")
        elif audio:
            raise ValueError("The master is silent but the manifest declares audio layers.")
        issues = audio_issues_for(master_info, seconds, tolerance, master_info["audio_stream"])
        warnings = []
        summaries = []
        for i, name in enumerate(captions):
            srt = materialize(name, f"captions-{i}")
            current = []
            summary = review_srt(srt, seconds, tolerance, issues, current)
            summary["file"] = name
            summaries.append(summary)
            warnings.extend(note.replace(srt.name, name) for note in current)
        if issues:
            return dict(
                status="failed",
                reason=" ".join(issues),
                problems=issues,
                warnings=warnings,
                measured=master_info,
                subtitles=summaries,
            ), times
        tracks = {}
        for i, name in enumerate(dict.fromkeys(audio.values())):
            track = materialize(name, f"track-{i}")
            check_audio(ff, track, name, seconds, tolerance)
            tracks[name] = track
        report = {
            "status": "passed",
            "frames": plate["frames"],
            "seconds": seconds,
            "caption_files": len(captions),
            "audio_roles": sorted(audio),
            "files": len(entries),
        }
        report.update(
            warnings=warnings,
            measured=master_info,
            subtitles=summaries,
            asset_hashes_checked=hashes is not None,
        )
        if "evidence" in spec:
            doc = read_json(materialize(require(spec["evidence"]), "evidence"))
            report["evidence"] = check_evidence(doc, master=master_info, require=require)
            warnings.extend(report["evidence"]["warnings"])
        if pro is not None:
            report["pro_digest_matched"] = True
        options = comparison_options(spec)
        if "voice_sources" in spec:
            if not audio:
                raise ValueError("Only index voice_sources for a voiced film.")
            report["voice_review"] = check_sources(
                spec["voice_sources"],
                require,
                materialize,
                ff,
                master_info,
                tracks.get(audio.get("narration") or audio.get("voice")),
                controls=options,
            )
            warnings.extend(report["voice_review"]["warnings"])
        if "review_note" in spec:
            report["review_note"] = spec["review_note"]
        return report, times


def pair_report(operation, *args):
    """Preserve CLI stage information on early rejection and keep Python input exceptions."""
    try:
        return operation(*args)
    except (ValueError, OSError, zipfile.BadZipFile, zipfile.LargeZipFile, EOFError, zlib.error) as exc:
        status = "unavailable" if isinstance(exc, OSError) else "failed"
        return dict(
            status=status, reason=str(exc), kind=type(exc).__name__,
            integrity=dict(status=status), rebuild=dict(status="not_run"), content=dict(status="not_run")
        )


def run_check(master, bundle, ffmpeg, pro=None):
    report, times = check_assets(master, bundle, ffmpeg, pro)
    report.update(
        integrity=dict(status=report["status"]),
        rebuild=dict(status="not_run"),
        content=dict(status="not_run"),
        review_required=True,
    )
    if report["status"] != "passed":
        return report
    ff = executable(ffmpeg)
    # Reopen the ZIP after the asset check and discard all previously materialized files.
    with tempfile.TemporaryDirectory() as folder:
        watch = Path(folder) / "rebuilt.mp4"
        try:
            result = rebuild(bundle, watch, ff, include_timing=True)
        except (ValueError, OSError, zipfile.BadZipFile, EOFError, zlib.error) as exc:
            status = "unavailable" if isinstance(exc, OSError) else "failed"
            report.update(status=status, reason=str(exc), rebuild=dict(status=status, reason=str(exc)))
            return report
        rebuilt_times = result.pop("times")
        info = result.pop("measured")
        result.pop("output")
        report["rebuild"] = dict(status="passed", source="zip_only", **result)
        content = compare(ff, master, watch, report["measured"], times, info, rebuilt_times)
        report["content"] = content
        if content["status"] != "passed":
            reasons = [
                content[k]["reason"] for k in ("picture", "mix", "soft_captions")
                if isinstance(content.get(k), dict) and "reason" in content[k]
            ]
            report.update(status="failed", reason=" ".join(reasons), problems=reasons)
        return report


def check_audio(ff, track, name, seconds, tolerance):
    cmd = [
        ff,
        "-hide_banner",
        "-nostdin",
        "-v",
        "info",
        "-xerror",
        *LOCAL,
        "-i",
        str(track),
        "-map",
        "0:a:0",
        "-af",
        "astats=metadata=0:reset=0",
        "-nostats",
        "-progress",
        "pipe:1",
        "-f",
        "null",
        "-",
    ]
    result = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace")
    ends = re.findall(r"^out_time_us=(\d+)", result.stdout, re.M)
    if result.returncode or not ends:
        raise ValueError(f"Could not decode the audio file {name}.")
    if abs(int(ends[-1]) / 1_000_000 - seconds) > tolerance:
        raise ValueError(f"Audio duration differs from the picture in {name}.")
    peaks = re.findall(r"Peak level dB:\s*([^\s]+)", result.stderr)
    if not peaks or all(peak.lower() == "-inf" for peak in peaks):
        raise ValueError(f"The declared audio layer is digitally silent: {name}.")


if __name__ == "__main__":
    parser = Parser(description=__doc__)
    parser.add_argument("master", type=Path)
    parser.add_argument("edit_zip", type=Path)
    parser.add_argument(
        "--pro",
        type=Path,
        help="Check external VMG against pro_sha256. Import and edit tests remain separate.",
    )
    parser.add_argument("--ffmpeg", help="Path to a local FFmpeg executable.")
    sys.exit(run_report(
        lambda a: pair_report(run_check, a.master, a.edit_zip, a.ffmpeg, a.pro), parser.parse_args()
    ))
