"""Build a parallel, opt-in variant from the local release. No checkout edits."""
import argparse
import hashlib
from pathlib import Path
import sys
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from install_preview import ALIAS, preview_file
from package_open import build


def package(destination):
    destination = Path(destination).absolute()
    if destination.suffix.lower() != ".zip" or destination.exists() or destination.is_symlink():
        raise ValueError("Supply a fresh .zip path.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as work:
        source = Path(work) / "canonical.zip"
        ready = Path(work) / "alias.zip"
        build(source)
        with zipfile.ZipFile(source) as src, zipfile.ZipFile(ready, "x") as out:
            for member in src.infolist():
                rel = member.filename.split("/", 1)[1]
                info = zipfile.ZipInfo(ALIAS + "/" + rel, member.date_time)
                info.create_system = member.create_system
                info.external_attr = member.external_attr
                out.writestr(info, preview_file(rel, src.read(member)), compress_type=member.compress_type,
                             compresslevel=9)
        with zipfile.ZipFile(ready) as z:
            if z.testzip():
                raise ValueError("Side-by-side package integrity failure.")
        payload = ready.read_bytes()
        with destination.open("xb") as out:
            out.write(payload)
        return hashlib.sha256(payload).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    cli = parser.parse_args()
    try:
        print(f"{package(cli.output)}  {cli.output.name}")
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))
