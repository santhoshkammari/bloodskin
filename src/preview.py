"""Draws ../docs/preview.png. Needs rsvg-convert and Pillow. Run after build.py."""
import io
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

from sheet import shot

ROOT = Path(__file__).resolve().parent.parent
ROWS = [
    ("apps", "google-chrome=Chrome firefox=Firefox vlc=VLC visual-studio-code=VS Code brave=Brave microsoft-edge=Edge spotify=Spotify discord=Discord slack=Slack telegram=Telegram"),
    ("apps", "org.gnome.Nautilus=Files utilities-terminal=Terminal org.gnome.Settings=Settings org.gnome.Software=Software org.gnome.TextEditor=Text editor org.gnome.Calculator=Calculator org.gnome.Calendar=Calendar org.gnome.clocks=Clocks org.gnome.SystemMonitor=System monitor org.gnome.Loupe=Images"),
    ("apps", "libreoffice-writer=Writer libreoffice-calc=Calc libreoffice-impress=Impress thunderbird=Thunderbird org.gnome.Evince=Documents gimp=GIMP org.inkscape.Inkscape=Inkscape blender=Blender com.obsproject.Studio=OBS org.kde.kdenlive=Kdenlive"),
    ("apps", "jetbrains-pycharm=PyCharm jetbrains-idea=IntelliJ jetbrains-webstorm=WebStorm docker-desktop=Docker postman=Postman android-studio=Android Studio cursor=Cursor obsidian=Obsidian notion=Notion jupyter=Jupyter"),
    ("apps", "steam=Steam net.lutris.Lutris=Lutris com.heroicgameslauncher.hgl=Heroic wine=Wine virtualbox=VirtualBox qbittorrent=qBittorrent bitwarden=Bitwarden whatsapp=WhatsApp us.zoom.Zoom=Zoom bloodtalk=Bloodtalk"),
    ("places", "folder=Folder folder-documents=Documents folder-download=Downloads folder-music=Music folder-pictures=Pictures folder-videos=Videos folder-code=Code user-home=Home user-trash=Trash user-trash-full=Trash, full"),
    ("mimetypes", "application-pdf=PDF text-x-python=Python application-json=JSON x-office-spreadsheet=Sheet x-office-document=Document image-x-generic=Image audio-x-generic=Audio video-x-generic=Video application-x-archive=Archive text-x-script=Code"),
]


def main():
    font = TTFont(ROOT / "src/anton.woff2")
    font.flavor = None
    raw = io.BytesIO()
    font.save(raw)
    face = lambda px: ImageFont.truetype(io.BytesIO(raw.getvalue()), px)
    cell, icon, top = 150, 104, 190
    im = Image.new("RGB", (cell * 10 + 60, top + len(ROWS) * 158 + 30), "#151314")
    pen = ImageDraw.Draw(im)
    mark = shot(str(ROOT / "Bloodicons/scalable/apps/blood-blood.svg"), 124)
    im.paste(mark, (46, 34), mark)
    pen.text((192, 28), "BLOODICONS", font=face(92), fill="#dc1f3a")
    small = face(19)
    for r, (context, row) in enumerate(ROWS):
        items, words = [], row.split(" ")
        for word in words:
            if "=" in word:
                items.append(word.split("=", 1))
            else:
                items[-1][1] += " " + word
        for c, (name, label) in enumerate(items):
            x, y = 30 + c * cell, top + r * 158
            art = shot(str(ROOT / f"Bloodicons/scalable/{context}/{name}.svg"), icon)
            im.paste(art, (x + (cell - icon) // 2, y), art)
            pen.text((x + cell / 2, y + icon + 8), label, font=small, fill="#b9b4ad", anchor="ma")
    (ROOT / "docs").mkdir(exist_ok=True)
    im.save(ROOT / "docs/preview.png", optimize=True)


if __name__ == "__main__":
    main()
