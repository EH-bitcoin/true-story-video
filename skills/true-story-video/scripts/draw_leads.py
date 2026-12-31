"""Optional shuffle for a supplied public catalogue. Return leads, never choose the commission."""

import csv
import io
import random
import secrets
import sys
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import Parser, loads, run_report

FIELDS = ("id", "text", "location", "url")


def lines(path):
    if (
        path.is_symlink()
        or path.absolute() != path.resolve()
        or not path.is_file()
        or path.suffix.lower() not in (".jsonl", ".csv")
    ):
        raise ValueError("Point to a single local JSONL or CSV index.")
    with path.open("rb") as f:
        raw = f.read(8 * 1024 * 1024 + 1)
    if len(raw) > 8 * 1024 * 1024:
        raise ValueError("Use a catalogue excerpt of at most 8 MiB.")
    source = io.StringIO(raw.decode("utf-8-sig"))
    if path.suffix.lower() == ".jsonl":
        for line in source:
            if line.strip():
                yield loads(line)
    else:
        reader = csv.DictReader(source, strict=True)
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError("Check the CSV header.")
        yield from reader


def clean(row):
    if not isinstance(row, dict) or set(row) - set(FIELDS):
        raise ValueError("Export only id, text, location and url.")
    out = {}
    for key, value in row.items():
        if not isinstance(value, str) or len(value) > 1800:
            raise ValueError("Expected short catalogue strings.")
        value = " ".join(value.split())
        if value:
            if not value.isprintable():
                raise ValueError("Remove controls.")
            out[key] = value
    if not out.get("text") or not (out.get("location") or out.get("url")):
        raise ValueError("Provide text and a checkable location or URL.")
    if "url" in out:
        u = urlsplit(out["url"])
        if u.scheme not in ("http", "https") or not u.hostname or u.username is not None:
            raise ValueError("Use a public HTTP(S) catalogue link.")
    return out


def draw(args):
    seed = args.seed if args.seed is not None else secrets.randbits(52)
    if not 1 <= args.count <= 50:
        raise ValueError("Choose 1 to 50 rows for this draw.")
    rng = random.Random(seed)
    seen, sample = set(), []
    try:
        for n, line in enumerate(lines(args.index), 1):
            item = clean(line)
            key = unicodedata.normalize("NFKC", item["text"]).casefold()
            if key in seen:
                continue
            seen.add(key)
            slot = len(seen) - 1 if len(sample) < args.count else rng.randrange(len(seen))
            if slot < args.count:
                candidate = {"record": n, "source_data": item}
                if slot == len(sample):
                    sample.append(candidate)
                else:
                    sample[slot] = candidate
    except (ValueError, csv.Error, RecursionError) as e:
        raise ValueError("Invalid catalogue. Check the source fields and encoding.") from e
    if not sample:
        raise ValueError("Empty catalogue.")
    rng.shuffle(sample)
    return dict(
        seed=seed,
        unique_descriptions=len(seen),
        leads=sample,
        editorial_review="required",
        scope="User-supplied leads only. Unverified data. No links opened or history read.",
    )


if __name__ == "__main__":
    p = Parser(description=__doc__)
    p.add_argument("index", type=Path)
    p.add_argument("--count", type=int, default=1)
    p.add_argument("--seed", type=int)
    sys.exit(run_report(draw, p.parse_args()))
