"""Draws the mouse cursors and writes them as an Xcursor theme into Bloodicons-cursor/.

    python src/cursor.py            # the theme
    python src/cursor.py --preview  # docs/cursor.png, from the finished theme

Needs numpy and Pillow. Every shape is a distance field: a function of the pixel grid that says how
far each point is from the edge, below zero inside. One field gives all the layers of a cursor: the
red body, the off-white rim (the same shape grown a little), the dark line round it and the shadow.

Lengths are in units of 1/24 of the cursor size, so one unit is one pixel at size 24. The origin is
the hot spot: the corner of its pixel for pointers with a tip (default), its middle for the rest.
"""
import copy
import math
import shutil
import struct
import sys
from functools import partial
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
THEME = ROOT / "Bloodicons-cursor"
SIZES = (24, 32, 48, 64, 96)

BLOOD = ((240, 48, 76), (220, 31, 58), (181, 18, 42))   # top, middle, bottom
BONE = (244, 242, 238)
INK = (37, 6, 12)
TILE = (10, 10, 10)


# ---- fields -----------------------------------------------------------------
class Grid:
    """The sample points of one picture, and the shapes measured on them."""

    def __init__(self, size, box=(-26, -26, 28, 30), centred=False):
        self.size, self.k = size, size / 24
        self.ss = 6 if size < 60 else 4
        x0, y0, x1, y1 = (math.floor(v * self.k) for v in box)
        self.left, self.top, self.w, self.h = x0, y0, x1 - x0, y1 - y0
        nudge = .5 if centred else 0
        step = (np.arange(self.w * self.ss) + .5) / self.ss + x0 - nudge
        down = (np.arange(self.h * self.ss) + .5) / self.ss + y0 - nudge
        self.x, self.y = np.meshgrid(step / self.k, down / self.k)
        self.torn = max(0, min(1, (size - 36) / 40))    # small sizes stay clean

    def snap(self, v):
        """v moved to the nearest whole pixel."""
        return round(v * self.k) / self.k

    def turned(self, degrees):
        """The same points seen by a shape turned clockwise round the hot spot."""
        g = copy.copy(self)
        c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
        g.x, g.y = self.x * c + self.y * s, self.y * c - self.x * s
        return g

    def moved(self, x, y):
        g = copy.copy(self)
        g.x, g.y = self.x - x, self.y - y
        return g

    def odd(self, half):
        """Half the thickness of a stroke, set so that it fills an odd number of whole pixels."""
        return (2 * math.ceil(half * self.k - 1) + 1) / self.k / 2

    def dot(self, x, y, r):
        return np.hypot(self.x - x, self.y - y) - r

    def bar(self, x0, y0, x1, y1, r0, r1=None):
        """A line with round ends, r0 thick at one end and r1 at the other."""
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((self.x - x0) * dx + (self.y - y0) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
        return np.hypot(self.x - x0 - t * dx, self.y - y0 - t * dy) - (r0 + ((r0 if r1 is None else r1) - r0) * t)

    def convex(self, *points):
        """Convex shape, points clockwise on screen. Grown, its corners stay sharp."""
        d = None
        for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
            n = math.hypot(x1 - x0, y1 - y0)
            side = ((self.x - x0) * (y1 - y0) - (self.y - y0) * (x1 - x0)) / n
            d = side if d is None else np.maximum(d, side)
        return d

    def rect(self, x0, y0, x1, y1):
        return self.convex((x0, y0), (x1, y0), (x1, y1), (x0, y1))

    def shape(self, points, r=0):
        """Any outline. r rounds the corners and grows it."""
        best = np.full(self.x.shape, 1e9)
        inside = np.zeros(self.x.shape, bool)
        for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
            dx, dy = x1 - x0, y1 - y0
            if dx == dy == 0:
                continue
            px, py = self.x - x0, self.y - y0
            t = np.clip((px * dx + py * dy) / (dx * dx + dy * dy), 0, 1)
            best = np.minimum(best, (px - t * dx) ** 2 + (py - t * dy) ** 2)
            if dy:
                inside ^= ((y0 > self.y) != (y1 > self.y)) & (px < dx * py / dy)
        return np.where(inside, -1, 1) * np.sqrt(best) - r

    def rough(self, seed, scale=1.7):
        """Smooth noise, about -1 to 1."""
        rng = np.random.default_rng(seed)
        total = 0
        for period, weight in ((scale, .7), (scale / 2.1, .3)):
            table = rng.uniform(-1, 1, (64, 64))
            gx, gy = self.x / period + 30, self.y / period + 30
            ix, iy = np.floor(gx).astype(int), np.floor(gy).astype(int)
            fx, fy = gx - ix, gy - iy
            fx, fy = (f * f * f * (f * (f * 6 - 15) + 10) for f in (fx, fy))
            a, b = table[iy % 64, ix % 64], table[iy % 64, (ix + 1) % 64]
            c, d = table[(iy + 1) % 64, ix % 64], table[(iy + 1) % 64, (ix + 1) % 64]
            total = total + weight * ((a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy)
        return total * 1.6


def join(*fields, soft=0):
    """All of them as one shape. soft fills the corners where they meet."""
    out = fields[0]
    for f in fields[1:]:
        if soft:
            h = np.clip(.5 + .5 * (f - out) / soft, 0, 1)
            out = f + (out - f) * h - soft * h * (1 - h)
        else:
            out = np.minimum(out, f)
    return out


def cut(field, *holes):
    for hole in holes:
        field = np.maximum(field, -hole)
    return field


def bezier(start, *curves, steps=14):
    """Points along cubic curves, each given as (control, control, end)."""
    points = [start]
    for c1, c2, end in curves:
        p0 = points[-1]
        for t in np.linspace(0, 1, steps + 1)[1:]:
            u = 1 - t
            points.append(tuple(u**3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t**3 * d
                                for a, b, c, d in zip(p0, c1, c2, end)))
    return points


# ---- painting ---------------------------------------------------------------
class Paint:
    """Layers of flat colour on a grid, then one picture of whole pixels."""

    def __init__(self, grid):
        self.g = grid
        self.rgb = np.zeros((*grid.x.shape, 3), np.float32)
        self.a = np.zeros(grid.x.shape, np.float32)

    def cover(self, field):
        return np.clip(.5 - field * self.g.k * self.g.ss, 0, 1).astype(np.float32)

    def lay(self, cover, colour):
        c = cover[..., None]
        self.rgb = self.rgb * (1 - c) + np.asarray(colour, np.float32) * c
        self.a = self.a * (1 - cover) + cover

    def blood(self, field, inside=None):
        """Fills a shape with the red, light at the top of the shape and dark at the bottom."""
        cover = self.cover(field)
        if inside is not None:
            cover = cover * self.cover(inside)
        rows = np.nonzero(cover.max(1) > .5)[0]
        if len(rows):
            self.lay(cover, self.red(rows[0], rows[-1]))

    def red(self, top, bottom):
        t = np.clip((np.arange(self.a.shape[0]) - top) / max(bottom - top, 1), 0, 1)
        ramp = np.stack([np.interp(t, (0, .55, 1), [c[i] for c in BLOOD]) for i in range(3)], -1)
        return ramp[:, None, :]

    def body(self, field, rim=None, tip=None, rough=.12, whole=False):
        """The look of every cursor: dark line, off-white rim, red inside.
        rim is the shape the rim grows from, when it is not the body itself; whole keeps it to whole pixels;
        tip is a field that ends the dark line short."""
        g = self.g
        rim = field if rim is None else rim
        if g.torn:
            # a clean edge near the hot spot, so that the tip is where it should be
            noise = g.rough(1) * rough * g.torn * np.clip(np.hypot(g.x, g.y) / 4 - .5, 0, 1)
            field, rim = field + noise * 1.1, rim + noise * .8
        edge, line = (math.floor(RIM[g.size]) if whole else RIM[g.size]) / g.k, LINE[g.size] / g.k
        blunt = np.maximum(rim - edge - line, tip) if tip is not None else rim - edge - line
        self.lay(self.cover(blunt) * .8, INK)
        self.lay(self.cover(rim - edge), BONE)
        self.blood(field)
        return field

    def pixels(self):
        g, s = self.g, self.g.ss
        full = np.dstack([self.rgb / 255, self.a])
        small = full.reshape(g.h, s, g.w, s, 4).mean((1, 3))    # colours stay multiplied by alpha
        solid = Image.fromarray((small[..., 3] * 255).astype(np.uint8))
        soft = np.asarray(solid.filter(ImageFilter.GaussianBlur(.75 * g.k)), np.float32) / 255 * .4
        soft = np.roll(soft, max(1, round(.7 * g.k)), 0)
        small[..., 3] += soft * (1 - small[..., 3])
        return small


# Thickness in pixels of the off-white rim and of the dark line outside it.
RIM = {24: 1, 32: 1.5, 48: 2, 64: 3, 96: 4}
LINE = {24: .7, 32: .75, 48: .85, 64: .95, 96: 1.2}
# Thickness in pixels of a thin red stroke, like the text cursor's. Odd ones sit on the middle of a pixel.
THIN = {24: 1, 32: 1, 48: 2, 64: 3, 96: 4}


# ---- the cursors ------------------------------------------------------------
def arrow(g):
    """The pointer, with a drip off the end of its tail. The off-white tip is the hot spot."""
    e = RIM[g.size] / g.k
    x, y = e, e * 2.414         # the tip of the red, so that the rim's tip is at 0, 0
    side = g.snap(15.2)
    head = join(g.convex((x, y), (x + 10.1, y + 10.1), (4.6, 11.5), (x, 10.9)),
                g.convex((x, y), (x + 6, y + 6), (4.6, 11.5), (x, side)))
    stem = g.shape([(4.7, 10), (7, 9), *bezier((9.4, 14.6), ((10.2, 16.3), (10.4, 17.1), (10.4, 19.8))),
                    (8.3, 19.8), *bezier((8.3, 18.8), ((8.2, 17.7), (7.8, 16.7), (7.0, 15.4)))])
    drop = g.dot(9.35, 19.7, 1.2)
    return join(join(head, stem), drop, soft=.5)


def blunt(g):
    """Cuts the long spike that the dark line would have above the pointer's tip."""
    return -g.y - 1 / g.k


def default(p):
    p.body(arrow(p.g), tip=blunt(p.g))


def right_ptr(p):
    g = p.g.moved(0, 0)
    g.x = 1 / g.k - g.x
    p.body(arrow(g), tip=blunt(g))


def badge(p, glyph, colour=TILE, x=15.4, y=16.2, r=5.2):
    """A small black disc at the pointer's lower right with a sign on it."""
    g = p.g.moved(p.g.snap(x + .5) - .5, p.g.snap(y + .5) - .5)
    disc = g.dot(0, 0, r - 1)
    edge, line = RIM[g.size] / g.k, LINE[g.size] / g.k
    p.lay(p.cover(disc - edge - line) * .8, INK)
    p.lay(p.cover(disc - edge), BONE)
    if colour is BLOOD:
        p.blood(disc)
    else:
        p.lay(p.cover(disc), colour)
    p.lay(p.cover(glyph(g)), BONE)


def plus(g, reach=2.5, half=.5):
    return join(g.rect(-reach, -half, reach, half), g.rect(-half, -reach, half, reach))


def copy_(p):
    default(p)
    badge(p, plus)


def alias(p):
    default(p)
    badge(p, lambda g: join(g.convex((-1.1, -2.5), (2.5, -2.5), (2.5, 1.1)), g.bar(-2, 2, .8, -.8, .6)))


def no_drop(p):
    default(p)
    badge(p, lambda g: g.rect(-2.5, -g.odd(.9), 2.5, g.odd(.9)), BLOOD)


def context_menu(p):
    default(p)
    badge(p, lambda g: join(*(g.rect(-2.5, y - .5, 2.5, y + .5) for y in (-2, 0, 2))))


def ask(p):
    default(p)
    g = p.g.moved(p.g.snap(16.5), 13)
    path = bezier((-2.7, -2.7), ((-2.7, -6.2), (3, -6.2), (3, -2.9)), ((3, -.6), (.2, -.6), (.2, 1.9)))
    p.body(join(*(g.bar(*a, *b, 1.05) for a, b in zip(path, path[1:])), g.dot(.2, 5.1, 1.25)))


def head(g, y, long=4.6, half=4.6):
    """An arrow head pointing up with its tip at y."""
    return g.convex((0, y), (half, y + long), (-half, y + long))


def up_arrow(p, turn=0):
    g = p.g.turned(turn)
    e, w = RIM[g.size] / g.k * 1.414, g.odd(1.5)
    p.body(join(head(g, e, 6.5, 6.5), g.rect(-w, e + 5, w, 19)))


def double(p, turn=0):
    g = p.g.turned(turn)
    w = g.odd(1.5)
    p.body(join(head(g, -9), head(g.turned(180), -9), g.rect(-w, -6, w, 6)))


def split(p, turn=0):
    """Two arrows leaving a line, for the border between two columns or rows."""
    g = p.g.turned(turn)
    w, bar = g.odd(1.5), g.odd(1.2)
    p.body(join(head(g, -10, 4.5, 4.5), head(g.turned(180), -10, 4.5, 4.5), g.rect(-9.5, -bar, 9.5, bar),
                g.rect(-w, -6, w, 6)))


def side(p, turn=0):
    """An arrow that runs against a border."""
    g = p.g.turned(turn)
    w, bar = g.odd(1.5), g.odd(1.2)
    p.body(join(g.rect(-7.5, -bar, 7.5, bar), head(g, 3.8, 5, 5), g.rect(-w, 8, w, 15.5)))


def corner(p, turn=0):
    """The same for the corner of a window, drawn for the top left one."""
    g = p.g.turned(turn)
    bar = g.odd(1.2)
    at = g.snap(3.5 + bar) + .5 / g.k
    p.body(join(g.rect(-bar, -bar, 11, bar), g.rect(-bar, -bar, bar, 11),
                g.convex((at, at), (at + 7, at), (at, at + 7)), g.turned(-45).rect(-1.5, 8, 1.5, 18.5)))


def compass(g, y, long):
    return join(*(head(g.turned(a), y, long, long) for a in (0, 90, 180, 270)))


def move(p):
    g = p.g
    w = g.odd(1.5)
    red = join(compass(g, -10.5, 4), g.rect(-w, -7, w, 7), g.rect(-7, -w, 7, w))
    p.body(red, join(red, g.turned(45).rect(-7, -7, 7, 7)))


def all_scroll(p):
    g = p.g
    red = join(compass(g, -10.5, 4.6), g.dot(0, 0, 2.5))
    p.body(red, join(red, g.turned(45).rect(-7, -7, 7, 7)))


def not_allowed(p):
    g = p.g
    ring = abs(g.dot(0, 0, 7.7)) - 1.4
    p.body(join(ring, np.maximum(g.turned(-45).rect(-1.3, -8, 1.3, 8), g.dot(0, 0, 8))), g.dot(0, 0, 9.1), rough=.07)


def x_cursor(p):
    g = p.g.turned(45)
    p.body(join(g.rect(-10, -1.9, 10, 1.9), g.rect(-1.9, -10, 1.9, 10)))


def cell(p):
    p.body(plus(p.g, p.g.odd(8.5), p.g.odd(1.5)))


def thin(g):
    return THIN[g.size] / g.k / 2


def crosshair(p):
    g, t = p.g, thin(p.g)
    p.body(join(*(g.turned(a).rect(-t, -10.5, t, -3.5) for a in (0, 90, 180, 270)), g.rect(-t, -t, t, t)), rough=0, whole=True)


def text(p, turn=0):
    g = p.g.turned(turn)
    t = thin(g)
    top = g.snap(8.6)
    if g.size < 48:             # whole pixels only
        serif = [g.rect(-t - g.snap(2.5), y - t, t + g.snap(2.5), y + t) for y in (-top, top)]
        p.body(join(g.rect(-t, -top, t, top), *serif), rough=0, whole=True)
        return
    curl = [g.bar(*a, *b, t) for s in (-1, 1) for m in (-1, 1)
            for q in [bezier((0, s * (top - 2.4)), ((0, s * (top - .8)), (m * .8, s * top), (m * 3.4, s * top)))]
            for a, b in zip(q, q[1:])]
    p.body(join(g.rect(-t, -top + 2.2, t, top - 2.2), *curl), rough=0, whole=True)


def zoom(p, more):
    g = p.g
    grip = g.turned(-45).bar(0, 7.6, 0, 13.6, 1.45, 1.75)
    lens = g.dot(0, 0, 7.4)
    p.body(join(lens, grip), rough=.07)
    p.lay(p.cover(g.dot(0, 0, 5.4)), BONE)
    bar = g.odd(.7)
    p.blood(plus(g, 3.5, bar) if more else g.rect(-3.5, -bar, 3.5, bar))


def pencil(p):
    g = p.g.turned(45)
    p.body(g.convex((0, -2.5), (-2.2, -7), (-2.2, -19), (2.2, -19), (2.2, -7)))
    p.lay(p.cover(g.rect(-2.2, -7.2, 2.2, -6.2)), BONE)
    p.lay(p.cover(g.rect(-2.2, -16.7, 2.2, -15.7)), BONE)


def color_picker(p):
    """A pipette with blood in it."""
    g = p.g.turned(45)
    tube = g.convex((0, -2), (-1.9, -5), (-1.9, -11), (1.9, -11), (1.9, -5))
    p.body(join(tube, g.rect(-3.6, -13, 3.6, -11), g.bar(0, -13, 0, -17, 2.1, 2.4)))
    p.lay(p.cover(np.maximum(g.rect(-.9, -11, .9, -7.4), tube)), BONE)


# Hands, in a glove. Each finger is a bar; the gaps between them are dark lines laid over the red.
def hand(p, palm, thumb, fingers, gaps, cuff):
    g = p.g
    field = join(join(g.shape(palm), g.bar(*thumb), soft=.8), *(g.bar(*f) for f in fingers))
    field = p.body(field, rough=.08)
    t = max(.4, .5 / g.k)
    for x, top, bottom in gaps:
        x = g.snap(x)
        p.lay(p.cover(np.maximum(g.bar(x, top, x, bottom, t, t * .8), field - .35)) * .85, INK)
    cuff = g.snap(cuff)
    p.lay(p.cover(np.maximum(abs(g.y - cuff) - g.odd(.45), field - .5 / g.k)), BONE)


def pointer(p):
    hand(p, [(-1.5, 10.5), (10.8, 11), *bezier((10.8, 12), ((10.8, 16), (9.2, 16.8), (9, 19.5))),
             (.6, 19.5), *bezier((.4, 18.8), ((0, 17), (-2.6, 15.6), (-3.6, 13)))],
         (-3.7, 11.2, -.6, 15.4, 1.35, 1.8),
         [(0, 2.5, 0, 13, 1.5), (3.5, 8.7, 3.5, 13, 1.5), (6.5, 9.2, 6.5, 13, 1.5), (9.4, 10.2, 9.4, 13, 1.4)],
         [(2, 8, 13), (5, 8, 13), (8, 8, 13)], 16.9)


PALM = [(-6, 0), (6, 0), *bezier((6, 2), ((6, 6), (4.6, 6.5), (4.2, 9.5))), (-3.8, 9.5),
        *bezier((-4, 8.8), ((-4.4, 7), (-6, 6), (-7, 3.4)))]


def grab(p):
    hand(p, PALM, (-7.8, 1.4, -4.4, 5.6, 1.35, 1.8),
         [(-4.5, -6.6, -4.5, 2, 1.5), (-1.5, -8.4, -1.5, 2, 1.5), (1.5, -7.6, 1.5, 2, 1.5), (4.5, -5, 4.5, 2, 1.45)],
         [(-3, -9, 1), (0, -9, 1), (3, -9, 1)], 7)


def grabbing(p):
    hand(p, PALM, (-6.4, 2.4, -4.4, 5.6, 1.35, 1.8),
         [(-4.5, -1.2, -4.5, 3, 1.5), (-1.5, -2, -1.5, 3, 1.5), (1.5, -1.7, 1.5, 3, 1.5), (4.5, -.8, 4.5, 3, 1.45)],
         [(-3, -4, 2.5), (0, -4, 2.5), (3, -4, 2.5)], 7)


# Waiting: a drop that fills, then lets one small drop go.
def ease(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def filling(p, t, x=0, y=0, big=1):
    """t runs from 0 to 1 and round again. The drop's middle is at x, y."""
    g = p.g.moved(x, y)
    g.x, g.y = g.x / big, g.y / big
    half = bezier((0, -10.2), ((1.0, -6.6), (6.2, -2.4), (6.2, 2.6)), ((6.2, 6.2), (3.4, 8.6), (0, 8.6)))
    drop = g.shape(half + [(-a, b) for a, b in half[-2:0:-1]]) * big
    level = (ease(t / .74) + t / .74) / 2 if t < .74 else 1 - ease((t - .74) / .26)
    surface = 7.6 - 16 * level + .75 * math.sin(math.pi * level) * np.sin(g.x * .75 + 4 * math.pi * t)
    loose = ease((t - .66) / .3)
    shapes = [drop]
    if t > .66:
        fall = 7.4 + 5.2 * loose ** 1.3
        r = 1.5 * min(1, (t - .66) / .1) * (1 - max(0, (t - .9) / .1))
        if r > .15:
            shapes.append(g.dot(0, fall, r) * big)
    whole = join(*shapes, soft=1.2 * big)
    edge, line = RIM[g.size] / g.k, LINE[g.size] / g.k
    p.lay(p.cover(whole - edge - line) * .8, INK)
    p.lay(p.cover(whole - edge), BONE)
    p.lay(p.cover(whole), TILE)
    rows = np.nonzero((drop < 0).max(1))[0]
    inside = p.cover(whole) * np.clip(.5 + (g.y - surface) * big * g.k * g.ss, 0, 1)
    p.lay(inside.astype(np.float32), p.red(rows[0], rows[-1]))


def wait(p, t):
    filling(p, t)


def progress(p, t):
    default(p)
    filling(p, t, 16.6, 14.8, .62)


# ---- the theme --------------------------------------------------------------
# One entry a picture: how to draw it, then every name it answers to, the first one being the file and
# the rest links. After the names in CSS come the old X11 and Qt ones. The long numbers are what
# libXcursor calls the bitmaps that old Qt, GTK and Firefox versions ask for.
TIP = (default, right_ptr, copy_, alias, no_drop, context_menu, ask, progress)     # hot spot in a corner
CURSORS = [
    (default, "default left_ptr arrow top_left_arrow wayland-cursor pointer-move"),
    (right_ptr, "right_ptr draft_large draft_small"),
    (pointer, """pointer hand2 hand pointing_hand 9d800788f1b08800ae810202380a0822
        e29285e634086352946a0e7090d73106"""),
    (text, "text xterm ibeam"),
    (partial(text, turn=90), "vertical-text 048008013003cff3c00c801001200000"),
    (wait, "wait watch"),
    (progress, """progress left_ptr_watch half-busy 00000000000000020006000e7e9ffc3f
        08e8e1c95fe2fc01f976f1e063a24ccd 3ecb610c1bf2410f44200f48c40d3599"""),
    (ask, """help question_arrow whats_this left_ptr_help dnd-ask 5c6cd98b3f3ebcb1f9c7f1c204630408
        d9ce0ab605698f320427677b458ad60b"""),
    (crosshair, "crosshair cross cross_reverse diamond_cross tcross target dot dotbox dot_box_mask draped_box icon"),
    (cell, "cell plus"),
    (context_menu, "context-menu 08ffe1e65f80fcfdf9fff11263e74c48"),
    (alias, """alias link dnd-link 0876e1c15ff2fc01f906f1c363074c0f 3085a0e285430894940527032f8b26df
        640fb0e74195791501fd1ed57b41487f a2a266d0498c3104214a47bd64ab0fc8"""),
    (copy_, """copy dnd-copy 08ffe1cb5fe6fc01f906f1c063814ccf 1081e37283d90000800003c07f3ef6bf
        6407b0e94181790501fd1e167b474872 b66166c04f8c3109214a4fbd64a50fc8"""),
    (move, "move fleur size_all all-resize"),
    (all_scroll, "all-scroll"),
    (no_drop, "no-drop dnd-no-drop dnd_no_drop"),
    (not_allowed, """not-allowed forbidden crossed_circle circle 03b6e0fcb3499374a867c041f52298f0
        03b6e0fcb3499374a867d041f52298f0"""),
    (grab, "grab openhand hand1 5aca4d189052212118709018842178c0"),
    (grabbing, """grabbing closedhand dnd-move dnd-none 208530c400c041818281048008011002
        4498f0e0c1937ffe01fd06f973665830 9081237383d90e509aa00f00170e968f fcf21c00b30f7e3f83fe0dfd12e71cff"""),
    (split, """row-resize split_v 2870a09082c103050810ffdffffe0204 c07385c7190e701020ff7ffffd08103c"""),
    (partial(split, turn=90), """col-resize split_h 14fef782d02440884392942c11205230
        043a9f68147c53184671403ffa811cc5"""),
    (double, "ns-resize sb_v_double_arrow v_double_arrow double_arrow size_ver size-ver 00008160000006810000408080010102"),
    (partial(double, turn=90), "ew-resize sb_h_double_arrow h_double_arrow size_hor size-hor 028006030e0e7ebffc7f7070c0600140"),
    (partial(double, turn=45), """nesw-resize fd_double_arrow size_bdiag size-bdiag
        fcf1c3c7cd4491d801f1e1c78f100000 50585d75b494802d0151028115016902"""),
    (partial(double, turn=-45), """nwse-resize bd_double_arrow size_fdiag size-fdiag
        c7088f0f3e6c8088236ef8e1e3e70000 38c5dff7c7b8962045400281044508d2"""),
    (side, "n-resize top_side top_tee"),
    (partial(side, turn=90), "e-resize right_side right_tee"),
    (partial(side, turn=180), "s-resize bottom_side bottom_tee"),
    (partial(side, turn=270), "w-resize left_side left_tee"),
    (corner, "nw-resize top_left_corner ul_angle"),
    (partial(corner, turn=90), "ne-resize top_right_corner ur_angle"),
    (partial(corner, turn=180), "se-resize bottom_right_corner lr_angle"),
    (partial(corner, turn=270), "sw-resize bottom_left_corner ll_angle"),
    (up_arrow, "up_arrow up-arrow sb_up_arrow center_ptr based_arrow_up"),
    (partial(up_arrow, turn=90), "right-arrow sb_right_arrow"),
    (partial(up_arrow, turn=180), "down-arrow sb_down_arrow based_arrow_down"),
    (partial(up_arrow, turn=270), "left-arrow sb_left_arrow"),
    (partial(zoom, more=True), "zoom-in zoom_in f41c0e382c94c0958e07017e42b00462"),
    (partial(zoom, more=False), "zoom-out zoom_out f41c0e382c97c0938e07017e42800402"),
    (pencil, "pencil draft"),
    (color_picker, "color-picker"),
    (x_cursor, "X_cursor x-cursor pirate kill"),
]
LOOP = 1200                                             # milliseconds
FRAMES = {24: 24, 32: 24, 48: 24, 64: 20, 96: 15}


def picture(draw, size, *t):
    """Pixels with the colour multiplied by alpha, and the hot spot, not cropped yet."""
    kind = draw.func if isinstance(draw, partial) else draw
    centred = kind not in TIP and not (kind in (text, crosshair) and THIN[size] % 2 == 0)
    paint = Paint(Grid(size, centred=centred))
    draw(paint, *t)
    return paint.pixels(), (-paint.g.left, -paint.g.top)


def pictures(draw, size):
    """All frames of a cursor at one size, cropped alike: (pixels, hot spot, milliseconds)."""
    moving = draw in (wait, progress)
    count = FRAMES[size] if moving else 1
    shots = [picture(draw, size, *([i / count] if moving else [])) for i in range(count)]
    seen = np.argwhere(np.max([s[0][..., 3] for s in shots], 0) > 1.5 / 255)
    (top, left), (bottom, right) = seen.min(0), seen.max(0) + 1
    assert not (0 in (top, left)), draw
    return [(np.round(s[top:bottom, left:right] * 255).astype(np.uint32), (x - left, y - top),
             LOOP // count if moving else 0) for s, (x, y) in shots]


def xcursor(images):
    """The bytes of an Xcursor file. images: (size, pixels, hot spot, milliseconds)."""
    at = 16 + 12 * len(images)
    table, chunks = b"", b""
    for size, px, (x, y), delay in images:
        h, w = px.shape[:2]
        assert 0 <= x < w and 0 <= y < h
        rgb = np.minimum(px[..., :3], px[..., 3:])
        argb = px[..., 3] << 24 | rgb[..., 0] << 16 | rgb[..., 1] << 8 | rgb[..., 2]
        table += struct.pack("<3I", 0xfffd0002, size, at + len(chunks))
        chunks += struct.pack("<9I", 36, 0xfffd0002, size, 1, w, h, x, y, delay) + argb.astype("<u4").tobytes()
    return struct.pack("<4s3I", b"Xcur", 16, 0x10000, len(images)) + table + chunks


def one(entry):
    draw, names = entry
    file, *links = names.split()
    images = [(size, *shot) for size in SIZES for shot in pictures(draw, size)]
    (THEME / "cursors" / file).write_bytes(xcursor(images))
    for link in links:
        (THEME / "cursors" / link).symlink_to(file)
    return len(links) + 1


def build():
    shutil.rmtree(THEME, ignore_errors=True)
    (THEME / "cursors").mkdir(parents=True)
    about = "[Icon Theme]\nName=Bloodicons-cursor\nComment=Blood red mouse cursors with an off-white rim\n"
    (THEME / "index.theme").write_text(about + "Inherits=Adwaita,breeze_cursors,DMZ-White,hicolor\n")
    with Pool(2) as pool:
        names = sum(pool.imap_unordered(one, CURSORS))
    size = sum(f.stat().st_size for f in (THEME / "cursors").iterdir() if not f.is_symlink())
    print(f"{len(CURSORS)} cursors, {names} names, sizes {', '.join(map(str, SIZES))}, {size / 1e6:.1f} MB")


# ---- the preview ------------------------------------------------------------
SHOWN = [("default", "Pointer"), ("pointer", "Link"), ("text", "Text"), ("wait", "Wait"), ("progress", "Busy"),
         ("grab", "Grab"), ("grabbing", "Drag"), ("not-allowed", "Not allowed"),
         ("help", "Help"), ("copy", "Copy"), ("alias", "Shortcut"), ("no-drop", "No drop"),
         ("context-menu", "Menu"), ("move", "Move"), ("all-scroll", "Scroll"), ("cell", "Cell"),
         ("ns-resize", "Resize"), ("nwse-resize", "Resize"), ("col-resize", "Column"), ("e-resize", "Edge"),
         ("nw-resize", "Corner"), ("crosshair", "Precise"), ("zoom-in", "Zoom"), ("color-picker", "Pick colour")]
SMALL = ("default pointer text wait progress grab grabbing not-allowed help copy move ew-resize nesw-resize "
         "col-resize crosshair zoom-in").split()


def read(name, size, turn=.5):
    """One frame of a finished cursor: pixels and hot spot."""
    data = (THEME / "cursors" / name).read_bytes()
    count = struct.unpack_from("<I", data, 12)[0]
    table = [struct.unpack_from("<3I", data, 16 + 12 * i) for i in range(count)]
    places = [at for _, nominal, at in table if nominal == size]
    at = places[int(len(places) * turn)]
    w, h, x, y = struct.unpack_from("<4I", data, at + 16)
    argb = np.frombuffer(data, "<u4", w * h, at + 36).reshape(h, w)
    return np.stack([argb >> 16 & 255, argb >> 8 & 255, argb & 255, argb >> 24], -1), (x, y)


def preview():
    wide, step, tall = 1560, 184, 164
    grounds = [((10, 10, 10), "Dark"), ((255, 255, 255), "Light"), (BLOOD[1], "Red")]
    rows = (len(SHOWN) + 7) // 8
    band = 170
    page = Image.new("RGB", (wide, 60 + rows * tall + 20 + len(grounds) * band + 40), (21, 19, 20))
    pen = ImageDraw.Draw(page)
    font = ImageFont.truetype(str(ROOT / "src" / "anton.woff2"), 21)
    for i, (_, label) in enumerate(SHOWN):
        x, y = 44 + step * (i % 8) + step // 2, 40 + tall * (i // 8)
        pen.text((x, y + 114), label, font=font, fill=(185, 180, 173), anchor="ma")
    top = 60 + rows * tall + 20
    for i, (colour, label) in enumerate(grounds):
        pen.rounded_rectangle((44, top + i * band, wide - 44, top + i * band + band - 16), 18, fill=colour)
    art = np.asarray(page).astype(float)

    def put(name, size, x, y):
        px, _ = read(name, size)
        h, w = px.shape[:2]
        x, y = round(x - w / 2), round(y - h / 2)
        spot = art[y:y + h, x:x + w]
        spot[:] = px[..., :3] + spot * (1 - px[..., 3:] / 255)

    for i, (name, _) in enumerate(SHOWN):
        put(name, 96, 44 + step * (i % 8) + step // 2, 40 + tall * (i // 8) + 54)
    for i in range(len(grounds)):
        for size, down in ((24, 26), (32, 65), (48, 116)):
            for n, name in enumerate(SMALL):
                put(name, size, 44 + 62 + n * 90, top + i * band + down)
    out = ROOT / "docs" / "cursor.png"
    Image.fromarray(np.clip(art, 0, 255).round().astype(np.uint8)).save(out, optimize=True)
    print(out)


if __name__ == "__main__":
    if "--preview" in sys.argv:
        preview()
    else:
        build()
