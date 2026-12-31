"""Install the side-by-side edition for explicit use in Codex without touching a canonical installation."""

import argparse
from pathlib import Path
import sys
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from package_open import build, NAME

ALIAS = NAME + "-open-v2"
VERSION = "2.0.0"


def once(data, before, after):
    if data.count(before) != 1:
        raise ValueError("Unexpected side-by-side package anchor " + before)
    return data.replace(before, after, 1)


def preview_file(relative, body):
    """Change metadata and displayed invocation instructions only. Assets stay byte-identical."""
    if relative == "SKILL.md":
        text = body.decode()
        if f'version: "{VERSION}"' not in text:
            raise ValueError("This installer is for " + VERSION)
        text = once(text, f"\nname: {NAME}\n", f"\nname: {ALIAS}\n")
        text = once(text, "description: Use when", "description: Use when explicitly selecting the side-by-side edition or when")
        return text.encode()
    if relative == "agents/openai.yaml":
        text = once(body.decode(), "$" + NAME + " ", "$" + ALIAS + " ")
        text = once(text, "Open · 真事短视频", "Open v2 · 真事短视频（并行）")
        return (text.rstrip() + "\n\npolicy:\n  allow_implicit_invocation: false\n").encode()
    if relative in ("START-HERE.md", "START-HERE.zh-CN.md"):
        text = body.decode()
        heading, _, rest = text.split("\n\n", 2)
        if relative == "START-HERE.md":
            note = f"**{VERSION}** · Side-by-side installation. Select " + "`" + "$" + ALIAS + "`" + " in Codex."
        else:
            note = f"**{VERSION}** · 正式版并行安装包。请在 Codex 点名 " + "`" + "$" + ALIAS + "`" + "。"
        _, body = rest.split("\n\n", 1)
        intro = ("This folder has a separate name. Keep it intact and select it explicitly. "
                 "In another client, open the SKILL.md in this folder. Keep other editions in their own directories."
                 if relative == "START-HERE.md" else
                 "保留整个独立目录。在其他客户端中打开本目录的 SKILL.md。与已有版本对照时请分别指定各自的路径。")
        rest = intro + "\n\n" + body
        rest = rest.replace(NAME + "/SKILL.md", ALIAS + "/SKILL.md")
        rest = rest.replace("$" + NAME + "`", "$" + ALIAS + "`")
        rest = rest.replace("`" + NAME + "`", "`" + ALIAS + "`")
        return (heading + "\n\n" + note + "\n\n" + rest).encode()
    return body


def install(package, parent):
    if not parent.is_dir():
        raise ValueError("Specify an existing skills parent directory.")
    target = parent / ALIAS
    if target.exists() or target.is_symlink():
        raise ValueError("The side-by-side installation already exists. Choose another parent folder.")
    # Compare the complete payload against a locally built reference. Never extract arbitrary paths.
    with tempfile.TemporaryDirectory(dir=parent, prefix=".tsv-preview-") as work:
        check = Path(work) / "reference.zip"
        build(check)
        ready = Path(work) / ALIAS
        with zipfile.ZipFile(check) as reference, zipfile.ZipFile(package) as supplied:
            if supplied.namelist() != reference.namelist():
                raise ValueError("Archive contents differ from this checkout.")
            for entry in reference.infolist():
                name = entry.filename
                expected = reference.read(entry)
                if supplied.getinfo(name).file_size != len(expected) or supplied.read(name) != expected:
                    raise ValueError("Different release content in " + name)
                relative = name.split("/", 1)[1]
                path = ready / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(preview_file(relative, expected))
        if target.exists() or target.is_symlink():
            raise ValueError("Destination appeared during verification.")
        ready.rename(target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--parent", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(install(args.package, args.parent))
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))
