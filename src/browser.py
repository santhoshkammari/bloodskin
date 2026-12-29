"""The browser themes. Writes ../browser/chrome and ../browser/firefox from one set of colours, and draws ../docs/browser.png.

    python src/browser.py            # everything
    python src/browser.py --check    # only checks the colours and the manifests, needs nothing but Python

Needs numpy and Pillow, and the Inter font for the letters in the drawing.
"""
import base64
import io
import json
import sys
from pathlib import Path

from terminal import contrast, rgb

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "browser"
VERSION = "1.0"
ABOUT = "Near-black, bone and blood red, with a torn-paper blood drop on the new tab page."

FRAME, FRAME_OFF = "#0a0a0a", "#110d0e"           # behind the tabs, and the same when another window is in front
PRIVATE, PRIVATE_OFF = "#17070b", "#1b0d11"       # the same in an incognito window
TOOLBAR = "#2e171d"                               # toolbar, bookmarks and the open tab
FIELD, FIELD_EDGE = "#150d0f", "#54222f"          # address bar
POPUP, POPUP_EDGE = "#1c1214", "#4a1f2a"          # menus, address bar list, panels
SIDEBAR = "#130d0e"
HOVER, PRESS = "#43212a", "#5a2733"
PICK = "#6b1626"                                  # picked line in a list, selected text
TEXT, SOFT = "#f4f2ee", "#b9b4ad"
RED, ICON = "#f0304c", "#f5667b"                  # line of the open tab, icons and links
CARD = "#1f1417"                                  # search box and tiles on the new tab page
PAGE = FRAME

# What the documentation of each browser lists. The test holds the manifests against these.
# Chromium: kOverwritableColorTable, kPersistingImages and kDisplayProperties in chrome/browser/themes/browser_theme_pack.cc
CHROME_KEYS = {
    "colors": """background_tab background_tab_inactive background_tab_incognito background_tab_incognito_inactive bookmark_text
        button_background frame frame_inactive frame_incognito frame_incognito_inactive ntp_background ntp_header ntp_link ntp_text
        omnibox_background omnibox_text tab_background_text tab_background_text_inactive tab_background_text_incognito
        tab_background_text_incognito_inactive tab_text toolbar toolbar_button_icon toolbar_text""".split(),
    "images": """theme_frame theme_frame_inactive theme_frame_incognito theme_frame_incognito_inactive theme_toolbar theme_tab_background
        theme_tab_background_inactive theme_tab_background_incognito theme_tab_background_incognito_inactive theme_ntp_background
        theme_frame_overlay theme_frame_overlay_inactive theme_button_background theme_ntp_attribution
        theme_window_control_background""".split(),
    "properties": "ntp_background_alignment ntp_background_repeat ntp_logo_alternate".split(),
}
# Firefox: toolkit/components/extensions/schemas/theme.json, without the keys it calls deprecated
FIREFOX_KEYS = {
    "colors": """tab_selected frame frame_inactive tab_background_text tab_background_separator tab_loading tab_text tab_line toolbar
        toolbar_text bookmark_text toolbar_field toolbar_field_text toolbar_field_border toolbar_top_separator toolbar_bottom_separator
        toolbar_vertical_separator icons icons_attention button_background_hover button_background_active popup popup_text popup_border
        toolbar_field_focus toolbar_field_text_focus toolbar_field_border_focus popup_highlight popup_highlight_text ntp_background
        ntp_card_background ntp_text sidebar sidebar_border sidebar_text sidebar_highlight sidebar_highlight_text
        toolbar_field_highlight toolbar_field_highlight_text""".split(),
    "properties": "additional_backgrounds_alignment additional_backgrounds_tiling color_scheme content_color_scheme".split(),
}

CHROME = {
    "frame": FRAME, "frame_inactive": FRAME_OFF, "frame_incognito": PRIVATE, "frame_incognito_inactive": PRIVATE_OFF,
    "background_tab": FRAME, "background_tab_inactive": FRAME_OFF,
    "background_tab_incognito": PRIVATE, "background_tab_incognito_inactive": PRIVATE_OFF,
    "tab_text": TEXT, "tab_background_text": SOFT, "tab_background_text_inactive": SOFT,
    "tab_background_text_incognito": SOFT, "tab_background_text_incognito_inactive": SOFT,
    "toolbar": TOOLBAR, "toolbar_text": TEXT, "toolbar_button_icon": ICON, "bookmark_text": TEXT,
    "omnibox_background": FIELD, "omnibox_text": TEXT,
    "ntp_background": PAGE, "ntp_text": TEXT, "ntp_link": ICON, "ntp_header": TOOLBAR,
}
FIREFOX = {
    "frame": FRAME, "frame_inactive": FRAME_OFF, "tab_background_text": SOFT, "tab_text": TEXT, "tab_selected": TOOLBAR, "tab_line": RED,
    "toolbar": TOOLBAR, "toolbar_text": TEXT, "icons": ICON, "icons_attention": RED,
    "button_background_hover": HOVER, "button_background_active": PRESS,
    "toolbar_top_separator": FRAME, "toolbar_bottom_separator": POPUP_EDGE, "toolbar_vertical_separator": POPUP_EDGE,
    "toolbar_field": FIELD, "toolbar_field_text": TEXT, "toolbar_field_border": FIELD_EDGE,
    "toolbar_field_focus": POPUP, "toolbar_field_text_focus": TEXT, "toolbar_field_border_focus": RED,
    "toolbar_field_highlight": PICK, "toolbar_field_highlight_text": TEXT,
    "popup": POPUP, "popup_text": TEXT, "popup_border": POPUP_EDGE, "popup_highlight": PICK, "popup_highlight_text": TEXT,
    "sidebar": SIDEBAR, "sidebar_text": TEXT, "sidebar_border": POPUP_EDGE,
    "ntp_background": PAGE, "ntp_card_background": CARD, "ntp_text": TEXT,
}

# The names Firefox itself uses, as in Firefox 153 and later (browser/themes/shared and toolkit/themes/shared/design-system).
USER_CHROME = [
    ("behind the tabs", {
        "toolbox-background-color": FRAME, "toolbox-background-color-inactive": FRAME_OFF, "toolbox-background-gradient": "none",
        "toolbox-background-image": "none", "toolbox-text-color": SOFT, "toolbox-text-color-inactive": SOFT,
        "lwt-accent-color": FRAME, "lwt-accent-color-inactive": FRAME_OFF, "lwt-text-color": SOFT}),
    ("tabs", {
        "tab-text-color": SOFT, "tab-text-color-hover": TEXT, "tab-text-color-selected": TEXT,
        "tab-background-color-hover": POPUP, "tab-background-color-selected": TOOLBAR,
        "tab-border-color-selected": RED, "tab-border-color-selected-leading": RED, "tab-border-color-selected-trailing": RED,
        "tab-attention-dot-color": RED, "tab-icon-fill-loading": RED, "tab-selected-color-scheme": "dark"}),
    ("toolbar and address bar", {
        "toolbar-background-color": TOOLBAR, "toolbar-text-color": TEXT, "toolbar-color-scheme": "dark",
        "toolbarbutton-icon-fill": ICON, "toolbarbutton-icon-fill-attention": RED,
        "toolbarbutton-background-color-hover": HOVER, "toolbarbutton-background-color-active": PRESS,
        "tabs-navbar-separator-color": FRAME, "chrome-content-separator-color": POPUP_EDGE,
        "toolbar-field-background-color": FIELD, "toolbar-field-text-color": TEXT, "toolbar-field-border-color": FIELD_EDGE,
        "toolbar-field-background-color-focus": POPUP, "toolbar-field-text-color-focus": TEXT, "toolbar-field-border-color-focus": RED,
        "urlbarview-background-color-hover": HOVER, "urlbarview-background-color-selected": PICK, "urlbarview-text-color-selected": TEXT,
        "urlbarview-text-color-secondary": SOFT, "urlbarview-text-color-action": ICON, "urlbarview-separator-color": POPUP_EDGE}),
    ("menus, panels and the sidebar", {
        "panel-background-color": POPUP, "panel-text-color": TEXT, "panel-border-color": POPUP_EDGE, "panel-separator-color": POPUP_EDGE,
        "popup-background-color": POPUP, "popup-text-color": TEXT, "popup-border-color": POPUP_EDGE,
        "background-color-list-item-hover": HOVER, "button-background-color-ghost-hover": HOVER,
        "button-background-color-ghost-active": PRESS,
        "sidebar-background-color": SIDEBAR, "sidebar-text-color": TEXT, "sidebar-border-color": POPUP_EDGE}),
    ("accents", {
        "color-accent-primary": ICON, "color-accent-primary-hover": "#f98394", "color-accent-primary-active": "#fba0ad",
        "color-accent-attention": RED, "focus-outline-color": ICON,
        "link-color": ICON, "link-color-hover": "#f98394", "link-color-active": "#fba0ad"}),
]
USER_CONTENT = {
    "newtab-background-color": PAGE, "newtab-background-color-secondary": CARD, "newtab-background-card": CARD,
    "newtab-text-primary-color": TEXT, "newtab-text-secondary-text": SOFT, "newtab-text-secondary-color": SOFT,
    "newtab-contextual-text-primary-color": TEXT, "newtab-contextual-text-secondary-color": SOFT,
    "newtab-primary-action-background": ICON, "newtab-primary-element-text-color": FRAME, "newtab-wordmark-color": TEXT,
    "newtab-element-hover-color": HOVER, "newtab-element-active-color": PRESS,
    "background-color-canvas": PAGE, "background-color-box": CARD, "card-background-color": CARD, "text-color": TEXT,
    "color-accent-primary": ICON, "focus-outline-color": ICON,
}


# ---- the files --------------------------------------------------------------

def chrome_manifest():
    theme = {"colors": {key: rgb(colour) for key, colour in CHROME.items()},
             "images": {"theme_ntp_background": "images/drop.png"},
             "properties": {"ntp_background_alignment": "right", "ntp_background_repeat": "no-repeat", "ntp_logo_alternate": 1}}
    return {"manifest_version": 3, "name": "Bloodskin", "version": VERSION, "description": ABOUT,
            "icons": {"128": "images/icon-128.png"}, "theme": theme}


def firefox_manifest():
    return {"manifest_version": 2, "name": "Bloodskin", "version": VERSION, "description": ABOUT,
            "icons": {"128": "icon-128.png"},
            "browser_specific_settings": {"gecko": {"id": "bloodskin@santhoshkammari.github.io"}},
            "theme": {"colors": FIREFOX, "properties": {"color_scheme": "dark", "content_color_scheme": "dark"}}}


def flat(manifest):
    """JSON with one line for each colour."""
    text = json.dumps(manifest, indent=2)
    for value in manifest["theme"]["colors"].values():
        if isinstance(value, list):
            text = text.replace(json.dumps(value, indent=2).replace("\n", "\n      "), json.dumps(value))
    return text + "\n"


def lines(names, indent):
    return "".join(f"{indent}--{name}: {value} !important;\n" for name, value in names.items())


def user_chrome():
    body = "".join(f"\n    /* {title} */\n{lines(names, '    ')}" for title, names in USER_CHROME)
    return (f"/* Bloodskin for Firefox: the window. Written by src/browser.py. Colours only, no layout.\n"
            f"   Made for Firefox 153 and later. A name that Firefox drops one day just stops working. */\n"
            f"@media not (forced-colors) {{\n  :root {{\n    color-scheme: dark !important;\n{body}  }}\n\n"
            f"  panel, menupopup, tooltip {{\n    color-scheme: dark !important;\n  }}\n}}\n")


def user_content(picture):
    data = base64.b64encode(picture).decode()
    return (f"/* Bloodskin for Firefox: the new tab page. Written by src/browser.py. */\n"
            f'@-moz-document url-prefix("about:newtab"), url-prefix("about:home") {{\n'
            f"  @media not (forced-colors) {{\n    :root {{\n      color-scheme: dark !important;\n{lines(USER_CONTENT, '      ')}    }}\n\n"
            f"    /* Not when you picked a wallpaper of your own. */\n"
            f"    :root:not(.lightWallpaper, .darkWallpaper) body {{\n"
            f'      background: {PAGE} url("data:image/webp;base64,{data}") right center / {ART[0]}px {ART[1]}px no-repeat fixed !important;\n'
            f"    }}\n  }}\n}}\n")


# ---- the pictures -----------------------------------------------------------

ART = (440, 540)            # size of the drop picture on the page
UNIT = 3.8                  # pixels of the wallpaper board for each pixel of it


def art(density):
    """The torn drop on the near-black of the page. It fades into the page on all sides."""
    import math

    import numpy as np
    from PIL import Image

    import wallpaper as w
    b = w.Board(sum(b"browser"), density / UNIT)
    x, y, r = 836, 1215, 262
    for away, colour, rim in ((430, "#0f0b0c", "#1f1417"), (305, "#170d10", "#2a161c"), (190, "#210e14", "#3b1922"), (78, "#30101a", "#551c2b")):
        ring = [(x + (r + .5 * away) * math.cos(a), y + (r + .5 * away) * math.sin(a)) for a in np.linspace(-.42, math.pi + .42, 60)]
        b.sheet(b.polygon([(x, y - 2.35 * r - .72 * away), *ring]) - .5 * away + b.tear(1.35), colour, rim, 50)
    tear = b.tear(.8)
    shape = b.polygon(w.drop_outline(x, y, r)) + tear
    for dx, end, half in ((-112, 1580, 21), (24, 1665, 28), (134, 1510, 17)):
        shape = w.melt(shape, b.run(x + dx, y + math.sqrt(r * r - dx * dx) - 50, end, half) + tear * .3, 75)
    b.shadow(shape, 36, .45)
    b.paint(b.cover(shape), w.ramp(((b.y - (y - 2.35 * r)) * .9 + (b.x - x + r) * .25) / (3.5 * r), w.BLOOD))
    b.paint(b.cover(b.stroke(x, y, r * .70, 128, 196, 21) + tear * .4), w.BONE)
    across, down = np.minimum(b.x / UNIT, ART[0] - b.x / UNIT), np.minimum(b.y / UNIT, ART[1] - b.y / UNIT)
    b.paint(1 - w.smooth(0, 20, np.minimum(across, down)), PAGE)
    cut = b.picture[:ART[1] * density, :ART[0] * density]
    # Dither, so that the dark steps don't show as bands.
    grain = np.tile(w.blue_noise(128) + .5, (cut.shape[0] // 128 + 1, cut.shape[1] // 128 + 1))[:cut.shape[0], :cut.shape[1], None]
    return Image.fromarray(np.clip(cut + grain, 0, 255).astype(np.uint8))


def icon():
    """The drop on its near-black tile, as in the icons."""
    from PIL import Image, ImageDraw

    import wallpaper as w
    b = w.Board(sum(b"icon"), .5)
    shape = b.polygon(w.drop_outline(1000, 1180, 330)) + b.tear(1.2)
    b.paint(b.cover(shape), w.ramp((b.y[:, 0] - 405) / 1105, w.BLOOD)[:, None, :])
    b.paint(b.cover(b.stroke(1000, 1180, 220, 128, 196, 30)), w.BONE)
    import numpy as np
    drop = Image.fromarray(np.clip(b.picture, 0, 255).astype(np.uint8)).crop((116, 90, 884, 858))
    mask = Image.new("L", drop.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((24, 24, 743, 743), 162, fill=255)
    ImageDraw.Draw(drop).rounded_rectangle((24, 24, 743, 743), 162, outline="#2f2727", width=9)
    drop.putalpha(mask)
    return drop.resize((128, 128), Image.Resampling.LANCZOS)


def write():
    for folder in ("chrome/images", "firefox"):
        (OUT / folder).mkdir(parents=True, exist_ok=True)
    art(1).save(OUT / "chrome/images/drop.png", optimize=True)
    badge = icon()
    badge.save(OUT / "chrome/images/icon-128.png", optimize=True)
    badge.save(OUT / "firefox/icon-128.png", optimize=True)
    sharp = io.BytesIO()
    art(2).save(sharp, "WEBP", quality=88, method=6)
    (OUT / "chrome/manifest.json").write_text(flat(chrome_manifest()))
    (OUT / "firefox/manifest.json").write_text(flat(firefox_manifest()))
    (OUT / "firefox/userChrome.css").write_text(user_chrome())
    (OUT / "firefox/userContent.css").write_text(user_content(sharp.getvalue()))


# ---- check ------------------------------------------------------------------

def check():
    good = True

    def want(text, value, least):
        nonlocal good
        good &= value >= least
        print(f"{'ok  ' if value >= least else 'FAIL'} {text}: {value:.1f}, at least {least}")

    c, f = CHROME, FIREFOX
    for text, front, back in (
            ("Chrome, open tab", c["tab_text"], c["toolbar"]), ("Chrome, other tabs", c["tab_background_text"], c["background_tab"]),
            ("Chrome, other tabs in a window behind", c["tab_background_text_inactive"], c["background_tab_inactive"]),
            ("Chrome, other tabs in incognito", c["tab_background_text_incognito"], c["background_tab_incognito"]),
            ("Chrome, other tabs in incognito behind", c["tab_background_text_incognito_inactive"], c["background_tab_incognito_inactive"]),
            ("Chrome, bookmarks", c["bookmark_text"], c["toolbar"]), ("Chrome, toolbar text", c["toolbar_text"], c["toolbar"]),
            ("Chrome, toolbar icons", c["toolbar_button_icon"], c["toolbar"]), ("Chrome, address bar", c["omnibox_text"], c["omnibox_background"]),
            ("Chrome, new tab page", c["ntp_text"], c["ntp_background"]), ("Chrome, links on it", c["ntp_link"], c["ntp_background"]),
            ("Firefox, open tab", f["tab_text"], f["tab_selected"]), ("Firefox, other tabs", f["tab_background_text"], f["frame"]),
            ("Firefox, other tabs in a window behind", f["tab_background_text"], f["frame_inactive"]),
            ("Firefox, tab under the mouse", TEXT, POPUP), ("Firefox, toolbar", f["toolbar_text"], f["toolbar"]),
            ("Firefox, toolbar icons", f["icons"], f["toolbar"]), ("Firefox, icon under the mouse", f["icons"], f["button_background_hover"]),
            ("Firefox, address bar", f["toolbar_field_text"], f["toolbar_field"]),
            ("Firefox, address bar in use", f["toolbar_field_text_focus"], f["toolbar_field_focus"]),
            ("Firefox, second text in its list", SOFT, POPUP), ("Firefox, second text on the picked line", SOFT, PICK),
            ("Firefox, action text in its list", ICON, POPUP), ("Firefox, selected text", TEXT, PICK),
            ("Firefox, menus", f["popup_text"], f["popup"]), ("Firefox, menu line under the mouse", TEXT, HOVER),
            ("Firefox, sidebar", f["sidebar_text"], f["sidebar"]), ("Firefox, cards on the new tab page", TEXT, CARD),
            ("Firefox, second text on the cards", SOFT, CARD), ("Firefox, letters on a red button", FRAME, ICON)):
        want(text, contrast(front, back), 4.5)
    want("line of the open tab", contrast(RED, FRAME), 3)
    want("open tab against the frame", contrast(TOOLBAR, FRAME), 1.15)
    for name, theme, keys in (("Chrome", chrome_manifest()["theme"], CHROME_KEYS), ("Firefox", firefox_manifest()["theme"], FIREFOX_KEYS)):
        for part, values in theme.items():
            unknown = set(values) - set(keys[part])
            good &= not unknown
            print(f"{'FAIL' if unknown else 'ok  '} {name}, {len(values)} {part}: {'not documented: ' + ', '.join(unknown) if unknown else 'all documented'}")
    return good


if __name__ == "__main__":
    if not check():
        sys.exit("the colours need work")
    if "--check" not in sys.argv:
        write()
        import browser_preview
        browser_preview.draw()
