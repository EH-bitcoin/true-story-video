"""Small shared contract for the offline command-line tools. Python 3.8+."""

import argparse
import hashlib
import json
import math
import re
import shutil
import struct
import sys
import unicodedata
import zipfile
import zlib
from fractions import Fraction
from pathlib import Path

VERSION = "2.0.0-rc.6.1"
ROOT = Path(__file__).resolve().parent.parent
# Local media only. In particular, never follow a network playlist from an edit pack.
LOCAL = [
    "-protocol_whitelist",
    "file,pipe",
    "-format_whitelist",
    "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,avi,mpeg,mpegts,flac,aiff,wav,w64,mp3,aac,ogg,opus,caf,ac3,asf,flv",
]


def is_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def rate(value):
    """Keep the original fraction until a sample or frame boundary is chosen."""
    if isinstance(value, str):
        if len(value) > 48 or not re.fullmatch(r"[0-9]+(?:/[1-9][0-9]*|\.[0-9]+)?", value):
            raise ValueError("Use a positive fps or a fraction such as 30000/1001.")
    elif not is_number(value):
        raise ValueError("Use a positive, finite fps.")
    try:
        result = Fraction(str(value))
    except (ValueError, ZeroDivisionError, OverflowError):
        raise ValueError("Invalid frame rate.") from None
    if result <= 0 or not math.isfinite(float(result)):
        raise ValueError("Use a positive, finite fps.")
    return result


def frame_rate(value):
    return float(rate(value))


def integer(value, label, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{label} must be an integer >= {minimum}.")
    return value


def check_version(data, kind):
    if not isinstance(data, dict):
        raise ValueError(f"Expected a {kind} object.")
    if data.get("schema", kind + "/1") != kind + "/1":
        raise ValueError(f"Unsupported schema for {kind}. Expected {kind}/1.")
    return data


def executable(explicit=None):
    if explicit:
        path = shutil.which(explicit) or (
            str(Path(explicit).resolve()) if Path(explicit).is_file() else None
        )
        if not path:
            raise FileNotFoundError("The requested FFmpeg executable could not be found.")
        return str(Path(path).resolve())
    found = shutil.which("ffmpeg")
    if found:
        return str(Path(found).resolve())
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, RuntimeError, OSError) as exc:
        raise FileNotFoundError("FFmpeg unavailable. Pass --ffmpeg with a working local binary.") from exc


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            sha.update(block)
    return sha.hexdigest()


def relative_name(name):
    # Keep names safe on both POSIX and Windows even when checking on a different OS.
    if (
        not isinstance(name, str)
        or not name
        or re.search(r'[\\:*?"<>|\x00-\x1f]', name)
        or any(
            not part
            or part.endswith((".", " "))
            or re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])", part.split(".")[0].rstrip())
            for part in name.split("/")
        )
    ):
        raise ValueError(f"Use a portable relative path with forward slashes: {name!r}")
    return name


def name_key(name):
    return unicodedata.normalize("NFC", name).casefold()


def member(root, name):
    root = root.resolve(strict=True)
    p = root
    for part in relative_name(name).split("/"):
        p = p / part
        if p.is_symlink() or root not in p.resolve().parents:
            raise ValueError(f"Unsafe asset link: {name}")
    if not p.is_file() or not p.stat().st_size:
        raise ValueError(f"Missing or empty asset: {name}")
    return p


def _pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Duplicate JSON key: {key}")
        obj[key] = value
    return obj


def _number(text):
    number = float(text)
    if not math.isfinite(number):
        raise ValueError("Non-finite JSON number.")
    return number


def loads(data):
    return json.loads(data, object_pairs_hook=_pairs, parse_float=_number, parse_constant=_number)


def read_json(path):
    return loads(path.read_text(encoding="utf-8-sig"))


def dumps(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def write_new(path, data):
    if path.exists() or path.is_symlink():
        raise ValueError(f"Output already exists, choose a new path: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(data if isinstance(data, bytes) else data.encode("utf-8"))


def emit(data):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    data.setdefault("warnings", [])
    data.setdefault("problems", [])
    summary = {
        "status": data.get("status"),
        "warning_count": len(data["warnings"]),
        "review_required": bool(
            data["warnings"]
            or data["problems"]
            or data.get("listening") == "required"
            or data.get("editorial_review") == "required"
            or data.get("voice_review")
            or data.get("measured")
            or data.get("evidence")
            or data.get("status") != "passed"
        ),
    }
    sys.stdout.write(dumps({**summary, **data}))


class Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, allow_abbrev=False, **kwargs)

    def error(self, message):
        emit(dict(status="unavailable", reason=message, kind="usage"))
        self.exit(2)


def run_report(fn, args):
    try:
        result = fn(args)
        result.setdefault("status", "passed")
        code = {"passed": 0, "failed": 1, "unavailable": 2}[result["status"]]
        emit(result)
        return code
    except OSError as exc:
        result, code = dict(status="unavailable", reason=str(exc)), 2
    except (
        ValueError,
        ArithmeticError,
        struct.error,
        zipfile.BadZipFile,
        zipfile.LargeZipFile,
        zlib.error,
        EOFError,
        RuntimeError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
    ) as exc:
        result, code = dict(status="failed", kind=type(exc).__name__, reason=str(exc)), 1
    emit(result)
    return code
