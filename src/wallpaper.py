"""Draws ../wallpapers/*.png and ../docs/wallpaper.png. Needs only numpy and Pillow.

    python src/wallpaper.py                 # all of them, at 3840 x 2160
    python src/wallpaper.py blood-moon      # just one
    python src/wallpaper.py --scale .25 --out /tmp/try    # small and quick

A shape is a field over the picture: the distance to its edge, in pixels of the 3840 x 2160 board, negative inside.
Adding a smooth random field moves the edge in and out, which is the torn stamp edge of the icons, and the smooth
minimum of two fields joins shapes the way liquid does. The edge is antialiased from the field itself.
"""
import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
WIDTH, HEIGHT = 3840, 2160
NEAR_BLACK, BONE = "#0a0a0a", "#f4f2ee"
BLOOD = ((0, "#f0304c"), (.55, "#dc1f3a"), (1, "#b5122a"))


def rgb(colour):
    return np.array([int(colour[i:i + 2], 16) for i in (1, 3, 5)], np.float32)


def smooth(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def melt(a, b, k):
    """Smooth minimum: joins two fields with a fillet about k wide."""
    h = np.clip(k - np.abs(a - b), 0, None) / k
    return np.minimum(a, b) - h * h * h * k / 6


def ramp(t, stops):
    places = [place for place, _ in stops]
    colours = np.array([rgb(colour) for _, colour in stops])
    return np.stack([np.interp(t, places, colours[:, c]) for c in range(3)], -1).astype(np.float32)


class Board:
    """A picture being painted, back to front. All sizes are in pixels of the full 3840 x 2160 size."""

    def __init__(self, seed, scale):
        self.rng = np.random.default_rng(seed)
        self.scale = scale
        self.w, self.h = round(WIDTH * scale), round(HEIGHT * scale)
        self.x = ((np.arange(self.w, dtype=np.float32) + .5) / scale)[None, :]
        self.y = ((np.arange(self.h, dtype=np.float32) + .5) / scale)[:, None]
        self.picture = np.empty((self.h, self.w, 3), np.float32)
        self.picture[:] = rgb(NEAR_BLACK)

    def noise(self, period, stretch=1):
        """Smooth random field from about -1 to 1, with bumps about one period wide."""
        across, down = WIDTH / period, HEIGHT / (period * stretch)
        lattice = self.rng.uniform(-1, 1, (math.ceil(down) + 5, math.ceil(across) + 5)).astype(np.float32)
        dx, dy = self.rng.uniform(1.5, 2.5, 2)
        return np.asarray(Image.fromarray(lattice).resize(
            (self.w, self.h), Image.Resampling.BICUBIC, box=(dx, dy, dx + across, dy + down)))

    def tear(self, size=1.0, fine=1.0):
        """How far the edge is pushed: slow wobble, stamp-like nicks, and some fine fibre in places."""
        patches = .35 + .65 * smooth(-.35, .5, self.noise(310))
        edge = 7 * self.noise(260) + 7 * self.noise(97) + patches * (7.5 * self.noise(43) + 4 * self.noise(21))
        return size * edge + fine * patches * (1.7 * self.noise(10) + .9 * self.noise(5))

    def cover(self, field):
        """How much of each pixel is inside the field's shape, 0 to 1."""
        down, across = np.gradient(field)
        return np.clip(.5 - field / np.maximum(np.hypot(down, across), 1e-3), 0, 1)

    def paint(self, cover, colour, strength=1.0):
        if isinstance(colour, str):
            colour = rgb(colour)
        self.picture += (cover * strength)[..., None] * (colour - self.picture)

    def shadow(self, field, reach, strength=.5):
        self.paint(np.exp(-np.clip(field, 0, None) / reach), "#000000", strength)

    def sheet(self, field, colour, rim, reach=70, shadow=None):
        """A torn sheet of paper: its shadow on what is below, the pale torn rim, then the sheet."""
        self.shadow(field if shadow is None else shadow, reach)
        self.paint(self.cover(field), rim)
        self.paint(self.cover(field + 4 + 5 * self.noise(60) + 3 * self.noise(14)), colour)

    def glow(self, x, y, rx, ry, colour, strength):
        d = np.hypot((self.x - x) / rx, (self.y - y) / ry)
        self.paint(np.exp(-2.2 * d * d), colour, strength)

    def polygon(self, points):
        """Distance field of a closed outline, worked out on a coarse grid because it is smooth."""
        step = 6
        gx = np.arange(-step, WIDTH + 2 * step, step, dtype=np.float32)
        gy = np.arange(-step, HEIGHT + 2 * step, step, dtype=np.float32)
        px, py = np.meshgrid(gx, gy)
        near = np.full(px.shape, 1e12, np.float32)
        inside = np.zeros(px.shape, bool)
        for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
            ex, ey = bx - ax, by - ay
            if ex == ey == 0:
                continue
            t = np.clip(((px - ax) * ex + (py - ay) * ey) / (ex * ex + ey * ey), 0, 1)
            near = np.minimum(near, (px - ax - t * ex) ** 2 + (py - ay - t * ey) ** 2)
            if ay != by:
                inside ^= ((ay > py) != (by > py)) & (px < ex * (py - ay) / ey + ax)
        coarse = np.sqrt(near) * np.where(inside, -1, 1)
        x0 = y0 = 1.5
        return np.asarray(Image.fromarray(coarse.astype(np.float32)).resize(
            (self.w, self.h), Image.Resampling.BICUBIC, box=(x0, y0, x0 + WIDTH / step, y0 + HEIGHT / step)))

    def circle(self, x, y, r):
        return np.hypot(self.x - x, self.y - y) - r

    def run(self, x, top, end, w, sway=0.0, phase=0.0):
        """A run of blood from top down to end: w is half its width at the bulb, and it is slimmer above that."""
        t = (self.y - top) / max(end - top, 1)
        line = x + sway * (np.sin(t * 2.6 + phase) - math.sin(2.6 + phase))
        half = w * (.42 + .60 * np.exp(-np.clip(t, 0, None) * 3.2) + .08 * smooth(.6, 1, t))
        below = np.clip(self.y - (end - 1.7 * w), 0, None)
        body = np.maximum(np.hypot(self.x - line, below) - half, top - self.y)
        return melt(body, self.circle(x, end - w, w), w * 2.4)

    def stroke(self, x, y, r, start, end, w):
        """An arc with round ends, in degrees clockwise from three o'clock, thickest in the middle."""
        angle = np.degrees(np.arctan2(self.y - y, self.x - x)) % 360
        t = np.clip((angle - start) / (end - start), 0, 1)
        at = np.radians(start + t * (end - start))
        return np.hypot(self.x - x - r * np.cos(at), self.y - y - r * np.sin(at)) - w * (.45 + .55 * np.sin(math.pi * t))

    def save(self, path):
        """Light paper grain and dither from one repeating tile: it hides banding, and PNG can still pack it."""
        tile = blue_noise(128)
        grain = np.tile(tile, (self.h // 128 + 1, self.w // 128 + 1))[:self.h, :self.w, None]
        path.parent.mkdir(parents=True, exist_ok=True)
        picture = np.clip(self.picture + grain + .5, 0, 255).astype(np.uint8)
        Image.fromarray(picture).save(path, optimize=True)


def blue_noise(n):
    """Even, clump-free noise from -.5 to .5 that repeats without a seam."""
    rng = np.random.default_rng(1)
    f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None, :])
    keep = 1 - np.exp(-(f / .23) ** 2)
    tile = rng.random((n, n))
    for _ in range(40):
        tile = np.fft.ifft2(np.fft.fft2(tile) * keep).real
        tile = tile.ravel().argsort().argsort().reshape(n, n) / (n * n - 1) - .5
    return tile.astype(np.float32)


def drop_outline(x, y, r):
    """The drop of the icons: the round part has radius r and centre x, y."""
    half = [((0, -2.35), (.12, -1.75), (1, -.95), (1, 0)), ((1, 0), (1, .56), (.56, 1), (0, 1))]
    points = []
    for a, b, c, d in half:
        for t in np.linspace(0, 1, 40)[:-1]:
            s = 1 - t
            points.append(tuple(s ** 3 * a[i] + 3 * s * s * t * b[i] + 3 * s * t * t * c[i] + t ** 3 * d[i] for i in (0, 1)))
    points += [(0, 1)] + [(-px, py) for px, py in reversed(points[1:])]
    return [(x + px * r, y + py * r) for px, py in points]


# ---- the wallpapers ---------------------------------------------------------
def blood_drop(b):
    x, y, r = 2440, 1185, 352
    drop = b.polygon(drop_outline(x, y, r))
    for away, colour, rim in ((780, "#0f0b0c", "#1a1214"), (520, "#150c0f", "#24141a"),
                              (300, "#1e0d13", "#33161f"), (125, "#2b0e18", "#4a1826")):
        around = [(x + (r + .5 * away) * math.cos(a), y + (r + .5 * away) * math.sin(a)) for a in np.linspace(-.42, math.pi + .42, 60)]
        b.sheet(b.polygon([(x, y - 2.35 * r - .72 * away), *around]) - .5 * away + b.tear(1.45), colour, rim)
    tear = b.tear(.85)
    shape = drop + tear
    for dx, end, w in ((-155, 1702, 24), (28, 1800, 33), (178, 1604, 20)):
        shape = melt(shape, b.run(x + dx, y + math.sqrt(r * r - dx * dx) - 60, end, w) + tear * .35, 90)
    b.shadow(shape, 45, .45)
    b.paint(b.cover(shape), ramp(((b.y - (y - 2.35 * r)) * .9 + (b.x - x + r) * .25) / (3.5 * r), BLOOD))
    b.paint(b.cover(b.stroke(x, y, r * .70, 128, 196, 26) + tear * .5), BONE)


def blood_drip(b):
    back = ((170, 790, 30), (520, 600, 22), (900, 1040, 36), (1330, 690, 24), (1690, 900, 30), (2030, 1300, 40),
            (2330, 760, 24), (2590, 1500, 40), (3000, 980, 30), (3290, 1360, 36), (3690, 800, 28))
    front = ((40, 640, 36), (345, 900, 48), (610, 560, 24), (1090, 1130, 54), (1240, 700, 30), (1500, 590, 24),
             (1850, 960, 48), (2180, 650, 27), (2430, 1230, 54), (2790, 1700, 66), (2945, 830, 32),
             (3150, 1120, 48), (3400, 640, 26), (3560, 990, 44), (3800, 700, 36))
    b.glow(2790, 500, 2300, 1500, "#2a0a12", .8)
    for runs, base, colours, k in ((back, 300, ((0, "#1c060b"), (1, "#5c0e1c")), 260),
                                   (front, 290, ((0, "#30070f"), (.17, "#640f1e"), (.4, "#b0162c"), (.75, "#dc1f3a"), (1, "#f0304c")), 330)):
        tear, soft = b.tear(.8), 7 * b.noise(260) + 3 * b.noise(110)
        curtain = b.y - base + 110 * b.noise(620, 99) + tear
        # A soft minimum over the runs, so that the arches between two of them come out round.
        near = sum(np.exp(-np.maximum(b.run(x, base - 90, end, w, sway=w * .3, phase=x) + soft * w / 60 + tear * .22, -200) / 24)
                   for x, end, w in runs)
        shape = melt(curtain, -24 * np.log(near + 1e-30), k)
        b.shadow(shape, 60)
        b.paint(b.cover(shape), ramp(b.y[:, 0] / max(end for _, end, _ in runs), colours)[:, None, :])
    for x, end, w in front:
        if w > 45:
            b.paint(b.cover(b.stroke(x, end - w, w * .55, 130, 205, w * .13)), BONE)


def blood_moon(b):
    x, y, r = 2380, 900, 505
    moon = b.circle(x, y, r)
    for away, colour, rim in ((620, "#100b0c", "#1c1215"), (360, "#180c10", "#2a141b"), (150, "#240d15", "#401722")):
        b.sheet(moon - away + b.tear(1.5), colour, rim)
    tear = b.tear(.8)
    b.shadow(moon + tear, 60, .4)
    b.paint(b.cover(moon + tear), ramp(((b.y - y + r) * .95 + (b.x - x + r) * .2) / (2.2 * r), BLOOD))
    for base, height, slope, colour, rim in ((1330, 120, .02, "#6d1122", "#a01a30"), (1520, 130, -.05, "#3d0c17", "#641525"),
                                             (1720, 120, .04, "#1d0a0f", "#3a121c"), (1910, 90, -.02, "#0c0a0a", "#231416")):
        hills = base + slope * (b.x - WIDTH / 2) - b.y
        far = hills + height * (b.noise(900, 99) + .53 * b.noise(430, 99))
        near = far + height * (.28 * b.noise(205, 99) + .15 * b.noise(100, 99))
        b.sheet(near * .8 + b.tear(.8), colour, rim, 80, shadow=far * .8 + 20)
    for sx, sy, size in ((760, 560, 13), (1335, 372, 8), (1130, 800, 6), (3215, 470, 11), (430, 905, 7), (3345, 800, 6),
                         (1010, 310, 5), (520, 390, 6), (1560, 180, 7), (3420, 250, 5), (300, 640, 4), (1290, 1010, 4)):
        b.paint(b.cover(b.circle(sx, sy, size) + size * .22 * b.noise(size * 1.6 + 6)), BONE, .9)


def blood_still(b):
    x, y = 1920, 1390
    pool = np.hypot(b.x - x, (b.y - y) * 3.1)
    for r, colour, rim in ((1420, "#0f0b0c", "#1c1316"), (1060, "#160c0f", "#281519"), (740, "#220d14", "#3d1822"),
                           (455, "#3d0e1a", "#6a1a2b"), (215, "#8f1428", "#b5122a")):
        b.sheet((pool - r) * (.4 + .6 * np.abs(b.x - x) / np.maximum(pool, 1)) + b.tear(.9), colour, rim, 45)
    drop = b.polygon(drop_outline(x, 775, 104)) + b.tear(.3, .3)
    b.paint(b.cover(drop), ramp((b.y[:, 0] - 531) / 348, BLOOD)[:, None, :])
    b.paint(b.cover(b.stroke(x, 775, 68, 128, 200, 8.5)), BONE)


WALLPAPERS = {"blood-drop": blood_drop, "blood-drip": blood_drip, "blood-moon": blood_moon, "blood-still": blood_still}


def preview(folder, path):
    """All of them side by side, with their names."""
    w, h, gap, line = 800, 450, 30, 52
    sheet = Image.new("RGB", (2 * w + 3 * gap, 2 * (h + line) + gap), "#151314")
    pen = ImageDraw.Draw(sheet)
    face = ImageFont.truetype(ROOT / "src/anton.woff2", 22)
    for i, name in enumerate(WALLPAPERS):
        x, y = gap + i % 2 * (w + gap), gap + i // 2 * (h + line)
        sheet.paste(Image.open(folder / f"{name}.png").resize((w, h), Image.Resampling.LANCZOS), (x, y))
        pen.rectangle((x - 1, y - 1, x + w, y + h), outline="#2f2727")
        pen.text((x + w / 2, y + h + 9), name, font=face, fill="#b9b4ad", anchor="ma")
    sheet.save(path, optimize=True)


def main():
    options = argparse.ArgumentParser()
    options.add_argument("names", nargs="*", help=f"from {', '.join(WALLPAPERS)}; all when left out")
    options.add_argument("--scale", type=float, default=1)
    options.add_argument("--out", type=Path, default=ROOT / "wallpapers")
    options = options.parse_args()
    for name in options.names or WALLPAPERS:
        board = Board(sum(name.encode()), options.scale)
        WALLPAPERS[name](board)
        board.save(options.out / f"{name}.png")
        print(name, round((options.out / f"{name}.png").stat().st_size / 1e6, 2), "MB")
    if options.out == ROOT / "wallpapers":
        preview(options.out, ROOT / "docs/wallpaper.png")


if __name__ == "__main__":
    main()
