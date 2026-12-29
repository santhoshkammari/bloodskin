"""One picture per app. `red` is the stamp, `bone` the one bright detail, `deep` the dark red behind.

Brand apps get a picture of their name or their job, never their logo.
"""
from ink import *

APPS = {}


def app(names, red, bone=NONE, deep=NONE, brand=False):
    names = names.split()
    APPS[names[0]] = dict(names=names, red=red, bone=bone, deep=deep, brand=brand)


def brand(names, red, bone=NONE, deep=NONE):
    app(names, red, bone, deep, brand=True)


# ---- parts used more than once ---------------------------------------------
def window(body=True):
    """A window frame; its screen runs 15..85 by 31..76."""
    frame = R(8, 12, 84, 71, 10) - R(15.5, 31, 69, 44.5, 4)
    return frame - C(19, 21.5, 3.2) - C(29, 21.5, 3.2) - C(39, 21.5, 3.2)


def page(x=18, y=6, w=64, h=80, fold=20):
    sheet = P((x, y), (x + w - fold, y), (x + w, y + fold), (x + w, y + h), (x, y + h), r=5)
    return sheet - L((x + w - fold - 1, y - 2), (x + w - fold - 1, y + fold + 1), (x + w + 2, y + fold + 1), w=3.4)


def bubble(x=8, y=12, w=84, h=58, r=16, tail=26):
    return R(x, y, w, h, r) | P((x + 14, y + h - 8), (x + 14, y + h + 15), (x + 14 + tail, y + h - 8), r=1)


def monitor():
    """Screen runs 16..84 by 18..61."""
    return (R(8, 10, 84, 59, 8) - R(16, 18, 68, 43, 3)) | R(42, 66, 16, 12) | R(27, 76, 46, 9, 4.5)


def envelope(x=8, y=18, w=84, h=62):
    return R(x, y, w, h, 9) - L((x + 7, y + 9), (x + w / 2, y + h * .57), (x + w - 7, y + 9), w=6)


def cylinder(x=20, y=8, w=60, h=76):
    top = 11
    body = R(x, y + top, w, h - 2 * top) | E(x + w / 2, y + top, w / 2, top) | E(x + w / 2, y + h - top, w / 2, top)
    for level in (y + top, y + top + 19, y + top + 38):
        body -= A(x + w / 2, level, w / 2, 0, 180, w=4.6, ry=top)
    return body


def note(x=0, y=0):
    return move(E(28, 74, 15, 11.5) | E(74, 66, 15, 11.5) | L((40, 72), (40, 20), w=7) | L((86, 64), (86, 12), w=7)
                | P((36.5, 14), (89.5, 5), (89.5, 24), (36.5, 33)), x - 7, y)


def headset():
    band = A(50, 48, 36, 180, 360, w=9, ry=38)
    return band | R(6, 44, 21, 34, 9) | R(73, 44, 21, 34, 9)


def globe(x=50, y=48, r=41, w=6):
    disc = O(x, y, r, w)
    return disc | (E(x, y, r * .47, r) - E(x, y, r * .47 - w, r - w * .6)) | L((x - r + 3, y - r * .36), (x + r - 3, y - r * .36), w=w) & C(x, y, r) \
        | L((x - r + 3, y + r * .36), (x + r - 3, y + r * .36), w=w) & C(x, y, r)


def cloud(x=0, y=0, k=1.0):
    return size(move(C(30, 54, 20) | C(52, 40, 25) | C(74, 55, 18) | R(28, 50, 48, 24, 6), x, y), k)


def bolt(x=50, y=50, k=1.0):
    return size(P((x + 8, y - 32), (x - 20, y + 6), (x - 3, y + 6), (x - 9, y + 32), (x + 20, y - 8), (x + 2, y - 8)), k, at=(x, y))


def play(x=50, y=50, r=18):
    return P((x - r * .72, y - r), (x + r, y), (x - r * .72, y + r), r=2.2)


def arrow(x, y, length, w=8, turn=0, head=13):
    """Points up; turn is clockwise."""
    return rot(L((x, y + length / 2), (x, y - length / 2 + 4), w=w, flat=True)
               | P((x - head, y - length / 2 + head), (x, y - length / 2 - 3), (x + head, y - length / 2 + head), r=1.2), turn, (x, y))


def magnifier(x=42, y=40, r=32, w=9):
    return O(x, y, r, w) | L((x + r * .72, y + r * .72), (x + r * .72 + 23, y + r * .72 + 23), w=13)


def person(x=50, y=50, k=1.0):
    return size(C(x, y - 18, 15) | (E(x, y + 26, 27, 24) & box(x - 40, y, x + 40, y + 26)), k, at=(x, y))


def key(x=50, y=50, k=1.0):
    shape = O(28, 34, 22, 9) | L((43, 47), (84, 82), w=10) | L((70, 71), (80, 59), w=9) | L((57, 60), (66, 50), w=8)
    return size(move(shape, x - 50, y - 50), k, at=(x, y))


def flame(x=50, y=50, k=1.0):
    shape = S("M 52 6 C 56 24 82 34 82 60 C 82 78 68 88 50 88 C 32 88 18 78 18 60 C 18 46 26 40 30 28 C 34 34 37 38 40 40 C 46 32 52 22 52 6")
    return size(move(shape, x - 50, y - 50), k, at=(x, y))


def pencil(x=50, y=50, k=1.0, turn=45):
    shape = R(41, 8, 18, 12, 4) | R(41, 23, 18, 43) | P((41, 69), (59, 69), (50, 90), r=.6)
    return size(rot(move(shape, x - 50, y - 50), turn, (x, y)), k, at=(x, y))


def scissors(x=50, y=50, k=1.0):
    half = L((30, 14), (62, 66), w=8) | O(69, 76, 13, 5.5)
    return size(move((half | flip(half)) - C(46, 44, 0.1) - C(50, 46.5, 2.6), x - 50, y - 50), k, at=(x, y))


def lock(shackle=True):
    body = R(18, 40, 64, 46, 9)
    return body | (A(50, 40, 21, 180, 360, w=9, ry=26) if shackle else NONE)


def gamepad():
    body = S("M 26 22 C 40 27 60 27 74 22 C 92 22 98 52 96 72 C 95 86 80 86 73 76 L 66 65 L 34 65 L 27 76 C 20 86 5 86 4 72 C 2 52 8 22 26 22")
    return body - R(20, 40.5, 20, 6) - R(27, 33.5, 6, 20) - C(67, 49, 4) - C(77, 41, 4)


def book():
    left = S("M 48 22 C 38 13 22 12 7 15 L 7 74 C 22 71 38 72 48 80")
    return left | flip(left)


def clapper():
    top = rot(R(9, 14, 82, 17, 3) - unary_union([P((18 + i * 21, 11), (29 + i * 21, 11), (21 + i * 21, 34), (10 + i * 21, 34)) for i in range(5)]), -9, (9, 31))
    return top | R(9, 36, 82, 47, 7)


def film(x=10, y=16, w=80, h=62):
    holes = unary_union([R(x + 7 + i * (w - 6) / 6, y + v, 6.4, 7, 1.5) for i in range(6) for v in (5, h - 12)])
    return R(x, y, w, h, 6) - holes


def photo():
    hills = P((16, 72), (38, 44), (52, 60), (63, 49), (84, 72))
    return (R(8, 14, 84, 66, 9) - R(16, 22, 68, 50, 3)) | hills


def disk():
    return (R(10, 20, 80, 58, 9) - R(10, 53, 80, 4)) - C(77, 67, 4.2) - R(19, 64.5, 30, 5, 2)


def usb():
    return R(30, 34, 40, 50, 9) | (R(37, 8, 26, 24, 3) - R(43, 14, 5, 8) - R(52, 14, 5, 8))


def cube(x=50, y=48, r=40):
    """A box seen from a corner: three faces with gaps."""
    a = [(x + r * math.cos(math.radians(d)), y + r * math.sin(math.radians(d))) for d in range(-90, 270, 60)]
    faces = [Polygon([a[0], a[1], (x, y), a[5]]), Polygon([a[1], a[2], a[3], (x, y)]), Polygon([a[5], (x, y), a[3], a[4]])]
    return [f.buffer(-2.2).buffer(.8) for f in faces]


def calendar():
    return (R(10, 16, 80, 68, 9) | L((30, 9), (30, 22), w=8) | L((70, 9), (70, 22), w=8)) - R(17.5, 36, 65, 40.5, 3)


def bars(heights, x=16, w=12, gap=7, floor=84):
    return unary_union([R(x + i * (w + gap), floor - h, w, h, 2.5) for i, h in enumerate(heights)])


def braces(x=50, y=50, k=1.0, w=8):
    half = W("M 38 18 C 26 18 29 28 29 36 C 29 45 25 49 18 50 C 25 51 29 55 29 64 C 29 72 26 82 38 82", w=w)
    return size(move(half | flip(half), x - 50, y - 50), k, at=(x, y))


def code(x=50, y=50, k=1.0, w=8):
    half = L((33, 28), (11, 50), (33, 72), w=w)
    return size(move(half | flip(half) | L((58, 20), (42, 80), w=w), x - 50, y - 50), k, at=(x, y))


def prompt(x=50, y=53, k=1.0, w=7.5):
    return size(move(L((28, 38), (43, 52), (28, 66), w=w) | L((52, 67), (73, 67), w=w), x - 50, y - 52), k, at=(x, y))


def branch():
    return (L((28, 22), (28, 74), w=8) | W("M 28 62 C 28 46 72 58 72 34", w=8)) | C(28, 18, 12) | C(28, 77, 12) | C(72, 26, 12)


def box3():
    """A closed parcel from the front."""
    return P((20, 12), (80, 12), (92, 33), (92, 84), (8, 84), (8, 33), r=4) - R(6, 32, 88, 4.5) - R(41, 10, 18, 40) | R(44.5, 12, 11, 34)


def bottle():
    return S("M 41 6 L 59 6 L 59 28 C 59 36 74 40 74 54 L 74 82 C 74 87 71 89 67 89 L 33 89 C 29 89 26 87 26 82 L 26 54 C 26 40 41 36 41 28 L 41 6")


def paw():
    return S("M 50 45 C 66 45 76 64 74 75 C 72 87 60 81 50 81 C 40 81 28 87 26 75 C 24 64 34 45 50 45") | E(36, 24, 9, 13) | E(64, 24, 9, 13) | E(17, 45, 8.5, 12) | E(83, 45, 8.5, 12)


def vinyl(x=50, y=48, r=41):
    disc = C(x, y, r) - O(x, y, r * .8, 2.6) - O(x, y, r * .6, 2.6)
    return disc - O(x, y, r * .4, 3)


def mic(x=50, y=46):
    return move(R(35, 6, 30, 48, 15) | A(50, 40, 27, 0, 180, w=7.5) | L((50, 68), (50, 82), w=8) | L((33, 84), (67, 84), w=8), x - 50, y - 46)


def screen_box():
    return R(9, 12, 82, 70, 10)


# ---- Blood family ----------------------------------------------------------
def blood(names, mark):
    app(names, size(drop(50, 58, 31) - mark, .85, at=(50, 89)))


blood("blood bterm", prompt(50, 62, .72, w=9))
blood("bloodtalk", unary_union([L((50 + d, 60 - h), (50 + d, 60 + h), w=5) for d, h in ((-18, 5), (-9, 14), (0, 22), (9, 12), (18, 5))]))
blood("bloodsheet", R(33, 46, 34, 30, 2) - unary_union([R(36.5 + 10 * i, 49 + 9 * j, 7, 6.2) for i in range(3) for j in range(3)]))
blood("bloodbrowser", globe(50, 60, 19, 4))

# ---- browsers ----------------------------------------------------------------
app("web-browser", globe())
brand("google-chrome", window(), bone=star(50, 53, 20, 5.6, 4) | star(72, 41, 7, 2.2, 4))
brand("chromium", R(10, 8, 80, 78, 9) - R(17, 15, 66, 64, 4) | T("Cr", 50, 52, 34), bone=T("24", 28, 25, 9))
brand("firefox", flame() - flame(51, 63, .5), bone=flame(51, 67, .3))
brand("brave", C(50, 58, 27) | P((22, 4), (42, 4), (54, 30), (38, 36)) | P((78, 4), (58, 4), (46, 30), (62, 36)), bone=star(50, 58, 15, 6.4))
brand("microsoft-edge", rot(R(6, 26, 88, 44, 5) - C(6, 48, 7) - C(94, 48, 7) - R(24, 45, 52, 6, 3) - C(32, 48, 6.5) - C(50, 48, 6.5) - C(68, 48, 6.5), -28, (50, 48)))
brand("opera", S("M 12 16 C 32 24 68 24 88 16 C 92 54 76 86 50 88 C 24 86 8 54 12 16") - A(31, 47, 9, 190, 350, w=6) - A(69, 47, 9, 190, 350, w=6) - S("M 28 58 C 40 66 60 66 72 58 C 68 80 32 80 28 58"))
_violin = (C(50, 36, 17) | C(50, 66, 22) | R(38, 38, 24, 20)) - C(27, 50, 7) - C(73, 50, 7) | L((50, 30), (50, 4), w=8) | L((41, 7), (59, 7), w=5)
brand("vivaldi", rot(_violin - L((43, 46), (43, 60), w=3.4) - L((57, 46), (57, 60), w=3.4) - R(41, 68, 18, 5), 30, (50, 48)), bone=L((78, 8), (88, 86), w=4))
brand("torbrowser", W("M 6 48 C 22 20 78 20 94 48 C 78 76 22 76 6 48", w=8) | C(50, 48, 14), bone=L((18, 82), (82, 14), w=7.5))
brand("librewolf", paw())
brand("zen-browser", E(50, 74, 38, 13) | E(48, 47, 26, 11) | E(52, 25, 16, 8))
brand("falkon", S("M 88 6 C 50 8 22 32 22 66 L 34 66 C 60 66 88 46 88 6") - L((70, 24), (20, 80), w=4) - L((44, 47), (44, 30), w=3) - L((36, 57), (58, 57), w=3) | L((33, 65), (12, 88), w=6))
brand("waterfox", S("M 6 80 C 8 34 40 6 74 14 C 92 20 94 42 80 46 C 86 32 66 24 58 38 C 50 56 66 72 94 74 L 94 84 L 6 84"))

# ---- code ----------------------------------------------------------------------
brand("visual-studio-code", window(), bone=code(50, 53, .62, w=10))
brand("vscodium", window() | braces(50, 53, .54, w=11))
brand("cursor", L((50, 16), (50, 78), w=9) | W("M 30 10 C 42 10 50 12 50 22 C 50 12 58 10 70 10", w=9) | W("M 30 85 C 42 85 50 83 50 73 C 50 83 58 85 70 85", w=9), bone=L((8, 48), (28, 48), w=7) | L((72, 48), (92, 48), w=7))
app("code-editor", unary_union([L((x, y), (x + n, y), w=8) for x, y, n in ((12, 14, 40), (26, 30, 52), (40, 46, 34), (40, 62, 46), (26, 78, 24))]), bone=L((66, 14), (88, 14), w=8) | L((64, 78), (78, 78), w=8))
brand("sublime-text", L((12, 14), (88, 14), w=8) | L((12, 34), (46, 34), w=8) | L((12, 78), (60, 78), w=8) | R(8, 46, 84, 20, 5) - L((20, 56), (58, 56), w=5), bone=L((62, 25), (62, 40), w=5))
brand("zed", window() | L((24, 42), (44, 42), w=6) | L((24, 53), (36, 53), w=6) | L((24, 64), (48, 64), w=6), bone=L((54, 36), (54, 48), w=4.6) | L((62, 58), (62, 70), w=4.6))
brand("atom", (window() | R(46.5, 28, 7, 50)) | L((23, 42), (38, 42), w=5) | L((23, 53), (33, 53), w=5), bone=L((62, 42), (77, 42), w=5) | L((62, 53), (72, 53), w=5) | L((62, 64), (77, 64), w=5))
_bulb = S("M 50 6 C 70 6 82 20 82 36 C 82 52 68 56 66 68 L 34 68 C 32 56 18 52 18 36 C 18 20 30 6 50 6") | R(35, 72, 30, 6, 3) | R(40, 81, 20, 6, 3)
brand("intellij-idea", _bulb - braces(50, 38, .42, w=12))
_snake = W("M 50 62 C 50 50 72 50 72 38 C 72 26 40 32 40 18 C 40 10 48 8 56 8", w=10) | E(60, 10, 11, 7.5)
brand("pycharm", _snake | S("M 14 58 L 86 58 C 86 74 78 86 70 87 L 30 87 C 22 86 14 74 14 58") - L((12, 68), (88, 68), w=3.4) - L((14, 78), (86, 78), w=3), bone=L((71, 11), (82, 8), w=3))
brand("webstorm", cloud(0, -16), bone=bolt(50, 72, .62))
_claw = [S(f"M {x} 8 C {x + 12} 30 {x + 6} 60 {x - 10} 88 C {x - 8} 60 {x - 6} 34 {x} 8") for x in (28, 50, 72, 92)]
brand("clion", unary_union(_claw))
_flag = R(24, 10, 66, 44) - unary_union([R(24 + 16.5 * i, 10 + 14.7 * j, 16.5, 14.7) for i in range(4) for j in range(3) if (i + j) % 2])
brand("goland", grow(_flag, .4) | R(24, 10, 66, 44) - R(27.5, 13.5, 59, 37) | L((17, 9), (17, 88), w=8))
_shoe = A(50, 42, 31, 125, 415, w=17, ry=34) | L((30, 72), (22, 82), w=14) | L((70, 72), (78, 82), w=14)
brand("rider", _shoe - unary_union([C(50 + 31 * math.cos(math.radians(a)), 42 + 34 * math.sin(math.radians(a)), 3) for a in (150, 190, 230, 310, 350, 390)]))
brand("phpstorm", unary_union([L((50 - n + s, y), (50 + n + s, y), w=8) for y, n, s in ((14, 40, 0), (29, 30, 6), (44, 21, -3), (59, 13, 4), (73, 6, -2), (85, 1, 1))]))
brand("datagrip", size(cylinder(), .72, at=(50, 48)), bone=(L((8, 26), (8, 72), w=8) | L((8, 26), (22, 26), w=8) | L((8, 72), (22, 72), w=8)) | flip(L((8, 26), (8, 72), w=8) | L((8, 26), (22, 26), w=8) | L((8, 72), (22, 72), w=8)))
_gem = P((26, 12), (74, 12), (94, 36), (50, 86), (6, 36))
brand("rubymine", _gem - L((6, 36), (94, 36), w=4) - L((26, 12), (37, 36), (50, 86), w=4) - L((74, 12), (63, 36), (50, 86), w=4) - L((37, 36), (50, 12), (63, 36), w=4))
brand("rustrover", unary_union([gear(x, 70, 17, 8, 5) for x in (22, 78)]) | R(12, 30, 76, 16, 5) | L((60, 32), (60, 14), w=6) | L((22, 44), (22, 66), w=6) | L((78, 44), (78, 66), w=6), bone=R(48, 5, 26, 13, 4))
brand("android-studio", R(27, 5, 46, 82, 9) - R(33.5, 15, 33, 58, 2) - R(43, 78, 14, 4, 2), bone=L((50, 24), (38, 64), w=5) | L((50, 24), (62, 64), w=5) | A(50, 40, 13, 25, 155, w=4) | C(50, 24, 5.5))
brand("jetbrains-toolbox", R(8, 32, 84, 51, 7) | A(50, 32, 17, 180, 360, w=8, ry=20), bone=R(42, 47, 16, 14, 3))
APPS["jetbrains-toolbox"]["red"] -= R(8, 52, 84, 4)
brand("eclipse", O(50, 48, 30, 6) | unary_union([rot(L((50, 5), (50, 10), w=6), i * 30, (50, 48)) for i in range(12)]) | C(50, 48, 30) - C(57, 48, 25))
brand("netbeans", rot(E(50, 48, 28, 41) - W("M 50 5 C 36 30 64 62 50 92", w=6), 35, (50, 48)))
app("qtcreator", window(), bone=rot(R(46, 42, 8, 30, 2) | R(36, 34, 28, 13, 3), 35, (50, 54)))
brand("arduino", R(22, 20, 56, 56, 6) | unary_union([L((x, 8), (x, 88), w=5.5) for x in (34, 50, 66)]) | unary_union([L((10, y), (90, y), w=5.5) for y in (32, 48, 64)]) - R(32, 30, 36, 36, 3), bone=bolt(50, 48, .42))
brand("docker", L((50, 4), (50, 16), w=6) | A(50, 22, 7, -90, 150, w=5) | L((50, 30), (20, 42), w=4) | L((50, 30), (80, 42), w=4) | unary_union([R(12, y, 76, 18, 3) - unary_union([R(20 + 10 * i, y + 4.5, 3.6, 9) for i in range(7)]) for y in (43, 65)]))
brand("podman", rot(S("M 4 48 C 24 14 76 14 96 48 C 76 82 24 82 4 48") - S("M 16 48 C 30 28 70 28 84 48 C 70 68 30 68 16 48") | C(33, 48, 9) | C(51, 48, 10.5) | C(69, 48, 9), -25, (50, 48)))
app("kubernetes lens", cube()[0] | cube()[1] | cube()[2])
brand("postman", R(8, 18, 84, 64, 5) - R(14, 24, 72, 52, 2) | braces(38, 50, .42, w=13), bone=R(64, 30, 16, 18, 1.5) - C(72, 39, 4))
brand("insomnia", S("M 60 8 C 26 6 8 34 14 60 C 20 84 50 94 72 78 C 40 78 30 38 60 8"), bone=T("Z", 74, 30, 20) | T("Z", 60, 52, 13))
app("database-manager", size(cylinder(), .88, at=(38, 40)), bone=size(magnifier(), .52, at=(100, 96)))
brand("dbeaver", cylinder(), bone=R(38, 41, 11, 17, 2) | R(51, 41, 11, 17, 2))
brand("mysql-workbench", R(6, 48, 88, 10, 2) | L((18, 56), (18, 86), w=9, flat=True) | L((82, 56), (82, 86), w=9, flat=True) | R(18, 68, 64, 6) | size(cylinder(), .5, at=(50, 2)))
brand("mongodb-compass", O(50, 48, 41, 7), bone=rot(P((50, 16), (59, 48), (41, 48)), 35, (50, 48)), deep=rot(P((50, 80), (59, 48), (41, 48)), 35, (50, 48)))
app("git", branch())
brand("github-desktop", monitor() | size(branch(), .42, at=(50, 32)))
brand("gitkraken", O(50, 16, 11, 5) | L((50, 26), (50, 80), w=9) | L((32, 36), (68, 36), w=8) | A(50, 48, 34, 10, 170, w=9) | P((6, 50), (28, 50), (14, 68)) | P((94, 50), (72, 50), (86, 68)))
app("meld", R(6, 14, 36, 68, 5) | R(58, 14, 36, 68, 5), bone=P((28, 36), (62, 36), (62, 27), (80, 42), (62, 57), (62, 48), (28, 48), r=1))
brand("godot", L((38, 58), (38, 12), w=8) | L((38, 58), (84, 70), w=8) | P((26, 18), (38, 2), (50, 18)) | P((78, 57), (95, 73), (74, 81)), bone=L((38, 58), (16, 78), w=8) | P((8, 68), (6, 88), (26, 84)))
brand("unityhub", O(50, 48, 40, 9) | unary_union([rot(L((50, 48), (50, 12), w=6), i * 60, (50, 48)) for i in range(6)]) | C(50, 48, 14), bone=C(50, 48, 5.5))
brand("unreal-engine", O(50, 48, 42, 5) | P((50, 14), (76, 62), (50, 50), (24, 62)) | R(34, 68, 32, 6, 3))
app("virtualbox", monitor() | unary_union(cube(50, 39.5, 19)), brand=True)
brand("vmware-workstation", R(8, 10, 56, 48, 7) - R(15, 24, 42, 27, 2), deep=R(36, 36, 56, 48, 7) - R(43, 50, 42, 27, 2))
APPS["vmware-workstation"]["red"] |= R(36, 36, 56, 48, 7) - R(43, 50, 42, 27, 2)
APPS["vmware-workstation"]["red"] -= grow(R(36, 36, 56, 48, 7), 3) - R(36, 36, 56, 48, 7)
APPS["vmware-workstation"]["red"] -= R(43, 50, 42, 27, 2)
APPS["vmware-workstation"]["deep"] = NONE
app("virt-manager", monitor() | R(28, 26, 44, 27, 3) - R(33, 31, 34, 17, 1))
app("gnome-boxes", R(8, 12, 84, 70, 5) - R(15, 19, 70, 56, 2) | L((18, 70), (82, 24), w=8) | R(8, 33, 84, 6) | R(8, 55, 84, 6))
app("jupyter", (R(20, 6, 68, 80, 7) - R(34, 16, 44, 26, 3) - L((36, 55), (74, 55), w=5) - L((36, 69), (62, 69), w=5)) - unary_union([C(26, y, 2.4) for y in (18, 34, 50, 66)]) | unary_union([L((11, y), (22, y), w=5) for y in (18, 34, 50, 66)]), bone=play(55, 29, 9), brand=True)
_beaker = P((36, 8), (64, 8), (64, 14), (60, 14), (60, 36), (84, 78), (78, 88), (22, 88), (16, 78), (40, 36), (40, 14), (36, 14), r=1.5)
app("spyder science-lab", _beaker - P((46, 14), (54, 14), (54, 38), (62, 53), (38, 53), (46, 38)), bone=C(42, 68, 5) | C(56, 74, 4) | C(56, 60, 3))
app("rstudio", bars([26, 44, 62, 34, 18], x=10, w=12.5, gap=4.6), bone=W("M 8 50 C 24 44 30 10 46 10 C 62 10 68 46 92 54", w=5))
app("matlab", W("M 6 74 C 22 72 24 14 40 12 C 54 10 56 58 66 56 C 74 54 76 38 94 36", w=6) | W("M 6 84 C 26 82 28 40 42 38 C 54 36 58 72 68 72 C 78 72 80 60 94 58", w=5) | L((6, 87), (94, 87), w=5), brand=True)
app("octave", L((8, 48), (92, 48), w=4) | L((14, 8), (14, 88), w=6), bone=W("M 14 48 C 24 0 40 0 50 48 C 60 96 76 96 88 48", w=7))
app("ai-model ollama lmstudio", (R(24, 22, 52, 52, 8) | unary_union([L((x, 8), (x, 88), w=5) for x in (36, 50, 64)]) | unary_union([L((10, y), (90, y), w=5) for y in (34, 48, 62)])) - R(32, 30, 36, 36, 4), bone=star(50, 48, 15, 4, 4))
app("opencode", L((30, 14), (12, 14), (12, 82), (30, 82), w=9) | L((70, 14), (88, 14), (88, 82), (70, 82), w=9), bone=prompt(50, 48, .85))
app("ai-chat chatgpt claude", bubble(), bone=star(50, 41, 21, 5.6, 4), brand=True)

# ---- terminals and editors -------------------------------------------------
app("utilities-terminal", screen_box() - prompt(50, 46, 1.15), )
app("konsole", window() | prompt(50, 54, .8, w=9))
brand("alacritty", screen_box() - prompt(38, 52, .8, w=9), bone=flame(76, 26, .3))
_yarn = C(52, 44, 35) - unary_union([A(20, 78, r, 270, 360, w=3.6) for r in (30, 41, 52, 63)]) - unary_union([A(84, 80, r, 180, 270, w=3.6) for r in (60, 69)]) 
brand("kitty", _yarn | W("M 60 78 C 40 92 20 76 8 86", w=5.5))
brand("wezterm", screen_box() - T("$", 32, 46, 34) - L((50, 63), (76, 63), w=7))
app("tilix", R(8, 12, 84, 71, 9) - R(15, 19, 33, 57, 2) - R(54, 19, 31, 25, 2) - R(54, 50, 31, 26, 2), bone=size(L((20, 40), (30, 48), (20, 56), w=6), 1) | L((60, 63), (74, 63), w=5))
app("terminator", R(8, 12, 84, 71, 9) - R(15, 19, 70, 25, 2) - R(15, 51, 70, 25, 2) | L((23, 26), (30, 32), (23, 38), w=5) | L((23, 58), (30, 64), (23, 70), w=5) | L((38, 37), (52, 37), w=5) | L((38, 69), (52, 69), w=5))
_candle = R(32, 42, 36, 44, 4) - W("M 31 52 C 38 50 38 62 44 60 C 50 58 48 48 56 50", w=4)
brand("ghostty", _candle | L((50, 40), (50, 34), w=4), bone=flame(50, 20, .34))
app("guake", R(8, 6, 84, 46, 6) - prompt(42, 29, .62, w=9), bone=arrow(50, 71, 26, turn=180, w=9))
app("xterm", screen_box() - T("X", 34, 46, 34) - L((52, 63), (76, 63), w=7))
brand("vim", unary_union([R(9 + 28.5 * i, 46, 25, 25, 5) for i in range(3)]) | R(37.5, 17, 25, 25, 5), bone=NONE)
APPS["vim"]["red"] -= P((44, 33), (50, 24), (56, 33)) | P((44, 55), (50, 64), (56, 55)) | P((26, 52), (17, 58.5), (26, 65)) | P((74, 52), (83, 58.5), (74, 65))
brand("emacs", A(42, 48, 44, 130, 230, w=9) | A(58, 48, 44, -50, 50, w=9), bone=W("M 34 20 C 46 18 48 34 52 48 C 56 62 60 74 68 74", w=7.5) | L((50, 44), (34, 74), w=7.5))
app("text-editor", page() - L((30, 34), (52, 34), w=5) - L((30, 48), (60, 48), w=5) - L((30, 62), (46, 62), w=5), bone=pencil(70, 66, .62, 42))
app("notes", R(14, 10, 72, 74, 5) - P((60, 84.5), (86.5, 84.5), (86.5, 58)) - L((26, 28), (74, 28), w=5) - L((26, 43), (74, 43), w=5) - L((26, 58), (50, 58), w=5), bone=P((63, 81), (63, 62), (83, 62)))
app("hex-editor", screen_box() - T("0x", 50, 34, 26) - T("BF", 50, 65, 20))
app("latex", page() - T("T", 40, 48, 28) - T("X", 63, 56, 28))

# ---- talk ----------------------------------------------------------------------
app("internet-mail", envelope())
brand("thunderbird", envelope(8, 12, 84, 58), bone=bolt(66, 66, .72))
app("evolution", envelope(8, 12, 76, 54), bone=O(74, 68, 20, 5) | L((74, 57), (74, 68), (82, 72), w=4.4))
brand("discord", headset() | W("M 84 72 C 84 86 72 86 60 86", w=6), bone=L((54, 86), (62, 86), w=8))
brand("slack", bubble(8, 26, 84, 46, 9) | A(50, 24, 14, 180, 360, w=7, ry=14) - L((18, 45), (82, 45), w=4), bone=R(43, 40, 14, 11, 2.5))
brand("teams", E(50, 48, 26, 17) | R(34, 8, 32, 12, 6) | R(34, 76, 32, 12, 6) | R(4, 34, 12, 28, 6) | R(84, 34, 12, 28, 6))
brand("zoom", magnifier(42, 40, 34, 8) | person(42, 42, .52))
brand("telegram", R(8, 72, 84, 13, 4) | L((22, 50), (78, 40), w=8) | R(36, 48, 12, 25, 2) | C(82, 38, 11) | R(16, 54, 12, 20, 2), bone=C(28, 20, 5) | L((44, 20), (60, 20), w=9) | C(76, 20, 5))
brand("whatsapp", bubble() - arrow(50, 41, 36, w=9, head=14))
_tower = L((50, 40), (28, 86), w=7) | L((50, 40), (72, 86), w=7) | L((38, 66), (62, 66), w=5) | C(50, 34, 9)
brand("signal", _tower, bone=A(50, 34, 22, -48, 48, w=6) | A(50, 34, 22, 132, 228, w=6) | A(50, 34, 36, -48, 48, w=6) | A(50, 34, 36, 132, 228, w=6))
brand("element", L((26, 12), (12, 12), (12, 84), (26, 84), w=8) | L((74, 12), (88, 12), (88, 84), (74, 84), w=8) | unary_union([C(34 + 16 * i, 28 + 20 * j, 5.6) for i in range(3) for j in range(3) if (i, j) != (1, 1)]), bone=C(50, 48, 7))
_handset = S("M 14 18 C 18 10 26 6 32 10 L 42 28 C 43 33 38 36 34 39 C 38 50 48 60 59 64 C 62 60 65 55 70 56 L 88 66 C 92 72 88 80 80 84 C 50 94 4 48 14 18")
brand("skype", _handset, bone=A(52, 44, 18, -80, -10, w=6) | A(52, 44, 32, -80, -10, w=6))
brand("viber", size(_handset, .8, at=(50, 48)), bone=L((74, 14), (88, 6), w=5) | L((80, 28), (94, 26), w=5) | L((62, 8), (68, -0 + 4), w=5) | L((8, 66), (16, 78), w=5) | L((22, 80), (30, 90), w=5))
app("irc-chat", bubble() - T("#", 50, 41, 34))
app("chat", bubble(6, 8, 62, 42, 12, 20) - L((20, 24), (54, 24), w=4.6) - L((20, 35), (44, 35), w=4.6), bone=flip(bubble(12, 44, 50, 30, 10, 14), 53) )
_rocket = S("M 50 4 C 66 16 70 36 66 62 L 34 62 C 30 36 34 16 50 4") - C(50, 32, 8) | P((33, 40), (16, 62), (18, 74), (35, 62)) | P((67, 40), (84, 62), (82, 74), (65, 62))
brand("rocketchat", bubble() - size(rot(_rocket, 35, (50, 42)), .5, at=(50, 41)))
app("mumble", mic(38), bone=A(60, 30, 18, -45, 45, w=6) | A(60, 30, 32, -45, 45, w=6))
_horn = P((40, 28), (82, 8), (82, 72), (40, 54)) | R(10, 28, 32, 26, 8) | P((18, 50), (32, 50), (38, 84), (24, 84), r=2)
brand("teamspeak", _horn, bone=L((90, 40), (96, 40), w=6))
app("video-call", R(6, 22, 60, 52, 10) | P((69, 44), (94, 28), (94, 68), (69, 52), r=2), bone=person(36, 50, .5))
app("feed-reader", C(22, 76, 11) | A(14, 84, 40, -88, -2, w=11) | A(14, 84, 68, -88, -2, w=11))

# ---- sound and video --------------------------------------------------------
_reel = C(46, 46, 38) - C(46, 46, 5) - unary_union([C(46 + 21 * math.cos(math.radians(a)), 46 + 21 * math.sin(math.radians(a)), 9) for a in range(-90, 270, 72)])
brand("vlc", _reel | W("M 46 80 C 60 86 78 84 95 84", w=8))
app("video-player", R(8, 12, 84, 62, 9) - play(52, 43, 19) | L((8, 84), (92, 84), w=5), bone=C(38, 84, 6))
app("totem", clapper() - play(52, 60, 14))
app("celluloid", film() - R(22, 33, 56, 28, 2) | play(51, 47, 11))
app("mpv", O(50, 48, 42, 8) | play(53, 48, 19))
app("multimedia-player rhythmbox", (R(6, 30, 88, 50, 8) | A(50, 30, 24, 180, 360, w=6, ry=20)) - O(27, 56, 15, 4) - O(73, 56, 15, 4) - R(44, 40, 12, 7, 2) - R(44, 54, 12, 5, 2) - R(44, 64, 12, 5, 2))
brand("spotify", headset(), bone=unary_union([L((50 + d, 58 - h), (50 + d, 58 + h), w=5) for d, h in ((-14, 5), (-5, 13), (5, 8), (14, 15))]))
app("music-player", note())
app("lollypop", O(50, 34, 29, 7) | W("M 50 18 C 66 20 64 44 48 44 C 36 42 40 28 50 32", w=6) | L((50, 62), (50, 88), w=8))
app("cassette-player clementine strawberry", R(6, 18, 88, 60, 7) - R(22, 32, 56, 24, 12) - P((26, 78.5), (32, 65), (68, 65), (74, 78.5)) | O(35, 44, 8, 4) | O(65, 44, 8, 4))
app("audacity", unary_union([L((10 + 10 * i, 48 - h), (10 + 10 * i, 48 + h), w=6) for i, h in enumerate((6, 18, 32, 14))]) | unary_union([L((60 + 10 * i, 48 - h), (60 + 10 * i, 48 + h), w=6) for i, h in enumerate((14, 34, 20, 7))]), bone=L((50, 6), (50, 90), w=4), brand=True)
app("ardour", unary_union([L((x, 10), (x, 84), w=6) for x in (18, 39, 61, 82)]), bone=unary_union([R(x - 9, y, 18, 12, 3) for x, y in ((18, 54), (39, 24), (61, 42), (82, 18))]))
app("lmms", R(8, 14, 84, 68, 6) - unary_union([L((x, 40), (x, 84), w=3) for x in (25, 42, 58, 75)]) - unary_union([R(x - 5.5, 13, 11, 38, 2) for x in (25, 42, 75)]))
app("audio-mixer", unary_union([L((12, y), (88, y), w=6) for y in (20, 48, 76)]), bone=C(34, 20, 9.5) | C(66, 48, 9.5) | C(44, 76, 9.5))
_corner = L((8, 30), (8, 10), (30, 10), w=8)
_corners = unary_union([_corner, flip(_corner), size(_corner, 1, -1, at=(50, 48)), size(flip(_corner), 1, -1, at=(50, 48))])
brand("obs", _corners | C(50, 48, 22), bone=NONE)
app("kdenlive", film(8, 8, 84, 50), bone=size(rot(scissors(), 90, (50, 50)), .55, at=(50, 96)))
app("shotcut", film(8, 8, 84, 50) - bolt(50, 34, .5) | R(8, 66, 38, 16, 3) | R(52, 66, 40, 16, 3))
app("openshot", clapper() - star(50, 60, 17, 7))
brand("davinci-resolve", R(8, 8, 84, 76, 7) - R(15, 15, 70, 62, 3), bone=W("M 18 74 C 48 72 40 22 82 18", w=6) | C(36, 62, 6.5) | C(62, 28, 6.5))
app("handbrake", rot(R(42, 0, 16, 44, 8) | L((50, 40), (50, 76), w=8), -40, (50, 78)) | R(38, 68, 52, 18, 6) , bone=rot(R(46, -5, 8, 8, 3), -40, (50, 78)), brand=True)
brand("kodi", R(18, 8, 64, 38, 5) - R(24, 14, 52, 26, 2) | R(18, 56, 64, 20, 6) | R(8, 60, 16, 24, 6) | R(76, 60, 16, 24, 6))
_curtain = S("M 8 18 L 46 18 C 44 44 30 58 14 62 L 18 86 L 8 86")
brand("plex", R(5, 7, 90, 10, 4) | _curtain | flip(_curtain), bone=star(50, 68, 13, 5.5))
_bell = S("M 18 44 C 18 -4 82 -4 82 44 C 74 50 68 40 60 46 C 54 50 46 50 40 46 C 32 40 26 50 18 44")
brand("jellyfin", _bell | unary_union([W(f"M {x} 54 C {x - 8} 64 {x + 8} 74 {x} 86", w=5.5) for x in (30, 43, 57, 70)]))
app("cheese camera-web", O(50, 38, 33, 8) | C(50, 38, 14) | R(26, 76, 48, 9, 4.5), bone=C(44, 32, 3.6))
app("sound-recorder", mic(), bone=C(84, 16, 7))
app("podcast", mic(), bone=A(50, 34, 38, -38, 38, w=6) | A(50, 34, 38, 142, 218, w=6))
app("radio", R(6, 32, 88, 50, 8) - O(30, 57, 17, 4.5) - R(56, 44, 28, 8, 2) - C(63, 66, 4.5) - C(78, 66, 4.5) | L((18, 32), (78, 8), w=6))
app("disc-burner", C(50, 48, 41) - C(50, 48, 7) - A(50, 48, 28, 200, 250, w=5) - A(50, 48, 28, 20, 70, w=5), bone=flame(74, 66, .42))
app("youtube", R(16, 26, 68, 48, 7) - R(23, 33, 40, 34, 4) - C(73, 41, 4) - C(73, 54, 4) | L((50, 26), (34, 6), w=5) | L((50, 26), (66, 6), w=5) | R(24, 76, 12, 8, 2) | R(64, 76, 12, 8, 2), bone=play(43, 50, 9), brand=True)
app("subtitles", R(8, 16, 84, 62, 9) - L((20, 52), (46, 52), w=6) - L((58, 52), (80, 52), w=6) - L((20, 65), (32, 65), w=6) - L((44, 65), (80, 65), w=6))
app("equalizer easyeffects", unary_union([R(9 + 15 * i, 84 - 10 * j, 11, 7, 1.5) for i, n in enumerate((3, 6, 8, 5, 7, 4)) for j in range(1, n + 1)]))

# ---- pictures ------------------------------------------------------------------
_palette = S("M 50 10 C 78 10 94 28 92 48 C 90 66 72 60 64 64 C 56 70 68 82 54 86 C 26 88 8 70 8 48 C 8 26 26 10 50 10")
app("gimp", _palette - C(28, 48, 7) - C(38, 28, 7) - C(60, 25, 7) - C(77, 41, 6), brand=True)
_nib = S("M 50 92 C 44 74 26 60 26 42 L 38 12 L 62 12 L 74 42 C 74 60 56 74 50 92")
brand("inkscape", _nib - C(50, 46, 7) - L((50, 50), (50, 94), w=3.6) | R(33, 2, 34, 6, 2))
brand("krita", R(6, 24, 76, 58, 7) - R(14, 32, 60, 42, 2) | W("M 22 64 C 30 40 38 72 48 54", w=5.5), bone=pencil(70, 36, .74, 40))
_jar = P((24, 8), (72, 8), (66, 58), (32, 58), r=2) - P((33, 16), (62.5, 16), (58.5, 50), (39, 50), r=1) | W("M 70 16 C 88 14 86 44 68 46", w=6)
brand("blender", _jar | P((28, 62), (70, 62), (76, 88), (22, 88), r=3) - C(49, 75, 5.5), bone=rot(L((40, 44), (58, 44), w=5), 0) | L((42, 28), (52, 32), w=4))
app("darktable aperture", C(50, 48, 41) - unary_union([rot(L((37, 25.5), (93, 25.5), w=4.4), i * 60, (50, 48)) for i in range(6)]) - Polygon(arc_points(50, 48, 19, 0, 360))  , brand=True)
app("rawtherapee", film(8, 10, 84, 74) - R(20, 28, 60, 38, 2) | P((24, 62), (40, 42), (50, 53), (58, 44), (74, 62)) | C(66, 36, 4.5))
_camera = (R(6, 24, 88, 58, 9) | P((32, 26), (38, 12), (62, 12), (68, 26), r=2)) - O(50, 53, 22, 5)
app("camera digikam", _camera - C(81, 36, 4), bone=C(50, 53, 9))
app("photo-manager shotwell", rot(R(14, 10, 60, 60, 4), -10, (44, 40)) - grow(rot(R(28, 22, 62, 62, 4), 6, (59, 53)), 3) | rot(R(28, 22, 62, 62, 4) - R(35, 29, 48, 38, 1.5) | P((35, 67), (50, 46), (60, 57), (67, 50), (83, 67)), 6, (59, 53)))
app("image-viewer", photo(), bone=C(66, 35, 6.5))
_roller = R(10, 8, 66, 26, 5) | W("M 76 20 L 90 20 L 90 44 L 48 48 L 48 60", w=6) | R(40, 58, 16, 30, 5)
app("paint", _roller)
brand("figma", W("M 18 76 C 18 30 82 30 82 76", w=6) | L((14, 26), (86, 26), w=5), bone=R(42, 18, 16, 16, 2.5) | C(14, 26, 6.5) | C(86, 26, 6.5) | R(10, 70, 15, 15, 2.5) | R(75, 70, 15, 15, 2.5))
app("easel canva", R(16, 14, 68, 48, 4) - W("M 28 48 C 40 20 52 56 72 28", w=6) | L((50, 4), (50, 14), w=7) | L((34, 62), (22, 88), w=7) | L((66, 62), (78, 88), w=7) | L((50, 62), (50, 78), w=6), brand=True)
app("freecad", R(8, 62, 84, 20, 3) | R(8, 14, 22, 50, 3) | L((30, 62), (52, 40), w=5) - C(19, 28, 5) - C(76, 72, 4.5) - C(55, 72, 4.5), bone=O(72, 32, 18, 6) | C(72, 32, 3))
app("kicad", L((8, 30), (36, 30), (54, 48), (78, 48), w=6) | L((8, 66), (40, 66), (54, 80), (78, 80), w=6) | L((40, 10), (60, 10), (74, 22), (78, 22), w=6) | L((8, 48), (28, 48), w=6) | L((8, 10), (28, 10), w=6), bone=unary_union([O(x, y, 9, 4.5) for x, y in ((84, 48), (84, 80), (84, 22), (34, 48), (34, 10))]))
app("openscad", unary_union(cube()) - C(50, 48, 15), bone=C(50, 48, 11))
app("scribus", R(10, 8, 80, 78, 5) - R(18, 16, 64, 16, 1.5) - R(18, 39, 28, 39, 1.5) - L((55, 43), (80, 43), w=4.4) - L((55, 54), (80, 54), w=4.4) - L((55, 65), (80, 65), w=4.4) - L((55, 76), (70, 76), w=4.4))
app("scanner simple-scan", R(6, 52, 88, 32, 7) - L((18, 68), (60, 68), w=5) - C(80, 68, 4) | rot(R(8, 40, 86, 8, 3), -16, (8, 44)), bone=NONE)
app("fonts", T("Aa", 50, 46, 60))
app("color-picker", rot(R(42, 34, 16, 42, 3) - R(46.5, 42, 7, 34, 1) | R(32, 26, 36, 9, 3) | R(40, 0, 20, 28, 9) | P((44, 76), (56, 76), (50, 88)), 42, (50, 46)), bone=drop(18, 84, 6))
app("screenshot", _corners | size(_camera, .58, at=(50, 47)))
brand("flameshot", _corners, bone=flame(50, 48, .62))
app("screen-recorder peek", monitor(), bone=C(50, 39.5, 12))
app("drawing", photo() - P((16, 72), (38, 44), (52, 60), (63, 49), (84, 72)), bone=pencil(52, 46, .62, 42))

# ---- office ---------------------------------------------------------------------
app("libreoffice-startcenter", page(30, 4, 56, 66, 18), deep=NONE, brand=True)
APPS["libreoffice-startcenter"]["red"] |= R(14, 20, 56, 66, 5) - grow(R(30, 4, 56, 66, 4), 3.4)
app("libreoffice-writer", page() - unary_union([L((30, y), (n, y), w=5) for y, n in ((36, 68), (48, 68), (60, 68), (72, 54))]))
app("libreoffice-calc", page() - (R(28, 34, 44, 42, 2) - unary_union([R(31 + 13.4 * i, 37 + 9.4 * j, 11, 7) for i in range(3) for j in range(4)])))
app("libreoffice-impress", (R(8, 8, 84, 8, 3) | R(13, 16, 74, 46, 3) | L((50, 60), (30, 88), w=6) | L((50, 60), (70, 88), w=6)) - bars([12, 22, 32], 28, 11, 6, 55))
app("libreoffice-draw", R(8, 42, 42, 42, 4) | P((66, 42), (94, 86), (38, 86), r=2) - grow(R(8, 42, 42, 42, 4), 3), bone=C(56, 26, 20))
app("libreoffice-base", cylinder())
app("libreoffice-math", L((6, 52), (18, 46), (32, 80), (46, 12), (94, 12), w=8), bone=T("x", 68, 53, 46))
app("office-suite onlyoffice", R(12, 8, 24, 78, 4) - O(24, 70, 7, 3) - R(18, 18, 12, 24, 1.5) | R(39, 8, 24, 78, 4) - O(51, 70, 7, 3) - R(45, 18, 12, 24, 1.5) | rot(R(66, 8, 22, 78, 4) - O(77, 70, 7, 3) - R(71, 18, 12, 24, 1.5), -6, (77, 86)))
app("document-viewer", page() - T("PDF", 50, 55, 25))
app("calibre", R(10, 14, 18, 66, 2) - R(14, 24, 10, 5) | R(31, 22, 15, 58, 2) - R(35, 62, 7, 8) | R(49, 10, 18, 70, 2) - R(53, 20, 10, 5) - R(53, 29, 10, 5) | rot(R(71, 18, 16, 62, 2), -10, (88, 80)) | R(5, 82, 90, 6, 2))
app("ebook-reader", book() - W("M 18 30 C 26 28 34 30 40 34", w=4) - W("M 18 44 C 26 42 34 44 40 48", w=4) - flip(W("M 18 30 C 26 28 34 30 40 34", w=4) | W("M 18 44 C 26 42 34 44 40 48", w=4)))
app("xournalpp", R(10, 12, 66, 74, 5) - W("M 20 40 C 30 20 34 60 44 40 C 50 30 54 44 62 38", w=5) - L((20, 72), (44, 72), w=4), bone=pencil(74, 54, .72, 35))
app("zotero references", R(16, 34, 68, 50, 5) - L((28, 50), (72, 50), w=5) - L((28, 64), (56, 64), w=5) | R(20, 22, 60, 7, 2.5) | R(25, 11, 50, 7, 2.5), brand=True)
app("joplin notebook", R(18, 6, 66, 80, 7) - L((33, 4), (33, 88), w=3.6), bone=P((58, 3), (72, 3), (72, 40), (65, 32), (58, 40)))
brand("obsidian", S("M 50 4 C 66 24 74 48 70 66 L 58 72 L 62 90 L 38 90 L 42 72 L 30 66 C 26 48 34 24 50 4") - L((50, 14), (45, 32), (54, 46), (48, 66), w=3) - L((45, 32), (36, 46), w=3) - L((54, 46), (65, 52), w=3))
brand("notion", page() - size(_bulb, .5, at=(50, 58)))
app("todo", R(10, 10, 80, 76, 9) - L((24, 31), (30, 37), (40, 24), w=5.5) - L((24, 56), (30, 62), (40, 49), w=5.5) - L((51, 31), (76, 31), w=6) - L((51, 56), (76, 56), w=6) - L((24, 75), (76, 75), w=4))
app("calendar", calendar() | unary_union([R(25 + 14 * i, 43 + 15 * j, 9, 9, 2) for i in range(4) for j in range(2) if (i, j) != (2, 1)]), bone=R(51, 56, 13, 13, 3))
app("contacts", R(12, 8, 72, 78, 8) - size(person(48, 48), .9, at=(48, 48)) | unary_union([R(87, y, 7, 17, 2) for y in (14, 37, 60)]))
app("calculator", R(16, 6, 68, 80, 8) - R(25, 15, 50, 16, 2.5) - unary_union([R(25 + 17.6 * i, 39 + 13.6 * j, 14, 9.6, 2) for i in range(3) for j in range(3) if (i, j) != (2, 2)]) - R(60.2, 66.2, 14, 9.6, 2), bone=R(60.2, 66.2, 14, 9.6, 2))
app("clocks", O(50, 48, 41, 8), bone=L((50, 24), (50, 48), (66, 58), w=7))
app("alarm", O(50, 52, 34, 7) | L((22, 80), (14, 88), w=7) | L((78, 80), (86, 88), w=7) | A(24, 20, 13, 135, 315, w=9) | A(76, 20, 13, 225, 405, w=9), bone=L((50, 34), (50, 52), (62, 58), w=6))
_sun = C(34, 32, 15) | unary_union([rot(L((34, 7), (34, 11), w=5), i * 45, (34, 32)) for i in range(8)])
app("weather", cloud(8, 14, .92), bone=_sun - grow(cloud(8, 14, .92), 4))
_pin = S("M 50 88 C 40 68 20 54 20 34 C 20 16 34 6 50 6 C 66 6 80 16 80 34 C 80 54 60 68 50 88")
app("maps", _pin - C(50, 35, 12))
app("dictionary", R(16, 6, 68, 80, 6) - L((16, 74), (86, 74), w=4) - T("A", 38, 34, 24) - T("Z", 63, 50, 24))
app("anki flashcards", rot(R(12, 18, 50, 64, 6), -12, (37, 50)) - grow(rot(R(34, 12, 52, 68, 6), 8, (60, 46)), 3.4) | rot(R(34, 12, 52, 68, 6), 8, (60, 46)), bone=star(60, 46, 17, 7), brand=True)
app("finance gnucash", O(50, 48, 41, 6) | T("$", 50, 48, 48))
app("mindmap", L((50, 48), (18, 20), w=5) | L((50, 48), (82, 20), w=5) | L((50, 48), (18, 76), w=5) | L((50, 48), (82, 76), w=5) | C(18, 20, 12) | C(82, 20, 12) | C(18, 76, 12) | C(82, 76, 12), bone=C(50, 48, 14))
app("diagram drawio", R(32, 8, 36, 22, 4) | R(6, 62, 36, 22, 4) | R(58, 62, 36, 22, 4) | L((50, 30), (50, 46), w=5) | L((24, 62), (24, 46), (76, 46), (76, 62), w=5), brand=True)
app("tasks-planner", R(6, 10, 88, 74, 8) - R(14, 18, 20, 56, 3) - R(40, 18, 20, 38, 3) - R(66, 18, 20, 48, 3), bone=R(17, 22, 14, 11, 2) | R(43, 22, 14, 11, 2) | R(69, 22, 14, 11, 2) | R(17, 37, 14, 11, 2))

# ---- system -------------------------------------------------------------------
_cabinet = R(16, 6, 68, 80, 6) - L((14, 46), (86, 46), w=4.4) - R(38, 22, 24, 7, 3) - R(38, 61, 24, 7, 3)
app("system-file-manager", S("M 8 20 C 8 14 11 12 16 12 L 38 12 L 47 23 L 84 23 C 89 23 92 26 92 31 L 92 76 C 92 81 89 84 84 84 L 16 84 C 11 84 8 81 8 76") - L((8, 38), (92, 38), w=4.6), bone=R(39, 52, 22, 8, 4))
app("preferences-system", gear(50, 48, 43))
app("system-software-install", S("M 16 30 L 84 30 L 90 86 L 10 86") | A(50, 32, 17, 180, 360, w=7, ry=25), bone=arrow(50, 58, 28, turn=180, w=8, head=11))
app("package-manager", box3())
app("system-software-update", A(50, 48, 32, 200, 335, w=9) | A(50, 48, 32, 20, 155, w=9) | P((94, 26), (90, 50), (68, 40)) | P((6, 70), (10, 46), (32, 56)))
app("system-monitor", R(6, 14, 88, 68, 9) - L((4, 50), (28, 50), (38, 26), (52, 70), (62, 42), (68, 50), (96, 50), w=6.5))
app("htop task-list", unary_union([R(8, y, n, 13, 3) for y, n in ((10, 62), (30, 34), (50, 78), (70, 48))]), bone=unary_union([R(8 + n + 4, y, 6, 13, 2) for y, n in ((10, 62), (30, 34), (70, 48))]))
app("disk-utility", disk(), bone=C(77, 67, 3))
app("baobab", pie(48, 50, 40, -90, 160) - C(48, 50, 12) | move(pie(50, 48, 40, 165, 265) - C(50, 48, 12), -2, -3), bone=NONE)
app("gparted", R(6, 22, 88, 52, 8) - R(13, 29, 74, 38, 3) | R(17, 33, 28, 30, 2) | R(65, 33, 18, 30, 2), bone=R(49, 33, 12, 30, 2))
app("logs", page() - unary_union([L((29, y), (32, y), w=5) | L((42, y), (n, y), w=5) for y, n in ((34, 70), (48, 60), (62, 70), (75, 54))]))
app("passwords seahorse", key())
brand("keepassxc", O(36, 30, 24, 7) | rot(L((36, 54), (36, 84), w=8) | L((36, 82), (47, 82), w=6) | L((36, 70), (46, 70), w=6), 18, (36, 50)) | rot(L((52, 50), (52, 86), w=8) | L((52, 84), (63, 84), w=6) | L((52, 72), (62, 72), w=6), -38, (46, 46)))
_safe = R(8, 8, 84, 72, 7) - R(16, 16, 68, 56, 3) | O(52, 44, 21, 6) | L((52, 30), (52, 58), w=5) | L((38, 44), (66, 44), w=5) | R(16, 78, 14, 9, 2) | R(70, 78, 14, 9, 2)
brand("bitwarden", _safe)
brand("1password", lock() - C(50, 58, 7) - P((46, 60), (54, 60), (57, 76), (43, 76)))
app("timeshift", A(52, 48, 36, -140, 160, w=8) | P((10, 14), (14, 42), (38, 30)), bone=L((52, 28), (52, 50), (66, 58), w=6.5))
app("backup", R(8, 58, 84, 26, 6) - C(77, 71, 4.4) - L((20, 71), (48, 71), w=5), bone=arrow(50, 29, 42, turn=180, w=10, head=16))
_jig = R(12, 30, 54, 54, 4) | C(39, 24, 11) | C(72, 57, 11)
app("extensions", (_jig - C(39, 84, 9.5) - C(12, 57, 9.5)))
app("tweaks", (R(8, 10, 84, 34, 17) - R(15, 17, 70, 20, 10)) | R(8, 52, 84, 34, 17), bone=C(26, 27, 10) | C(74, 69, 11))
app("printer", R(6, 34, 88, 36, 7) - C(82, 45, 3.6) - R(24, 53, 52, 20) | R(26, 8, 48, 21, 3) | R(29, 57, 42, 29, 2) - L((37, 67), (63, 67), w=4) - L((37, 76), (55, 76), w=4))
app("bluetooth", R(38, 42, 24, 44, 11) - C(50, 56, 4.5), bone=A(50, 44, 22, 215, 325, w=7) | A(50, 44, 37, 215, 325, w=7))
app("network-wired", R(36, 8, 28, 22, 4) | L((50, 30), (50, 60), w=6) | L((20, 62), (20, 46), (80, 46), (80, 62), w=6) | R(6, 60, 28, 22, 4) | R(36, 60, 28, 22, 4) | R(66, 60, 28, 22, 4))
app("network-wireless", C(50, 78, 9) | A(50, 78, 26, 225, 315, w=9) | A(50, 78, 44, 225, 315, w=9) | A(50, 78, 62, 225, 315, w=9))
app("firewall", R(8, 30, 84, 54, 3) - unary_union([L((6, y), (94, y), w=3.4) for y in (48, 66)]) - unary_union([L((x, y), (x, y + 18), w=3.4) for x, y in ((36, 30), (64, 30), (22, 48), (50, 48), (78, 48), (36, 66), (64, 66))]), bone=flame(50, 17, .28))
app("users", person(36, 50, 1.0) | (person(72, 54, .74) - grow(person(36, 50, 1.0), 4)))
app("help-browser", O(50, 48, 41, 24) - unary_union([rot(R(44, 4, 12, 24), a, (50, 48)) for a in (45, 135, 225, 315)]), bone=unary_union([rot(R(46, 7.4, 8, 22.8), a, (50, 48)) for a in (45, 135, 225, 315)]))
app("about info", C(50, 48, 41) - C(50, 27, 6) - L((50, 44), (50, 71), w=11))
app("characters", L((14, 80), (34, 80), (34, 74), w=8) | L((86, 80), (66, 80), (66, 74), w=8) | A(50, 42, 31, 122, 418, w=9))
app("archive-manager", R(16, 6, 68, 80, 6) - unary_union([R(43 + 7 * (i % 2), 4 + 8 * i, 7, 7) for i in range(6)]), bone=R(43, 56, 14, 20, 3) - R(47, 65, 6, 7, 1.5))
app("usb-creator", usb(), bone=arrow(50, 60, 26, turn=180, w=7, head=10))
app("balena-etcher", usb() - flame(50, 59, .4), brand=True)
app("raspberry-pi-imager", R(26, 8, 48, 78, 5) - P((25, 7), (44, 7), (25, 26)) - unary_union([R(47 + 8 * i, 14, 4.6, 14) for i in range(3)]) , bone=arrow(50, 56, 28, turn=180, w=8, head=11), brand=True)
app("filezilla", R(8, 60, 84, 24, 6) - C(77, 72, 4) - L((20, 72), (50, 72), w=5) | arrow(32, 31, 46, w=9), bone=arrow(68, 31, 46, w=9, turn=180), brand=True)
_stick = L((22, 18), (22, 74), w=7) | L((50, 18), (50, 74), w=7) | L((78, 18), (78, 46), (22, 46), w=7)
brand("transmission", _stick | C(22, 80, 7) | C(50, 80, 7) | C(78, 14, 7) | C(22, 14, 7), bone=C(50, 16, 12))
brand("qbittorrent", rot(A(50, 52, 28, 0, 180, w=18, flat=True) | R(13, 28, 18, 25) | R(69, 28, 18, 25), 0), bone=R(13, 10, 18, 14, 1.5) | R(69, 10, 18, 14, 1.5))
brand("deluge", cloud(0, -18, .95), bone=drop(30, 78, 6.5) | drop(50, 84, 6.5) | drop(70, 78, 6.5))
_folder = S("M 4 10 L 20 10 L 25 16 L 48 16 L 48 46 L 4 46")
app("syncthing", _folder | move(_folder, 48, 40), bone=W("M 60 16 C 78 14 82 26 80 34", w=6) | P((71, 32), (89, 32), (80, 44)) | W("M 40 82 C 22 84 18 72 20 64", w=6) | P((11, 66), (29, 66), (20, 54)), brand=True)
app("cloud-storage", cloud(0, -6), bone=NONE)
APPS["cloud-storage"]["red"] -= arrow(50, 48, 30, w=8, head=12)
brand("nextcloud", cloud(0, -14, .95) , bone=L((50, 66), (50, 80), w=5) | L((14, 82), (86, 82), w=5) | C(14, 82, 6) | C(50, 82, 6) | C(86, 82, 6))
brand("dropbox", P((18, 44), (82, 44), (76, 86), (24, 86), r=2) | P((18, 40), (46, 40), (30, 22), (4, 26)) | P((82, 40), (54, 40), (70, 22), (96, 26)), bone=drop(50, 25, 8))
app("google-drive", R(10, 28, 80, 56, 7) - C(76, 72, 4.4) - L((22, 72), (50, 72), w=5) - cloud(0, -3, .5) , brand=True)
APPS["google-drive"]["red"] = cloud(0, -14, .92) | R(12, 66, 76, 20, 6) - C(76, 76, 3.8) - L((24, 76), (48, 76), w=4.4)
app("remote-desktop", monitor(), bone=L((44, 26), (31, 39), (44, 52), w=6) | L((56, 26), (69, 39), (56, 52), w=6))
brand("anydesk", R(6, 38, 88, 11, 3) | L((16, 46), (16, 86), w=8, flat=True) | R(60, 46, 28, 40, 3) - L((68, 58), (80, 58), w=4) - L((68, 73), (80, 73), w=4) | R(20, 8, 38, 24, 3) - R(25, 13, 28, 14, 1) | R(35, 31, 8, 8))
_bino = S("M 14 30 L 26 10 L 40 10 L 44 30 L 44 60 L 8 60 C 8 48 10 38 14 30") | C(26, 64, 20) 
brand("teamviewer", (_bino - C(26, 64, 10)) | flip(_bino - C(26, 64, 10)) | R(40, 28, 20, 18))
app("vnc-viewer", monitor() | W("M 24 40 C 36 24 64 24 76 40 C 64 56 36 56 24 40", w=5) | C(50, 40, 6.5))
_tunnel = R(6, 10, 88, 74, 6) - (C(50, 52, 28) | R(22, 52, 56, 34)) 
app("vpn", _tunnel, bone=P((46, 56), (54, 56), (68, 84), (32, 84)) - L((50, 62), (50, 68), w=3) - L((50, 74), (50, 81), w=4))
app("network-analyzer wireshark", W("M 4 60 C 18 60 20 60 22 60", w=5) | O(56, 40, 32, 7) | L((80, 63), (94, 78), w=12) | W("M 4 40 L 26 40", w=5), bone=L((34, 42), (44, 42), (50, 26), (58, 56), (64, 42), (77, 42), w=5), brand=True)
app("bleachbit cleaner", rot(L((50, 2), (50, 44), w=8) | R(34, 42, 32, 12, 3) | P((33, 57), (67, 57), (76, 88), (24, 88), r=1) - L((42, 68), (40, 90), w=3) - L((50, 68), (50, 90), w=3) - L((58, 68), (60, 90), w=3), 28, (50, 46)))
app("startup-applications", rot(_rocket, 35, (50, 44)), bone=rot(size(flame(50, 78, .26), 1, -1, at=(50, 78)), 35, (50, 44)))
app("keyboard", R(4, 24, 92, 54, 7) - unary_union([R(12 + 11.2 * i, 32 + 12 * j, 7.6, 7.6, 1.5) for i in range(7) for j in range(2)]) - R(28, 58, 44, 8, 2) - R(12, 57, 10, 8, 1.5) - R(78, 57, 10, 8, 1.5))
app("mouse", R(26, 6, 48, 80, 24) - L((50, 4), (50, 40), w=4) - L((24, 42), (76, 42), w=4), bone=R(45.5, 18, 9, 16, 4.5))
app("display", monitor())
_speaker = P((8, 36), (24, 36), (46, 14), (46, 82), (24, 60), (8, 60), r=2)
app("sound", _speaker | A(46, 48, 20, -45, 45, w=7) | A(46, 48, 34, -45, 45, w=7) | A(46, 48, 48, -40, 40, w=7))
app("accessibility", C(50, 48, 42) - C(50, 24, 6) - L((26, 38), (74, 38), w=6) - L((50, 38), (50, 54), w=9) - L((49, 54), (39, 76), w=6) - L((51, 54), (61, 76), w=6))
app("language", L((18, 8), (18, 88), w=7) | S("M 22 12 C 40 4 56 24 88 12 L 88 56 C 56 68 40 46 22 56") - T("A", 44, 34, 24) - L((62, 26), (78, 26), w=4) - L((62, 38), (78, 38), w=4))
app("wallpaper", monitor() | P((16, 61), (34, 38), (46, 50), (58, 34), (84, 61)), bone=C(34, 28, 4.5))
app("power battery", R(6, 26, 80, 44, 8) - R(13, 33, 66, 30, 3) | R(88, 38, 7, 20, 2.5) | R(18, 38, 36, 20, 2), bone=bolt(66, 48, .4))
app("shutdown", A(50, 50, 33, -55, 235, w=10) | L((50, 8), (50, 44), w=10))
app("notifications", S("M 50 8 C 72 8 78 26 78 44 C 78 60 84 66 90 72 L 10 72 C 16 66 22 60 22 44 C 22 26 28 8 50 8") | L((50, 4), (50, 10), w=7), bone=S("M 38 77 L 62 77 C 60 90 40 90 38 77"))
app("search", magnifier())
app("privacy", W("M 6 48 C 22 20 78 20 94 48 C 78 76 22 76 6 48", w=8) | C(50, 48, 14))
app("security", S("M 50 4 C 62 12 76 16 88 16 C 90 48 78 76 50 90 C 22 76 10 48 12 16 C 24 16 38 12 50 4") - L((30, 46), (45, 62), (71, 30), w=9))
app("kdeconnect", R(6, 26, 58, 40, 5) - R(13, 33, 44, 26, 1.5) | R(2, 69, 62, 9, 4), bone=R(68, 18, 26, 64, 6) - R(72.5, 27, 17, 43, 1))
app("fingerprint", unary_union([A(50, 52, r, 180, 360, w=5.4) for r in (40, 28, 16)]) | L((10, 52), (10, 62), w=5.4) | L((90, 52), (90, 66), w=5.4) | L((22, 52), (22, 74), w=5.4) | L((78, 52), (78, 78), w=5.4) | L((34, 52), (34, 82), w=5.4) | L((66, 52), (66, 84), w=5.4) | L((50, 50), (50, 88), w=5.4))
app("run-command", R(6, 26, 88, 40, 9) - L((20, 38), (30, 46), (20, 54), w=5.5) - L((40, 56), (62, 56), w=5.5))
app("application-default-icon", R(12, 10, 32, 32, 7) | R(12, 52, 32, 32, 7) | R(56, 52, 32, 32, 7), bone=drop(72, 29, 13))

# ---- games ---------------------------------------------------------------------
app("applications-games", gamepad())
brand("steam", gamepad(), bone=NONE)
APPS["steam"]["red"] = move(size(gamepad(), .92, at=(50, 50)), 0, 8)
APPS["steam"]["bone"] = unary_union([W(f"M {x} 22 C {x - 7} 16 {x + 7} 10 {x} 4", w=5) for x in (32, 50, 68)])
app("lutris arcade", R(28, 66, 60, 20, 6) | L((52, 66), (40, 26), w=8), bone=C(38, 22, 14), brand=True)
APPS["lutris"]["red"] = R(12, 64, 76, 22, 7) - C(72, 75, 5) | L((46, 64), (40, 28), w=8)
_sword = P((50, 0), (56, 10), (56, 60), (44, 60), (44, 10)) | R(31, 60, 38, 8, 3) | R(46, 68, 8, 14) | C(50, 86, 6)
brand("heroic", rot(_sword, 42, (50, 46)) | (rot(_sword, -42, (50, 46)) - grow(rot(_sword, 42, (50, 46)), 3)))
_pick = A(50, 78, 62, 232, 308, w=13) | L((50, 18), (50, 88), w=9)
brand("minecraft", rot(_pick, 42, (50, 50)))
app("retroarch", P((22, 4), (78, 4), (78, 40), (90, 54), (90, 88), (10, 88), (10, 54), (22, 40), r=3) - R(30, 12, 40, 28, 2) - L((34, 70), (34, 56), w=4.6) - C(34, 55, 5) - C(56, 62, 4.6) - C(70, 62, 4.6), bone=P((50, 17), (59, 33), (41, 33)), brand=True)
app("wine bottles", bottle() - R(34, 54, 32, 22, 2), bone=R(41, 2, 18, 8, 2), brand=True)
_pawn = C(50, 24, 16) | R(34, 38, 32, 7, 3.5) | P((42, 44), (58, 44), (66, 72), (34, 72)) | R(24, 74, 52, 12, 4)
app("chess", _pawn)
app("mines", C(48, 52, 27) | unary_union([rot(L((48, 14), (48, 24), w=7), i * 45, (48, 52)) for i in range(8)]), bone=C(39, 43, 6))
_heart = S("M 50 80 C 20 58 10 44 12 30 C 14 12 40 10 50 28 C 60 10 86 12 88 30 C 90 44 80 58 50 80")
app("solitaire", rot(R(8, 16, 46, 64, 6), -12, (31, 48)) - grow(rot(R(38, 12, 50, 70, 6), 8, (63, 47)), 3.4) | rot(R(38, 12, 50, 70, 6) - size(move(_heart, 13, 1), .3, at=(63, 47)), 8, (63, 47)))
app("sudoku", R(8, 6, 84, 80, 6) - unary_union([R(14 + 25.4 * i, 12 + 24 * j, 21.4, 20, 1.5) for i in range(3) for j in range(3)]) | T("5", 24.7, 22, 14) | T("3", 75.5, 46, 14) | T("7", 50, 70, 14))
app("mahjongg", R(20, 6, 60, 74, 7) - C(38, 26, 6) - C(62, 26, 6) - C(50, 43, 6) - C(38, 60, 6) - C(62, 60, 6) | L((22, 85), (78, 85), w=5))
app("puzzle-blocks quadrapassel", unary_union([R(*q, 24, 24, 4) for q in ((12, 34), (38, 34), (38, 60), (64, 60))]), bone=R(64, 8, 24, 24, 4))

# ---- extra bits that desktops ask for ----------------------------------------
app("java", W("M 50 84 C 48 60 50 44 58 32", w=8) | S("M 58 30 C 44 10 26 12 14 28 C 32 24 44 26 58 30") | S("M 58 30 C 40 30 28 42 28 58 C 38 44 46 38 58 30") | S("M 58 30 C 66 10 82 8 94 20 C 80 20 70 24 58 30") | S("M 58 30 C 74 30 86 42 86 58 C 76 44 70 38 58 30"), bone=W("M 10 86 C 30 74 70 74 90 86", w=6), brand=True)
app("home-automation", P((50, 6), (94, 44), (84, 44), (84, 86), (16, 86), (16, 44), (6, 44), r=2) - bolt(50, 58, .55))
app("education", P((50, 14), (96, 36), (50, 58), (4, 36), r=1) | S("M 24 50 L 50 63 L 76 50 L 76 70 C 64 82 36 82 24 70"), bone=L((88, 40), (88, 68), w=4.4) | C(88, 72, 5))
app("stocks", bars([20, 34, 28, 48], 12, 14, 7), bone=L((12, 46), (36, 28), (54, 38), (88, 8), w=6))
app("shopping", L((4, 14), (20, 14), (32, 62), (82, 62), w=7) | P((25, 24), (92, 24), (84, 54), (32, 54), r=2) | C(40, 78, 8) | C(74, 78, 8))
app("tv-streaming netflix", R(8, 16, 84, 54, 7) - R(15, 23, 70, 40, 2) | R(28, 76, 44, 8, 4) | P((40, 31), (64, 43), (40, 55), r=2), brand=True)
app("medical", R(8, 10, 84, 74, 12) - R(42, 24, 16, 46, 2) - R(27, 39, 46, 16, 2))
app("telescope stellarium", rot(R(12, 30, 40, 22, 4) | R(54, 27, 30, 28, 4), -24, (50, 40)) | L((50, 50), (34, 88), w=6) | L((50, 50), (66, 88), w=6), bone=star(20, 16, 9, 3, 4) | star(88, 70, 7, 2.4, 4))
app("plugin-manager", R(28, 34, 44, 32, 8) | L((39, 10), (39, 34), w=9) | L((61, 10), (61, 34), w=9) | W("M 50 64 C 50 84 74 76 74 90", w=7))
app("crash-reporter", C(50, 56, 25) | A(50, 30, 13, 180, 360, w=8, ry=12) | unary_union([L((50 + s * 22, y), (50 + s * 42, y + d), w=6) for s in (-1, 1) for y, d in ((44, -10), (58, 0), (70, 12))]) - L((50, 34), (50, 82), w=4))
app("clipboard", R(14, 12, 72, 74, 7) - R(23, 24, 54, 54, 2) | R(34, 5, 32, 15, 5) | L((34, 38), (66, 38), w=5) | L((34, 51), (66, 51), w=5) | L((34, 64), (52, 64), w=5))
app("applications-development", code(50, 48, 1.12, w=9))
app("social", bubble(6, 10, 58, 40, 12, 18) - size(_heart, .28, at=(35, 30)), bone=person(74, 62, .62))
app("download-manager", O(50, 48, 42, 7) | arrow(50, 47, 40, turn=180, w=9, head=14))
app("wallet", R(8, 22, 84, 60, 9) - R(60, 42, 34, 20, 8) | P((18, 18), (72, 5), (76, 18)), bone=C(74, 52, 5.5))
app("dj", vinyl(42, 50, 38) | C(42, 50, 6), bone=L((84, 10), (84, 44), (62, 64), w=6) | C(84, 11, 7))
SERPENT = W("M 10 82 C 34 90 46 78 30 66 C 10 52 24 34 48 44 C 74 54 88 36 66 24", w=11) | E(58, 20, 13, 9)
app("python", SERPENT, bone=L((44, 17), (30, 12), w=3) | C(60, 18, 2.4), brand=True)

# these stand for other people's apps too, so --keep-logos leaves them out
for _name in "chat social code-editor cloud-storage shopping passwords wallet vpn cassette-player download-manager".split():
    APPS[_name]["brand"] = True
