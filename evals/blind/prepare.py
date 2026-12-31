"""Prepare counterbalanced blind scripts from two JSON submissions. Keep the key private."""

import argparse
import json
from pathlib import Path
import secrets

FIELDS = ("id", "spoken", "picture", "sound", "end")


def entries(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, list) or not data:
        raise ValueError("Expected a nonempty list.")
    result = {}
    for obj in data:
        if not isinstance(obj, dict) or set(obj) != set(FIELDS) or any(not isinstance(v, str) for v in obj.values()):
            raise ValueError("Supply the exact five text fields from the brief.")
        key = obj["id"]
        if not key.strip() or key in result:
            raise ValueError("Expected unique, nonempty task IDs.")
        result[key] = {k: obj[k] for k in FIELDS[1:]}
    return result


def make(first, second, output):
    a, b = entries(first), entries(second)
    if a.keys() != b.keys():
        raise ValueError("Mismatched tasks.")
    order = [i % 2 for i in range(len(a))]
    rng = secrets.SystemRandom()
    if rng.randrange(2):
        order = [1-i for i in order]
    rng.shuffle(order)
    output.mkdir(parents=True, exist_ok=False)

    def save(name, data):
        (output / name).write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())

    key = {}
    for r in (0, 1):
        sheet = []
        label = f"sheet-{r+1}.json"
        key[label] = {}
        for task, flip in zip(a, order):
            i = flip ^ r
            sheet.append({"id": task, "甲": (a, b)[i][task], "乙": (a, b)[1-i][task]})
            key[label][task] = {"甲": i+1, "乙": 2-i}
        save(label, sheet)
    save("organizer-only.json", {"inputs": [first.name, second.name], "order": key})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    make(args.first, args.second, args.output)
