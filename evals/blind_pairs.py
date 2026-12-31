"""Prepare two anonymous reading orders. Offline evaluation only, outside the skill."""
import argparse
import hashlib
import json
import random
import secrets
import sys
from pathlib import Path


def require_text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected non-empty text")
    return value.replace("\r\n", "\n").strip("\r\n")


def prepare(items, seed):
    """a and b have a consistent meaning across rows. Never expose the key to readers."""
    if not isinstance(items, list) or not items:
        raise ValueError("Expected a nonempty JSON list")
    rng = random.Random(seed)
    rows = []
    seen = set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Expected objects with id, a and b")
        label = require_text(item.get("id"))
        if label in seen:
            raise ValueError("Duplicate id")
        seen.add(label)
        rows.append((label, require_text(item.get("a")), require_text(item.get("b"))))
    rng.shuffle(rows)
    sides = [i % 2 for i in range(len(rows))]
    rng.shuffle(sides)
    orders = []
    for reverse in (False, True):
        indexes = list(range(len(rows)))
        if reverse:
            indexes.reverse()
        first, second, key = [], [], {}
        for seq, idx in enumerate(indexes, 1):
            label, a, b = rows[idx]
            left_b = bool(sides[idx]) != reverse
            first_text, next_text = (b, a) if left_b else (a, b)
            token = "R%03d" % seq
            first.append({"id": token, "text": first_text})
            second.append({"id": token, "text": None if a == b else next_text})
            key[token] = {"id": label, "first": "b" if left_b else "a", "same": a == b}
        orders.append((first, second, key))
    return orders


def write_json(path, obj):
    path.write_bytes((json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf8"))


def build(source, target, seed=None):
    raw = source.read_bytes()
    chosen = secrets.randbits(64) if seed is None else seed
    orders = prepare(json.loads(raw.decode("utf-8-sig")), chosen)
    target.mkdir(parents=True, exist_ok=False)
    private = {"seed": chosen, "input_sha256": hashlib.sha256(raw).hexdigest(), "keys": {}}
    for i, (first, second, key) in enumerate(orders, 1):
        index = "reader%d" % i
        folder = target / index
        folder.mkdir()
        write_json(folder / "first.json", first)
        write_json(folder / "second.json", second)
        private["keys"][index] = key
    write_json(target / "private.json", private)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    try:
        build(args.input, args.out, args.seed)
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
