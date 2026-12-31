"""Typeset transparent bilingual overlays with Pillow and Noto Serif SC VF (OFL).

Development only. Supply the font and a new path for marks.png. Page order is
fixed. The offline film uses just the resulting artwork, never a font service.
"""

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

INK, RED, PAPER, GOLD = "#181c1b", "#a42c19", "#f8efdc", "#eeb35f"
S = 2
W, H = 720, 1280


class Page:
    def __init__(self, font):
        self.font = str(font)
        self.im = Image.new("RGBA", (W * S, H * S))
        self.draw = ImageDraw.Draw(self.im)

    def line(self, x, y, xx, yy, color=INK, width=1):
        self.draw.line((x * S, y * S, xx * S, yy * S), fill=color, width=width * S)

    def words(self, x, y, text, size, color=INK, weight=640, slant=0, width=None):
        """Position actual ink bounds. Optional optical width for display faces."""
        face = ImageFont.truetype(self.font, size * S)
        face.set_variation_by_axes([weight])
        left, top, right, bottom = face.getbbox(text)
        mask = Image.new("L", (right - left, bottom - top))
        ImageDraw.Draw(mask).text((-left, -top), text, fill=255, font=face)
        mask = mask.crop(mask.getbbox())
        if slant:
            mask = mask.transform(
                (mask.width + int(mask.height * slant), mask.height),
                Image.Transform.AFFINE,
                (1, slant, -mask.height * slant, 0, 1, 0),
                resample=Image.Resampling.BICUBIC,
            )
            mask = mask.crop(mask.getbbox())
        if width:
            mask = mask.resize((width * S, mask.height), Image.Resampling.LANCZOS)
        if x * S + mask.width > W * S:
            raise ValueError("Type exceeds page: " + text)
        ink = Image.new("RGBA", mask.size, color)
        ink.putalpha(mask)
        self.im.paste(ink, (x * S, y * S))

    def proof(self):
        return self.im.resize((W, H), Image.Resampling.LANCZOS)


def panels(font, zh):
    p = Page(font)
    p.words(50, 65, "H A R V A R D    /    M A R K    I I", 21, weight=720)
    p.words(565, 54, "1947", 36, RED, 780)
    p.line(50, 101, 663, 101, width=2)
    if zh:
        p.words(54, 142, "这只飞蛾，", 92, weight=780)
        p.words(52, 266, "没给", 90, weight=780)
        p.words(267, 254, "bug", 100, RED, 820, .21, 173)
        p.words(463, 266, "起名。", 88, weight=780, width=207)
    else:
        p.words(52, 142, "This moth didn't", 81, weight=770, width=610)
        p.words(51, 258, "name the", 91, weight=770, width=398)
        p.words(482, 249, "bug.", 94, RED, 820, .2, 182)
    p.line(50, 404, 50, 454, RED, 4)
    yield p.proof()

    p = Page(font)
    p.words(47, 98, "1870", 220, PAPER, 760, width=487)
    p.words(547, 151, "s", 155, GOLD, 740, .24, 95)
    p.line(53, 317, 663, 317, GOLD, 2)
    if zh:
        p.words(53, 364, "爱迪生把电路里的毛病", 57, PAPER, 680, width=568)
        p.words(52, 470, "叫作", 72, PAPER, 710)
        p.words(235, 457, "bug", 93, GOLD, 760, .2, 162)
        p.words(411, 527, "。", 69, PAPER, 680)
        p.words(50, 998, "上图摘自 1947 年的计算机日志", 29, PAPER)
    else:
        p.words(50, 373, "Edison already called", 55, PAPER, 650)
        p.words(50, 459, "circuit faults", 59, PAPER, 650)
        p.words(470, 441, "bugs.", 82, GOLD, 750, .2, 182)
        p.words(50, 998, "Detail from the 1947 computer log", 29, PAPER)
    yield p.proof()

    p = Page(font)
    p.line(50, 745, 50, 785, GOLD, 4)
    p.words(52, 811, "1947   /   HARVARD    MARK II", 26, GOLD, 750)
    if zh:
        p.words(50, 883, "70 号继电器里，", 64, PAPER, 670)
        p.words(50, 978, "卡着一只飞蛾。", 71, PAPER, 770)
    else:
        p.words(50, 888, "A moth was stuck", 63, PAPER, 690)
        p.words(50, 980, "in relay 70.", 71, PAPER, 740)
    yield p.proof()

    p = Page(font)
    if zh:
        p.words(54, 100, "他们把它贴进了日志。", 65, weight=730, width=592)
    else:
        p.words(52, 76, "They taped it", 57, weight=720)
        p.words(52, 155, "into the logbook.", 58, weight=720)
    p.line(50, 232, 665, 232, RED, 2)
    p.line(52, 222, 52, 279, RED, 4)
    yield p.proof()

    p = Page(font)
    p.words(51, 71, "9   S E P T E M B E R    1 9 4 7", 21, RED, 760)
    p.line(52, 115, 660, 115, width=2)
    p.words(50, 164, "First", 60, weight=710, width=142)
    p.words(221, 156, "actual", 69, RED, 830, .22, 195)
    p.words(441, 164, "case of", 60, weight=710, width=202)
    p.words(51, 263, "bug being found.", 67, weight=710, width=559)
    p.line(219, 238, 406, 232, RED, 3)
    if zh:
        p.words(50, 953, "头一回，", 57, weight=720)
        p.words(278, 953, "还真", 57, RED, 840)
        p.words(398, 953, "找着一只。", 57, weight=720)
    else:
        p.words(51, 957, "HARVARD   /   MARK II", 29, RED, 720)
        p.words(50, 1023, "U.S. NAVAL HISTORICAL CENTER    ·    NH 96566-KN", 19, weight=700)
    yield p.proof()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path)
    parser.add_argument("output", type=Path)
    a = parser.parse_args()
    art = Image.new("RGBA", (2 * W, 5 * H))
    for column in range(2):
        for i, frame in enumerate(panels(a.font, column == 0)):
            art.paste(frame, (column * W, i * H))
    with a.output.open("xb") as out:
        art.quantize(colors=256, method=Image.Quantize.FASTOCTREE).save(out, "PNG", optimize=True)


if __name__ == "__main__":
    main()