"""Folders, file types and devices. A folder or a page stands on its own, a device sits on the tile."""
from apps import *
from apps import _heart, _pin, _rocket, _speaker, _bulb, _palette

FRONT = S("M 3 38 C 3 35 5 33 8 33 L 92 33 C 95 33 97 35 97 38 L 95 78 C 95 82 92 84 88 84 L 12 84 C 8 84 5 82 5 78")
BACK = S("M 5 18 C 5 13 8 11 12 11 L 37 11 L 46 21 L 88 21 C 92 21 95 24 95 28 L 95 60 L 5 60")
FRONT_OPEN = S("M 17 44 C 18 41 20 39 23 39 L 99 39 C 102 39 103 41 102 44 L 91 80 C 90 83 88 84 85 84 L 8 84 C 5 84 4 82 5 79")


def small_mark(shape, k=.4, x=50, y=58):
    """An app picture shrunk to sit on a folder."""
    return size(move(shape, x - 50, y - 48), k, at=(x, y))


def art(name):
    a = APPS[name]
    return (a["red"] - grow(a["bone"], 3)) | a["bone"]


_down = arrow(50, 40, 40, turn=180, w=11, head=17) | L((20, 82), (80, 82), w=10)
_house = P((50, 8), (94, 46), (82, 46), (82, 86), (60, 86), (60, 62), (40, 62), (40, 86), (18, 86), (18, 46), (6, 46), r=1.5)
_clock = art("clocks")
_star = star(50, 50, 44, 18)
_link = arrow(50, 48, 70, turn=45, w=12, head=20)
_people = art("users")

FOLDERS = {
    "folder": NONE,
    "folder-documents": art("libreoffice-writer"),
    "folder-download": _down,
    "folder-music": note(),
    "folder-pictures": art("image-viewer"),
    "folder-videos": art("totem"),
    "folder-publicshare": _people,
    "folder-templates": art("libreoffice-startcenter"),
    "folder-desktop": monitor(),
    "folder-home": _house,
    "folder-games": gamepad(),
    "folder-code": code(w=10),
    "folder-git": branch(),
    "folder-docker": art("docker"),
    "folder-cloud": cloud(0, 2, 1.15),
    "folder-books": book(),
    "folder-camera": art("camera"),
    "folder-favorites": _star,
    "folder-recent": _clock,
    "folder-locked": lock(),
    "folder-unlocked": lock(False) | A(50, 40, 21, 180, 330, w=9, ry=30),
    "folder-mail": envelope(),
    "folder-remote": globe(w=8),
    "folder-root": disk(),
    "folder-script": prompt(50, 48, 1.7),
    "folder-tar": art("archive-manager"),
    "folder-torrent": art("qbittorrent"),
    "folder-notes": art("notes"),
    "folder-temp": _clock,
    "folder-android": art("android-studio"),
    "folder-wine": bottle(),
    "folder-linux": art("preferences-system"),
    "folder-backup": art("timeshift"),
    "folder-print": art("printer"),
    "folder-important": L((50, 12), (50, 54), w=15) | C(50, 78, 9),
    "folder-private": art("privacy"),
    "folder-vbox": art("virtualbox"),
    "folder-blood": drop(50, 60, 30),
    "folder-drag-accept": L((50, 16), (50, 80), w=13) | L((18, 48), (82, 48), w=13),
}

_bin = P((14, 24), (86, 24), (79, 88), (21, 88), r=4) - unary_union([L((x, 38), (50 + (x - 50) * .82, 76), w=5.5) for x in (34, 50, 66)]) | R(8, 12, 84, 9, 3) | R(37, 4, 26, 9, 3)
TRASH = {"user-trash": _bin, "user-trash-full": _bin}


# ---- file types: pattern -> picture on the page ------------------------------
def lines(*ends):
    return unary_union([L((22, 20 + 16 * i), (n, 20 + 16 * i), w=6) for i, n in enumerate(ends)])


_chip = art("ai-model")
_cog = gear(50, 48, 44)
MIMES = [
    ("application-pdf", T("PDF", 50, 46, 44), r"pdf|postscript|x-dvi|dvi$|djvu|xps"),
    ("x-office-document", lines(78, 78, 60, 78, 48), r"msword|ms-word|wordprocess|opendocument\.text|writer|abiword|rtf|wps-office\.(doc|wp)|kword|x-hwp|hwpx|google-apps\.document|drive\.doc|office-document|text-richtext|wordperfect|mswrite"),
    ("x-office-spreadsheet", R(10, 14, 80, 70, 4) - unary_union([R(16 + 24.5 * i, 20 + 21 * j, 19, 15.5, 1) for i in range(3) for j in range(3)]), r"excel|spreadsheet|\.calc|sheet|csv|tab-separated|gnumeric|quattro|wps-office\.(et|xl)|dbase|dbf|parquet"),
    ("x-office-presentation", art("libreoffice-impress"), r"powerpoint|presentation|impress|kpresenter|wps-office\.(dp|po|pp)|slides"),
    ("x-office-drawing", art("libreoffice-draw"), r"opendocument\.graphics|\.draw|illustrator|x-dia|visio|drawing|mxfile|excalidraw|graphviz|afdesigner|affinity"),
    ("x-office-calendar", calendar(), r"calendar|vcal|ical"),
    ("x-office-address-book", person(50, 48, 1.2), r"vcard|address-book|directory$|x-vcard|contact"),
    ("application-vnd.oasis.opendocument.formula", art("libreoffice-math"), r"formula|math|mathematica|wolfram|maxima|octave|matlab"),
    ("application-epub+zip", book(), r"epub|ebook|mobipocket|fictionbook|comicbook|x-cb|palm|oebps|chm|htmlhelp|winhlp"),
    ("application-x-ipynb+json", art("jupyter"), r"ipynb"),
    ("text-x-python", SERPENT | L((44, 17), (30, 12), w=4), r"python"),
    ("application-json", braces(50, 48, 1.2, w=10), r"json|yaml|toml|xml|xsl|rdf|relaxng|x-ini|cmake|dockerfile|text-css|css$|scss|less|sass"),
    ("text-html", globe(w=8), r"html|xhtml|web|mswinurl|x-uri|url$|maff|mimearchive|asp$|php"),
    ("application-x-shellscript", prompt(50, 48, 1.7), r"shell|script-|x-sh$|awk|perl|x-m4|bat$|powershell|fish|x-tcl|makefile"),
    ("text-x-script", code(50, 48, 1.15, w=10), r"javascript|typescript|coffeescript|text-x-|java|ruby|text-rust|rust|go$|lua|haskell|sql|gambas|dart|cson|text-vnd\.trolltech|source|qml|x-object|class-file|wasm|glade|designer|linguist|gettext|patch|diff"),
    ("application-certificate", art("security"), r"certificate|pgp|pkcs|pkix|pem|keystore|spkac|keepass|kwallet|encrypted|gpg"),
    ("application-x-bittorrent", art("qbittorrent"), r"torrent|metalink|partial-download|nzb|kgetlist"),
    ("application-x-sqlite3", cylinder(), r"sqlite|database|kexi|ms-access|dbm|lmdb|\.base"),
    ("application-x-iso9660-image", C(50, 48, 42) - C(50, 48, 14) | O(50, 48, 9, 4), r"iso|disk-image|cd-image|diskimage|cue$|nrg|qemu-disk|vdi|vmdk|x-virtualbox|ovf|chd|raw-disk|x-wim|\.img|cda$"),
    ("package-x-generic", art("package-manager"), r"^package|deb$|debian|rpm|alpm|flatpak|appimage|snap$|android\.package|java-archive|x-jar|squashfs|x-msi|package"),
    ("application-x-archive", unary_union([R(42 + 10 * (i % 2), 4 + 11 * i, 9, 9.5) for i in range(6)]) | R(38, 72, 24, 18, 3), r"zip|tar|7z|rar|gz|xz|lz|bz|compress|arj|ace$|archive|cpio|stuffit|cab|lha|zoo|shar$|arc$|lrzip|zst"),
    ("font-x-generic", T("Aa", 50, 48, 62), r"font"),
    ("image-svg+xml", art("figma"), r"svg|image-x-eps|wmf|emf"),
    ("image-x-generic", art("image-viewer"), r"^image|xcf|photoshop|krita|raster"),
    ("audio-x-generic", note(), r"^audio|ogg|mpegurl|playlist|midi|musescore|musicxml|bitwig|audacity|lmms|ardour|rosegarden|wpl$"),
    ("video-x-generic", art("celluloid"), r"^video|matroska|flash|realmedia|ms-asf|kdenlive|mp4|shockwave"),
    ("text-x-subtitle", art("subtitles"), r"subrip|srt|sami|subtitle|ssa$|ass$|vtt|microdvd|mpsub|subviewer"),
    ("application-x-blender", cube()[0] | cube()[1] | cube()[2], r"blender|^model|step$|stl|cad|dwg|dxf|gvdesign|openscad|3ds|obj$|sweethome|kicad|gerber"),
    ("application-x-rom", gamepad(), r"rom$|nintendo|gameboy|spectrum|commodore|atari|pico8|amiga|godot|puzzle"),
    ("application-geo+json", _pin - C(50, 35, 12), r"gpx|kml|kmz|geo|osm|oziexplorer|garmin|tcx|nmea|map$"),
    ("message-rfc822", envelope(), r"^message|mbox|mail|eml$|tnef"),
    ("application-x-desktop", _rocket, r"desktop$|ms-shortcut|remote-connection"),
    ("application-x-executable", _cog, r"executable|sharedlib|dos|msdownload|binary|core$|firmware|efi|exec"),
    ("application-x-trash", _bin, r"trash|bak$|old$"),
    ("text-x-log", art("logs"), r"log$|x-log"),
    ("text-markdown", T("M", 32, 48, 44) | arrow(76, 48, 44, turn=180, w=9, head=14), r"markdown"),
    ("text-x-readme", C(50, 14, 9) | L((50, 38), (50, 84), w=15) | L((36, 38), (50, 38), w=8) | L((34, 84), (66, 84), w=8), r"readme|copying|authors|install$|changelog|credits"),
    ("text-x-generic", lines(78, 62, 78, 70, 40), r"^text|template"),
    ("unknown", T("?", 50, 46, 74), r"unknown|octet-stream|x-generic|x-zerosize|^application|none"),
]

# ---- devices -------------------------------------------------------------------
_laptop = R(16, 14, 68, 50, 6) - R(23, 21, 54, 36, 2) | P((12, 67), (88, 67), (96, 82), (4, 82), r=2)
_plug = art("plugin-manager")
_sd = R(24, 8, 52, 78, 5) - P((23, 7), (44, 7), (23, 28)) - unary_union([R(45 + 9 * i, 15, 5, 16) for i in range(3)])
DEVICES = {
    "drive-harddisk": (disk(), C(77, 67, 3)),
    "drive-harddisk-solidstate": (R(12, 10, 76, 74, 6) - R(22, 20, 56, 28, 2) | T("SSD", 50, 34, 18), C(24, 70, 4) | C(76, 70, 4)),
    "drive-harddisk-usb": (size(disk(), .82, at=(50, 14)) | L((50, 68), (50, 78), w=6), R(42, 76, 16, 13, 2)),
    "drive-removable-media": (usb(), NONE),
    "drive-optical": (R(8, 30, 84, 48, 7) - L((18, 50), (82, 50), w=5), C(78, 66, 4)),
    "drive-multidisk": (unary_union([R(12, y, 76, 21, 4) - C(77, y + 10.5, 3.4) - L((22, y + 10.5), (46, y + 10.5), w=4) for y in (10, 36, 62)]), NONE),
    "media-optical": (C(50, 48, 42) - C(50, 48, 14) - A(50, 48, 28, 200, 250, w=5) - A(50, 48, 28, 20, 70, w=5) | O(50, 48, 9.5, 4.5), NONE),
    "media-flash": (_sd, NONE),
    "media-floppy": (R(12, 10, 76, 76, 6) - R(26, 9, 48, 25, 2) - R(22, 46, 56, 40.5, 2) | R(28, 9, 44, 22, 2) - R(56, 13, 9, 14, 1) | L((31, 58), (69, 58), w=4) | L((31, 70), (69, 70), w=4), NONE),
    "media-tape": (art("cassette-player"), NONE),
    "computer": (monitor(), NONE),
    "computer-laptop": (_laptop, NONE),
    "network-server": (unary_union([R(16, y, 68, 22, 4) - L((26, y + 11), (50, y + 11), w=5) for y in (8, 35, 62)]), unary_union([C(72, y, 3.6) for y in (19, 46, 73)])),
    "phone": (R(26, 5, 48, 82, 9) - R(33, 15, 34, 56, 2) - R(43, 76, 14, 4.4, 2), NONE),
    "tablet": (R(14, 8, 72, 78, 8) - R(21, 15, 58, 58, 2) - C(50, 80, 3), NONE),
    "multimedia-player": (R(14, 22, 72, 52, 8) - R(21, 29, 40, 38, 2) - C(74, 36, 3.6) - C(74, 48, 3.6) - C(74, 60, 3.6) | size(note(), .3, at=(41, 48)), W("M 50 22 C 50 6 66 16 70 6", w=4)),
    "camera-photo": (APPS["camera"]["red"], APPS["camera"]["bone"]),
    "camera-video": (R(6, 24, 60, 48, 8) - R(14, 32, 30, 16, 2) | P((69, 44), (94, 28), (94, 68), (69, 52), r=2), C(56, 36, 3.6)),
    "camera-web": (APPS["cheese"]["red"], APPS["cheese"]["bone"]),
    "audio-input-microphone": (mic(), NONE),
    "audio-headphones": (headset(), NONE),
    "audio-speakers": (R(22, 6, 56, 80, 7) - O(50, 58, 20, 5) - C(50, 23, 8), NONE),
    "audio-card": (APPS["sound"]["red"], NONE),
    "input-keyboard": (APPS["keyboard"]["red"], NONE),
    "input-mouse": (APPS["mouse"]["red"], APPS["mouse"]["bone"]),
    "input-gaming": (gamepad(), NONE),
    "input-tablet": (APPS["krita"]["red"], APPS["krita"]["bone"]),
    "input-touchpad": (R(10, 14, 80, 68, 8) - R(17, 21, 66, 38, 2) - R(17, 64, 30, 11, 2) - R(53, 64, 30, 11, 2), NONE),
    "printer": (APPS["printer"]["red"], NONE),
    "scanner": (APPS["scanner"]["red"], NONE),
    "network-wired": (APPS["network-wired"]["red"], NONE),
    "network-wireless": (APPS["network-wireless"]["red"], NONE),
    "modem": (R(8, 52, 84, 30, 6) - L((20, 67), (46, 67), w=5) | L((24, 54), (16, 14), w=6) | L((76, 54), (84, 14), w=6), C(62, 67, 3.6) | C(75, 67, 3.6)),
    "bluetooth": (APPS["bluetooth"]["red"], APPS["bluetooth"]["bone"]),
    "battery": (APPS["power"]["red"], APPS["power"]["bone"]),
    "uninterruptible-power-supply": (R(20, 8, 60, 78, 6) - C(38, 70, 5) - C(62, 70, 5), bolt(50, 36, .62)),
    "video-display": (monitor(), NONE),
    "video-television": (APPS["youtube"]["red"] | R(23, 33, 40, 34, 4), NONE),
    "cpu": (_chip, NONE),
    "memory": (R(4, 28, 92, 36, 3) - unary_union([R(12 + 20 * i, 35, 14, 16, 1) for i in range(4)]) | unary_union([R(9 + 9.4 * i, 67, 6, 9, 1) for i in range(9)]), NONE),
    "device-usb": (_plug, NONE),
}
# other spellings the desktops use
ALSO = {
    "folder": "inode-directory gtk-directory folder_open folder-open folder-visiting folder_wordprocessing stock_folder stock_open folder-man folder-text folder-txt folder-html",
    "folder-documents": "folder-documents-open folder-document library-documents",
    "folder-download": "folder-downloads folder-download-open",
    "folder-music": "folder-sound folder-music-open library-music",
    "folder-pictures": "folder-picture folder-image folder-images folder-photo folder-photos folder-image-people folder-pictures-open",
    "folder-videos": "folder-video folder-videos-open folder-videocamera",
    "folder-publicshare": "folder-public folder-publicshare-open folder-network network-workgroup folder-shared",
    "folder-templates": "folder-templates-open",
    "folder-desktop": "user-desktop desktop gnome-fs-desktop",
    "folder-home": "user-home user-home-open folder_home gnome-home gnome-fs-home",
    "folder-games": "folder-steam",
    "folder-code": "folder-development folder-projects folder-projects-open folder-java folder-arduino",
    "folder-git": "folder-github folder-gitlab",
    "folder-cloud": "folder-dropbox folder-google-drive folder-gdrive folder-onedrive folder-nextcloud folder-owncloud folder-mega folder-pcloud folder-sync folder-syncthing folder-yandex-disk insync-folder folder-meocloud",
    "folder-camera": "folder-dcim",
    "folder-favorites": "folder-bookmark folder-bookmarks user-bookmarks folder-saved-search",
    "folder-recent": "folder-activities",
    "folder-locked": "folder-encrypted",
    "folder-unlocked": "folder-decrypted",
    "folder-mail": "folder-mail-cloud",
    "folder-remote": "folder-remote-open network folder-wifi gtk-network gnome-fs-network network-server-folder",
    "folder-notes": "folder-obsidian",
    "folder-linux": "folder-systemd folder-gnome folder-kde folder-applications",
    "folder-private": "folder-hidden",
    "folder-vbox": "folder-vmware folder-snap",
    "user-trash": "trashcan_empty gnome-stock-trash gnome-fs-trash-empty edittrash",
    "user-trash-full": "trashcan_full gnome-stock-trash-full gnome-fs-trash-full",
    "drive-harddisk": "drive-harddisk-ieee1394 drive-harddisk-system drive-harddisk-root drive-virtual gnome-dev-harddisk harddrive blockdevice",
    "drive-harddisk-usb": "gnome-dev-harddisk-usb gnome-dev-harddisk-1394",
    "drive-removable-media": "drive-removable-media-usb drive-removable-media-usb-pendrive media-removable gnome-dev-removable gnome-dev-removable-usb removable-media media-usb",
    "drive-optical": "gnome-dev-dvd",
    "media-optical": "media-cdrom media-optical-audio media-optical-cd-audio media-optical-data media-optical-dvd media-optical-dvd-video media-optical-blu-ray media-optical-bd media-optical-recordable media-optical-video media-optical-mixed-cd gnome-dev-cdrom gnome-dev-cdrom-audio gnome-dev-disc-cdr gnome-dev-disc-dvdrom",
    "media-flash": "media-flash-sd-mmc media-flash-memory-stick media-flash-smart-media media-flash-cf media-memory media-memory-sd media-zip gnome-dev-media-sdmmc gnome-dev-memory",
    "media-floppy": "media-floppy-3_5 gnome-dev-floppy",
    "computer": "system gnome-dev-computer blueman-desktop",
    "computer-laptop": "laptop blueman-laptop",
    "network-server": "network-server-database server-database server",
    "phone": "smartphone pda gnome-phone-manager multimedia-player-apple-iphone blueman-smart-phone blueman-cellular phone-apple-iphone phone-google-nexus-one",
    "tablet": "computer-apple-ipad",
    "multimedia-player": "gnome-dev-ipod multimedia-player-apple-ipod",
    "audio-headphones": "audio-headset headphones blueman-headset blueman-handsfree audio-headphones-bluetooth",
    "audio-speakers": "hifi audio-speakers-bluetooth blueman-loudspeaker speaker",
    "audio-card": "soundcard",
    "input-keyboard": "gnome-dev-keyboard blueman-keyboard",
    "input-mouse": "gnome-dev-mouse-optical gnome-dev-mouse-ball blueman-mouse blueman-pointing",
    "input-gaming": "joystick wiimotedev",
    "printer": "gnome-dev-printer printer-network i-network-printer printer-laser",
    "scanner": "blueman-scanner",
    "network-wired": "network-card gnome-dev-ethernet lan-segment",
    "network-wireless": "gnome-dev-wavelan",
    "modem": "network-modem",
    "battery": "gnome-dev-battery",
    "video-display": "display",
    "cpu": "device_cpu",
    "memory": "device_mem",
    "device-usb": "bus-usb device_usb",
}
