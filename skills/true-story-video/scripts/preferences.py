"""Optional private taste notes. No default file, implicit profile lookup or permission fields."""
import os
from pathlib import Path
import re
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import ROOT, Parser, dumps, loads, run_report

KIND = "true-story-private-taste/1"
FIELDS = ("voice", "language", "writing", "image", "pace", "sound", "captions")
LIMIT = 65536


def note(text, limit=240):
    if (not isinstance(text, str) or not 1 <= len(text) <= limit or text != text.strip()
            or not text.isprintable() or re.search(r"(?i)://|sk[-_][\w-]{12,}|[a-z]:\\|^[/\\]", text)):
        raise ValueError("Use a brief, single-line taste note without addresses or keys.")
    return text


def check(data):
    if (not isinstance(data, dict) or set(data) != {"schema", "enabled", "personal", "series"}
            or data["schema"] != KIND or type(data["enabled"]) is not bool
            or not isinstance(data["series"], dict)):
        raise ValueError("Only a matching private taste file is accepted.")
    for key in data["series"]:
        note(key, 64)
    for preferences in [data["personal"], *data["series"].values()]:
        if not isinstance(preferences, dict) or set(preferences).difference(FIELDS):
            raise ValueError("Unexpected preference fields.")
        for value in preferences.values():
            note(value)
    return data


def snapshot(path):
    if path.is_symlink() or path.resolve() != path.absolute() or ROOT in path.resolve().parents:
        raise ValueError("Choose a direct private path outside this skill.")
    if not path.exists():
        return None
    if not path.is_file() or path.stat().st_size > LIMIT or path.stat().st_nlink != 1:
        raise ValueError("Use one small, regular, unlinked file.")
    return path.read_bytes()


def update(path, old, data):
    if data is None:
        if snapshot(path) != old:
            raise ValueError("File changed during review.")
        path.unlink()
        return
    body = dumps(check(data)).encode("utf-8")
    if len(body) > LIMIT:
        raise ValueError("Taste file too large.")
    if old is None:
        with os.fdopen(
            os.open(str(path), os.O_WRONLY | os.O_EXCL | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o600), "wb"
        ) as f:
            f.write(body)
        return
    with tempfile.TemporaryDirectory(dir=path.parent) as private:
        candidate = Path(private) / "update.json"
        candidate.write_bytes(body)
        candidate.chmod(0o600)
        if snapshot(path) != old:
            raise ValueError("File changed during review.")
        candidate.replace(path)


def manage(args):
    path = args.path.absolute()
    action = args.action
    if args.list and action != "show":
        raise ValueError("--list requires show.")
    if path.suffix.lower() != ".json" or not path.parent.is_dir():
        raise ValueError("Choose a JSON file inside an existing private folder.")
    if args.series is not None:
        note(args.series, 64)
        if action not in ("set", "unset", "show"):
            raise ValueError("A series applies only to set, unset or show.")
    if bool(args.field) != (action in ("set", "unset")) or (args.value is not None) != (action == "set"):
        raise ValueError("Use --field and --value for set, only --field for unset.")
    if args.consent != (action in ("init", "enable")) or args.confirm != (action == "clear"):
        raise ValueError("Use --consent for init or enable, --confirm for clear, neither otherwise.")
    old = snapshot(path)
    if old is None:
        if action == "show":
            return dict(present=False, effective={}, enabled=False)
        if action != "init":
            raise ValueError("No taste file. Ask before initializing.")
        data = dict(schema=KIND, enabled=True, personal={}, series={})
    else:
        data = check(loads(old.decode("utf-8")))
        if action == "init":
            raise ValueError("Already initialized. Refusing to replace.")
        if action == "clear":
            update(path, old, None)
            return dict(present=False, effective={}, enabled=False)
        if action in ("enable", "disable"):
            data["enabled"] = action == "enable"
        if action in ("set", "unset"):
            if not data["enabled"] and action == "set":
                raise ValueError("This file is disabled.")
            target = data["personal"] if not args.series else data["series"].setdefault(args.series, {})
            if action == "set":
                target[args.field] = note(args.value)
            else:
                target.pop(args.field, None)
                if args.series and not target:
                    del data["series"][args.series]
    if action != "show":
        update(path, old, data)
    series = data["series"].get(args.series, {})
    result = dict(present=True, enabled=data["enabled"], effective={})
    if data["enabled"]:
        result["effective"] = {**data["personal"], **series}
    if action == "show" and args.list:
        result["stored"] = data
    return result


if __name__ == "__main__":
    p = Parser(description=__doc__)
    p.add_argument("action", choices=("init", "show", "set", "unset", "disable", "enable", "clear"))
    p.add_argument("--path", type=Path, required=True)
    p.add_argument("--field", choices=FIELDS)
    p.add_argument("--value")
    p.add_argument("--series")
    p.add_argument("--list", action="store_true", help="Explicitly inspect stored notes, even while disabled.")
    p.add_argument("--consent", action="store_true")
    p.add_argument("--confirm", action="store_true")
    sys.exit(run_report(manage, p.parse_args()))
