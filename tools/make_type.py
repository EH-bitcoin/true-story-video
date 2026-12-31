"""Optional designer tool. Export fixed title masks for the app-free Apollo lesson."""

from pathlib import Path
import argparse
import base64
import hashlib
import json
import zlib
from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[1]
SERIF = ROOT / "docs/media/fonts/InstrumentSerif-Regular.ttf"


def render(serif, mono):
    # Individual typeset captions, no runtime font discovery or conversion of user files.
    labels = {
        "mission": ("APOLLO  11", 29),
        "date": ("16 JUL 1969", 25),
        "question": ("Liftoff at zero?", 114),
        "audio": ("NASA   /   LAUNCH AUDIO", 22),
        "engine": ("IGNITION", 22),
        "count": ("COUNTDOWN", 22),
        "run": ("ENGINES ON", 22),
        "call": ("LIFTOFF CALL", 22),
        "contact": ("THE MISSION LOG", 24),
        "answer": ("After zero.", 118),
        "missionTime": ("MISSION TIME   /   SECONDS", 21),
        "time": ("+0.63 s", 228),
        "reference": ("NASA HISTORY   /   SP-4029", 21),
        "zero": ("RANGE ZERO", 22),
        "lift": ("LIFTOFF", 22),
        "release": ("UMBILICAL DISCONNECT", 19),
        "start": ("0.00", 26),
        "stop": ("+0.63", 26),
        "one": ("+1.00", 21),
        "clock": ("RECORDING", 20),
        "margin": ("SATURN V", 20),
        "ign": ("T", 245),
        "questionMark": ("?", 255),
        "launch": ("UP", 163),
        **{str(i): (str(i), 254) for i in range(7)},
    }
    out = {}
    for name, (text, size) in labels.items():
        font = ImageFont.truetype(str(serif if size >= 100 else mono), size)
        glyph = font.getmask(text, "L")
        w, h = glyph.size
        out[name] = dict(
            text=text,
            width=w,
            height=h,
            alpha=base64.b64encode(zlib.compress(bytes(glyph), 9)).decode("ascii"),
        )
        print(name, w, h)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mono", type=Path, help="IBM Plex Mono Medium TTF (google/fonts ofl/ibmplexmono)")
    p.add_argument("output", type=Path, help="New lettering.json")
    a = p.parse_args()
    print("Mono SHA-256", hashlib.sha256(a.mono.read_bytes()).hexdigest())
    result = render(SERIF, a.mono)
    with a.output.open("xb") as file:
        file.write((json.dumps(result, indent=2) + "\n").encode("utf-8"))
