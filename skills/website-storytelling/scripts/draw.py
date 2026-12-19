import bisect
import math
import subprocess as sp
import time
from functools import lru_cache

import numpy as np
import skia as k
from base import FPS, Path, W, get, os, sys
from film import rec
from PIL import Image

sw, sh = 1920, 1080
white = 0xFFFDFDFC
ink = 0xFF10171B


def clamp(r):
    return max(0, min(r, 1))


def brush(color, a=1, stroke=0):
    paint = k.Paint(AntiAlias=True, Color=color)
    paint.setAlphaf(clamp(a))
    if stroke:
        paint.setStyle(k.Paint.kStroke_Style)
        paint.setStrokeWidth(stroke)
    return paint


@lru_cache(maxsize=32)
def font(face, size):
    path = str(Path(os.environ["WINDIR"]) / "Fonts" / (face + ".ttf"))
    f = k.Font(k.Typeface.MakeFromFile(path), size)
    f.setSubpixel(True)
    f.setHinting(k.FontHinting.kNone)
    return f


def text(c, line, x, y, size=36, color=white, a=1, face="seguisb", width=1600, align=0):
    if a <= 0.001:
        return
    f = font(face, size)
    w = f.measureText(line)
    shrink = min(width / max(w, 1), 1.0)
    c.save()
    c.translate(x, y)
    c.scale(shrink, shrink)
    c.drawString(line, -align * w, 0, f, brush(color, a))
    c.restore()


def bg(accent):
    y, x = np.mgrid[0:sh, 0:sw].astype(np.float32)
    warm = np.exp(-((x - 1790) ** 2 + (y + 100) ** 2) / 510000)
    cool = np.exp(-((x - 100) ** 2 + (y - 950) ** 2) / 650000)
    vals = np.stack(
        [
            13 + warm * ((accent >> 16) & 255) * 0.31 + cool * 10,
            17 + warm * ((accent >> 8) & 255) * 0.22 + cool * 27,
            23 + warm * (accent & 255) * 0.19 + cool * 32,
            np.full_like(x, 255),
        ],
        axis=-1,
    )
    vals[:, :, :3] += np.random.default_rng(66).normal(0, 1.45, x.shape)[:, :, None]
    a = np.clip(vals, 0, 255).astype("uint8")
    return np.ascontiguousarray(a[:, :, [2, 1, 0, 3]])


def rectangle(c, x, y, w, h, r, paint):
    c.drawRoundRect(k.Rect.MakeXYWH(x, y, w, h), r, r, paint)


@lru_cache(maxsize=3)
def read_image(file):
    im = k.Image.open(str(file))
    if not im:
        raise ValueError("Missing recorded frame " + str(file))
    return im.makeRasterImage()


class Design:
    def __init__(self, out, data, take):
        self.data = data
        self.take = take
        self.folder = out / ("draft" if take["preview"] else "take")
        self.motion = get(out / "motion.json")
        self.accent = 0xFF000000 | int(data["accent"].lstrip("#"), 16)
        self.background = bg(self.accent)
        self.plates = {}
        self.pixels = np.empty((sh, sw, 4), np.uint8)
        self.surface = k.Surface.MakeRasterDirect(
            k.ImageInfo.Make(
                sw, sh, k.ColorType.kBGRA_8888_ColorType, k.AlphaType.kPremul_AlphaType
            ),
            self.pixels,
        )
        self.starts = [s["start"] for s in data["shots"]]

    def render(self, f):
        d = self.data
        i = bisect.bisect_right(self.starts, f) - 1
        s = d["shots"][i]
        event = self.take["events"][i]
        ac = self.accent
        wide, zoom, cx, cy, intro, title, opacity = self.motion[f]
        n = f - s["start"]
        dt = (f - s["hit"]) / FPS
        c = self.surface.getCanvas()
        screen = self.take["frames"][bisect.bisect_right(self.take["frames"], f) - 1]
        im = read_image(self.folder / f"{screen}.jpg")
        w = 1584 - 409 * wide
        h = w * 9 / 16
        x = 168 + 515 * wide
        y = 79 + 91 * wide
        if not i:
            x += 80 * (1 - intro)
            y += 26 * (1 - intro)
        r = 24 + 8 * wide
        key = (round(x, 2), round(y, 2), round(w, 2))
        if key in self.plates:
            self.pixels[:] = self.plates[key]
        else:
            self.pixels[:] = self.background
            for radius in [655, 687, 725, 774, 837, 918, 1020, 1146]:
                c.drawCircle(1710, 480, radius, brush(ac, 0.052 * wide + 0.021, 1.35))
            # Shade the perimeter only. Interiors are covered by the recorded page.
            c.save()
            c.clipRRect(
                k.RRect.MakeRectXY(k.Rect.MakeXYWH(x + 3, y + 3, w - 6, h - 6), r, r),
                k.ClipOp.kDifference,
                False,
            )
            for j in [9, 23, 40]:
                rectangle(
                    c,
                    x - j,
                    y - j + 14,
                    w + j * 2,
                    h + j * 2,
                    r + j,
                    brush(0xFF04060B, 0.085),
                )
            c.restore()
            if x == 168 or x == 683:
                self.plates[key] = self.pixels.copy()
        c.save()
        c.clipRRect(
            k.RRect.MakeRectXY(k.Rect.MakeXYWH(x, y, w, h), r, r), doAntiAlias=True
        )
        u = x - (zoom - 1) * cx * w
        v = y - (zoom - 1) * cy * h
        scale = w * zoom / W
        dst = k.Rect.MakeXYWH(u, v, w * zoom, h * zoom)
        c.drawImageRect(
            im, dst, k.SamplingOptions(k.FilterMode.kLinear), brush(white, opacity)
        )

        def halo(box, amount):
            if amount < 0.005:
                return
            bx, by, bw, bh = box
            xx, yy = u + bx * scale - 7, v + by * scale - 5
            ww, hh = bw * scale + 14, bh * scale + 10
            for st, col, alpha in [(14, ink, 0.22), (8, white, 0.98), (5, ac, 1)]:
                rectangle(
                    c, xx, yy, ww, hh, min(hh / 2, 20), brush(col, alpha * amount, st)
                )

        if "box" in event:
            bx, by, bw, bh = event["box"]
            mx, my = bx + bw / 2, by + bh / 2
            x0, y0 = event["from"]
            progress = rec.smooth(
                (f - max(s["start"], s["hit"] - 49))
                / max(1, min(49, s["hit"] - s["start"]))
            )
            px = u + (x0 + (mx - x0) * progress) * scale
            py = (
                v
                + (y0 + (my - y0) * progress - 32 * math.sin(math.pi * progress))
                * scale
            )
            pointer = clamp(progress * 4) * clamp((0.7 - dt) * 3)
            glow = clamp((dt + 0.33) * 6) * clamp((0.99 - dt) * 3)
            if event["glide"]:
                glow *= clamp((0.11 - dt) * 10)
            halo(event["box"], glow)
            if "click" in s and 0 <= dt < 0.53:
                c.drawCircle(
                    px,
                    py,
                    10 + 54 * (1 - (1 - dt / 0.53) ** 2),
                    brush(ac, 1 - dt / 0.53, 5),
                )
            if pointer > 0:
                c.save()
                c.translate(px, py)
                sc = 1 - 0.22 * max(0, 1 - abs(dt) * 7)
                c.scale(sc, sc)
                c.rotate(-13)
                p = k.Path()
                p.moveTo(0, 0)
                for pt in [(2, 34), (10, 26), (17, 40), (24, 37), (17, 23), (30, 22)]:
                    p.lineTo(*pt)
                p.close()
                c.drawPath(p, brush(ink, pointer, 5))
                c.drawPath(p, brush(white, pointer))
                c.restore()
        if "mark" in event:
            time = dt - event["glide"] / FPS - (0.5 if event.get("target") else -0.3)
            halo(event["mark"], clamp(time * 3.2) * clamp((3.05 - time) * 2))
        c.restore()
        rectangle(c, x, y, w, h, r, brush(white, 0.32 * opacity, 1.8))
        if s.get("layout") == "split":
            a = title * clamp((wide - 0.46) * 2.4)
            lines = s["title"].splitlines()
            xx = 82
            base = 506 - (len(lines) - 1) * 52
            c.drawLine(xx, base - 150, xx + 92 * intro, base - 150, brush(ac, a, 5))
            for j, line in enumerate(lines):
                t = rec.smooth((n - 4 - j * 5) / 35)
                text(
                    c,
                    line,
                    xx,
                    base + j * 105 + 44 * (1 - t),
                    115,
                    white if not j else ac,
                    a * t,
                    "segoeuib",
                    552,
                )
            text(
                c,
                s["tag"],
                xx,
                base + (len(lines) - 1) * 105 + 78 + 23 * (1 - intro),
                34,
                0xFFE5E8E9,
                a,
                "segoeui",
                538,
            )
        else:
            a = title * (1 - wide)
            text(c, f"{i + 1:02}", 168, 52, 27, ac, a, "seguisb", 65)
            c.drawLine(226, 29, 226, 54, brush(white, 0.45 * a, 1.5))
            text(
                c,
                s["title"].replace("\n", " "),
                250,
                53 + 19 * (1 - intro),
                35,
                white,
                a,
                "seguisb",
                950,
            )
            text(c, s["tag"].upper(), 1750, 51, 21, ac, a, "seguisb", 460, 1)
        for a, b, line in d["subs"]:
            if a <= f / FPS < b:
                amount = clamp((f / FPS - a) * 18 + 0.3) * clamp(
                    (b - f / FPS) * 18 + 0.3
                )
                text(c, line, 960, 1037, 41, white, amount, "seguisb", 1710, 0.5)
                break
        c.drawRect(k.Rect.MakeXYWH(0, 1076, 1920 * f / d["frames"], 4), brush(ac, 0.88))
        return self.pixels

    def still(self, f):
        return Image.fromarray(self.render(f)[:, :, [2, 1, 0]])


def preview(out, design):
    shots = design.data["shots"]
    tiles = Image.new("RGB", (1280, 360 * ((len(shots) + 1) // 2)), "#0f1217")
    proof = out / "proof"
    proof.mkdir(exist_ok=True)
    for i, s in enumerate(shots):
        k = min(
            s["end"] - 45,
            max(s["start"] + 90, s["hit"] + int(60 * s.get("glide", 0)) + 78),
        )
        frame = design.still(k)
        frame.save(proof / f"{i}.jpg", quality=93, subsampling=0)
        tiles.paste(
            frame.resize((640, 360), Image.Resampling.LANCZOS),
            (i % 2 * 640, i // 2 * 360),
        )
    tiles.save(out / "preview.jpg", quality=93)


def encode(out, design):
    dest = out / "showcase.mp4"
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-v",
        "warning",
        "-nostdin",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "bgra",
        "-video_size",
        "1920x1080",
        "-framerate",
        "60",
        "-i",
        "pipe:0",
        "-i",
        str(out / "mix.wav"),
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_primaries",
        "bt709",
        "-c:v",
        "libx264",
        "-threads",
        "6",
        "-preset",
        "veryfast",
        "-profile:v",
        "high",
        "-level:v",
        "4.2",
        "-crf",
        "16",
        "-g",
        "120",
        "-c:a",
        "aac",
        "-b:a",
        "224k",
        "-ar",
        "48000",
        "-movflags",
        "+faststart",
        str(dest),
    ]
    start = time.monotonic()
    with sp.Popen(cmd, stdin=sp.PIPE) as p:
        try:
            for f in range(design.data["frames"]):
                p.stdin.write(design.render(f))
                if f % 300 == 0:
                    print(
                        "Export",
                        f,
                        "/",
                        design.data["frames"],
                        round(time.monotonic() - start, 1),
                        "s",
                        flush=True,
                    )
        finally:
            p.stdin.close()
        if p.wait():
            raise RuntimeError("Video encoder failed")


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    design = Design(out, get(out / "timing.json"), get(out / "take.json"))
    preview(out, design)
    if "--render" in sys.argv:
        encode(out, design)
