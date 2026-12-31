"""Offline motion graphic for the Apollo exercise. 720x1280 RGB, no system fonts."""

import base64
import math
import zlib
from functools import lru_cache

W, H = 720, 1280
INK = bytes.fromhex("0b1c22")
GRID = bytes.fromhex("193139")
LINE = bytes.fromhex("335059")
MUTED = bytes.fromhex("93b7b8")
MINT = bytes.fromhex("83e0c9")
CREAM = bytes.fromhex("fcf2db")
ORANGE = bytes.fromhex("ff7647")
RED = bytes.fromhex("df4824")


def rect(img, x, y, w, h, color):
    left, top, right, bottom = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if right <= left or bottom <= top:
        return
    stripe = color * (right - left)
    start = (W * top + left) * 3
    for i in range(start, start + (bottom - top) * W * 3, W * 3):
        img[i : i + len(stripe)] = stripe


def segment(img, x, y, u, v, color, width=1):
    steps = max(1, abs(u - x), abs(v - y))
    for j in range(steps + 1):
        rect(img, x + round(j * (u - x) / steps), y + round(j * (v - y) / steps), width, width, color)


def circle(img, x, y, r, color):
    for dy in range(-r, r + 1):
        rx = round(math.sqrt(r * r - dy * dy))
        rect(img, x - rx, y + dy, 2 * rx + 1, 1, color)


def polar(x, y, r, angle):
    return round(x + r * math.sin(angle)), round(y - r * math.cos(angle))


def tick(img, x, y, a, b, angle, color, thick):
    segment(img, *polar(x, y, a, angle), *polar(x, y, b, angle), color, thick)


def vehicle(img, shift):
    """Illustrative Saturn V silhouette, upright at right. No telemetry is implied."""
    x, base = 515, 844 - shift

    def body(y, h, w, top, bottom, ink=CREAM):
        for row in range(h):
            half = round(w * (top + (bottom - top) * row / max(1, h - 1)))
            rect(img, x - half, base + y + row, 2 * half, 1, ink)
            if ink == CREAM and half >= 6:
                rect(img, x + half // 3, base + y + row, half * 2 // 3, 1, bytes.fromhex("c2c6b7"))
                rect(img, x + half - 4, base + y + row, 4, 1, MUTED)

    def band(y, h, w, c=INK):
        rect(img, x - w, base + y, w * 2, h, c)

    body(-463, 41, 4, 0.15, 1)
    body(-422, 24, 6, 1, 1)
    for z in (-5, 4):
        segment(img, x + z, base - 399, x + z * 2, base - 382, CREAM, 2)
    body(-383, 24, 15, 0.35, 1)
    body(-360, 52, 17, 1, 1)
    body(-308, 24, 24, 0.7, 1)
    body(-284, 52, 24, 1, 1)
    body(-232, 34, 36, 0.67, 1)
    body(-198, 178, 36, 1, 1)
    for y, h, w in [
        (-361, 4, 14),
        (-340, 2, 17),
        (-309, 5, 16),
        (-304, 3, 17),
        (-285, 4, 22),
        (-238, 4, 23),
        (-199, 8, 35),
        (-188, 2, 35),
        (-129, 15, 35),
        (-104, 3, 35),
        (-65, 2, 35),
        (-30, 7, 35),
    ]:
        band(y, h, w)
    for y, h, w in [(-259, 20, 22), (-156, 29, 35), (-65, 39, 35)]:
        for dx in (-w + 3, 0):
            rect(img, x + dx, base + y, round(0.47 * w), h, INK)
    for dx in (-30, 24):
        rect(img, x + dx, base - 188, 3, 149, LINE)
    for y in (-279, -137, -116, -107, -77, -32):
        band(y, 1, 21 if y < -200 else 34, LINE)
    rect(img, x - 12, base - 92, 19, 10, RED)
    rect(img, x - 12, base - 88, 19, 2, CREAM)
    rect(img, x - 12, base - 92, 7, 5, LINE)
    for z in (-1, 1):
        for y in range(37):
            dx = int(0.49 * y)
            rect(img, x + 35 if z == 1 else x - 35 - dx, base - 55 + y, dx, 1, CREAM if z == 1 else MUTED)
    for dx in (-23, 0, 23):
        for y in range(18):
            w = 5 + y // 3
            rect(img, x + dx - w, base - 20 + y, 2 * w, 1, MUTED)
    band(-18, 2, 33)


class Plate:
    def __init__(self, labels, cues, envelope):
        self.labels = labels
        self.cues = cues
        self.envelope = envelope
        self.board = self.draw_board()
        self.log = self.draw_log()

    @lru_cache(maxsize=70)
    def glyph(self, key, color):
        data = self.labels[key]
        w, h = data["width"], data["height"]
        mask = zlib.decompress(base64.b64decode(data["alpha"]))
        if len(mask) != w * h:
            raise ValueError("Invalid lettering asset.")
        ramp = [bytes((a * (255 - i) + b * i + 127) // 255 for a, b in zip(INK, color)) for i in range(256)]
        return [b"".join(ramp[x] for x in mask[i : i + w]) for i in range(0, len(mask), w)]

    def type(self, img, key, x, y, color=CREAM, anchor="center"):
        lines = self.glyph(key, color)
        w = len(lines[0]) // 3
        left = x - {"center": w // 2, "left": 0, "right": w}[anchor]
        if left < 0 or left + w > W or y < 0 or y + len(lines) > H:
            raise ValueError("Lettering outside frame: " + key)
        for dy, row in enumerate(lines):
            start = ((y + dy) * W + left) * 3
            img[start : start + len(row)] = row

    def draw_board(self):
        img = bytearray(INK * (W * H))
        self.type(img, "question", 360, 174)
        cx, cy = 220, 560
        for x in range(413, 666, 36):
            rect(img, x, 329, 1, 556, GRID)
        for y in range(331, 886, 36):
            rect(img, 413, y, 252, 1, GRID)
        for y in range(331, 886, 9):
            rect(img, 653 if (y - 331) % 36 else 641, y, 13 if (y - 331) % 36 else 25, 1, LINE)
        for x, y in [(414, 331), (414, 870), (665, 331), (665, 870)]:
            rect(img, x - 5, y, 11, 1, MUTED)
            rect(img, x, y - 5, 1, 11, MUTED)
        for i in range(120):
            major = i % 10 == 0
            tick(
                img,
                cx,
                cy,
                141 if major else 149,
                157,
                i * math.pi / 60,
                MUTED if major else LINE,
                2 if major else 1,
            )
        for z in (-1, 1):
            rect(img, cx + z * 114 - 4, cy, 9, 1, MUTED)
        self.type(img, "margin", 518, 312, MUTED)
        self.type(img, "audio", 55, 952, CREAM, "left")
        self.type(img, "clock", 665, 955, MINT, "right")
        rect(img, 54, 1036, 610, 1, LINE)
        return img

    def draw_log(self):
        img = bytearray(INK * (W * H))
        self.type(img, "answer", 360, 174)
        self.type(img, "contact", 360, 355, MINT)
        self.type(img, "time", 360, 436, ORANGE)
        self.type(img, "missionTime", 360, 689, MUTED)
        rect(img, 84, 831, 550, 2, LINE)
        for k in range(101):
            h = 23 if k % 10 == 0 else 9 if k % 5 == 0 else 4
            rect(img, 84 + round(k * 5.5), 833, 2, h, LINE)
        self.type(img, "zero", 84, 779, MUTED, "left")
        self.type(img, "start", 84, 883, CREAM, "left")
        self.type(img, "one", 634, 883, MUTED, "right")
        self.type(img, "lift", 430, 779, CREAM)
        self.type(img, "stop", 430, 883, ORANGE)
        self.type(img, "release", 430, 929, MUTED)
        rect(img, 54, 1008, 612, 1, LINE)
        self.type(img, "reference", 360, 1042, MUTED)
        return img

    def frame(self, n):
        if n >= 300:
            img = self.log[:]
            x = 84 + round(346 * min(1, (n - 300) / 14))
            rect(img, 84, 829, x - 84, 6, ORANGE)
            circle(img, 84, 832, 6, CREAM)
            circle(img, x, 832, 10, ORANGE)
            circle(img, x, 832, 4, INK)
            return img
        img = self.board[:]
        k = max(i for i, c in enumerate(self.cues) if c["onset"] <= max(n, self.cues[0]["onset"]))
        key = ["ign", "6", "5", "4", "3", "2", "1", "0", "0", "launch"][k]
        status = "engine" if k == 0 else "count" if k < 8 else "run" if k == 8 else "call"
        # Introduce the record once. The first spoken number takes over the frame.
        if k == 0:
            self.type(img, "mission", 344, 109, CREAM, "right")
            self.type(img, "date", 376, 112, MUTED, "left")
        hy = self.labels[key]["height"]
        self.type(img, key, 221, 560 - hy // 2, CREAM if k < 7 else ORANGE)
        self.type(img, status, 220, 763, MINT)
        elapsed = min(120, int(n * 120 / 206))
        for i in range(0, elapsed, 2):
            tick(img, 220, 560, 161, 166, i * math.pi / 60, ORANGE, 3)
        circle(img, *polar(220, 560, 164, elapsed * math.pi / 60), 5, ORANGE)
        shift = round(max(0, n - 274) ** 2 * 0.070)
        if shift:
            # Keep the drawing inside the diagram area as it leaves the pad.
            shift = min(shift, 44)
        for dx in [-22, 0, 22]:
            length = round((10 + min(28, n / 5) + shift) * (0.9 + 0.15 * math.sin(dx + n * 1.91)))
            for dy in range(min(length, 40 + shift)):
                w = round((1 - dy / length) * 10)
                rect(img, 515 + dx - w, 842 - shift + dy, 2 * w, 1, ORANGE if dy < length * 0.8 else RED)
                if dy < length * 0.5:
                    rect(img, 515 + dx - w // 2, 842 - shift + dy, w, 1, CREAM)
        vehicle(img, shift)
        # A scrolling cursor over the actual audio envelope. This is recording time.
        pos = round(151 * n / 299)
        for i, h in enumerate(self.envelope):
            rect(img, 55 + 4 * i, 1036 - h, 2, 2 * h + 1, MINT if i <= pos else LINE)
        x = 55 + 4 * pos
        rect(img, x, 989, 3, 96, ORANGE)
        circle(img, x + 1, 989, 4, ORANGE)
        return img
