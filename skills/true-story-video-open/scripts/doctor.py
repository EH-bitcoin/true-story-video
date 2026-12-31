"""Report offline capabilities. Makes no network calls, reads no credentials and installs nothing."""

import sys
import subprocess
import platform
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import Parser, ROOT, VERSION, digest, executable, read_json, run_report


def sqlite_available():
    try:
        import sqlite3
    except ImportError:
        return False
    return bool(sqlite3.sqlite_version)


def doctor(args):
    capabilities = {
        "text": True,
        "catalogue_draw": (ROOT / "scripts/draw_leads.py").is_file(),
        "topic_check": (ROOT / "scripts/topics.py").is_file() and sqlite_available(),
        "timeline": True,
        "evidence": True,
        "alignment": True,
        "otio_export": True,
        "voice": False,
        "picture": False,
        "loudness": False,
        "demo": False,
        "logbook": False,
        "stage_scene": False,
        "review_moment": False,
        "quick_listen": False,
    }
    result = dict(
        skill=ROOT.name if ROOT.name == "true-story-video-open-rc6" else "true-story-video-open",
        version=VERSION,
        python=platform.python_version(),
        platform=platform.system(),
        capabilities=capabilities,
        scope="Local codecs and fixtures only. Test access to the actual media in the host.",
        review={
            "audio_perception": "unverified", "motion_perception": "unverified",
            "tts": "unverified", "native_editor": "unverified",
            "voice_means": "PCM encoding", "picture_means": "frame and audio metadata filters",
        },
        warnings=[],
        ffmpeg=None,
    )
    apollo = ROOT / "assets" / "apollo"
    fixture = all((apollo / file).is_file() for file in (
        "countdown.mp3", "demo.json", "alignment.json", "evidence.json", "timeline.json",
        "voice-edit.json", "transcript.txt", "en.srt", "zh.srt", "lettering.json", "cut.json",
        "CREDITS.md", "OFL-Mono.txt", "OFL-Serif.txt", "log-extract.csv",
    ))
    try:
        fixture = fixture and digest(apollo / "countdown.mp3") == read_json(apollo / "demo.json")["source_sha256"]
    except (OSError, ValueError, TypeError, KeyError):
        fixture = False
    if not fixture:
        result["warnings"].append("Incomplete Apollo assets or changed audio. Other workflows remain available.")
    try:
        ff = executable(args.ffmpeg)

        def info(option):
            data = subprocess.run(
                [ff, "-hide_banner", option],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=12,
            )
            if data.returncode:
                raise OSError("FFmpeg could not report " + option)
            return data.stdout + data.stderr

        result["ffmpeg"] = info("-version").splitlines()[0]

        def names(option):
            return {line.split()[1] for line in info(option).splitlines() if len(line.split()) >= 2}

        filters, encoders, decoders = names("-filters"), names("-encoders"), names("-decoders")
        capabilities.update(
            voice="pcm_f32le" in encoders,
            picture={"showinfo", "ashowinfo", "astats", "aresample", "asettb"} <= filters,
            loudness="ebur128" in filters,
        )
        checks = {"settb", "setpts", "psnr", "blackframe", "showinfo", "scale", "format"} <= filters
        common = bool(
            checks
            and {"libx264", "mov_text", "png"} <= encoders
            and {"h264", "mov_text"} <= decoders
            and {"srt", "subrip"} & encoders
            and {"srt", "subrip"} & decoders
        )
        capabilities["demo"] = bool(
            fixture and common and capabilities["voice"] and capabilities["picture"]
            and "aac" in encoders and "aac" in decoders and {"mp3", "mp3float"} & decoders
        )
        base_clip = bool(capabilities["picture"] and {"libx264", "aac"} <= encoders
                         and {"h264", "aac"} <= decoders
                         and {"scale", "trim", "atrim", "setpts", "asetpts"} <= filters)
        capabilities["stage_scene"] = bool(base_clip and {"tpad", "color", "loop", "setsar",
                                          "overlay", "settb", "format"} <= filters
                                          and {"mjpeg", "png"} <= decoders and "pcm_s16le" in encoders)
        capabilities["review_moment"] = base_clip and (ROOT / "assets/moment.html").is_file()
        capabilities["quick_listen"] = bool("pcm_s16le" in encoders and {"atrim", "aresample"} <= filters
                                            and (ROOT / "assets/listen.html").is_file())
        art = ROOT / "assets" / "logbook"
        art_files = ("logbook.jpg", "marks.png", "evidence.json", "scene.json", "CREDITS.md")
        capabilities["logbook"] = bool(
            common and {"perspective", "crop", "setsar", "loop", "pad", "overlay",
                        "split", "concat"} <= filters
            and {"png", "mjpeg"} <= decoders
            and all((art / n).is_file() for n in art_files)
        )
        if not common:
            result["warnings"].append(
                "The films need H.264/libx264, PNG, mov_text, SRT and picture comparison filters."
            )
        if not capabilities["logbook"]:
            result["warnings"].append(
                "Check logbook assets, JPEG/PNG decoding, perspective, overlay and concat."
            )
        if not capabilities["demo"]:
            result["warnings"].append(
                "Check Apollo assets, MP3, AAC, PCM and audio inspection filters."
            )
    except (OSError, subprocess.TimeoutExpired) as exc:
        result["warnings"].append(str(exc))
    missing = [k for k in args.require if not capabilities.get(k)]
    if missing or (args.ffmpeg and not result["ffmpeg"]):
        result.update(
            status="unavailable",
            reason="Required capability unavailable: " + ", ".join(missing or ["ffmpeg"]),
        )
    return result


if __name__ == "__main__":
    p = Parser(description=__doc__)
    p.add_argument("--ffmpeg")
    p.add_argument(
        "--require",
        action="append",
        choices=(
            "text",
            "catalogue_draw",
            "topic_check",
            "timeline",
            "evidence",
            "alignment",
            "voice",
            "picture",
            "loudness",
            "demo",
            "logbook",
            "otio_export",
            "stage_scene",
            "review_moment",
            "quick_listen",
        ),
        default=[],
    )
    sys.exit(run_report(doctor, p.parse_args()))
