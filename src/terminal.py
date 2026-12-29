"""The terminal colours. Writes every format into ../terminal. Run: python terminal.py
With --check it only checks that the colours can be read and told apart. Needs nothing but Python."""
import json
import sys
from itertools import combinations
from math import dist
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "terminal"
NAME = "Bloodicons"

BACK, TEXT = "#0a0a0a", "#e8e3dc"
CURSOR, CURSOR_TEXT = "#f0304c", "#0a0a0a"
PICK, PICK_TEXT = "#6b1626", "#f4f2ee"  # selected text
# black, red, green, yellow, blue, magenta, cyan, white
NORMAL = ["#1d1819", "#e5334c", "#8fbf86", "#e3b468", "#6b95cc", "#c67fae", "#78bdb2", "#cbc4bb"]
BRIGHT = ["#847a78", "#f7566c", "#addca5", "#f5d28f", "#99bcea", "#e6abd0", "#a2ded3", "#f4f2ee"]
ANSI = NORMAL + BRIGHT
NAMES = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]

# Made-up ids, so that the installer finds its own profile again.
PROFILE = "b100d1c0-0a0a-4a0a-8a0a-dc1f3af4f2ee"


def rgb(color):
    return [int(color[i:i + 2], 16) for i in (1, 3, 5)]


def plain(color):
    return color[1:]


def comma(color):
    return ",".join(map(str, rgb(color)))


def mix(color, share, other=BACK):
    return "#" + "".join(f"{round(a * share + b * (1 - share)):02x}" for a, b in zip(rgb(color), rgb(other)))


def gvariant(colors):
    return "[" + ", ".join(f"'{c}'" for c in colors) + "]"


# ---- formats ----------------------------------------------------------------

def vte_profile():
    """GNOME Terminal and Tilix keep a profile in gsettings: key, tab, value."""
    rows = {
        "visible-name": f"'{NAME}'", "use-theme-colors": "false",
        "background-color": f"'{BACK}'", "foreground-color": f"'{TEXT}'",
        "palette": gvariant(ANSI), "cursor-colors-set": "true",
        "cursor-background-color": f"'{CURSOR}'", "cursor-foreground-color": f"'{CURSOR_TEXT}'",
        "highlight-colors-set": "true", "highlight-background-color": f"'{PICK}'",
        "highlight-foreground-color": f"'{PICK_TEXT}'",
    }
    return "".join(f"{key}\t{value}\n" for key, value in rows.items())


def console():
    """Newer versions of GNOME Console: one entry of the custom-liveries setting."""
    def triple(color):
        return "(" + ", ".join(f"{v / 255:.6f}" for v in rgb(color)) + ")"
    night = (f"'colours': <[{', '.join(map(triple, ANSI))}]>, 'foreground': <{triple(TEXT)}>, "
             f"'background': <{triple(BACK)}>, 'transparency': <0.0>")
    return f"'{PROFILE}': <{{'uuid': <'{PROFILE}'>, 'name': <'{NAME}'>, 'night': <{{{night}}}>}}>\n"


def ptyxis():
    body = f"Foreground={TEXT}\nBackground={BACK}\nCursor={CURSOR}\n"
    body += "".join(f"Color{i}={c}\n" for i, c in enumerate(ANSI))
    return f"[Palette]\nName={NAME}\n\n[Dark]\n{body}\n[Light]\n{body}"


def konsole():
    def group(name, color):
        return f"[{name}]\nColor={comma(color)}\n\n"
    out = group("Background", BACK) + group("BackgroundFaint", BACK) + group("BackgroundIntense", BACK)
    for i in range(8):
        out += group(f"Color{i}", NORMAL[i]) + group(f"Color{i}Faint", mix(NORMAL[i], .66)) + group(f"Color{i}Intense", BRIGHT[i])
    out += group("Foreground", TEXT) + group("ForegroundFaint", mix(TEXT, .66)) + group("ForegroundIntense", PICK_TEXT)
    return out + f"[General]\nDescription={NAME}\nOpacity=1\nWallpaper=\n"


def konsole_profile():
    return (f"[Appearance]\nColorScheme={NAME}\n\n[Cursor Options]\nCustomCursorColor={comma(CURSOR)}\n"
            f"CustomCursorTextColor={comma(CURSOR_TEXT)}\nUseCustomCursorColor=true\n\n"
            f"[General]\nName={NAME}\nParent=FALLBACK/\n")


def xfce():
    return (f"[Scheme]\nName={NAME}\nColorForeground={TEXT}\nColorBackground={BACK}\n"
            f"ColorCursor={CURSOR}\nColorCursorForeground={CURSOR_TEXT}\nColorCursorUseDefault=FALSE\n"
            f"ColorSelection={PICK_TEXT}\nColorSelectionBackground={PICK}\nColorSelectionUseDefault=FALSE\n"
            f"ColorBoldUseDefault=TRUE\nTabActivityColor={CURSOR}\nColorPalette={';'.join(ANSI)}\n")


def tilix():
    rows = {"name": NAME, "comment": "Blood red on near-black", "use-theme-colors": False,
            "foreground-color": TEXT, "background-color": BACK,
            "use-cursor-color": True, "cursor-foreground-color": CURSOR_TEXT, "cursor-background-color": CURSOR,
            "use-highlight-color": True, "highlight-foreground-color": PICK_TEXT, "highlight-background-color": PICK,
            "use-badge-color": True, "badge-color": CURSOR, "use-bold-color": False, "palette": ANSI}
    return json.dumps(rows, indent=4) + "\n"


def kitty():
    rows = {"background": BACK, "foreground": TEXT, "cursor": CURSOR, "cursor_text_color": CURSOR_TEXT,
            "selection_background": PICK, "selection_foreground": PICK_TEXT, "url_color": NORMAL[4],
            "active_border_color": NORMAL[1], "inactive_border_color": "#2f2727", "bell_border_color": NORMAL[3],
            "active_tab_background": PICK, "active_tab_foreground": PICK_TEXT,
            "inactive_tab_background": NORMAL[0], "inactive_tab_foreground": "#b9b4ad", "tab_bar_background": BACK}
    rows |= {f"color{i}": c for i, c in enumerate(ANSI)}
    return f"## name: {NAME}\n## blurb: Blood red on near-black\n\n" + "".join(f"{k} {v}\n" for k, v in rows.items())


def alacritty():
    def table(name, rows):
        return f"[colors.{name}]\n" + "".join(f'{k} = "{v}"\n' for k, v in rows.items())
    return "\n".join([
        table("primary", {"background": BACK, "foreground": TEXT}),
        table("cursor", {"text": CURSOR_TEXT, "cursor": CURSOR}),
        table("vi_mode_cursor", {"text": CURSOR_TEXT, "cursor": NORMAL[3]}),
        table("selection", {"text": PICK_TEXT, "background": PICK}),
        table("search.matches", {"foreground": BACK, "background": NORMAL[3]}),
        table("search.focused_match", {"foreground": BACK, "background": BRIGHT[1]}),
        table("normal", dict(zip(NAMES, NORMAL))),
        table("bright", dict(zip(NAMES, BRIGHT)))])


def foot():
    """As foot 1.26 and later wants it. The installer rewrites it for an older foot."""
    rows = {"background": BACK, "foreground": TEXT, "selection-background": PICK, "selection-foreground": PICK_TEXT, "urls": NORMAL[4]}
    rows |= {f"regular{i}": c for i, c in enumerate(NORMAL)} | {f"bright{i}": c for i, c in enumerate(BRIGHT)}
    return f"[colors-dark]\ncursor={plain(CURSOR_TEXT)} {plain(CURSOR)}\n" + "".join(f"{k}={plain(v)}\n" for k, v in rows.items())


def ghostty():
    rows = {"background": BACK, "foreground": TEXT, "cursor-color": CURSOR, "cursor-text": CURSOR_TEXT,
            "selection-background": PICK, "selection-foreground": PICK_TEXT}
    return "".join(f"palette = {i}={c}\n" for i, c in enumerate(ANSI)) + "".join(f"{k} = {v}\n" for k, v in rows.items())


def wezterm():
    def many(colors):
        return "[" + ", ".join(f'"{c}"' for c in colors) + "]"
    rows = {"background": BACK, "foreground": TEXT, "cursor_bg": CURSOR, "cursor_border": CURSOR, "cursor_fg": CURSOR_TEXT,
            "selection_bg": PICK, "selection_fg": PICK_TEXT, "split": "#2f2727"}
    return (f"[colors]\nansi = {many(NORMAL)}\nbrights = {many(BRIGHT)}\n" + "".join(f'{k} = "{v}"\n' for k, v in rows.items())
            + f'\n[metadata]\nname = "{NAME}"\n')


def terminator():
    return (f'[profiles]\n  [[default]]\n    use_theme_colors = False\n    background_color = "{BACK}"\n    foreground_color = "{TEXT}"\n'
            f'    cursor_color_default = False\n    cursor_bg_color = "{CURSOR}"\n    cursor_fg_color = "{CURSOR_TEXT}"\n'
            f'    palette = "{":".join(ANSI)}"\n')


def xterm():
    rows = {"background": BACK, "foreground": TEXT, "cursorColor": CURSOR, "highlightColor": PICK,
            "highlightTextColor": PICK_TEXT, "highlightColorMode": "true"}
    rows |= {f"color{i}": c for i, c in enumerate(ANSI)}
    return "".join(f"{program}*{key}: {value}\n" for program in ("XTerm", "UXTerm") for key, value in rows.items())


def escapes():
    codes = [f"4;{i};{c}" for i, c in enumerate(ANSI)]
    codes += [f"10;{TEXT}", f"11;{BACK}", f"12;{CURSOR}", f"17;{PICK}", f"19;{PICK_TEXT}"]
    return ("#!/bin/sh\n# Colours the terminal window it runs in, until that window closes. For terminals with no theme file.\n"
            "printf '" + "".join(rf"\033]{code}\033\\" for code in codes) + "'\n")


FILES = {
    "gnome-terminal.tsv": vte_profile, "gnome-console.txt": console, "ptyxis.palette": ptyxis,
    "konsole.colorscheme": konsole, "konsole.profile": konsole_profile, "xfce4-terminal.theme": xfce, "tilix.json": tilix,
    "kitty.conf": kitty, "alacritty.toml": alacritty, "foot.ini": foot, "ghostty": ghostty, "wezterm.toml": wezterm,
    "terminator.conf": terminator, "xterm.Xresources": xterm, "escapes.sh": escapes,
}


# ---- check ------------------------------------------------------------------

def linear(color):
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in (x / 255 for x in rgb(color))]


def light(lin):
    return .2126 * lin[0] + .7152 * lin[1] + .0722 * lin[2]


def contrast(a, b):
    low, high = sorted((light(linear(a)), light(linear(b))))
    return (high + .05) / (low + .05)


def lab(lin):
    def f(t):
        return t ** (1 / 3) if t > .008856 else 7.787 * t + 16 / 116
    x = f((.4124 * lin[0] + .3576 * lin[1] + .1805 * lin[2]) / .9505)
    y = f(light(lin))
    z = f((.0193 * lin[0] + .1192 * lin[1] + .9505 * lin[2]) / 1.089)
    return 116 * y - 16, 500 * (x - y), 200 * (y - z)


# How the two kinds of red-green colour blindness see it (Machado, Oliveira and Fernandes, 2009).
EYES = {
    "full colour": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
    "protanopia": [[.152286, 1.052583, -.204868], [.114503, .786281, .099216], [-.003882, -.048116, 1.051998]],
    "deuteranopia": [[.367322, .860646, -.227968], [.280085, .672501, .047413], [-.011820, .042940, .968881]],
}


def seen(color, eyes):
    lin = linear(color)
    return lab([min(1, max(0, sum(a * b for a, b in zip(row, lin)))) for row in EYES[eyes]])


def check():
    bad = []

    def want(text, value, least):
        print(f"{'ok  ' if value >= least else 'FAIL'} {text}: {value:.1f}, at least {least}")
        if value < least:
            bad.append(text)

    want("text on the background", contrast(TEXT, BACK), 7)
    for i, color in enumerate(ANSI):
        if i:
            want(f"{'bright ' if i > 7 else ''}{NAMES[i % 8]} on the background", contrast(color, BACK), 4.5)
        if i not in (0, 8):
            want(f"black on {'bright ' if i > 7 else ''}{NAMES[i % 8]}", contrast(ANSI[0], color), 4)
    want("selected text", contrast(PICK_TEXT, PICK), 7)
    want("letter under the cursor", contrast(CURSOR_TEXT, CURSOR), 4.5)
    want("cursor on the background", contrast(CURSOR, BACK), 3)
    for row, word in ((NORMAL, ""), (BRIGHT, "bright ")):
        near = min((dist(seen(row[a], "full colour"), seen(row[b], "full colour")), a, b) for a, b in combinations(range(1, 8), 2))
        want(f"closest two {word}colours, {NAMES[near[1]]} and {NAMES[near[2]]}, apart by", near[0], 20)
        for eyes in ("protanopia", "deuteranopia"):
            green, red = seen(row[2], eyes), seen(row[1], eyes)
            want(f"{word}green lighter than red with {eyes} by", green[0] - red[0], 15)
    return not bad


if __name__ == "__main__":
    if not check():
        sys.exit("the colours need work")
    if "--check" not in sys.argv:
        OUT.mkdir(exist_ok=True)
        for name, make in FILES.items():
            (OUT / name).write_text(make())
