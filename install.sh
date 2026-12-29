#!/usr/bin/env bash
# Installs Bloodicons for this user. No sudo.
#
#   curl -fsSL https://raw.githubusercontent.com/santhoshkammari/bloodicons/main/install.sh | bash
#
# Options go after "bash -s --":
#   --apply        also switch the desktop to Bloodicons
#   --keep-logos   brand apps (Chrome, VS Code, Slack ...) keep their own icons
#   --cover-all    give every other installed app a picture by its category
#   --no-pinned    leave launchers with a fixed icon file alone (Firefox from Snap, JetBrains ...)
#   --uninstall    remove everything this script added
set -euo pipefail

REPO=santhoshkammari/bloodicons
NAME=Bloodicons
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
THEME="$DATA/icons/$NAME"
STATE="$DATA/bloodicons"
LAUNCHERS="$DATA/applications"
SYSTEM_LAUNCHERS="${BLOODICONS_SYSTEM_LAUNCHERS:-/var/lib/snapd/desktop/applications:/usr/local/share/applications:/usr/share/applications}"
FLATPAK_LAUNCHERS="${BLOODICONS_FLATPAK_LAUNCHERS:-/var/lib/flatpak/exports/share/applications:$DATA/flatpak/exports/share/applications}"

apply=no logos=no all=no pinned=yes remove=no
work=

fail() { echo "bloodicons: $*" >&2; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }

desktop() {
    case "$(echo "${XDG_CURRENT_DESKTOP:-}" | tr '[:upper:]' '[:lower:]')" in
        *cinnamon*) echo cinnamon ;;
        *mate*) echo mate ;;
        *xfce*) echo xfce ;;
        *kde*) echo kde ;;
        *lxqt*) echo lxqt ;;
        *gnome* | *unity* | *budgie* | *pop*) echo gnome ;;
        *) echo other ;;
    esac
}

schema() {
    case "$(desktop)" in
        cinnamon) echo org.cinnamon.desktop.interface ;;
        mate) echo org.mate.interface ;;
        *) echo org.gnome.desktop.interface ;;
    esac
}

kde_tool() {
    local tool
    for tool in /usr/libexec/plasma-changeicons /usr/lib/*/libexec/plasma-changeicons \
        /usr/lib/plasma-changeicons /usr/lib64/libexec/plasma-changeicons /usr/lib/*/libexec/kf5/plasma-changeicons; do
        if [ -x "$tool" ]; then echo "$tool"; return; fi
    done
}

# What to fall back on for the icons this theme leaves to the desktop, like toolbar buttons.
parents() {
    case "$(desktop)" in
        kde | lxqt) echo breeze-dark,breeze,Adwaita,hicolor ;;
        *) if [ -d /usr/share/icons/Yaru ]; then echo Yaru,Adwaita,gnome,hicolor; else echo Adwaita,gnome,breeze,hicolor; fi ;;
    esac
}

fetch() {
    local here=
    if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; fi
    if [ -n "$here" ] && [ -f "$here/$NAME/index.theme" ]; then
        cp -R "$here/$NAME" "$work/$NAME"
        return
    fi
    have curl || fail "curl is missing"
    have tar || fail "tar is missing"
    echo "fetching the icons"
    curl -fsSL "https://codeload.github.com/$REPO/tar.gz/refs/heads/main" | tar -xz -C "$work" --strip-components=1
    [ -f "$work/$NAME/index.theme" ] || fail "the download has no icons in it, nothing installed"
}

drop_logos() {
    local icon style
    while IFS= read -r icon; do
        for style in scalable small; do rm -f "$work/$NAME/$style/apps/$icon.svg"; done
    done < "$work/$NAME/brands.txt"
}

refresh() {
    if [ -d "$THEME" ]; then
        touch "$THEME"
        for tool in gtk-update-icon-cache gtk4-update-icon-cache; do
            if have "$tool"; then "$tool" -q -f -t -i "$THEME" >/dev/null 2>&1 || true; break; fi
        done
    fi
    rm -f "${XDG_CACHE_HOME:-$HOME/.cache}/icon-cache.kcache"
    if have update-desktop-database && [ -d "$LAUNCHERS" ]; then update-desktop-database "$LAUNCHERS" >/dev/null 2>&1 || true; fi
}

# The name in this theme that fits a launcher, tried on its file name, then its icon file, then its window class.
theme_name() {
    local file="$1" icon="$2" base guess form class
    base="$(basename "$file" .desktop)"
    icon="$(basename "$icon")"
    icon="${icon%.*}"
    class="$(sed -n 's/^StartupWMClass=//p' "$file" | head -n 1)"
    for guess in "$base" "${base#*_}" "${base%%_*}" "$icon" "$class"; do
        for form in "$guess" "${guess,,}"; do
            case "$form" in '' | */* | blood-*) continue ;; esac
            if [ -e "$THEME/scalable/apps/$form.svg" ]; then echo "$form"; return; fi
        done
    done
}

# Some launchers name an icon file, so no icon theme can reach them. Point those at the theme.
unpin() {
    local folder file icon name mine count=0 kind
    mkdir -p "$STATE" "$LAUNCHERS"
    while IFS= read -r -d : folder; do
        [ -d "$folder" ] || continue
        for file in "$folder"/*.desktop; do
            [ -f "$file" ] || continue
            icon="$(sed -n 's/^Icon=//p' "$file" | head -n 1)"
            case "$icon" in /*) ;; *) continue ;; esac
            mine="$LAUNCHERS/$(basename "$file")"
            if [ "$file" != "$mine" ] && [ -e "$mine" ]; then continue; fi
            name="$(theme_name "$file" "$icon")"
            [ -n "$name" ] || continue
            if [ "$file" = "$mine" ]; then
                if [ ! -w "$file" ] || [ -L "$file" ]; then continue; fi
                kind=edited
            else
                kind=copied
            fi
            awk -v name="$name" -v kind="$kind" -v old="$icon" '
                { print_line = $0 }
                /^Icon=/ && !done { print "Icon=" name; print "X-Bloodicons-" kind "=" old; done = 1; next }
                { print print_line }' "$file" > "$work/launcher"
            cat "$work/launcher" > "$mine"
            keep_original "$icon" "$name"
            count=$((count + 1))
        done
    done <<< "$SYSTEM_LAUNCHERS:$LAUNCHERS:"
    if [ "$count" -gt 0 ]; then echo "$count launchers with a fixed icon file now follow the icon theme"; fi
}

# The picture for an app this theme does not know, from the first category that says something.
by_category() {
    case ";$1" in
        *\;Game\;*) echo applications-games ;;
        *\;TerminalEmulator\;*) echo utilities-terminal ;;
        *\;WebBrowser\;*) echo web-browser ;;
        *\;Email\;*) echo internet-mail ;;
        *\;InstantMessaging\;* | *\;Chat\;* | *\;IRCClient\;*) echo blood-chat ;;
        *\;FileTransfer\;* | *\;P2P\;*) echo blood-download-manager ;;
        *\;TextEditor\;*) echo text-editor ;;
        *\;IDE\;* | *\;Development\;*) echo applications-development ;;
        *\;Player\;*Video\;* | *\;Video\;*) echo video-player ;;
        *\;Audio\;* | *\;Music\;* | *\;AudioVideo\;*) echo blood-music-player ;;
        *\;Photography\;* | *\;Viewer\;*Graphics\;* | *\;Graphics\;*Viewer\;*) echo image-viewer ;;
        *\;Graphics\;*) echo blood-paint ;;
        *\;Science\;* | *\;Math\;*) echo spyder ;;
        *\;Education\;*) echo blood-education ;;
        *\;Office\;*) echo blood-office-suite ;;
        *\;Network\;*) echo blood-network-wired ;;
        *\;Settings\;* | *\;System\;*) echo preferences-system ;;
        *) echo application-default-icon ;;
    esac
}

cover_all() {
    local folder file icon kind style picture count=0
    while IFS= read -r -d : folder; do
        for file in "$folder"/*.desktop; do
            [ -f "$file" ] || continue
            if grep -q '^NoDisplay=true' "$file"; then continue; fi
            icon="$(sed -n 's/^Icon=//p' "$file" | head -n 1)"
            case "$icon" in /*) icon="$(basename "$file" .desktop)" ;; '' | */*) continue ;; esac
            if find "$THEME/small" -name "$icon.svg" | grep -q .; then continue; fi
            if [ "$logos" = yes ] && grep -qxF -- "$icon" "$THEME/brands.txt"; then continue; fi
            kind="$(sed -n 's/^Categories=//p' "$file" | head -n 1)"
            picture="$(by_category "$kind;")"
            for style in scalable small; do
                if [ -e "$THEME/$style/apps/$picture.svg" ]; then ln -s "$picture.svg" "$THEME/$style/apps/$icon.svg"; fi
            done
            count=$((count + 1))
        done
    done <<< "$SYSTEM_LAUNCHERS:$FLATPAK_LAUNCHERS:$LAUNCHERS:"
    echo "$count more apps got a picture by their category"
}

# So that the app still has an icon when another theme is picked.
keep_original() {
    local folder="$DATA/icons/hicolor/256x256/apps" link
    case "$1" in *.svg) folder="$DATA/icons/hicolor/scalable/apps" ;; *.png) ;; *) return 0 ;; esac
    link="$folder/$2.${1##*.}"
    if [ -e "$link" ] || [ -L "$link" ] || [ ! -f "$1" ]; then return 0; fi
    mkdir -p "$folder"
    ln -s "$1" "$link"
    echo "$link" >> "$STATE/links"
}

repin() {
    local file link
    for file in "$LAUNCHERS"/*.desktop; do
        [ -f "$file" ] || continue
        if grep -q '^X-Bloodicons-copied=' "$file"; then
            rm -f "$file"
        elif grep -q '^X-Bloodicons-edited=' "$file"; then
            awk '
                /^Icon=/ && !held { held = $0; next }
                /^X-Bloodicons-edited=/ { sub(/^X-Bloodicons-edited=/, "Icon="); print; next }
                { print }' "$file" > "$work/launcher"
            cat "$work/launcher" > "$file"
        fi
    done
    if [ -f "$STATE/links" ]; then
        while IFS= read -r link; do if [ -L "$link" ]; then rm -f "$link"; fi; done < "$STATE/links"
        rm -f "$STATE/links"
    fi
    rmdir "$STATE" 2>/dev/null || true
}

remove_theme() {
    [ -e "$THEME" ] || return 0
    grep -qx "Name=$NAME" "$THEME/index.theme" 2>/dev/null || fail "$THEME is not mine, so I left it alone"
    rm -rf "${THEME:?}"
}

switch() {
    local tool
    case "$(desktop)" in
        kde)
            tool="$(kde_tool)"
            [ -n "$tool" ] || return 1
            "$tool" "$NAME" ;;
        xfce) xfconf-query -c xsettings -p /Net/IconThemeName -n -t string -s "$NAME" ;;
        lxqt | other) return 1 ;;
        *) gsettings set "$(schema)" icon-theme "$NAME" ;;
    esac
}

how_to_pick() {
    echo
    echo "Now pick $NAME:"
    case "$(desktop)" in
        kde) echo "  System Settings > Colors & Themes > Icons" ;;
        xfce) echo "  Settings > Appearance > Icons" ;;
        cinnamon) echo "  System Settings > Themes > Icons" ;;
        mate) echo "  Control Center > Appearance > Customize > Icons" ;;
        lxqt) echo "  LXQt settings > Appearance > Icons Theme" ;;
        *)
            echo "  GNOME Tweaks > Appearance > Icons, or run:"
            echo "  gsettings set org.gnome.desktop.interface icon-theme $NAME" ;;
    esac
}

uninstall() {
    if have gsettings && [ "$(gsettings get "$(schema)" icon-theme 2>/dev/null)" = "'$NAME'" ]; then
        gsettings reset "$(schema)" icon-theme || true
    fi
    repin
    remove_theme
    refresh
    echo "$NAME is removed"
}

main() {
    local option
    for option in "$@"; do
        case "$option" in
            --apply) apply=yes ;;
            --keep-logos) logos=yes ;;
            --cover-all) all=yes ;;
            --no-pinned) pinned=no ;;
            --uninstall) remove=yes ;;
            *) fail "I don't know the option $option" ;;
        esac
    done
    [ "$(uname -s)" = Linux ] || fail "this is for Linux"
    work="$(mktemp -d)"
    trap 'rm -rf "${work:?}"' EXIT
    if [ "$remove" = yes ]; then uninstall; return; fi

    fetch
    sed -i "s/^Inherits=.*/Inherits=$(parents)/" "$work/$NAME/index.theme"
    if [ "$logos" = yes ]; then drop_logos; fi
    repin
    remove_theme
    mkdir -p "$DATA/icons"
    mv "$work/$NAME" "$THEME"
    if [ "$all" = yes ]; then cover_all; fi
    if [ "$pinned" = yes ]; then unpin; fi
    refresh
    echo "$NAME is installed in $THEME"
    if [ "$apply" = yes ] && switch; then echo "and your desktop now uses it"; else how_to_pick; fi
}

main "$@"
