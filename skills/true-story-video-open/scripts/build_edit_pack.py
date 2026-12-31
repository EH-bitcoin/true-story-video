"""Package only explicitly indexed assets, pair with the master and test the staged ZIP."""

import shutil
import sys
import tempfile
from pathlib import Path
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_edit_pack import pair_report, run_check
from rebuild_cut import validate_languages
from runtime import Parser, check_version, digest, dumps, member, read_json, relative_name, run_report


def files(spec):
    names = [spec.get(k) for k in ("guide", "picture", "shots", "cover", "credits")]
    for field in ("captions", "visuals", "extras"):
        items = spec.get(field, [])
        if not isinstance(items, list):
            raise ValueError("Use a list for " + field)
        names.extend(items)
    for key in ("audio", "voice_sources"):
        roles = spec.get(key, {})
        if not isinstance(roles, dict):
            raise ValueError("Use a map for " + key)
        names.extend(roles.values())
    if "evidence" in spec:
        names.append(spec["evidence"])
    selected = {relative_name(name) for name in names}
    if "edit-pack.json" in selected:
        raise ValueError("The manifest cannot list itself as an asset.")
    return sorted(selected)


def entry(name):
    info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    if Path(name).suffix.lower() in {
        ".json", ".md", ".txt", ".srt", ".vtt", ".csv", ".tsv", ".otio", ".xml", ".svg",
        ".html", ".css", ".js", ".py", ".yaml", ".yml", ".ass", ".wav", ".wave",
    }:
        info.compress_type = zipfile.ZIP_DEFLATED
        # ZipFile.open(ZipInfo) reads the level from the entry on Python 3.8+.
        if hasattr(info, "compress_level"):
            info.compress_level = 6
        else:
            info._compresslevel = 6
    return info


def build(master, manifest, output, ff=None, pro=None, review_note=None):
    if output.suffix.lower() != ".zip" or output.exists() or output.is_symlink():
        raise ValueError("Use a new .zip output.")
    spec = dict(check_version(read_json(manifest), "edit-pack"))
    validate_languages(spec)
    if review_note is not None:
        if not review_note.strip() or len(review_note) > 1000:
            raise ValueError("Supply a nonblank review note up to 1,000 characters.")
        spec["review_note"] = review_note.strip()
    spec["schema"] = "edit-pack/1"
    spec["master_sha256"] = digest(master)
    if pro is not None:
        spec["pro_sha256"] = digest(pro)
    elif "pro_sha256" in spec:
        raise ValueError("Pass --pro to bind the project, or remove the stale pro_sha256.")
    paths = {k: member(manifest.parent, k) for k in files(spec)}
    for name, path in paths.items():
        if (
            path.samefile(master)
            or path.samefile(manifest)
            or (pro and path.samefile(pro))
            or path.suffix.lower() == ".vmg"
            or path.name.lower() in (".env", "id_rsa", "id_ed25519")
        ):
            raise ValueError(
                "Keep the master, manifest, secrets and Pro project outside indexed assets: " + name
            )
    spec["asset_sha256"] = {k: digest(p) for k, p in paths.items()}
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp) / "pair.zip"
        with zipfile.ZipFile(staged, "x") as z:
            z.writestr(entry("edit-pack.json"), dumps(spec).encode())
            for name, path in paths.items():
                info = entry(name)
                info.file_size = path.stat().st_size
                with z.open(info, "w") as dst, path.open("rb") as src:
                    shutil.copyfileobj(src, dst, 1024 * 1024)
        report = run_check(master, staged, ff, pro)
        if report["status"] != "passed":
            if not review_note or not report["content"].get("can_stage_for_review"):
                return report
            report["staged_for_review"] = True
        with staged.open("rb") as src, output.open("xb") as dst:
            shutil.copyfileobj(src, dst, 1024 * 1024)
    report.update(output=output.name, master_sha256=spec["master_sha256"], zip_sha256=digest(output))
    return report


if __name__ == "__main__":
    p = Parser(description=__doc__)
    p.add_argument("master", type=Path)
    p.add_argument("manifest", type=Path, help="Relative asset paths resolve beside this file")
    p.add_argument("output", type=Path)
    p.add_argument("--pro", type=Path)
    p.add_argument("--ffmpeg")
    p.add_argument(
        "--review-note", help="Explain an expected difference to save a review ZIP. Does not grant a pass."
    )
    sys.exit(run_report(
        lambda a: pair_report(build, a.master, a.manifest, a.output, a.ffmpeg, a.pro, a.review_note),
        p.parse_args(),
    ))
