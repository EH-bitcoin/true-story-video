"""Optional, original OpenGL study. Uses local texture maps, type and two authorized recordings."""

from functools import lru_cache
import json
from pathlib import Path
import subprocess

import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
SIZE = (1080, 1920)
RATE = 48000
WHITE, SOFT, ORANGE = "#fff8e9", "#cfdae0", "#ff9258"
MONO = "IBMPlexMono-Medium.ttf"
SERIF = "NotoSerifSC-VF.ttf"


def project():
    return json.loads((ROOT / "cut.json").read_text(encoding="utf8"))


def decode(ff, source):
    cmd = [ff, "-v", "error", "-nostdin", "-protocol_whitelist", "file", "-i", str(source),
           "-vn", "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.check_output(cmd), dtype="<f4")


def audio(ff, assets, plan):
    """Keep all samples, gap and original perspective. No speed change or added sound."""
    intro = decode(ff, assets / "intro.wav")
    recording = decode(ff, assets / "radio.mp3")
    width = round(RATE * plan["frames"] / plan["fps"])
    lead = round(RATE * plan["lead"] / plan["fps"])
    start = 2000
    if len(intro) + start > lead or lead + len(recording) > width:
        raise ValueError("Recordings exceed the edit. Retime the plan for this take.")
    a, b = (np.zeros(width, dtype="f4") for _ in range(2))
    a[start:start + len(intro)] = intro * 10 ** (4.85 / 20)
    b[lead:lead + len(recording)] = recording * 10 ** (-6.40 / 20)
    if np.max(np.abs(a + b)) >= .98:
        raise ValueError("Check output headroom before rendering.")
    # Each bar uses the actual RMS energy of 10 ms of radio input.
    levels = np.zeros(1500, dtype="f4")
    windows = recording[:len(recording) // 480 * 480].reshape(-1, 480)
    levels[:len(windows)] = np.sqrt((windows ** 2).mean(axis=1))
    return a, b, np.clip(np.sqrt(levels * 2.8) - .15, .015, 1.).astype("f4")


class Scene:
    def __init__(self, assets, plan, levels, size):
        self.assets = assets
        self.plan = plan
        self.size = size
        self.ctx = g = gl.create_standalone_context(require=330)
        self.program = p = g.program(
            vertex_shader="""#version 330
            in vec2 vertex;
            void main() { gl_Position = vec4(vertex, 0., 1.); }
            """,
            fragment_shader=(ROOT / "world.frag").read_text(encoding="utf8"),
        )
        self.vao = g.simple_vertex_array(
            p, g.buffer(np.array([[-1, -1], [3, -1], [-1, 3]], dtype="f4").tobytes()), "vertex"
        )
        self.fbo = g.framebuffer([g.texture(size, 4), g.texture(size, 4)])
        self.fbo.use()
        g.viewport = (0, 0, *size)
        self.images = []
        for name, file in (("lunar", "lroc_color_16bit_srgb_4k.tif"),
                           ("terrain", "ldem_16.tif"),
                           ("clouds", "cloud_combined_2048.jpg"),
                           ("earth", "world.topo.bathy.200408.3x5400x2700.jpg")):
            with Image.open(assets / file) as src:
                if name == "terrain":
                    layer = g.texture(src.size, 1, np.asarray(src, dtype="f4").tobytes(), dtype="f4")
                else:
                    layer = g.texture(src.size, 3, src.convert("RGB").tobytes())
            layer.build_mipmaps()
            layer.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
            layer.repeat_y = False
            self.bind(name, layer)
        self.bind("trace", g.texture((len(levels), 1), 1, levels.tobytes(), dtype="f4"))
        self.ink = self.bind("ink", g.texture(SIZE, 4))
        self.translation = self.bind("translation", g.texture(SIZE, 4))
        self.last = self.last_text = None
        p["pixels"].value = size
        p["lead"].value = plan["lead"] / plan["fps"]

    def bind(self, name, obj):
        i = len(self.images)
        self.program[name].value = i
        obj.use(location=i)
        self.images.append(obj)
        return obj

    @lru_cache(None)
    def font(self, pts, weight):
        f = ImageFont.truetype(str(self.assets / (MONO if weight == 0 else SERIF)), pts)
        if weight:
            f.set_variation_by_axes([weight])
        return f

    def label(self, d, position, string, pts, weight=600, color=WHITE, spacing=0):
        font = self.font(pts, weight)
        x, y = position
        for char in string:
            d.text((round(x), y), char, fill=color, anchor="ls", font=font)
            x += font.getlength(char) + spacing
        if x - spacing > 1034:
            raise ValueError("Line exceeds the image. " + string)

    def design(self, shot):
        if self.last == shot:
            return
        canvas = Image.new("RGBA", SIZE)
        d = ImageDraw.Draw(canvas)
        self.label(d, (92, 152), "APOLLO 11", 30, 0, WHITE, 3)
        self.label(d, (764, 152), "画面示意", 31, 600, WHITE, 5)
        if shot in ("opening", "listener"):
            if shot == "opening":
                self.label(d, (88, 968), "1969.07.20", 32, 0, ORANGE, 3)
                self.label(d, (78, 1158), "地球这头", 165, 660, WHITE, 5)
            else:
                self.label(d, (95, 1096), "HOUSTON", 32, 0, ORANGE, 3)
                self.label(d, (91, 1197), "休斯敦", 67, 520, WHITE, 8)
        else:
            earth = shot != "call"
            self.label(d, (100, 965), "HOUSTON" if earth else "TRANQUILITY BASE", 30, 0, ORANGE, 2)
            self.label(d, (96, 1061), "地球" if earth else "月球", 69, 670)
            d.line((266, 1007, 266, 1065), fill=ORANGE, width=3)
            self.label(d, (304, 1054), "查理·杜克" if earth else "阿姆斯特朗", 44, 530)
            self.label(d, (104, 1244), "NASA", 26, 0, SOFT, 2)
            self.label(d, (191, 1244), "原声", 26, 510, SOFT, 3)
        self.ink.write(canvas.tobytes())
        self.last = shot

    def subtitle(self, words):
        if self.last_text == words:
            return
        canvas = Image.new("RGBA", SIZE)
        d = ImageDraw.Draw(canvas)
        for i, line in enumerate(words.splitlines()):
            self.label(d, (97, 1404 + i * 92), line, 64, 560, WHITE, 3)
        self.translation.write(canvas.tobytes())
        self.last_text = words

    def draw(self, frame):
        t = frame / self.plan["fps"]
        shot = next(x for x in self.plan["shots"] if x[1] <= frame < x[2])
        name, start, end, air, a, b, key = shot
        self.design(name)
        words = next((x[2] for x in self.plan["titles"] if x[0] <= frame < x[1]), "")
        self.subtitle(words)
        p = self.program
        u = (frame - start) / (end - start - 1)
        q = u * (.64 + .36 * u * (3 - 2*u))
        values = np.asarray(a) * (1-q) + np.asarray(b) * q
        p["camera"].value = tuple(values[:3])
        p["orbit"].value = tuple(np.deg2rad(values[3:]))
        p["key"].value = tuple(key)
        p["air"].value = float(air)
        p["time"].value = t
        p["seed"].value = frame / 23.
        p["radio"].value = float(frame >= self.plan["lead"])
        self.vao.render(gl.TRIANGLES)

    def image(self, index):
        return self.fbo.read(components=3, alignment=1, attachment=index)


def output_video(ff, folder, camera, count):
    processes = []
    try:
        for title in ("plate.mp4", "open.mp4"):
            cmd = [ff, "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", "%dx%d" % camera.size, "-r", str(camera.plan["fps"]), "-i", "-",
                   "-an", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                   "-c:v", "libx264", "-threads", "4", "-crf", "16", "-preset", "fast",
                   "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                   "-movflags", "+faststart", str(folder / title)]
            processes.append(subprocess.Popen(cmd, stdin=subprocess.PIPE))
        for frame in range(count):
            camera.draw(frame)
            for i, process in enumerate(processes):
                process.stdin.write(camera.image(i))
            if frame % 72 == 0:
                print("frame", frame, flush=True)
        for process in processes:
            process.stdin.close()
        for process in processes:
            if process.wait():
                raise RuntimeError("Check encoder log")
    finally:
        for process in processes:
            if process.poll() is None:
                process.kill()
                process.wait()
