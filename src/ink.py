"""The drawing kit: small shape helpers and the torn, dripping edge.

Every shape is a shapely geometry on a 100 x 100 board, y pointing down.
`a | b` joins, `a - b` cuts, `a & b` keeps the overlap. The torn edge is baked into
the path, so the icons need no SVG filter and look the same in GTK and Qt.
"""
import math
import random
from functools import lru_cache
from pathlib import Path

import numpy as np
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from shapely import affinity, segmentize
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

NONE = Polygon()


# ---- shapes ---------------------------------------------------------------
def R(x, y, w, h, r=0):
    """Rectangle, corners rounded by r."""
    if not r:
        return box(x, y, x + w, y + h)
    r = min(r, w / 2 - .01, h / 2 - .01)
    return box(x + r, y + r, x + w - r, y + h - r).buffer(r, 24)


def C(x, y, r):
    return Point(x, y).buffer(r, 48)


def E(x, y, rx, ry):
    return affinity.scale(C(x, y, 1), rx, ry, origin=(x, y))


def P(*points, r=0):
    """Polygon; r softens the corners without growing the shape."""
    shape = Polygon(points)
    return shape.buffer(-r).buffer(r, 16) if r else shape


def L(*points, w=6, flat=False):
    """Stroke through the points."""
    return LineString(points).buffer(w / 2, 16, cap_style="flat" if flat else "round", join_style="round")


def arc_points(x, y, r, start, end, ry=None):
    """Degrees, clockwise from three o'clock."""
    n = max(8, int(abs(end - start) / 3))
    return [(x + r * math.cos(math.radians(a)), y + (ry or r) * math.sin(math.radians(a)))
            for a in np.linspace(start, end, n)]


def A(x, y, r, start, end, w=6, ry=None, flat=False):
    return L(*arc_points(x, y, r, start, end, ry), w=w, flat=flat)


def O(x, y, r, w=6):
    """Ring whose outer edge is r."""
    return C(x, y, r) - C(x, y, r - w)


def pie(x, y, r, start, end):
    return Polygon([(x, y), *arc_points(x, y, r, start, end)])


def curve(d, steps=20):
    """Points along a path of absolute M L Q C commands."""
    tokens = d.replace(",", " ").split()
    points, i, command = [], 0, "M"
    take = {"M": 1, "L": 1, "Q": 2, "C": 3}
    while i < len(tokens):
        if tokens[i] in take:
            command = tokens[i]
            i += 1
        n = take[command]
        c = [(float(tokens[i + 2 * k]), float(tokens[i + 2 * k + 1])) for k in range(n)]
        i += 2 * n
        if n == 1:
            points += c
            continue
        p = [points[-1], *c]
        for t in np.linspace(0, 1, steps + 1)[1:]:
            q = p
            while len(q) > 1:
                q = [((1 - t) * a[0] + t * b[0], (1 - t) * a[1] + t * b[1]) for a, b in zip(q, q[1:])]
            points.append(q[0])
    return points


def S(d):
    """Filled path."""
    return Polygon(curve(d)).buffer(0)


def W(d, w=6, flat=False):
    """Stroked path."""
    return L(*curve(d), w=w, flat=flat)


def rot(shape, degrees, at=(50, 50)):
    return affinity.rotate(shape, degrees, origin=at)


def move(shape, dx=0, dy=0):
    return affinity.translate(shape, dx, dy)


def size(shape, sx, sy=None, at=(50, 50)):
    return affinity.scale(shape, sx, sy or sx, origin=at)


def flip(shape, at=50):
    return affinity.scale(shape, -1, 1, origin=(at, 0))


def grow(shape, by):
    return shape.buffer(by, 16)


def star(x, y, r, inner, points=5, turn=-90):
    return Polygon([(x + q * math.cos(math.radians(turn + i * 180 / points)),
                     y + q * math.sin(math.radians(turn + i * 180 / points)))
                    for i in range(2 * points) for q in [inner if i % 2 else r]])


def gear(x, y, r, teeth=8, hole=None, depth=None):
    depth = depth or r * .24
    body = C(x, y, r - depth)
    tooth = P((x - r * .24, y - r + depth * 1.6), (x - r * .17, y - r), (x + r * .17, y - r), (x + r * .24, y - r + depth * 1.6))
    shape = unary_union([body] + [rot(tooth, i * 360 / teeth, (x, y)) for i in range(teeth)])
    return shape - C(x, y, r * .36 if hole is None else hole)


def drop(x, y, r):
    """A hanging drop: the round part has radius r and centre x, y."""
    return S(f"M {x} {y - 2.35 * r} C {x + .12 * r} {y - 1.75 * r} {x + r} {y - .95 * r} {x + r} {y} "
             f"C {x + r} {y + .56 * r} {x + .56 * r} {y + r} {x} {y + r} "
             f"C {x - .56 * r} {y + r} {x - r} {y + .56 * r} {x - r} {y} "
             f"C {x - r} {y - .95 * r} {x - .12 * r} {y - 1.75 * r} {x} {y - 2.35 * r}")


@lru_cache
def _font():
    font = TTFont(Path(__file__).parent / "anton.woff2")
    return font.getGlyphSet(), font.getBestCmap(), font["OS/2"].sCapHeight or 1434


def T(text, x, y, h, gap=.04):
    """Letters in Anton, centred on x, y, with capitals h high."""
    glyphs, cmap, cap = _font()
    k, pen_x, parts = h / cap, 0, []
    for ch in text:
        glyph = glyphs[cmap[ord(ch)]]
        pen = DecomposingRecordingPen(glyphs)
        glyph.draw(pen)
        rings, d = [], []
        for op, args in pen.value:
            if op == "moveTo":
                d = [args[0]]
            elif op == "lineTo":
                d.append(args[0])
            elif op == "qCurveTo":
                pts = list(args)
                while len(pts) > 1:
                    a = pts.pop(0)
                    b = pts[0] if len(pts) == 1 else ((a[0] + pts[0][0]) / 2, (a[1] + pts[0][1]) / 2)
                    s = d[-1]
                    d += [((1 - t) ** 2 * s[0] + 2 * t * (1 - t) * a[0] + t * t * b[0],
                           (1 - t) ** 2 * s[1] + 2 * t * (1 - t) * a[1] + t * t * b[1]) for t in np.linspace(0, 1, 9)[1:]]
            elif op in ("closePath", "endPath"):
                rings.append(Polygon(d).buffer(0))
        shape = NONE
        for ring in sorted(rings, key=lambda s: -s.area):
            shape = shape ^ ring
        parts.append(affinity.affine_transform(shape, [k, 0, 0, -k, pen_x, 0]))
        pen_x += glyph.width * k + h * gap
    word = unary_union(parts)
    x0, _, x1, _ = word.bounds
    return move(word, x - (x0 + x1) / 2, y + h / 2)


# ---- blood ----------------------------------------------------------------
def drips(shape, rng, floor=101):
    """Lets one long and one short run of blood hang off the lowest edges."""
    x0, y0, x1, y1 = shape.bounds
    spots = []
    for x in np.arange(x0 + 4, x1 - 4, 1.0):
        cut = shape & LineString([(x, y0 - 1), (x, y1 + 1)])
        if cut.is_empty:
            continue
        low = cut.bounds[3]
        sides = [(shape & LineString([(x + d, y0 - 1), (x + d, y1 + 1)])) for d in (-3, 3)]
        if any(s.is_empty or abs(s.bounds[3] - low) > 2.2 for s in sides) or low < y1 - 26:
            continue
        spots.append((x, low))
    if not spots:
        return shape
    rng.shuffle(spots)
    spots.sort(key=lambda s: -s[1] // 9)
    first = spots[0]
    second = next((s for s in spots if abs(s[0] - first[0]) > 13), None)
    for spot, length, w in ((first, rng.uniform(11, 15), 5.4), (second, rng.uniform(5, 8), 4.4)):
        if not spot:
            continue
        x, low = spot
        end = min(low + length, floor)
        if end - low < 4:
            continue
        run = L((x, low - 3), (x, end - w / 2), w=w * .82) | C(x, end - w * .62, w * .62)
        near = box(x - 8, low - 5, x + 8, low + 7)
        joined = shape | run
        joined |= joined.buffer(3.2, 12).buffer(-3.2, 12) & near & grow(run, 3.4)
        shape = joined
    return shape


class Tear:
    """A smooth random field that pushes edges about, with a few sharper nicks."""

    def __init__(self, rng, scale=1.0):
        self.scale = scale
        self.waves = []
        for period, push in ((30, .55), (13, .5), (6, .42), (3.1, .3)):
            for _ in range(5):
                turn = rng.uniform(0, 2 * math.pi)
                self.waves.append((2 * math.pi / period * math.cos(turn), 2 * math.pi / period * math.sin(turn),
                                   rng.uniform(0, 6.28), rng.uniform(0, 6.28), push * .45))

    def __call__(self, shape):
        def push(xy):
            x, y = xy[:, 0], xy[:, 1]
            dx = sum(a * np.sin(u * x + v * y + p) for u, v, p, _, a in self.waves)
            dy = sum(a * np.sin(u * x + v * y + q) for u, v, _, q, a in self.waves)
            return np.column_stack([x + self.scale * dx, y + self.scale * dy])
        from shapely import transform
        return transform(segmentize(shape, 1.0), push).buffer(0)


def path(shape, k=1.0, dx=0.0, dy=0.0, detail=.08):
    """SVG path data, scaled by k and moved."""
    shape = shape.simplify(detail)
    out = []
    for part in getattr(shape, "geoms", [shape]):
        if part.geom_type != "Polygon" or part.area < .35:
            continue
        for ring in (part.exterior, *part.interiors):
            pts = [(round(x * k + dx, 1), round(y * k + dy, 1)) for x, y in ring.coords[:-1]]
            pts = [p for i, p in enumerate(pts) if p != pts[i - 1]]
            if len(pts) > 2:
                out.append("M" + "L".join(f"{x:g} {y:g}" for x, y in pts) + "Z")
    return "".join(out)


def seeded(name):
    return random.Random("blood:" + name)
