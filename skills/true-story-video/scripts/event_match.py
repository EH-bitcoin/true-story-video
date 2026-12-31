"""Conservative candidate retrieval. No calls to external services or assumptions about taste."""

import datetime as dt
import hashlib
import json
import re
import unicodedata
from collections import Counter
from urllib.parse import urlsplit

STAGES = ("pitch", "script", "voice", "film", "published")
STATES = STAGES + ("correction", "avoid")
LISTS = ("event_aliases", "finding_aliases", "names", "sources", "topics")
FIELDS = ("event", "finding", "where", "when", "languages") + LISTS


def fingerprint(value):
    canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def phrase(value, maximum=320):
    if (
        not isinstance(value, str)
        or not 1 <= len(value) <= maximum
        or value.strip() != value
        or not value.isprintable()
        or re.search(
            r"(?i)(?:(?<!\w)[a-z]:[\\/]|\\\\|^[/\\]|(?:^|\s)(?:file|data|javascript):|"
            r"(?<!\w)(?:sk|pk)[-_][\w-]{12,}|bearer\s+|(?:password|token|key|secret|sig)=)",
            value,
        )
    ):
        raise ValueError("Use a short public line without paths, credentials or controls.")
    return value


def date(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("Use YYYY-MM-DD for the record date.")
    return dt.date.fromisoformat(value)


def validate(data):
    if not isinstance(data, dict) or not set(data) <= set(FIELDS):
        raise ValueError("Use only the documented public event fields.")
    for name in ("event", "finding"):
        if len(norm(phrase(data.get(name)))) < 2:
            raise ValueError("Describe both what happened and what was discovered.")
    for field in ("when", "where"):
        if field in data:
            phrase(data[field], 100)
    for field in LISTS:
        items = data.get(field, [])
        if not isinstance(items, list) or len(items) > 12:
            raise ValueError("Use a list of at most twelve values per field.")
        for item in items:
            phrase(item, 500 if field == "sources" else 220)
            if not norm(item):
                raise ValueError("Empty identity hint.")
            if field == "sources":
                uri = urlsplit(item)
                if (
                    uri.scheme not in ("http", "https")
                    or not uri.hostname
                    or uri.username is not None
                    or "\\" in item
                    or " " in item
                ):
                    raise ValueError("Use public http(s) references without user information.")
    if "languages" in data:
        languages = data["languages"]
        covered = min(len(data.get(k + "_aliases", [])) for k in ("event", "finding"))
        if (
            not isinstance(languages, list)
            or not 1 <= len(languages) <= covered + 1
            or any(not isinstance(code, str) or not re.fullmatch("[a-z]{2,3}", code) for code in languages)
            or len(set(languages)) != len(languages)
        ):
            raise ValueError("Use distinct primary language codes. Supply both translations per extra language.")
    return data


def norm(value):
    text = unicodedata.normalize("NFKD", value.casefold())

    # Preserve decimal points, signs, percent and ratios. Conflicting measurements need review.
    def significant(i, c):
        if c.isalnum() or (unicodedata.category(c).startswith("M") and not "\u0300" <= c <= "\u036f"):
            return True
        if c in "+-−.,:/×" and i + 1 < len(text) and text[i + 1].isdigit():
            return True
        return c in "%‰" and i > 0 and text[i - 1].isdigit()

    return "".join(c for i, c in enumerate(text) if significant(i, c))


def source_id(url):
    # Preserve case in collection paths, remove fragments and common advertising parameters.
    u = urlsplit(url)
    query = "&".join(
        sorted(
            p for p in u.query.split("&") if p and not p.casefold().startswith(("utm_", "gclid=", "fbclid="))
        )
    )
    return (re.sub(r"^www\.", "", u.netloc.casefold()), u.path.rstrip("/"), query)


def hints(card, field):
    return set(map(norm, card.get(field, [])))


def fragments(card, field, length=3):
    """Include translations without joining phrases or giving long summaries extra weight."""
    for value in (card[field], *card.get(field + "_aliases", [])):
        text = norm(value)
        yield {text[i : i + length] for i in range(len(text) - length + 1)}


def wording(a, b):
    # A short translation can be close to the original even when the primary text is not.
    paired = []
    for field in ("event", "finding"):
        left = list(fragments(a, field))
        right = list(fragments(b, field))
        for first in left:
            for second in right:
                common = len(first & second)
                if common >= 3 and common * 4 >= min(len(first), len(second)):
                    return True
        # Ideographic paraphrases often share short words only. Require support on both axes.
        grams = set().union(*fragments(a, field, 2)) & set().union(*fragments(b, field, 2))
        paired.append({g for g in grams if all(unicodedata.name(c, "").startswith("CJK") for c in g)})
    return all(paired) and len(set.union(*paired)) >= 3


def relation(a, b):
    """Return evidence for review. Only paired event and finding identity permits auto-matching."""
    reasons = []
    for key in ("event", "finding"):
        if ({norm(a[key])} | hints(a, key + "_aliases")) & ({norm(b[key])} | hints(b, key + "_aliases")):
            reasons.append(key)
    if set(map(source_id, a.get("sources", []))) & set(map(source_id, b.get("sources", []))):
        reasons.append("source")
    if hints(a, "names") & hints(b, "names"):
        reasons.append("name")
    if a.get("where") and norm(a["where"]) == norm(b.get("where", "")):
        reasons.append("place")
    years = [set(re.findall(r"(?<![0-9])[12][0-9]{3}(?![0-9])", x.get("when", ""))) for x in (a, b)]
    if all(years) and years[0] & years[1]:
        reasons.append("year")
    if "event" in reasons and "finding" in reasons:
        if (all(years) and not years[0] & years[1]) or (
            a.get("where") and b.get("where") and "place" not in reasons
        ):
            return "review", reasons + ["check_context"]
        return "same", reasons
    if any(k in reasons for k in ("event", "finding", "source", "name")) or len(reasons) > 1:
        return "review", reasons
    if wording(a, b):
        return "review", reasons + ["wording"]
    if hints(a, "topics") & hints(b, "topics"):
        return "related", ["topic"]
    return None, []


def writing_systems(card):
    """Only a coverage signal. Different scripts need a bridge; the same script proves nothing."""
    systems = set()
    fields = [
        card["event"],
        card["finding"],
        *card.get("event_aliases", []),
        *card.get("finding_aliases", []),
    ]
    for value in fields:
        for c in value:
            if c.isalpha():
                name = unicodedata.name(c, "")
                if name:
                    systems.add(name.split(" ", 1)[0])
    return systems


def coverage_gap(card, pool):
    """Return no text, IDs, locations or examples belonging to unrelated records."""
    ours = writing_systems(card)
    languages = set(card.get("languages", []))
    for record in pool:
        prior = record["card"]
        if languages and prior.get("languages") and languages.isdisjoint(prior["languages"]):
            return True
        other = writing_systems(prior)
        if ours and other and not other.intersection(ours):
            return True
    return False


def evaluate(card, entries, recent_days=7, today=None):
    """Do not disclose unrelated events, candidate rankings, paths or a writer's other ideas."""
    today = today or dt.datetime.now(dt.timezone.utc).date()
    matches = []
    for row in entries:
        r, reasons = relation(card, row["card"])
        if not r:
            continue
        recent = 0 <= (today - date(row["date"])).days <= recent_days
        if r == "related" and not recent:
            continue
        if r == "same" and row["stage"] == "pitch":
            r = "recent" if recent else "revisit"
        if r == "same" and row["stage"] == "correction":
            r = "verify_claim"
        matches.append(dict(id=row["id"], stage=row["stage"], relation=r, reasons=reasons))
    kinds = Counter(m["relation"] for m in matches)
    decision = next(
        (k for k in ("same", "verify_claim", "review", "recent", "revisit", "related") if kinds[k]), "clear"
    )
    return {"decision": decision, "matches": matches}
