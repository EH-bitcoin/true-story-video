"""One opt-in event register per local account. Run with --help for the scoped commands."""

import datetime as dt
import os
import re
import secrets
import sys
import time
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from event_match import STAGES, STATES, coverage_gap, date, evaluate, fingerprint, phrase, validate
from runtime import ROOT, Parser, dumps, loads, run_report

FORMAT = "true-story-events/1"
APP = 0x54535635
MAX_DATA = 8 * 1024 * 1024
MAX_COUNT = 5000
MODES = (
    "init",
    "enable",
    "disable",
    "status",
    "check",
    "reserve",
    "renew",
    "release",
    "deliver",
    "show",
    "list",
    "export",
    "preview",
    "import",
    "revise",
    "forget",
    "clear",
)
WRITES = {
    "init",
    "enable",
    "disable",
    "reserve",
    "renew",
    "release",
    "deliver",
    "import",
    "revise",
    "forget",
    "clear",
}


def direct(path, suffix, new=False):
    path = path.absolute()
    if (
        path.suffix.lower() != suffix
        or path.is_symlink()
        or path.resolve() != path
        or ROOT in path.parents
        or not path.parent.is_dir()
        or str(path).startswith("\\\\")
    ):
        raise ValueError(
            "Use a direct local " + suffix + " path outside the skill in an existing private folder."
        )
    if new:
        if path.exists():
            raise ValueError("Refusing to overwrite an existing file.")
    elif not path.is_file() or path.stat().st_nlink != 1:
        raise OSError("Missing or linked file. No other location was checked.")
    return path


def payload(path):
    if str(path) == "-":
        data = sys.stdin.buffer.read(MAX_DATA + 1)
    else:
        with direct(path, ".json").open("rb") as f:
            data = f.read(MAX_DATA + 1)
    if len(data) > MAX_DATA:
        raise ValueError("Input too large.")
    return loads(data.decode("utf-8-sig"))


def fresh(path, data):
    f = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
    with os.fdopen(f, "wb") as out:
        out.write(data)


def identifier():
    return secrets.token_hex(12)


def checkrow(row):
    if not isinstance(row, dict) or set(row) != {"card", "stage", "date", "versions"}:
        raise ValueError("Invalid event export fields.")
    validate(row["card"])
    date(row["date"])
    if row["stage"] not in STATES or not isinstance(row["versions"], list) or len(row["versions"]) > 256:
        raise ValueError("Invalid stage or version count.")
    for pair in row["versions"]:
        if not isinstance(pair, list) or len(pair) != 2 or pair[1] not in STATES:
            raise ValueError("Bad revision.")
        date(pair[0])
    if not row["versions"] or row["versions"][-1] != [row["date"], row["stage"]]:
        raise ValueError("Stage and revision history disagree.")
    return row


def public(row):
    return checkrow({k: row[k] for k in ("card", "stage", "date", "versions")})


def confirmed(old, card, stage, today):
    history = [] if old is None else list(old["versions"])
    history.append([today, stage])
    return checkrow(dict(card=card, stage=stage, date=today, versions=history))


def portable(raw):
    if (
        not isinstance(raw, dict)
        or set(raw) != {"format", "events"}
        or raw["format"] != FORMAT
        or not isinstance(raw["events"], list)
        or len(raw["events"]) > MAX_COUNT
    ):
        raise ValueError("Expected true-story-events/1 with a list of public events.")
    result = []
    for entry in raw["events"]:
        if isinstance(entry, dict) and set(entry) == {"card", "stage", "date"}:
            entry = dict(entry, versions=[[entry["date"], entry["stage"]]])
        result.append(checkrow(entry))
    return result


@contextmanager
def register(args, sqlite):
    """Never implicitly create a database. A transaction covers classification AND acquisition."""
    action = args.action
    path = direct(args.db, ".sqlite3", new=action == "init")
    if action == "init":
        fresh(path, b"")
    if action in WRITES and path.stat().st_mode & 0o222 == 0:
        raise OSError("Register is read-only.")
    mode = "rw" if action in WRITES else "ro"
    conn = sqlite.connect(path.as_uri() + "?mode=" + mode, uri=True, timeout=8, isolation_level=None)
    try:
        conn.execute("PRAGMA trusted_schema=OFF")
        conn.execute("PRAGMA secure_delete=ON")
        conn.execute("BEGIN IMMEDIATE" if mode == "rw" else "BEGIN")
        if action == "init":
            conn.execute("PRAGMA application_id=" + str(APP))
            conn.execute("CREATE TABLE config (scope TEXT, enabled INTEGER, instance TEXT)")
            conn.execute("INSERT INTO config VALUES(?,1,?)", (args.scope, identifier()))
            conn.execute("CREATE TABLE records (id TEXT PRIMARY KEY, body TEXT NOT NULL)")
            conn.execute(
                "CREATE TABLE leases (id TEXT PRIMARY KEY, job TEXT UNIQUE, ticket TEXT, expiry INTEGER, card TEXT)"
            )
        if conn.execute("PRAGMA application_id").fetchone() != (APP,):
            raise ValueError("Different or uninitialized register. No fallback.")
        tag = conn.execute("SELECT scope, enabled, instance FROM config").fetchone()
        if not tag or tag[0] != args.scope:
            raise ValueError("Account does not match this register.")
        if action in ("enable", "disable"):
            conn.execute("UPDATE config SET enabled=?", (int(action == "enable"),))
            if action == "disable":
                conn.execute("DELETE FROM leases")
        elif action not in ("init", "status", "clear") and not tag[1]:
            raise ValueError("Register disabled. No events read.")
        yield conn, tag
        conn.commit()
    finally:
        conn.close()


def records(conn):
    result = {}
    for key, body in conn.execute("SELECT id,body FROM records ORDER BY id"):
        row = loads(body)
        public(row)
        result[key] = row
    return result


def live(conn, now):
    return {
        k: dict(job=j, ticket=t, expiry=e, card=validate(loads(s)))
        for k, j, t, e, s in conn.execute("SELECT * FROM leases WHERE expiry > ?", (now,))
    }


def candidates(rows, leases, day):
    for key, row in rows.items():
        if key not in leases:
            yield dict(id=key, **public(row))
    for key, row in leases.items():
        yield dict(id=key, card=row["card"], stage="held", date=day)


def save(conn, key, row):
    public(row)
    conn.execute("INSERT OR REPLACE INTO records VALUES (?,?)", (key, dumps(row)))


def merges(args, conn, rows, leases, day, instance):
    incoming = portable(payload(args.input))
    if len(incoming) > 500:
        raise ValueError("Preview at most 500 entries at once.")
    separate = set(args.separate or ())
    accepted = set()
    snapshot = fingerprint([instance, rows, leases, incoming, sorted(separate)])
    report = {"preview": snapshot, "add": [], "existing": [], "review": []}
    if args.action == "import" and args.confirm != snapshot:
        raise ValueError("Preview changed or belongs to another scope. Preview again.")
    for pos, row in enumerate(incoming, 1):
        pool = list(candidates(rows, leases, day))
        found = evaluate(row["card"], pool)
        if found["decision"] in ("clear", "related") and coverage_gap(row["card"], pool):
            found["decision"] = "review"
        code = found["decision"]
        independent = (
            pos in separate
            and code == "review"
            and all(m["relation"] in ("related", "review") and m["stage"] != "held" for m in found["matches"])
        )
        if independent:
            accepted.add(pos)
        if code in ("clear", "related") or independent:
            report["add"].append(pos)
            key = identifier()
            rows[key] = row
            if args.action == "import":
                save(conn, key, row)
        elif code in ("same", "recent", "revisit", "verify_claim") and any(
            m["id"] in rows and public(rows[m["id"]]) == row for m in found["matches"]
        ):
            report["existing"].append(pos)
        else:
            report["review"].append(dict(position=pos, reason=code))
    if accepted != separate:
        raise ValueError("Use --separate only for current, independently reviewed ambiguous row numbers.")
    if report["review"]:
        report["warnings"] = ["Ambiguous entries left untouched. Review them separately."]
    report["added"] = len(report["add"]) if args.action == "import" else 0
    return report


def checked_matches(card, rows, leases, day, days, instance, exclude=None):
    pool = [r for r in candidates(rows, leases, day) if r["id"] != exclude]
    report = evaluate(card, pool, days)
    if report["decision"] in ("clear", "related") and coverage_gap(card, pool):
        report["decision"] = "translation_check"
        report["warnings"] = [
            "Some entries use another language or writing system. Re-query with local aliases or translations. "
            "If that is impossible, review the scope before accepting a partial check."
        ]
        report["coverage_token"] = fingerprint([instance, card, rows, leases])
    for m in report["matches"]:
        if m["relation"] == "review":
            k = m["id"]
            # Bind an editorial decision to both descriptions and the current ownership.
            prior = leases[k] if k in leases else rows[k]
            m["review_token"] = k + "@" + fingerprint([instance, card, k, prior])
    return report


def check_or_reserve(args, conn, rows, leases, day, now, instance):
    raw = payload(args.input)
    if (
        args.action == "check"
        and isinstance(raw, dict)
        and (set(raw) == {"title"} or set(raw) == {"event"} or set(raw) == {"finding"})
    ):
        return dict(
            decision="insufficient",
            matches=[],
            review_required=True,
            missing="State both what happened and what the audience learns.",
        )
    card = validate(raw)
    if args.action == "reserve":
        if not re.fullmatch("[a-zA-Z0-9_-]{8,80}", args.job):
            raise ValueError("Use a fresh, unpredictable job id for each new attempt.")
        job = fingerprint(args.job)
        for key, lease in leases.items():
            if lease["job"] == job:
                if card != lease["card"] or (args.id and key != args.id):
                    raise ValueError("Retry with the original candidate and id.")
                return dict(decision="held_by_you", id=key, ticket=lease["ticket"], expiry=lease["expiry"])
        for key, row in rows.items():
            if row.get("job") == job:
                return dict(decision="already_delivered", id=key)
    report = checked_matches(card, rows, leases, day, args.days, instance)
    if args.action == "check":
        if args.advisory:
            if report["decision"] == "translation_check":
                return dict(decision="translation_check", binding=False)
            return dict(decision="advisory" if report["matches"] else "clear", binding=False)
        if not card.get("sources") and not card.get("names") and not card.get("event_aliases"):
            report.setdefault("warnings", []).append(
                "Limited identifiers. Wording may miss translations. Add language codes and corroborate."
            )
        return report
    if report.get("coverage_token") != args.accept_partial:
        raise ValueError(
            "Recheck alternate names across languages first. This coverage decision is missing or stale."
        )
    # A follow-up is tied to an existing event. No blanket override or global 'ignore warnings'.
    target = args.id
    if target and (target not in rows or target in leases):
        raise ValueError("Unknown or already held continuation.")
    distinct = set(args.distinct or ())
    need = set()
    for m in report["matches"]:
        key, kind = m["id"], m["relation"]
        if key == target:
            continue
        if kind in ("same", "verify_claim", "recent", "revisit"):
            raise ValueError("Existing event or corrected claim. Check again or continue its id explicitly.")
        if kind == "review":
            need.add(m["review_token"])
    if need != distinct:
        raise ValueError(
            "Resolve the current review set. Use --distinct REVIEW_TOKEN only after verifying independence."
        )
    if target and card != rows[target]["card"]:
        raise ValueError("Use the original event card for a continuation.")
    if target and rows[target]["stage"] in ("avoid", "correction"):
        raise ValueError("Resolve the prior objection or correction with the owner first.")
    ticket = identifier()
    key = target or identifier()
    until = now + args.seconds
    conn.execute("INSERT INTO leases VALUES (?,?,?,?,?)", (key, job, ticket, until, dumps(card)))
    result = dict(decision="reserved", id=key, ticket=ticket, expiry=until)
    if args.accept_partial:
        result.update(warnings=report["warnings"], coverage="partial")
    return result


def finish(args, conn, rows, leases, day, now):
    key = args.id
    old = rows.get(key)
    lease = leases.get(key)
    if (
        args.action == "deliver"
        and old
        and not lease
        and old.get("receipt") == fingerprint(args.ticket)
        and old["versions"][-1][1] == args.stage
    ):
        return dict(decision="already_delivered", id=key)
    if not lease or lease["ticket"] != args.ticket:
        raise ValueError("Stale or wrong ticket. Recheck before resuming.")
    if args.action == "renew":
        expiry = max(lease["expiry"], now + args.seconds)
        conn.execute("UPDATE leases SET expiry=? WHERE id=?", (expiry, key))
        return dict(decision="renewed", id=key, expiry=expiry)
    if args.action == "deliver":
        if old and old["stage"] in STAGES[1:] and args.stage == "pitch":
            raise ValueError("A new proposal cannot undo a formal delivery.")
        if old and old["stage"] in ("avoid", "correction"):
            raise ValueError("Resolve the prior objection or correction with the owner first.")
        row = confirmed(old, old["card"] if old else lease["card"], args.stage, day)
        row.update(job=lease["job"], receipt=fingerprint(args.ticket))
        save(conn, key, row)
    conn.execute("DELETE FROM leases WHERE id=?", (key,))
    return dict(decision="delivered" if args.action == "deliver" else "released", id=key)


def perform(args, sqlite):
    action = args.action
    phrase(args.scope, 72)
    if hasattr(args, "seconds") and not 1 <= args.seconds <= 604800:
        raise ValueError("Choose a hold of one second through seven days.")
    if hasattr(args, "days") and not 0 <= args.days <= 3650:
        raise ValueError("Invalid reminder interval.")
    if action == "status" and not args.db.exists() and not args.db.is_symlink():
        return dict(scope=args.scope, present=False, enabled=False, coverage="none")
    with register(args, sqlite) as (conn, tag):
        now = int(time.time())
        day = dt.datetime.fromtimestamp(now, dt.timezone.utc).date().isoformat()
        if action in ("status", "init", "enable", "disable"):
            return dict(
                scope=args.scope,
                present=True,
                enabled=bool(tag[1]) if action == "status" else action != "disable",
            )
        if action == "clear":
            if args.confirm != args.scope:
                raise ValueError("Confirm the specific account to clear.")
            conn.execute("DELETE FROM records")
            conn.execute("DELETE FROM leases")
            conn.execute("UPDATE config SET enabled=0, instance=?", (identifier(),))
            return dict(cleared=True, enabled=False)
        if action in WRITES:
            conn.execute("DELETE FROM leases WHERE expiry <= ?", (now,))
        rows, leases = records(conn), live(conn, now)
        if action in ("preview", "import"):
            out = merges(args, conn, rows, leases, day, tag[2])
        elif action == "export":
            data = dumps(dict(format=FORMAT, events=[public(v) for v in rows.values()])).encode("utf-8")
            if len(rows) > 500 and not args.slice:
                raise ValueError("Export 500-event parts with --slice 1, --slice 2, etc.")
            if args.slice is not None:
                pos = (args.slice - 1) * 500
                if pos < 0 or pos >= len(rows):
                    raise ValueError("Invalid part number.")
                data = dumps(
                    dict(format=FORMAT, events=[public(v) for v in list(rows.values())[pos : pos + 500]])
                ).encode("utf-8")
            if len(data) > MAX_DATA:
                raise ValueError("Register exceeds transfer limit.")
            fresh(direct(args.output, ".json", new=True), data)
            out = dict(exported=len(loads(data)["events"]), total=len(rows))
        elif action == "list":
            out = dict(events=[dict(id=k, **public(v)) for k, v in rows.items()], active=len(leases))
        elif action in ("check", "reserve"):
            out = check_or_reserve(args, conn, rows, leases, day, now, tag[2])
        elif action in ("deliver", "renew", "release"):
            out = finish(args, conn, rows, leases, day, now)
        else:
            key = args.id
            if action == "show" and key in leases:
                return dict(id=key, stage="held", card=leases[key]["card"], scope=args.scope)
            if key not in rows:
                raise ValueError("Unknown event.")
            old = rows[key]
            revision = fingerprint([tag[2], key, old])
            if action == "show":
                return dict(scope=args.scope, id=key, revision=revision, **public(old))
            if key in leases or revision != args.confirm:
                raise ValueError("Held or changed. Review this event again.")
            if action == "forget":
                conn.execute("DELETE FROM records WHERE id=?", (key,))
                out = dict(forgotten=key)
            else:
                card = validate(payload(args.input))
                if args.stage != old["stage"] and not args.correct_stage:
                    raise ValueError(
                        "Changing a recorded stage requires explicit --correct-stage after owner review."
                    )
                hits = checked_matches(card, rows, leases, day, 7, tag[2], exclude=key)["matches"]
                if any(m["relation"] not in ("related", "review") for m in hits) or {
                    m["review_token"] for m in hits if m["relation"] == "review"
                } != set(args.distinct or ()):
                    raise ValueError("Check other matching events before revising this one.")
                save(conn, key, confirmed(old, card, args.stage, day))
                out = dict(revised=key)
        if action in WRITES:
            n, size = conn.execute("SELECT count(*),sum(length(CAST(body AS BLOB))) FROM records").fetchone()
            if n > MAX_COUNT or (size or 0) > MAX_DATA * 3 // 4:
                raise ValueError("Local register full. Export before extending it.")
        return dict(scope=args.scope, **out)


def command(args):
    try:
        import sqlite3
    except ImportError as e:
        raise OSError("Local SQLite unavailable. Use the authorized list or current session only.") from e
    try:
        result = perform(args, sqlite3)
    except sqlite3.Error as e:
        raise OSError("Cannot verify the specified register. Retry locally. No other scope checked.") from e
    result["action"] = args.action
    if args.action == "check":
        result["coverage"] = "specified register only"
        result["review_required"] = result.get("decision") in (
            "review",
            "verify_claim",
            "translation_check",
            "insufficient",
        ) or bool(result.get("warnings"))
    return result


def parse():
    p = Parser(description=__doc__)
    s = p.add_subparsers(dest="action", required=True)
    for mode in MODES:
        c = s.add_parser(mode)
        c.add_argument("--db", required=True, type=Path)
        c.add_argument("--scope", required=True)
        if mode in ("init", "enable"):
            c.add_argument("--consent", action="store_true", required=True)
        if mode in ("check", "reserve", "preview", "import", "revise"):
            c.add_argument("--input", type=Path, required=True, help="JSON file or - for stdin")
        if mode in ("check", "reserve"):
            c.add_argument("--days", type=int, default=7)
        if mode == "revise":
            c.add_argument("--correct-stage", action="store_true")
        if mode in ("preview", "import"):
            c.add_argument("--separate", type=int, action="append")
        if mode == "check":
            c.add_argument("--advisory", action="store_true")
        if mode == "reserve":
            c.add_argument("--job", required=True)
            c.add_argument("--accept-partial")
        if mode in ("reserve", "revise"):
            c.add_argument("--distinct", action="append")
        if mode in ("renew", "reserve"):
            c.add_argument("--seconds", type=int, default=21600)
        if mode in ("renew", "release", "deliver"):
            c.add_argument("--ticket", required=True)
        if mode in ("renew", "release", "deliver", "show", "forget", "revise", "reserve"):
            c.add_argument("--id", required=mode != "reserve")
        if mode in ("deliver", "revise"):
            c.add_argument("--stage", required=True, choices=STATES)
        if mode in ("import", "revise", "forget", "clear"):
            c.add_argument("--confirm", required=True)
        if mode == "export":
            c.add_argument("--output", type=Path, required=True)
            c.add_argument("--slice", type=int)
    return p.parse_args()


if __name__ == "__main__":
    sys.exit(run_report(command, parse()))
