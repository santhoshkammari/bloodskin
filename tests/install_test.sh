#!/usr/bin/env bash
# Installs into a throwaway home, checks the result, removes it and checks that nothing is left.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
box="$(mktemp -d)"
trap 'rm -rf "${box:?}"' EXIT
export HOME="$box/home" XDG_DATA_HOME="$box/home/.local/share" XDG_CACHE_HOME="$box/home/.cache" XDG_CONFIG_HOME="$box/home/.config"
export GSETTINGS_BACKEND=memory   # so that a test never reaches the real desktop
export BLOODSKIN_SYSTEM_LAUNCHERS="$box/snap:$box/usr" BLOODSKIN_FLATPAK_LAUNCHERS="$box/none"
# shellcheck disable=SC2034 # used inside the checks
theme="$XDG_DATA_HOME/icons/Bloodskin"
launchers="$XDG_DATA_HOME/applications"
mkdir -p "$launchers" "$box/snap" "$box/usr" "$box/art"
touch "$box/art/default256.png" "$box/art/pycharm.svg" "$box/art/odd.png"

entry() { printf '[Desktop Entry]\nType=Application\nName=%s\nIcon=%s\nExec=true\n%s' "$2" "$3" "${4:-}" > "$1"; }
entry "$box/snap/firefox_firefox.desktop" Firefox "$box/art/default256.png" $'\n[Desktop Action new]\nName=New\nIcon=stay\n'
entry "$box/usr/unknown-tool.desktop" Unknown "$box/art/odd.png" $'Categories=Office;\n'
entry "$box/usr/vlc.desktop" VLC vlc
entry "$launchers/jetbrains-pycharm.desktop" PyCharm "$box/art/pycharm.svg"
cp "$launchers/jetbrains-pycharm.desktop" "$box/before"

ok() { if eval "$1"; then echo "ok   $2"; else echo "FAIL $2"; exit 1; fi; }

# The pack was called Bloodicons at first. Leave what that version left.
old="$XDG_DATA_HOME/icons/Bloodicons"
mkdir -p "$old" "$XDG_DATA_HOME/bloodicons" "$XDG_DATA_HOME/icons/hicolor/256x256/apps"
printf '[Icon Theme]\nName=Bloodicons\n' > "$old/index.theme"
sed "s|^Icon=/.*default256.png|Icon=firefox\nX-Bloodicons-copied=$box/art/default256.png|" "$box/snap/firefox_firefox.desktop" > "$launchers/firefox_firefox.desktop"
sed "s|^Icon=.*|Icon=jetbrains-pycharm\nX-Bloodicons-edited=$box/art/pycharm.svg|" "$box/before" > "$launchers/jetbrains-pycharm.desktop"
ln -s "$box/art/default256.png" "$XDG_DATA_HOME/icons/hicolor/256x256/apps/firefox.png"
echo "$XDG_DATA_HOME/icons/hicolor/256x256/apps/firefox.png" > "$XDG_DATA_HOME/bloodicons/links"

for round in first second; do
    "$here/install.sh" --only=icons > "$box/out"
    ok '[ ! -e "$old" ] && [ ! -e "$XDG_DATA_HOME/bloodicons" ] && ! grep -rq Bloodicons "$launchers"' "$round install: nothing is left of Bloodicons"
    ok '[ -e "$theme/scalable/apps/org.mozilla.firefox.svg" ]' "$round install: icons are there"
    ok '[ -z "$(find "$theme" -xtype l)" ]' "$round install: no broken links"
    ok 'grep -qx "Icon=firefox" "$launchers/firefox_firefox.desktop"' "$round install: Snap Firefox follows the theme"
    ok 'grep -qx "Icon=stay" "$launchers/firefox_firefox.desktop"' "$round install: other icons in the launcher stay"
    ok 'grep -qx "Icon=jetbrains-pycharm" "$launchers/jetbrains-pycharm.desktop"' "$round install: PyCharm follows the theme"
    ok '[ ! -e "$launchers/unknown-tool.desktop" ] && [ ! -e "$launchers/vlc.desktop" ]' "$round install: other launchers are left alone"
    ok '[ -L "$XDG_DATA_HOME/icons/hicolor/256x256/apps/firefox.png" ]' "$round install: the original icon stays as a fallback"
done
"$here/install.sh" --only=icons --keep-logos > /dev/null
ok '[ ! -e "$theme/scalable/apps/google-chrome.svg" ] && [ -e "$theme/scalable/apps/org.gnome.Nautilus.svg" ]' "--keep-logos drops brand apps only"
ok '[ -z "$(find "$theme" -xtype l)" ]' "--keep-logos leaves no broken links"
"$here/install.sh" --only=icons --cover-all > /dev/null
ok '[ "$(readlink "$theme/small/apps/unknown-tool.svg")" = blood-office-suite.svg ] && grep -qx "Icon=unknown-tool" "$launchers/unknown-tool.desktop"' "--cover-all gives the rest a picture by category"
ok '[ -z "$(find "$theme" -xtype l)" ]' "--cover-all leaves no broken links"
ok '! "$here/install.sh" --only=nothing 2> /dev/null && ! "$here/install.sh" --only= 2> /dev/null' "an unknown part is refused"
"$here/install.sh" --uninstall=icons > /dev/null
ok '[ ! -e "$theme" ]' "--uninstall=icons removes the icons"
"$here/install.sh" --only=icons > /dev/null
ok '[ -e "$theme/index.theme" ]' "--only=icons installs the icons"
"$here/install.sh" --uninstall > /dev/null
ok '[ ! -e "$theme" ] && [ ! -e "$launchers/firefox_firefox.desktop" ] && [ ! -e "$XDG_DATA_HOME/bloodskin" ]' "uninstall removes what was added"
ok 'cmp -s "$launchers/jetbrains-pycharm.desktop" "$box/before"' "uninstall puts edited launchers back"
ok '[ -z "$(find "$XDG_DATA_HOME/icons" -type l)" ]' "uninstall removes the fallback links"
