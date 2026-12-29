"""Draws ../docs/browser.png: what the two themes should look like, from their real colours and pictures.

No browser takes part. The shapes are a plain copy of today's proportions, and no browser logo is in them.
"""
import math

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import browser as b

S = 2                       # drawn at this size, then made smaller
W, H = 1240, 700            # one window
SHEET = "#151314"


def font(size, weight="Regular"):
    for name in (f"Inter-{weight}.otf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, round(size * S))
        except OSError:
            continue
    return ImageFont.truetype(b.ROOT / "src/anton.woff2", round(size * S))


def mix(front, back, share):
    return tuple(round(x * share + y * (1 - share)) for x, y in zip(b.rgb(front), b.rgb(back)))


class Window:
    """All sizes are in the pixels of a browser at 100 %."""

    def __init__(self, frame):
        self.picture = Image.new("RGB", (W * S, H * S), frame)
        self.pen = ImageDraw.Draw(self.picture)

    def box(self, x, y, w, h, fill=None, r=0, edge=None, line=1, corners=(True,) * 4):
        # Drawn four times larger, because Pillow doesn't smooth its shapes.
        k, pad = 4, 2
        size = ((math.ceil(w * S) + 2 * pad) * k, (math.ceil(h * S) + 2 * pad) * k)
        at = (round(x * S) - pad, round(y * S) - pad)
        shape = (pad * k, pad * k, pad * k + w * S * k - 1, pad * k + h * S * k - 1)

        def stamp(colour, box, radius):
            mask = Image.new("L", size, 0)
            ImageDraw.Draw(mask).rounded_rectangle(box, max(radius, 0) * S * k, fill=255, corners=corners)
            mask = mask.resize((size[0] // k, size[1] // k), Image.Resampling.BOX)
            self.picture.paste(Image.new("RGB", mask.size, colour), at, mask)
        if edge:
            stamp(edge, shape, r)
            inner = line * S * k
            shape = (shape[0] + inner, shape[1] + inner, shape[2] - inner, shape[3] - inner)
        if fill:
            stamp(fill, shape, r - (line if edge else 0))

    def text(self, x, y, words, colour, size=12.5, weight="Regular", anchor="lm", wide=None):
        face = font(size, weight)
        if wide and face.getlength(words) > wide * S:
            while face.getlength(words + "…") > wide * S:
                words = words[:-1]
            words = words.rstrip() + "…"
        self.pen.text((x * S, y * S), words, font=face, fill=colour, anchor=anchor)

    def icon(self, name, x, y, colour, size=16):
        """A line icon around x, y, on a 16 by 16 grid."""
        k = 4 * S
        mask = Image.new("L", (20 * k, 20 * k), 0)
        pen = ImageDraw.Draw(mask)

        def path(*points, line=1.5):
            points = [((px + 2) * k, (py + 2) * k) for px, py in points]
            pen.line(points, fill=255, width=round(line * k), joint="curve")
            for px, py in (points[0], points[-1]):
                pen.ellipse((px - line * k / 2, py - line * k / 2, px + line * k / 2, py + line * k / 2), fill=255)

        def ring(cx, cy, r, start=0, end=360, line=1.5):
            path(*[(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in range(start, end + 1, 3)], line=line)

        def dot(cx, cy, r):
            pen.ellipse(((cx - r + 2) * k, (cy - r + 2) * k, (cx + r + 2) * k, (cy + r + 2) * k), fill=255)
        if name == "back":
            path((13.5, 8), (2.5, 8)), path((7.5, 3), (2.5, 8), (7.5, 13))
        elif name == "forward":
            path((2.5, 8), (13.5, 8)), path((8.5, 3), (13.5, 8), (8.5, 13))
        elif name == "reload":
            ring(8, 8, 5.6, 20, 320), path((13.4, 1.6), (13.4, 5), (10, 5))
        elif name == "star":
            points = [(8 + r * math.sin(a), 8.4 - r * math.cos(a)) for i in range(11) for r, a in [((6.6, 2.9)[i % 2], i * math.pi / 5)]]
            path(*points, line=1.3)
        elif name == "dots":
            for cy in (3, 8, 13):
                dot(8, cy, 1.5)
        elif name == "bars":
            for cy in (3.5, 8, 12.5):
                path((2, cy), (14, cy))
        elif name == "plus":
            path((8, 2.5), (8, 13.5)), path((2.5, 8), (13.5, 8))
        elif name == "close":
            path((3.5, 3.5), (12.5, 12.5)), path((12.5, 3.5), (3.5, 12.5))
        elif name == "down":
            path((3.5, 6), (8, 10.5), (12.5, 6))
        elif name == "search":
            ring(6.8, 6.8, 4.6), path((10.4, 10.4), (14, 14))
        elif name == "lock":
            path((3.5, 7), (12.5, 7), (12.5, 13.5), (3.5, 13.5), (3.5, 7)), path((5.2, 7), (5.2, 4.8), (6.4, 3), (8, 2.4), (9.6, 3), (10.8, 4.8), (10.8, 7))
        elif name == "sliders":
            path((2, 5), (14, 5)), path((2, 11), (14, 11)), dot(5.5, 5, 2.3), dot(10.5, 11, 2.3)
        elif name == "person":
            ring(8, 5.4, 2.7), path(*[(8 + 5.4 * math.cos(math.radians(a)), 14 + 4.4 * math.sin(math.radians(a))) for a in range(180, 361, 6)])
        elif name == "puzzle":
            path((3, 5), (6, 5), (6, 3.4), (7, 2.3), (8.4, 2.3), (9.4, 3.4), (9.4, 5), (12.4, 5), (12.4, 8), (13.8, 8.6), (14, 10), (13.4, 11),
                 (12.4, 11.3), (12.4, 14), (3, 14), (3, 11), (4.6, 10.6), (5, 9.5), (4.6, 8.4), (3, 8), (3, 5), line=1.4)
        elif name == "panel":
            path((2, 3), (14, 3), (14, 13), (2, 13), (2, 3)), path((6, 3), (6, 13))
        elif name == "folder":
            path((2, 13), (2, 3.5), (6.4, 3.5), (8, 5.4), (14, 5.4), (14, 13), (2, 13), line=1.4)
        elif name == "minus":
            path((3, 8), (13, 8), line=1.3)
        elif name == "square":
            path((3.5, 3.5), (12.5, 3.5), (12.5, 12.5), (3.5, 12.5), (3.5, 3.5), line=1.3)
        elif name == "drop":
            from wallpaper import drop_outline
            pen.polygon([((px + 2) * k, (py + 2) * k) for px, py in drop_outline(8, 10.2, 4.4)], fill=255)
        side = round(20 * size / 16 * S)
        mask = mask.resize((side, side), Image.Resampling.LANCZOS)
        self.picture.paste(Image.new("RGB", mask.size, colour), (round(x * S - side / 2), round(y * S - side / 2)), mask)

    def buttons(self, y, colour):
        for i, name in enumerate(("close", "square", "minus")):
            self.icon(name, W - 26 - 34 * i, y, colour, 12)

    def page(self, top):
        """The new tab page, with the real picture where the browser puts it: right, in the middle."""
        self.box(0, top, W, H - top, b.PAGE)
        drop = b.art(S)
        self.picture.paste(drop, ((W - b.ART[0]) * S, round((top + (H - top - b.ART[1]) / 2) * S)))

    def finished(self):
        mask = Image.new("L", (W * S * 2, H * S * 2), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * S * 2 - 1, H * S * 2 - 1), 12 * S * 2, fill=255)
        return self.picture, mask.resize(self.picture.size, Image.Resampling.BOX)


SITES = (("M", "Mail"), ("C", "Code"), ("N", "Notes"), ("P", "Photos"), ("T", "Tickets"))


def chrome():
    c = b.CHROME
    w = Window(c["frame"])
    # tabs
    w.icon("down", 26, 21, c["tab_background_text"], 13)
    x = 48
    for i, title in enumerate(("Bloodskin on GitHub", "New Tab", "The Blood language", "Linux news")):
        wide = 206
        if i == 1:
            w.box(x, 6, wide, 36, c["toolbar"], 10, corners=(True, True, False, False))
            for side in (-1, 1):            # the small feet of the open tab
                fx = x - 10 if side < 0 else x + wide
                w.box(fx, 32, 10, 10, c["toolbar"])
                w.box(fx - (10 if side > 0 else 0) + (0 if side < 0 else 10), 22, 20 if side > 0 else 10, 20, c["frame"], 10,
                      corners=(False, False, side < 0, side > 0))
        front = c["tab_text"] if i == 1 else c["tab_background_text"]
        w.icon("drop" if i < 3 else "star", x + 20, 23, b.ICON if i == 1 else front, 14)
        w.text(x + 36, 23.5, title, front, 12, wide=wide - 66)
        w.icon("close", x + wide - 18, 23.5, front, 9.5)
        if i in (2,):
            w.box(x + wide, 15, 1, 16, mix(b.SOFT, c["frame"], .35))
        x += wide + (2 if i != 1 else 0)
    w.icon("plus", x + 22, 23, c["tab_background_text"], 13)
    w.buttons(22, c["tab_background_text"])
    # toolbar
    w.box(0, 42, W, 44 + 34, c["toolbar"])
    for i, name in enumerate(("back", "forward", "reload")):
        w.icon(name, 26 + 36 * i, 64, mix(c["toolbar_button_icon"], c["toolbar"], .4) if name == "forward" else c["toolbar_button_icon"], 15)
    w.box(120, 47, W - 120 - 124, 34, c["omnibox_background"], 17)
    w.icon("search", 142, 64, b.SOFT, 14)
    w.text(162, 64.5, "Search Google or type a URL", mix(c["omnibox_text"], c["omnibox_background"], .72), 13.5)
    w.icon("star", W - 146, 64, c["toolbar_button_icon"], 15)
    for i, name in enumerate(("dots", "person", "puzzle")):
        w.icon(name, W - 24 - 36 * i, 64, c["toolbar_button_icon"], 15)
    # bookmarks
    x = 16
    for name, title in (("folder", "Work"), ("folder", "Papers"), ("drop", "Bloodskin"), ("star", "Linux news"), ("star", "Recipes")):
        w.icon(name, x + 8, 102, c["toolbar_button_icon"], 14)
        w.text(x + 23, 102.5, title, c["bookmark_text"], 12)
        x += 23 + font(12).getlength(title) / S + 24
    # new tab page
    w.page(120)
    middle, top = W / 2, 258
    w.box(middle - 292, top, 584, 48, b.CARD, 24, edge=mix(b.SOFT, b.PAGE, .22))
    w.icon("search", middle - 266, top + 24, b.SOFT, 17)
    w.text(middle - 242, top + 24.5, "Search Google or type a URL", b.SOFT, 15)
    for i, (letter, title) in enumerate(SITES):
        x = middle + (i - 2) * 112
        w.box(x - 24, top + 88, 48, 48, c["ntp_header"], 24)
        w.text(x, top + 112, letter, c["ntp_link"], 18, "SemiBold", "mm")
        w.text(x, top + 156, title, c["ntp_text"], 12.5, anchor="mm")
    w.box(W - 126, H - 48, 110, 32, c["ntp_header"], 16)
    w.icon("sliders", W - 107, H - 32, c["ntp_link"], 13)
    w.text(W - 93, H - 31.5, "Customize", c["ntp_text"], 12.5, "Medium")
    return w.finished()


def firefox():
    f = b.FIREFOX
    w = Window(f["frame"])
    # tabs
    w.icon("panel", 28, 25, f["icons"], 16)
    x = 54
    for i, title in enumerate(("Bloodskin on GitHub", "New Tab", "The Blood language", "Linux news")):
        wide = 206
        if i == 1:
            w.box(x, 7, wide, 36, f["tab_selected"], 12, edge=f["tab_line"], line=1.5)
        front = f["tab_text"] if i == 1 else f["tab_background_text"]
        w.icon("drop" if i < 3 else "star", x + 21, 25, b.ICON if i == 1 else front, 14)
        w.text(x + 38, 25.5, title, front, 12.5, wide=wide - 70)
        if i == 1:
            w.icon("close", x + wide - 19, 25, front, 9.5)
        x += wide + 6
    w.icon("plus", x + 18, 25, f["tab_background_text"], 13)
    w.buttons(25, f["tab_background_text"])
    # toolbar
    w.box(0, 50, W, 44 + 32, f["toolbar"])
    for i, name in enumerate(("back", "forward", "reload")):
        w.icon(name, 28 + 38 * i, 73, mix(f["icons"], f["toolbar"], .4) if name == "forward" else f["icons"], 15)
    left, wide = 226, W - 226 - 210
    w.box(left, 56, wide, 34, f["toolbar_field"], 12, edge=f["toolbar_field_border"])
    w.icon("search", left + 20, 73, f["icons"], 14)
    w.text(left + 40, 73.5, "Search or enter address", mix(f["toolbar_field_text"], f["toolbar_field"], .7), 13.5)
    for i, name in enumerate(("bars", "puzzle", "person")):
        w.icon(name, W - 28 - 38 * i, 73, f["icons"], 15)
    x = 16
    for name, title in (("folder", "Work"), ("folder", "Papers"), ("drop", "Bloodskin"), ("star", "Linux news"), ("star", "Recipes")):
        w.icon(name, x + 10, 108, f["icons"], 14)
        w.text(x + 25, 108.5, title, f["toolbar_text"], 12)
        x += 25 + font(12).getlength(title) / S + 24
    w.box(0, 126, W, 1, f["toolbar_bottom_separator"])
    # new tab page
    w.page(127)
    middle, top = W / 2, 262
    w.box(middle - 292, top, 584, 50, f["ntp_card_background"], 16, edge=f["popup_border"])
    w.icon("search", middle - 266, top + 25, f["icons"], 17)
    w.text(middle - 242, top + 25.5, "Search with your engine or enter address", b.SOFT, 15)
    for i, (letter, title) in enumerate(SITES):
        x = middle + (i - 2) * 112
        w.box(x - 28, top + 86, 56, 56, f["ntp_card_background"], 14, edge=f["popup_border"])
        w.text(x, top + 114, letter, f["icons"], 19, "SemiBold", "mm")
        w.text(x, top + 160, title, f["ntp_text"], 12.5, anchor="mm")
    # the menu of the right mouse button
    left, top, wide = 74, 428, 236
    rows = (("Save page as…", "Ctrl+S"), ("Select all", "Ctrl+A"), ("Take screenshot", ""), None, ("View page source", "Ctrl+U"), ("Inspect", "Q"))
    return w, (left, top, wide, rows)


def menu(w, left, top, wide, rows):
    f = b.FIREFOX
    tall = 16 + sum(32 if row else 13 for row in rows)
    shade = Image.new("L", w.picture.size, 0)
    ImageDraw.Draw(shade).rounded_rectangle([v * S for v in (left, top + 6, left + wide, top + tall + 6)], 12 * S, fill=170)
    w.picture.paste(Image.new("RGB", w.picture.size, "#000000"), (0, 0), shade.filter(ImageFilter.GaussianBlur(12 * S)))
    w.box(left, top, wide, tall, f["popup"], 12, edge=f["popup_border"])
    y = top + 8
    for row in rows:
        if not row:
            w.box(left + 14, y + 6, wide - 28, 1, f["popup_border"])
            y += 13
            continue
        if row[0] == "Take screenshot":
            w.box(left + 7, y, wide - 14, 32, b.HOVER, 8)
        w.text(left + 18, y + 16.5, row[0], f["popup_text"], 13)
        w.text(left + wide - 18, y + 16.5, row[1], b.SOFT, 11.5, anchor="rm")
        y += 32


def draw():
    margin, head = 44, 74
    sheet = Image.new("RGB", ((W + 2 * margin) * S, (2 * (H + head) + margin) * S), SHEET)
    pen = ImageDraw.Draw(sheet)
    face = ImageFont.truetype(b.ROOT / "src/anton.woff2", 30 * S)
    fox, opened = firefox()
    menu(fox, *opened)
    for i, (title, (picture, mask)) in enumerate((("FIREFOX", fox.finished()), ("CHROME", chrome()))):
        y = i * (H + head) + head
        pen.text((margin * S, (y - 16) * S), title, font=face, fill="#dc1f3a", anchor="ls")
        pen.rounded_rectangle([v * S for v in (margin - 1, y - 1, margin + W + 1, y + H + 1)], 13 * S, fill="#2f2727")
        sheet.paste(picture, (margin * S, y * S), mask)
    sheet = sheet.resize((sheet.width * 13 // 20, sheet.height * 13 // 20), Image.Resampling.LANCZOS)
    sheet.save(b.ROOT / "docs/browser.png", optimize=True)


if __name__ == "__main__":
    draw()
