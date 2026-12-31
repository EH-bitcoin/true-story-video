"""Make a self-contained, offline preference test from this trial or two new submissions."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from prepare import entries

NAMES = ("登月回话", "死亡谷", "蓝晒", "一封电报", "地球照片")


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def build(target, first=None, second=None):
    if bool(first) != bool(second):
        raise ValueError("Provide both submissions or neither.")
    cards = load(HERE / "brief.zh-CN.json")["cases"]
    ids = [row["id"] for row in cards]
    if len(set(ids)) != len(NAMES) or len(cards) != len(NAMES):
        raise ValueError("These labels are for the five published tasks.")
    for card, name in zip(cards, NAMES):
        card["name"] = name
    if first is not None:
        candidates = [entries(p) for p in (first, second)]
        labels, reviews = ["输入一", "输入二"], []
    else:
        trial = load(HERE / "trial.json")
        labels = ["RC.2", "RC.3"]
        candidates = [{item["id"]: item for item in trial["submissions"][ver]} for ver in labels]
        reviews = []
        for review in trial["reviews"]:
            notes = {}
            for row in review["decisions"]:
                key = row["id"]
                order = review["order"][key]
                if set(order.values()) != set(labels):
                    raise ValueError("Review key does not describe this pair.")
                # These are the original reviewers' labels. Translate only these known, checked mentions.
                notes[key] = {
                    "choice": order[row["pick"]],
                    **{field: "".join("〔" + order[ch] + "〕" if ch in order else ch for ch in row[field])
                       for field in ("why", "risk")}
                }
            if set(notes) != set(ids):
                raise ValueError("Review is incomplete.")
            reviews.append(notes)
    if not all(set(pair) == set(ids) for pair in candidates):
        raise ValueError("Use exactly the task IDs in brief.zh-CN.json.")
    data = dict(cards=cards, labels=labels, pair=candidates, reviews=reviews)
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    # No filenames, URLs fetched at page load, executable interpolation or unescaped script terminators.
    body = raw.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    template = (HERE / "reader.html").read_text(encoding="utf-8")
    if template.count("@@TRIAL@@") != 1:
        raise ValueError("Malformed template.")
    html = template.replace("@@ID@@", hashlib.sha256(raw.encode()).hexdigest()[:16])
    with target.open("xb") as f:
        f.write(html.replace("@@TRIAL@@", body).encode("utf-8"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, help="A new HTML file")
    parser.add_argument("--first", type=Path, help="First anonymous JSON array with an id in each entry")
    parser.add_argument("--second", type=Path, help="Second JSON array under the same brief")
    args = parser.parse_args()
    try:
        build(args.target, args.first, args.second)
    except (KeyError, ValueError, OSError, TypeError) as exc:
        parser.error(str(exc))
