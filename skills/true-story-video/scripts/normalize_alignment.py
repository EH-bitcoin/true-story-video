"""Normalize a local character, word or phrase alignment. Input times are seconds on one take."""

import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import Parser, check_version, dumps, is_number, read_json, run_report, write_new

# Only remove explicit, known performance controls, never arbitrary bracketed facts.
LEGACY = (
    "conversational|thoughtful|gentle|curious|whispers?|sighs?|laughs?|chuckles|softly|"
    "excited|calm|surprised|serious|short pause|long pause|pause"
)
ELEVENLABS = "whispering|laughing|sighing|chuckle|chuckling|slowly|warmly|breathes|exhales|sarcastic"
CJK = r"[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff]"


def control_tag(value):
    if len(value) > 40 or not re.fullmatch(r"[a-zA-Z]+(?: [a-zA-Z]+){0,3}", value):
        raise ValueError("Expected one to four ASCII words without brackets (40 characters max).")
    return value


def control_options(parser):
    parser.add_argument(
        "--provider", choices=["elevenlabs"], help="Enable additional local delivery tag comparisons"
    )
    parser.add_argument(
        "--control-tag", type=control_tag, action="append", default=[], metavar="WORDS",
        help="Explicit control label without brackets, 1-4 ASCII words. Repeat for more labels.",
    )


def controls(provider=None, control_tags=()):
    patterns = [LEGACY]
    if provider == "elevenlabs":
        patterns.append(ELEVENLABS)
    patterns.extend(re.escape(control_tag(t)) for t in control_tags)
    return re.compile(r"\[(?:" + "|".join(patterns) + r")\]", re.I | re.ASCII)


CONTROL = controls()


def normalize(raw):
    if isinstance(raw, list):
        raw = {"segments": raw}
    check_version(raw, "alignment")
    if "alignment" in raw:
        raw = check_version(raw["alignment"], "alignment")
    if raw.get("time_unit", "seconds") not in ("seconds", "s"):
        raise ValueError("Convert time_unit to seconds on the original recording first.")
    unit = raw.get("unit")
    if "characters" in raw:
        columns = [
            raw.get(k)
            for k in ("characters", "character_start_times_seconds", "character_end_times_seconds")
        ]
        if not all(isinstance(c, list) and c for c in columns) or len({len(c) for c in columns}) != 1:
            raise ValueError("Character, start and end arrays must have the same nonzero length.")
        if unit not in (None, "character"):
            raise ValueError("Unexpected character unit.")
        rows = [dict(text=t, start=a, end=b) for t, a, b in zip(*columns)]
        unit = "character"
    else:
        if "words" in raw:
            rows, unit = raw["words"], "word"
        else:
            rows, unit = raw.get("segments"), unit or "phrase"
    if unit not in ("character", "word", "phrase") or not isinstance(rows, list) or not rows:
        raise ValueError("Expected timed characters, words or segments. See references/formats.md.")
    clean = []
    a0 = b0 = 0
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValueError(f"Expected an object at index {i}.")
        t, a, b = row.get("text", row.get("word")), row.get("start"), row.get("end")
        if not isinstance(t, str) or not t or (unit != "character" and not t.strip()):
            raise ValueError(f"Missing text at index {i}.")
        if not (is_number(a) and is_number(b) and a0 <= a <= b and b0 <= b):
            raise ValueError(f"Invalid or unordered seconds at index {i}.")
        clean.append(dict(text=t, start=a, end=b))
        a0, b0 = a, b
    if not "".join(s["text"] for s in clean).strip():
        raise ValueError("Empty alignment text.")
    return {"schema": "alignment/1", "unit": unit, "segments": clean}


def folded(value, pattern=CONTROL):
    value = unicodedata.normalize("NFC", value)
    value = " ".join(pattern.sub("", value).split())
    return re.sub(r"(?<=" + CJK + r")\s+(?=" + CJK + r")", "", value)


def variants_for(items, unit):
    texts = [r["text"] for r in items]
    variants = ["".join(texts).replace("\r\n", "\n").strip()]
    if unit != "character":
        variants.append(" ".join(s.strip() for s in texts))
    return variants


def compare(items, sent, unit, pattern=CONTROL):
    mode, warnings, _ = match_text(variants_for(items, unit), sent, pattern)
    return mode, warnings


def match_text(variants, sent, pattern):
    if sent is None:
        return "unchecked", [], variants[0]
    if sent in variants:
        return "exact" if sent == variants[0] else "segments", [], sent
    target = folded(sent, pattern)
    candidates = [folded(v, pattern) for v in variants]
    if target and target in candidates:
        warning = "Only known controls, Unicode composition or spacing differed. Verify text and performance."
        return "normalized", [warning], variants[candidates.index(target)]

    def common_prefix(actual):
        return next(
            (i for i, (x, y) in enumerate(zip(target, actual)) if x != y), min(len(actual), len(target))
        )

    actual = max(candidates, key=common_prefix)
    pos = common_prefix(actual)
    raise ValueError(
        f"Alignment text differs at normalized character {pos + 1}: "
        f"sent {target[pos:pos+1] or '<end>'!r}, aligned {actual[pos:pos+1] or '<end>'!r}. "
        "Check words, numbers, punctuation, delivery controls and the take."
    )


def check(doc, text=None, seconds=None, tolerance=0, provider=None, control_tags=()):
    rows = doc["segments"]
    overhang = 0
    for i, row in enumerate(rows):
        if seconds is not None and row["end"] > seconds + tolerance:
            if (
                i != len(rows) - 1
                or row["start"] > seconds
                or row["end"] > seconds + 0.100001
                or not all(unicodedata.category(c).startswith("P") for c in row["text"])
            ):
                raise ValueError(f"Item {i} runs beyond the recording.")
            overhang = round(row["end"] - seconds, 6)
    pattern = controls(provider, control_tags)
    sent = text.read_text(encoding="utf-8-sig").strip() if text is not None else None
    mode, warnings, matched = match_text(variants_for(rows, doc["unit"]), sent, pattern)
    result = dict(
        unit=doc["unit"],
        items=len(rows),
        characters=sum(len(s["text"]) for s in rows),
        last_s=rows[-1]["end"],
        text_checked=text is not None,
        text_match=mode,
        warnings=warnings,
        punctuation_overhang_s=overhang,
    )
    aligned = pattern.findall(matched)
    requested = pattern.findall(sent) if sent is not None else None
    if requested or aligned:
        result["control_tags"] = dict(sent=requested, aligned=aligned)
        warnings.append(
            "Delivery tags appear in the text or alignment. Listen for the intended delivery, "
            "spoken labels and timing shifts. Original marks are unchanged."
        )
    if warnings:
        result["listening"] = "required"
    return result


def crosscheck(path, text, seconds, tolerance, provider=None, control_tags=()):
    return check(normalize(read_json(path)), text, seconds, tolerance, provider, control_tags)


def main(args):
    doc = normalize(read_json(args.source))
    result = check(
        doc, args.text, provider=getattr(args, "provider", None), control_tags=getattr(args, "control_tag", ())
    )
    if args.output:
        write_new(args.output, dumps(doc))
        result["output"] = str(args.output)
    else:
        result["alignment"] = doc
    return result


if __name__ == "__main__":
    p = Parser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--text", type=Path, help="Optional UTF-8 text actually sent/read")
    control_options(p)
    p.add_argument(
        "--output", type=Path, help="Write new alignment/1 JSON instead of embedding it in the report"
    )
    sys.exit(run_report(main, p.parse_args()))
