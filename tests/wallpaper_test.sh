#!/usr/bin/env bash
# Installs the wallpapers into a throwaway home, switches to them, updates, removes them, and checks the settings each time.
# GNOME, MATE and Cinnamon go through the real gsettings, XFCE through the real xfconf-query when it is there, KDE through a stand-in.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ -z "${BLOODICONS_TEST_BOX:-}" ]; then
    for tool in dbus-run-session gsettings glib-compile-schemas; do
        command -v "$tool" > /dev/null || { echo "skipped: $tool is missing"; exit 0; }
    done
    box="$(mktemp -d)"
    trap 'rm -rf "${box:?}"' EXIT
    mkdir -m 700 "$box/run"
    env -u XDG_CONFIG_HOME -u XDG_CURRENT_DESKTOP BLOODICONS_TEST_BOX="$box" HOME="$box/a home & more" \
        XDG_DATA_HOME="$box/a home & more/.local/share" XDG_CACHE_HOME="$box/cache" XDG_RUNTIME_DIR="$box/run" \
        PATH="$box/bin:$PATH" GSETTINGS_BACKEND=dconf GSETTINGS_SCHEMA_DIR="$box/schemas" dbus-run-session -- bash "$0"
    exit
fi

box="$BLOODICONS_TEST_BOX"
walls="$XDG_DATA_HOME/backgrounds/bloodicons"
uri="file://$box/a%20home%20%26%20more/.local/share/backgrounds/bloodicons"
mkdir -p "$HOME" "$box/schemas" "$box/bin"
ok() { if eval "$1"; then echo "ok   $2"; else echo "FAIL $2"; exit 1; fi; }
run() { "$here/install.sh" "$@" > "$box/out" 2>&1; }

keys() { printf '<key name="%s" type="s"><default>"%s"</default></key>' "$@"; }
{
    echo '<schemalist>'
    echo '<schema id="org.gnome.desktop.background" path="/org/gnome/desktop/background/">'
    keys picture-uri file:///usr/light.png picture-uri-dark file:///usr/dark.png picture-options scaled primary-color '#023c88'
    echo '</schema><schema id="org.cinnamon.desktop.background" path="/org/cinnamon/desktop/background/">'
    keys picture-uri file:///usr/mint.png picture-options scaled primary-color '#000000'
    echo '</schema><schema id="org.mate.background" path="/org/mate/desktop/background/">'
    keys picture-filename /usr/mate.png picture-options scaled primary-color '#000000'
    echo '</schema></schemalist>'
} > "$box/schemas/test.gschema.xml"
glib-compile-schemas "$box/schemas"

# ---- files
run --only=wallpaper
ok '[ "$(ls "$walls" | xargs)" = "blood-drip.png blood-drop.png blood-moon.png blood-still.png" ]' "install: four wallpapers"
ok '[ -f "$XDG_DATA_HOME/wallpapers/bloodicons-blood-moon/contents/images/3840x2160.png" ]' "install: KDE packages"
ok '[ -z "$(find "$XDG_DATA_HOME/wallpapers" -type l)" ]' "install: no links that KDE would skip"
if command -v python3 > /dev/null; then
    ok 'python3 -I -c "import json, sys; [json.load(open(f)) for f in sys.argv[1:]]" "$XDG_DATA_HOME"/wallpapers/*/metadata.json' "install: KDE metadata is valid"
    ok 'python3 -I -c "
import os, sys, xml.dom.minidom as m
for f in sys.argv[1:]:
    names = [n.firstChild.data for n in m.parse(f).getElementsByTagName(\"filename\")]
    assert len(names) == 4 and all(map(os.path.isfile, names)), names
" "$XDG_DATA_HOME"/{gnome,mate}-background-properties/bloodicons.xml' "install: the picker lists are valid and lead to the files"
fi
ok '! run --only=wallpaper --wallpaper=blood-bath && grep -q "blood-drop blood-drip blood-moon blood-still" "$box/out"' "an unknown wallpaper is refused, with the list"
run --uninstall=wallpaper
ok '! run --apply=wallpaper --wallpaper= && [ ! -e "$walls" ]' "an empty name is refused before anything is installed"
ok '[ -z "$(find "$XDG_DATA_HOME" -type f)" ]' "uninstall leaves no files"
run --uninstall=wallpaper
ok 'grep -qx "wallpaper: removed" "$box/out"' "uninstall works when nothing is installed"

# ---- GNOME, Cinnamon and MATE
round() {   # DESKTOP SCHEMA KEY OUR_PREFIX THEIRS
    export XDG_CURRENT_DESKTOP="$1"
    # shellcheck disable=SC2034 # used inside the checks
    local get="gsettings get $2" key="$3" ours="$4" theirs="$5"
    gsettings set "$2" "$key" "$theirs"
    gsettings set "$2" picture-options stretched
    run --only=wallpaper
    ok '[ "$($get $key)" = "'\''$theirs'\''" ]' "$1: install alone switches nothing"
    run --apply=wallpaper
    ok '[ "$($get $key)" = "'\''$ours/blood-drop.png'\''" ] && [ "$($get picture-options)" = "'\''zoom'\''" ]' "$1: --apply sets blood-drop"
    run --apply=wallpaper --wallpaper=blood-moon
    ok '[ "$($get $key)" = "'\''$ours/blood-moon.png'\''" ]' "$1: --wallpaper=blood-moon sets that one"
    run --only=wallpaper
    ok '[ "$($get $key)" = "'\''$ours/blood-moon.png'\''" ]' "$1: an update keeps the choice"
    run --apply=wallpaper
    ok '[ "$($get $key)" = "'\''$ours/blood-moon.png'\''" ]' "$1: so does --apply without a name"
    run --uninstall=wallpaper
    ok '[ "$($get $key)" = "'\''$theirs'\''" ] && [ "$($get picture-options)" = "'\''stretched'\''" ]' "$1: uninstall puts the old one back"
    ok '[ ! -e "$XDG_DATA_HOME/bloodicons" ]' "$1: uninstall forgets what it kept"
    run --apply=wallpaper
    gsettings set "$2" "$key" "${theirs/old/new}"
    run --uninstall=wallpaper
    ok '[ "$($get $key)" = "'\''${theirs/old/new}'\''" ]' "$1: uninstall leaves a wallpaper picked since"
    run --apply=wallpaper
    gsettings set "$2" "$key" "$theirs"
    run --apply=wallpaper
    run --uninstall=wallpaper
    ok '[ "$($get $key)" = "'\''$theirs'\''" ]' "$1: the last pick before --apply is the one that comes back"
}
round ubuntu:GNOME org.gnome.desktop.background picture-uri "$uri" "file:///old%20one.png"
round X-Cinnamon org.cinnamon.desktop.background picture-uri "$uri" "file:///old%20one.png"
round MATE org.mate.background picture-filename "$walls" "/old one.png"

export XDG_CURRENT_DESKTOP=GNOME
dark() { gsettings get org.gnome.desktop.background picture-uri-dark; }
gsettings reset org.gnome.desktop.background picture-uri
run --apply=wallpaper
ok '[ "$(dark)" = "'\''$uri/blood-drop.png'\''" ]' "GNOME: the dark style gets it too"
gsettings set org.gnome.desktop.background picture-uri file:///mine.png
run --uninstall=wallpaper
ok '[ "$(dark)" = "'\''file:///usr/dark.png'\''" ]' "GNOME: light and dark come back on their own"
ok '[ "$(gsettings get org.gnome.desktop.background picture-uri)" = "'\''file:///mine.png'\''" ]' "GNOME: the light one picked since stays"
run --only=wallpaper
gsettings set org.gnome.desktop.background picture-uri "$uri/blood-still.png"
run --uninstall=wallpaper
ok '[ "$(gsettings get org.gnome.desktop.background picture-uri)" = "'\''file:///usr/light.png'\''" ]' "GNOME: picked by hand, uninstall goes back to the default"

# ---- XFCE
export XDG_CURRENT_DESKTOP=XFCE
xf() { xfconf-query -c xfce4-desktop "$@" 2> /dev/null; }
if command -v xfconf-query > /dev/null && xf -p /test -n -t int -s 1; then
    one=/backdrop/screen0/monitorDP-1/workspace0 two=/backdrop/screen0/monitorHDMI-1/workspace0
    xf -p "$one/last-image" -n -t string -s "/old one.png"
    xf -p "$one/image-style" -n -t int -s 3
    xf -p "$two/last-image" -n -t string -s /other.png
    run --apply=wallpaper
    ok '[ "$(xf -p "$one/last-image")" = "$walls/blood-drop.png" ] && [ "$(xf -p "$two/last-image")" = "$walls/blood-drop.png" ]' "XFCE: every monitor gets it"
    ok '[ "$(xf -p "$one/image-style")" = 5 ]' "XFCE: zoomed"
    run --apply=wallpaper --wallpaper=blood-drip
    xf -p "$two/last-image" -s /since.png
    run --uninstall=wallpaper
    ok '[ "$(xf -p "$one/last-image")" = "/old one.png" ] && [ "$(xf -p "$one/image-style")" = 3 ]' "XFCE: uninstall puts the old one back"
    ok '[ "$(xf -p "$two/last-image")" = /since.png ]' "XFCE: a wallpaper picked since stays"
    xf -p /backdrop -r -R
    run --apply=wallpaper
    ok 'xf -l -v | grep -q "last-image .*blood-drop.png"' "XFCE: sets it where nothing was set yet"
    run --uninstall=wallpaper
    ok '! xf -l | grep -q last-image' "XFCE: and takes it away again"
else
    echo "skipped: XFCE, xfconf-query does not work here"
fi

# ---- KDE and the rest
export XDG_CURRENT_DESKTOP=KDE
printf '#!/bin/sh\nprintf "%%s" "$1" > "%s/kde"\n' "$box" > "$box/bin/plasma-apply-wallpaperimage"
chmod +x "$box/bin/plasma-apply-wallpaperimage"
run --apply=wallpaper --wallpaper=blood-still
ok '[ "$(cat "$box/kde")" = "$walls/blood-still.png" ] && grep -q "your desktop now uses it" "$box/out"' "KDE: hands the file to Plasma's own tool"
mkdir -p "$HOME/.config"
echo "Image=file://$walls/blood-still.png" > "$HOME/.config/plasma-org.kde.plasma.desktop-appletsrc"
run --uninstall=wallpaper
ok 'grep -q "Pick another" "$box/out"' "KDE: uninstall says to pick another"
rm "$HOME/.config/plasma-org.kde.plasma.desktop-appletsrc"
run --uninstall=wallpaper
ok '! grep -q "Pick another" "$box/out"' "KDE: and only when it is in use"
export XDG_CURRENT_DESKTOP=sway
run --apply=wallpaper
ok 'grep -q "pick one from $walls" "$box/out"' "other desktops: says where the files are"
run --uninstall
ok '[ -z "$(find "$XDG_DATA_HOME" -type f)" ]' "uninstall leaves no files"
