"""Draws the whole theme into ../Bloodicons. Run: python build.py"""
import re
import shutil
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import files
from apps import APPS
from ink import *

HERE = Path(__file__).resolve().parent
THEME = HERE.parent / "Bloodicons"
RED, FLAT, DEEP, BONE, BLACK, RIM = "url(#r)", "#e3243f", "#8f1428", "#f4f2ee", "#0a0a0a", "#2f2727"
DEFS = ('<defs><linearGradient id="r" x1="0" y1="0" x2=".25" y2="1"><stop offset="0" stop-color="#f0304c"/>'
        '<stop offset=".55" stop-color="#dc1f3a"/><stop offset="1" stop-color="#b5122a"/></linearGradient></defs>')
FOLDS = "#cfc8bf"
INK = "#25060c"

BIG_TILE = (f'<rect x="4" y="4" width="120" height="120" rx="27" fill="{BLACK}"/>'
            f'<rect x="4.75" y="4.75" width="118.5" height="118.5" rx="26.3" fill="none" stroke="{RIM}" stroke-width="1.5"/>')
SMALL_TILE = f'<rect x=".5" y=".5" width="23" height="23" rx="5.2" fill="{BLACK}"/>'


def svg(body, side):
    defs = DEFS if RED in body else ""
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{side}" height="{side}" viewBox="0 0 {side} {side}">{defs}{body}</svg>\n'


def fill(shape, color, at):
    d = path(shape, *at)
    return f'<path fill="{color}" d="{d}"/>' if d else ""


def tile(name, red, bone, deep, big):
    """An app or a device: the stamp on the black tile."""
    red = red - grow(bone, 3)
    if not big:
        at = (.2, 2, 2.4)
        return svg(SMALL_TILE + fill(deep, DEEP, at) + fill(red, FLAT, at) + fill(bone, BONE, at), 24)
    rng = seeded(name)
    red = drips(red, rng) - grow(bone, 2.4)
    tear = Tear(rng, .72)
    at = (.95, 16.5, 14.5)
    return svg(BIG_TILE + fill(tear(deep), DEEP, at) + fill(tear(red), RED, at) + fill(tear(bone), BONE, at), 128)


def folder(name, mark, big, opened=False):
    front, back = (files.FRONT_OPEN if opened else files.FRONT), files.BACK
    mark = mark if mark.is_empty else files.small_mark(mark, .42 if big else .46, 53 if opened else 50, 59)
    if not big:
        at = (.225, .75, 1.3)
        return svg(fill(back - grow(front, 2.4), DEEP, at) + fill(front, FLAT, at) + fill(mark, INK, at), 24)
    rng = seeded(name)
    front = drips(front, rng, floor=99)
    tear = Tear(rng, .72)
    at = (1.18, 5, 4)
    return svg(fill(tear(back) - grow(tear(front), 1.8), DEEP, at) + fill(tear(front), RED, at) + fill(tear(mark), INK, at), 128)


def bin_(name, big):
    can = files.TRASH[name]
    fullness = drop(50, 66, 17) if name.endswith("full") else NONE
    can = (can | grow(fullness, 5) & R(20, 26, 60, 60)) - grow(fullness, 3) if name.endswith("full") else can
    if not big:
        at = (.225, .75, 1.3)
        return svg(fill(can, FLAT, at) + fill(fullness, BONE, at), 24)
    rng = seeded(name)
    tear = Tear(rng, .72)
    at = (1.12, 8, 5)
    return svg(fill(tear(drips(can, rng) - grow(fullness, 2.6)), RED, at) + fill(tear(fullness), BONE, at), 128)


def sheet(name, mark, big):
    """A file: red print on a bone page."""
    paper = P((16, 3), (62, 3), (85, 26), (85, 96), (16, 96), r=4)
    corner = P((62, 3), (62, 26), (85, 26))
    fold = P((63, 6), (63, 25), (82, 25), r=1)
    mark = files.small_mark(mark, .54 if big else .6, 50.5, 58)
    if not big:
        at = (.23, .4, .6)
        return svg(fill(paper - corner, BONE, at) + fill(fold, FOLDS, at) + fill(mark, FLAT, at), 24)
    rng = seeded(name)
    tear = Tear(rng, .6)
    at = (1.2, 3.4, 4)
    print_ = mark
    if name not in ("text-x-generic", "x-office-document", "text-x-log"):
        print_ = drips(mark, rng, floor=92)
    return svg(fill(tear(paper - corner), BONE, at) + fill(tear(fold), FOLDS, at) + fill(tear(print_), RED, at), 128)


def jobs():
    """(folder, file name, drawing function, its arguments)"""
    for name, a in APPS.items():
        yield "apps", name, tile, (name, a["red"], a["bone"], a["deep"])
    for name, mark in files.FOLDERS.items():
        yield "places", name, folder, (name, mark)
    yield "places", "folder-open", opened, ("folder-open",)
    for name in files.TRASH:
        yield "places", name, bin_, (name,)
    for name, mark, _ in files.MIMES:
        yield "mimetypes", name, sheet, (name, mark)
    for name, (red, bone) in files.DEVICES.items():
        yield "devices", name, tile, (name, red, bone, NONE)


def opened(name, big):
    return folder(name, NONE, big, opened=True)


def draw(job):
    context, name, how, args, file_name = job
    for style, big in (("scalable", True), ("small", False)):
        (THEME / style / context / f"{file_name}.svg").write_text(how(*args, big))


def app_names():
    table = {}
    for line in (HERE / "names.txt").read_text().splitlines():
        if line and not line.startswith("#"):
            picture, names = line.split(":", 1)
            table[picture] = names.split()
    return table


def mime_names():
    """Every type the freedesktop list knows, each on the first picture whose pattern fits."""
    table = {name: [] for name, _, _ in files.MIMES}
    drawn = set(table)
    for kind in (HERE / "mimetypes.txt").read_text().split():
        icon = kind.replace("/", "-")
        if icon in drawn or kind.startswith(("inode/", "x-content/")):
            continue
        for name, _, pattern in files.MIMES:
            if re.search(pattern, icon):
                table[name].append(icon)
                break
    return table


INDEX = """[Icon Theme]
Name=Bloodicons
Comment=Linux icons in the look of the Blood programming language
Inherits=Adwaita,breeze-dark,breeze,gnome,hicolor
Example=folder
FollowsColorScheme=true
Directories={dirs}
"""


def main():
    shutil.rmtree(THEME, ignore_errors=True)
    contexts = {"apps": "Applications", "places": "Places", "mimetypes": "MimeTypes", "devices": "Devices"}
    names = app_names()
    work = []
    for context, name, how, args in jobs():
        # a picture whose own name is a common word must not answer to that word
        file_name = f"blood-{name}" if context == "apps" and name not in names[name] else name
        work.append((context, name, how, args, file_name))
    dirs = []
    for style in ("scalable", "small"):
        for context in contexts:
            (THEME / style / context).mkdir(parents=True)
            dirs.append((f"{style}/{context}", style, contexts[context]))
    with ProcessPoolExecutor() as pool:
        list(pool.map(draw, work, chunksize=8))

    also = {("apps", p): n for p, n in names.items()}
    also |= {("mimetypes", p): n for p, n in mime_names().items()}
    also |= {("places" if p in files.FOLDERS or p in files.TRASH else "devices", p): n.split() for p, n in files.ALSO.items()}
    links = 0
    for context, name, _, _, file_name in work:
        for other in also.get((context, name), []):
            for style in ("scalable", "small"):
                link = THEME / style / context / f"{other}.svg"
                if not link.exists():
                    link.symlink_to(f"{file_name}.svg")
                    links += style == "scalable"

    index = INDEX.format(dirs=",".join(d for d, _, _ in dirs))
    for path_, style, context in dirs:
        low, size_, high = (40, 64, 1024) if style == "scalable" else (8, 24, 39)
        index += f"\n[{path_}]\nContext={context}\nSize={size_}\nMinSize={low}\nMaxSize={high}\nType=Scalable\n"
    (THEME / "index.theme").write_text(index)
    brands = sorted({n for p, a in APPS.items() if a["brand"] for n in names[p]}, key=str.lower)
    (THEME / "brands.txt").write_text("\n".join(brands) + "\n")
    print(f"{len(work)} pictures ({len(APPS)} apps), {len(work) + links} icon names")


if __name__ == "__main__":
    main()
