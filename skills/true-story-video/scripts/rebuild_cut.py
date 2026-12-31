"""Remux a clean plate from an edit ZIP with a chosen stem and selectable captions."""

from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import LOCAL, Parser, digest, executable, relative_name, run_report
from runtime import check_version, loads, name_key
from review_cut import audio_issues_for, decode, review_srt, DEFAULT_TOLERANCES


def archive_index(archive):
    entries = {}
    seen = set()
    if len(archive.infolist()) > 50000 or sum(e.file_size for e in archive.infolist()) > 16 * 1024**3:
        raise ValueError("This local reviewer accepts up to 50,000 entries and 16 GiB uncompressed.")
    paths = {}
    for entry in archive.infolist():
        name = relative_name(entry.filename.rstrip("/") if entry.is_dir() else entry.filename)
        if (
            entry.orig_filename != entry.filename
            or entry.flag_bits & 1
            or entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
        ):
            raise ValueError("Use unencrypted stored or deflated entries with portable filenames.")
        parts = name.split("/")
        for i in range(1, len(parts) + 1):
            parent = "/".join(parts[:i])
            if name_key(parent) in paths and paths[name_key(parent)] != parent:
                raise ValueError("Case or Unicode path collision in ZIP.")
            paths[name_key(parent)] = parent
        if name_key(name) in seen or stat.S_ISLNK(entry.external_attr >> 16):
            raise ValueError(f"Duplicate path or symbolic link in ZIP: {name}")
        seen.add(name_key(name))
        if not entry.is_dir():
            entries[name] = entry
    if any(
        any("/".join(name.split("/")[:i]) in entries for i in range(1, len(name.split("/"))))
        for name in entries
    ):
        raise ValueError("File used as directory in ZIP.")
    candidates = [n for n in entries if PurePosixPath(n).name == "edit-pack.json" and n.count("/") <= 1]
    if len(candidates) != 1:
        raise ValueError("Put one edit-pack.json at the ZIP root or inside its enclosing folder.")
    manifest = candidates[0]
    parent = manifest[: -len("edit-pack.json")]
    if entries[manifest].file_size > 4 * 1024**2 or any(not k.startswith(parent) for k in entries):
        raise ValueError("Keep a compact edit-pack.json and all files in its folder.")
    spec = check_version(loads(archive.read(manifest).decode("utf-8-sig")), "edit-pack")
    if not isinstance(spec, dict):
        raise ValueError("edit-pack.json must contain an object.")
    validate_languages(spec)
    note = spec.get("review_note")
    if "review_note" in spec and (not isinstance(note, str) or not note.strip() or len(note) > 1000):
        raise ValueError("Use a nonblank review_note of at most 1,000 characters.")
    return spec, {name[len(parent) :]: info for name, info in entries.items() if name.startswith(parent)}


def validate_languages(spec):
    captions = spec.get("captions")
    if not isinstance(captions, list):
        raise ValueError("Missing caption list.")
    langs = spec.get("caption_languages")
    if "caption_languages" in spec and (
        not isinstance(langs, list)
        or len(langs) != len(captions)
        or not all(isinstance(t, str) and re.fullmatch("[a-z]{3}", t) for t in langs)
    ):
        raise ValueError("caption_languages needs one three-letter code per subtitle.")
    if "audio_language" in spec and (
        not isinstance(spec["audio_language"], str) or not re.fullmatch("[a-z]{3}", spec["audio_language"])
    ):
        raise ValueError("Invalid audio_language. Use a three-letter ISO 639-2 code.")


def mux(ff, plate, audio, srt, output, subtitle_language=None, audio_language=None):
    for tag in (subtitle_language, audio_language):
        if tag is not None and (not isinstance(tag, str) or not re.fullmatch("[a-z]{3}", tag)):
            raise ValueError("Use a three-letter ISO 639-2 language code, such as eng or zho.")
    cmd = [ff, "-nostdin", "-hide_banner", "-v", "error", "-xerror", "-n", *LOCAL, "-i", str(plate)]
    if audio:
        cmd.extend([*LOCAL, "-i", str(audio)])
    if srt:
        cmd.extend(["-protocol_whitelist", "file", "-f", "srt", "-i", str(srt)])
    cmd.extend(["-map", "0:V:0", "-c:v", "copy", "-map_metadata", "-1", "-map_chapters", "-1"])
    if audio:
        cmd.extend(["-map", "1:a:0", "-c:a", "aac", "-b:a", "192k"])
    if srt:
        cmd.extend(
            ["-map", "2:s:0" if audio else "1:s:0", "-c:s", "mov_text", "-disposition:s:0", "default"]
        )
    if srt and subtitle_language:
        cmd.extend(["-metadata:s:s:0", "language=" + subtitle_language])
    if audio and audio_language:
        cmd.extend(["-metadata:s:a:0", "language=" + audio_language])
    result = subprocess.run(
        cmd + ["-movflags", "+faststart", str(output)],
        capture_output=True,
        encoding="utf8",
        errors="replace",
    )
    if result.returncode:
        raise ValueError("MP4 mux failed. " + result.stderr[-420:])


def rebuild(
    bundle,
    output,
    ff=None,
    replacement=None,
    role="mix",
    silent=False,
    caption_index=0,
    no_captions=False,
    subtitle_language=None,
    include_timing=False,
):
    if output.suffix.lower() != ".mp4" or output.exists() or output.is_symlink():
        raise ValueError("Choose a new .mp4 output.")
    ff = executable(ff)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(bundle) as z, tempfile.TemporaryDirectory(dir=output.parent) as temp:
        root = Path(temp)
        spec, entries = archive_index(z)
        checks = spec.get("asset_sha256")
        warnings = []
        if checks is None:
            warnings.append("Legacy ZIP. Media identity cannot be checked without asset hashes.")

        def extract(name, label):
            key = relative_name(name)
            if key not in entries or not entries[key].file_size:
                raise ValueError("Missing edit asset: " + key)
            path = root / label
            with z.open(entries[key]) as src, path.open("xb") as out:
                shutil.copyfileobj(src, out)
            if checks is not None and digest(path) != checks.get(key):
                raise ValueError("Asset SHA-256 mismatch: " + key)
            return path

        plate = extract(spec.get("picture"), "picture.mp4")
        audio = spec.get("audio")
        if not isinstance(audio, dict):
            raise ValueError("Missing audio role map.")
        if not silent and (audio or role != "mix") and role not in audio:
            raise ValueError("Unknown audio role: " + role)
        sound = extract(audio[role], "sound.audio") if audio and not silent else None
        captions = spec["captions"]
        srt = None
        if not no_captions:
            if replacement:
                srt = replacement.resolve(strict=True)
            elif caption_index < 0 or (caption_index and caption_index >= len(captions)):
                raise ValueError("Unknown caption index.")
            elif captions:
                srt = extract(captions[caption_index], "caption.srt")
        gap = DEFAULT_TOLERANCES["audio_gap_ms"]
        spec0, _, tail = decode(ff, plate, gap)
        if spec0["audio_stream"]:
            raise ValueError("Expected a silent clean plate.")
        tolerance = (1 / spec0["nominal_fps"] if spec0["nominal_fps"] else tail) + 1e-6
        problems = []
        if srt:
            review_srt(srt, spec0["picture_seconds"], tolerance, problems, warnings)
        if problems:
            raise ValueError(" ".join(problems))
        staged = root / "watch.mp4"
        if srt and not replacement and not subtitle_language and "caption_languages" in spec:
            subtitle_language = spec["caption_languages"][caption_index]
        audio_language = spec.get("audio_language") if role in ("mix", "voice", "narration") else None
        mux(ff, plate, sound, srt, staged, subtitle_language, audio_language)
        info, times, _ = decode(ff, staged, gap)
        if info["frames"] != spec0["frames"] or bool(sound) != info["nonzero_audio"]:
            raise ValueError("Rebuild changed picture length or audio presence.")
        issues = audio_issues_for(info, info["picture_seconds"], tolerance, bool(sound))
        if issues:
            raise ValueError(" ".join(issues))
        with staged.open("rb") as src, output.open("xb") as dest:
            shutil.copyfileobj(src, dest)
        result = dict(
            output=output.name,
            frames=info["frames"],
            seconds=info["picture_seconds"],
            audio_role=role if sound else None,
            selectable_captions=bool(srt),
            warnings=warnings,
            listening="required" if sound else "not_applicable",
        )
        if include_timing:
            result.update(measured=info, times=times)
        return result


if __name__ == "__main__":
    p = Parser(description=__doc__)
    p.add_argument("edit_zip", type=Path)
    p.add_argument("output", type=Path)
    audio = p.add_mutually_exclusive_group()
    audio.add_argument(
        "--audio-role", default="mix", help="Solo a full-length role instead of the approved mix"
    )
    audio.add_argument("--silent", action="store_true")
    subs = p.add_mutually_exclusive_group()
    subs.add_argument("--srt", type=Path, help="Use a replacement UTF-8 subtitle file")
    subs.add_argument(
        "--caption-index", type=int, default=0, help="Choose one subtitle by zero-based index"
    )
    subs.add_argument("--no-captions", action="store_true")
    p.add_argument(
        "--subtitle-language", help="Set a three-letter ISO 639-2 code for a new SRT, e.g. zho or eng"
    )
    p.add_argument("--ffmpeg")
    sys.exit(
        run_report(
            lambda a: rebuild(
                a.edit_zip,
                a.output,
                a.ffmpeg,
                a.srt,
                a.audio_role,
                a.silent,
                a.caption_index,
                a.no_captions,
                a.subtitle_language,
            ),
            p.parse_args(),
        )
    )
