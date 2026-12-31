"""Validate evidence links and trace a zero-based frame to claims and records, offline."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import Parser, check_version, frame_rate, integer, read_json, relative_name, run_report

KINDS = ("observed", "reported", "inference", "hypothesis")
VISUALS = ("archive", "diagram", "reconstruction", "caption", "footage", "illustration")


def label(row, key):
    v = row.get(key)
    if not isinstance(v, str) or not v.strip():
        raise ValueError(f"Expected nonempty {key} in {row.get('id', 'row')}.")
    return v


def index(data, key):
    rows = data.get(key)
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"Expected a nonempty {key} list.")
    table = {}
    for r in rows:
        if not isinstance(r, dict):
            raise ValueError(f"Expected an object in {key}.")
        ident = label(r, "id")
        if ident in table:
            raise ValueError(f"Duplicate {key} id {ident}.")
        table[ident] = r
    return table


def links(row, key, available):
    values = row.get(key)
    if (
        not isinstance(values, list)
        or not values
        or any(not isinstance(v, str) or v not in available for v in values)
        or len(set(values)) != len(values)
    ):
        raise ValueError(f"Unknown, duplicate or missing {key} link in {row['id']}.")
    return set(values)


def inspect(data, at=None, master=None, require=None):
    if check_version(data, "evidence").get("schema") != "evidence/1":
        raise ValueError("Declare schema evidence/1.")
    count = integer(data.get("frames"), "frames", 1)
    fps = frame_rate(data.get("fps"))
    if master and (
        master["frames"] != count
        or abs(master["picture_seconds"] - count / fps) > 1 / fps + 1e-6
        or (master["nominal_fps"] and abs(master["nominal_fps"] - fps) > 0.01)
    ):
        raise ValueError("Evidence time base differs from the master.")
    if at is not None and integer(at, "frame") >= count:
        raise ValueError("Requested frame is outside the picture.")
    sources = index(data, "sources")
    claims = index(data, "claims")
    shots = index(data, "shots")
    used_sources, used_claims = set(), set()
    report = dict(
        frames=count,
        fps=fps,
        sources=len(sources),
        claims=len(claims),
        shots=len(shots),
        warnings=[],
        scope="links and timing only",
        editorial_review="required",
    )
    for r in sources.values():
        for key in ("title", "uri", "locator", "credit", "rights"):
            label(r, key)
        if "asset" in r:
            name = relative_name(r["asset"])
            if require:
                require(name)
    for r in claims.values():
        label(r, "text")
        if r.get("kind") not in KINDS:
            raise ValueError(f"Declare kind in {r['id']}: " + ", ".join(KINDS))
        used_sources.update(links(r, "sources", sources))
    end = 0
    for r in shots.values():
        a, b = [integer(r.get(k), k) for k in ("in_frame", "out_frame")]
        if not end <= a < b <= count:
            raise ValueError(f"Invalid or overlapping shot {r['id']}. Use the primary picture clock.")
        if a > end:
            report["warnings"].append(f"Unindexed frames [{end}, {a}).")
        end = b
        if r.get("visual") not in VISUALS:
            raise ValueError("Use a known visual type for " + r["id"])
        if r["visual"] == "reconstruction":
            label(r, "label")
        refs = links(r, "claims", claims)
        used_claims.update(refs)
        if at is not None and a <= at < b:
            ids = {s for c in refs for s in claims[c]["sources"]}
            report["trace"] = dict(
                frame=at,
                shot=r,
                claims=[claims[k] for k in r["claims"]],
                sources=[s for k, s in sources.items() if k in ids],
            )
    if at is not None and "trace" not in report:
        raise ValueError(f"No indexed shot at frame {at}.")
    if end < count:
        report["warnings"].append(f"Unindexed frames [{end}, {count}).")
    for table, used, what in ((claims, used_claims, "claim"), (sources, used_sources, "source")):
        for unused in sorted(set(table) - used):
            report["warnings"].append(f"Unreferenced {what}: {unused}.")
    return report


if __name__ == "__main__":
    p = Parser(description=__doc__)
    p.add_argument("evidence", type=Path)
    p.add_argument("--frame", type=int, help="Zero-based picture frame, exclusive out")
    sys.exit(run_report(lambda a: inspect(read_json(a.evidence), a.frame), p.parse_args()))
