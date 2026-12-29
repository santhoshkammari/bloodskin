#!/usr/bin/env bash
# Installs Bloodskin for this user. No sudo. Your desktop stays as it is until you use --apply.
#
#   curl -fsSL https://raw.githubusercontent.com/santhoshkammari/bloodskin/main/install.sh | bash
#
# Options go after "bash -s --":
#   --only=LIST       install just these parts, like --only=icons
#   --apply           also switch the desktop to the icons
#   --apply=LIST      install and switch to just these parts, --apply=all for everything
#   --uninstall       remove everything this script added
#   --uninstall=LIST  remove just these parts
#
# For the icons:
#   --keep-logos      brand apps (Chrome, VS Code, Slack ...) keep their own icons
#   --cover-all       give every other installed app a picture by its category
#   --no-pinned       leave launchers with a fixed icon file alone (Firefox from Snap, JetBrains ...)
#
# For the wallpaper:
#   --wallpaper=NAME  the one to switch to: blood-drop (the default), blood-drip, blood-moon or blood-still
set -euo pipefail

REPO=santhoshkammari/bloodskin
NAME=Bloodskin
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
THEME="$DATA/icons/$NAME"
STATE="$DATA/bloodskin"
OLD=Bloodicons   # what this pack was called at first. Its icons are replaced by these.
LAUNCHERS="$DATA/applications"
SYSTEM_LAUNCHERS="${BLOODSKIN_SYSTEM_LAUNCHERS:-/var/lib/snapd/desktop/applications:/usr/local/share/applications:/usr/share/applications}"
FLATPAK_LAUNCHERS="${BLOODSKIN_FLATPAK_LAUNCHERS:-/var/lib/flatpak/exports/share/applications:$DATA/flatpak/exports/share/applications}"

# A part NAME is the functions install_NAME, apply_NAME, pick_NAME and remove_NAME below.
PARTS="icons wallpaper cursor terminal"

logos=no all=no pinned=yes
work=   # a throwaway folder
from=   # where the files to install are: the checkout this script is in, or the download in $work

fail() { echo "bloodskin: $*" >&2; exit 1; }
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

# Remembers what the desktop used before a part was switched on: keep_before NAME VALUE
keep_before() {
    if [ -e "$STATE/before-$1" ]; then return 0; fi
    mkdir -p "$STATE"
    printf '%s\n' "$2" > "$STATE/before-$1"
}

# Prints what keep_before kept, and forgets it. Fails when there is nothing.
take_before() {
    [ -f "$STATE/before-$1" ] || return 1
    cat "$STATE/before-$1"
    rm -f "$STATE/before-$1"
}

fetch() {
    local here=
    if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; fi
    if [ -n "$here" ] && [ -f "$here/$NAME/index.theme" ]; then
        from="$here"
        return
    fi
    have curl || fail "curl is missing"
    have tar || fail "tar is missing"
    echo "fetching the files"
    curl -fsSL "https://codeload.github.com/$REPO/tar.gz/refs/heads/main" | tar -xz -C "$work" --strip-components=1
    [ -f "$work/$NAME/index.theme" ] || fail "the download has no icons in it, nothing installed"
    from="$work"
}

# ---- icons ------------------------------------------------------------------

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
                /^Icon=/ && !done { print "Icon=" name; print "X-Bloodskin-" kind "=" old; done = 1; next }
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

# Undoes what this script did to launchers, under both names it has had.
repin() {
    local file link links
    for file in "$LAUNCHERS"/*.desktop; do
        [ -f "$file" ] || continue
        if grep -Eq "^X-($NAME|$OLD)-copied=" "$file"; then
            rm -f "$file"
        elif grep -Eq "^X-($NAME|$OLD)-edited=" "$file"; then
            awk -v mark="^X-($NAME|$OLD)-edited=" '
                /^Icon=/ && !held { held = $0; next }
                $0 ~ mark { sub(mark, "Icon="); print; next }
                { print }' "$file" > "$work/launcher"
            cat "$work/launcher" > "$file"
        fi
    done
    for links in "$STATE/links" "$DATA/${OLD,,}/links"; do
        [ -f "$links" ] || continue
        while IFS= read -r link; do if [ -L "$link" ]; then rm -f "$link"; fi; done < "$links"
        rm -f "$links"
    done
    rmdir "$DATA/${OLD,,}" 2>/dev/null || true
}

remove_theme() {
    local name
    for name in "$OLD" "$NAME"; do
        [ -e "$DATA/icons/$name" ] || continue
        if grep -qx "Name=$name" "$DATA/icons/$name/index.theme" 2>/dev/null; then
            rm -rf "${DATA:?}/icons/$name"
        elif [ "$name" = "$NAME" ]; then
            fail "$THEME is not mine, so I left it alone"
        fi
    done
}

# The icon theme the desktop uses now.
icons_now() {
    local name=
    case "$(desktop)" in
        kde) sed -n '/^\[Icons\]/,/^\[/s/^Theme=//p' "${XDG_CONFIG_HOME:-$HOME/.config}/kdeglobals" 2>/dev/null | head -n 1 || true ;;
        xfce) xfconf-query -c xsettings -p /Net/IconThemeName 2>/dev/null || true ;;
        *)
            have gsettings || return 0
            name="$(gsettings get "$(schema)" icon-theme 2>/dev/null || true)"
            name="${name#\'}"
            echo "${name%\'}" ;;
    esac
}

install_icons() {
    local before
    [ "$from" = "$work" ] || cp -R "$from/$NAME" "$work/$NAME"
    sed -i "s/^Inherits=.*/Inherits=$(parents)/" "$work/$NAME/index.theme"
    if [ "$logos" = yes ]; then drop_logos; fi
    before="$(icons_now)"
    repin
    remove_theme
    mkdir -p "$DATA/icons"
    mv "$work/$NAME" "$THEME"
    if [ "$all" = yes ]; then cover_all; fi
    if [ "$pinned" = yes ]; then unpin; fi
    refresh
    echo "icons: installed in $THEME"
    if [ "$before" = "$OLD" ] && apply_icons; then echo "icons: they replace $OLD, and your desktop now uses them"; fi
}

apply_icons() {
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

pick_icons() {
    if [ "$(icons_now)" = "$NAME" ]; then return; fi
    echo "To use the icons, pick $NAME:"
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

remove_icons() {
    case "$(icons_now)" in
        "$NAME" | "$OLD") if have gsettings; then gsettings reset "$(schema)" icon-theme 2>/dev/null || true; fi ;;
    esac
    repin
    remove_theme
    refresh
    echo "icons: removed"
}

# ---- wallpaper --------------------------------------------------------------

WALLS="$DATA/backgrounds/bloodskin"
WALLPAPERS="blood-drop blood-drip blood-moon blood-still"
wallpaper=   # the one to switch to: blood-drop, or the one of ours that is already on

wallpaper_named() {
    grep -xF -- "$1" <<< "${WALLPAPERS// /$'\n'}" || fail "I don't know the wallpaper $1, only: $WALLPAPERS"
}

file_uri() {
    local LC_ALL=C path="$1" i char
    printf 'file://'
    for ((i = 0; i < ${#path}; i++)); do
        char="${path:i:1}"
        case "$char" in [a-zA-Z0-9/._~-]) printf '%s' "$char" ;; *) printf '%%%02X' "'$char" ;; esac
    done
}

# So that the wallpaper pickers of GNOME and MATE list them.
wallpaper_list() {
    local file="$DATA/$1-background-properties/bloodskin.xml" name words path
    mkdir -p "${file%/*}"
    {
        echo '<?xml version="1.0" encoding="UTF-8"?>'
        echo "<!DOCTYPE wallpapers SYSTEM \"$1-wp-list.dtd\">"
        echo '<wallpapers>'
        for name in $WALLPAPERS; do
            read -ra words <<< "${name//-/ }"
            path="$(sed 's/&/\&amp;/g; s/</\&lt;/g; s/>/\&gt;/g' <<< "$WALLS/$name.png")"
            echo '  <wallpaper deleted="false">'
            echo "    <name>${words[*]^}</name>"
            echo "    <filename>$path</filename>"
            if [ "$1" = gnome ]; then echo "    <filename-dark>$path</filename-dark>"; fi
            echo '    <options>zoom</options>'
            echo '    <shade_type>solid</shade_type>'
            echo '    <pcolor>#0a0a0a</pcolor>'
            echo '    <scolor>#0a0a0a</scolor>'
            echo '  </wallpaper>'
        done
        echo '</wallpapers>'
    } > "$file"
}

# KDE wants a folder for each. It skips links that lead out of that folder, so this is the same file under a second name.
wallpaper_package() {
    local folder="$DATA/wallpapers/bloodskin-$1" words
    read -ra words <<< "${1//-/ }"
    mkdir -p "$folder/contents/images"
    ln -f "$WALLS/$1.png" "$folder/contents/images/3840x2160.png" 2>/dev/null ||
        cp "$WALLS/$1.png" "$folder/contents/images/3840x2160.png"
    cat > "$folder/metadata.json" <<END
{
    "KPackageStructure": "Wallpaper/Images",
    "KPlugin": {
        "Authors": [{ "Name": "Bloodskin" }],
        "Id": "bloodskin-$1",
        "License": "MIT",
        "Name": "${words[*]^}"
    }
}
END
}

# The settings that hold a wallpaper on this desktop, one per line: where, then the key.
wallpaper_keys() {
    local where=org.gnome.desktop.background key=picture-uri screen found
    case "$(desktop)" in
        cinnamon) where=org.cinnamon.desktop.background ;;
        mate) where=org.mate.background key=picture-filename ;;
        xfce)
            have xfconf-query || return 0
            found="$(xfconf-query -c xfce4-desktop -l 2>/dev/null | grep '^/backdrop/.*/last-image$' || true)"
            if [ -z "$found" ] && have xrandr; then
                found="$(xrandr 2>/dev/null | sed -n 's|^\([^ ]*\) connected.*|/backdrop/screen0/monitor\1/workspace0/last-image|p' || true)"
            fi
            while IFS= read -r screen; do echo "xfce $screen"; done <<< "${found:-/backdrop/screen0/monitor0/workspace0/last-image}"
            return ;;
        kde | lxqt | other) return 0 ;;
    esac
    have gsettings || return 0
    found="$(gsettings list-keys "$where" 2>/dev/null || true)"
    for screen in "$key" picture-uri-dark; do
        if grep -qx -- "$screen" <<< "$found"; then echo "$where $screen"; fi
    done
}

# The settings that go with such a key, and what this wallpaper wants there.
wallpaper_extras() {
    case "$1" in
        xfce) printf '%s\t%s\n' "${2%/*}/image-style" 5 ;;
        *) if [ "$2" != picture-uri-dark ]; then printf '%s\t%s\n' picture-options zoom primary-color '#0a0a0a'; fi ;;
    esac
}

wallpaper_get() {
    case "$1" in
        xfce) xfconf-query -c xfce4-desktop -p "$2" 2>/dev/null || true ;;
        *) gsettings get "$1" "$2" 2>/dev/null || true ;;
    esac
}

wallpaper_set() {
    local type=string
    case "$1:$2" in
        xfce:*/image-style) type=int ;;
    esac
    case "$1" in
        xfce) xfconf-query -c xfce4-desktop -p "$2" -n -t "$type" -s "$3" ;;
        *) gsettings set "$1" "$2" "$3" ;;
    esac
}

# Sets it back to VALUE, or to nothing chosen when that is what it was.
wallpaper_restore() {
    case "$1" in
        xfce) if [ -n "$3" ]; then wallpaper_set "$1" "$2" "$3"; else xfconf-query -c xfce4-desktop -p "$2" -r; fi ;;
        *)
            gsettings reset "$1" "$2"
            if [ -n "$3" ] && [ "$(wallpaper_get "$1" "$2")" != "$3" ]; then gsettings set "$1" "$2" "$3"; fi ;;
    esac 2>/dev/null || true
}

wallpaper_is_mine() {
    case "$1" in *"$WALLS/"* | *"$(file_uri "$WALLS")/"*) return 0 ;; *) return 1 ;; esac
}

install_wallpaper() {
    local name kind
    [ -f "$from/wallpapers/blood-drop.png" ] || fail "the wallpapers are missing in $from"
    mkdir -p "$WALLS"
    for name in $WALLPAPERS; do
        cp "$from/wallpapers/$name.png" "$WALLS/.new"
        mv -f "$WALLS/.new" "$WALLS/$name.png"
        wallpaper_package "$name"
    done
    for kind in gnome mate; do wallpaper_list "$kind"; done
    echo "wallpaper: installed in $WALLS"
}

apply_wallpaper() {
    local file="$WALLS/${wallpaper:-blood-drop}.png" keys where key value extra now
    if [ "$(desktop)" = kde ]; then
        have plasma-apply-wallpaperimage && plasma-apply-wallpaperimage "$file" > /dev/null
        return
    fi
    keys="$(wallpaper_keys)"
    [ -n "$keys" ] || return 1
    while read -r where key; do
        now="$(wallpaper_get "$where" "$key")"
        if wallpaper_is_mine "$now"; then
            if [ -z "$wallpaper" ]; then continue; fi
        else
            rm -f "$STATE/before-wallpaper:$where:${key//\//:}"
            keep_before "wallpaper:$where:${key//\//:}" "$(
                printf '%s\t%s\n' "$key" "$now"
                while IFS=$'\t' read -r extra _; do
                    printf '%s\t%s\n' "$extra" "$(wallpaper_get "$where" "$extra")"
                done <<< "$(wallpaper_extras "$where" "$key")")"
        fi
        while IFS=$'\t' read -r extra value; do
            if [ -n "$extra" ]; then wallpaper_set "$where" "$extra" "$value" || return 1; fi
        done <<< "$(wallpaper_extras "$where" "$key")"
        value="$file"
        case "$key" in picture-uri*) value="$(file_uri "$file")" ;; esac
        wallpaper_set "$where" "$key" "$value" || return 1
    done <<< "$keys"
}

pick_wallpaper() {
    echo "To use a wallpaper, pick one from $WALLS:"
    case "$(desktop)" in
        kde) echo "  right-click the desktop > Desktop and Wallpaper" ;;
        xfce) echo "  Settings > Desktop > Background > Folder" ;;
        cinnamon) echo "  System Settings > Backgrounds > +, to add the folder" ;;
        mate) echo "  Control Center > Appearance > Background" ;;
        gnome) echo "  Settings > Appearance > Background" ;;
        *) echo "  in the settings of your desktop" ;;
    esac
    case "$(desktop)" in
        lxqt | other) ;;
        *) echo "  or run this again with --apply=wallpaper --wallpaper=NAME, from: $WALLPAPERS" ;;
    esac
}

remove_wallpaper() {
    local file where key first value name left=
    for file in "$STATE"/before-wallpaper:*; do
        [ -f "$file" ] || continue
        where="${file##*/before-wallpaper:}"
        where="${where%%:*}"
        IFS=$'\t' read -r first _ < "$file" || true
        if wallpaper_is_mine "$(wallpaper_get "$where" "$first")"; then
            while IFS=$'\t' read -r key value; do
                if [ -n "$key" ]; then wallpaper_restore "$where" "$key" "$value"; fi
            done <<< "$(take_before "${file##*/before-}")"
        else
            rm -f "$file"
        fi
    done
    # Picked by hand, so nothing was kept.
    while read -r where key; do
        if [ -n "$key" ] && wallpaper_is_mine "$(wallpaper_get "$where" "$key")"; then wallpaper_restore "$where" "$key" ''; fi
    done <<< "$(wallpaper_keys)"
    if grep -qsF -e "$WALLS/" -e "$DATA/wallpapers/bloodskin-" "${XDG_CONFIG_HOME:-$HOME/.config}/plasma-org.kde.plasma.desktop-appletsrc"; then left=yes; fi

    for name in $WALLPAPERS; do
        rm -f "$WALLS/$name.png"
        rm -rf "${DATA:?}/wallpapers/bloodskin-$name"
    done
    rm -f "$DATA/gnome-background-properties/bloodskin.xml" "$DATA/mate-background-properties/bloodskin.xml"
    for file in "$WALLS" "$DATA/backgrounds" "$DATA/wallpapers" "$DATA/gnome-background-properties" "$DATA/mate-background-properties"; do
        rmdir "$file" 2>/dev/null || true
    done
    echo "wallpaper: removed"
    if [ -n "$left" ]; then echo "  KDE was still set to it. Pick another: right-click the desktop > Desktop and Wallpaper"; fi
}

# ---- cursor -----------------------------------------------------------------

CURSOR="$NAME-cursor"
CURSOR_THEME="$DATA/icons/$CURSOR"
CURSOR_LINK="$HOME/.icons/$CURSOR"      # KDE's switcher and many X11 programs look only in ~/.icons

cursor_schema() {
    if [ "$(desktop)" = mate ]; then echo org.mate.peripherals-mouse; else schema; fi
}

# The cursor theme the desktop uses now.
cursor_now() {
    local file name=
    case "$(desktop)" in
        kde)
            for file in "${XDG_CONFIG_HOME:-$HOME/.config}"/{,kdedefaults/}kcminputrc; do
                [ -f "$file" ] || continue
                name="$(awk '/^\[/ { mouse = $0 == "[Mouse]" } mouse && sub(/^cursorTheme=/, "") { print; exit }' "$file")"
                if [ -n "$name" ]; then break; fi
            done
            echo "${name:-breeze_cursors}" ;;
        xfce) xfconf-query -c xsettings -p /Gtk/CursorThemeName 2>/dev/null || true ;;
        *)
            name="$(gsettings get "$(cursor_schema)" cursor-theme 2>/dev/null)" || return 0
            name="${name#\'}"
            echo "${name%\'}" ;;
    esac
}

set_cursor() {
    case "$(desktop)" in
        kde) plasma-apply-cursortheme "$1" > /dev/null ;;
        xfce) xfconf-query -c xsettings -p /Gtk/CursorThemeName -n -t string -s "$1" ;;
        *) gsettings set "$(cursor_schema)" cursor-theme "$1" ;;
    esac
}

remove_cursor_files() {
    if [ "$(readlink "$CURSOR_LINK" 2>/dev/null)" = "$CURSOR_THEME" ]; then
        rm -f "$CURSOR_LINK"
        rmdir "$HOME/.icons" 2>/dev/null || true
    fi
    [ -e "$CURSOR_THEME" ] || return 0
    grep -qx "Name=$CURSOR" "$CURSOR_THEME/index.theme" 2>/dev/null || fail "$CURSOR_THEME is not mine, so I left it alone"
    rm -rf "${CURSOR_THEME:?}"
}

install_cursor() {
    remove_cursor_files
    mkdir -p "$DATA/icons" "$HOME/.icons"
    cp -R "$from/$CURSOR" "$CURSOR_THEME"
    if [ ! -e "$CURSOR_LINK" ] && [ ! -L "$CURSOR_LINK" ]; then ln -s "$CURSOR_THEME" "$CURSOR_LINK"; fi
    echo "cursor: installed in $CURSOR_THEME"
}

apply_cursor() {
    local before
    case "$(desktop)" in
        kde) have plasma-apply-cursortheme || return 1 ;;
        xfce) have xfconf-query || return 1 ;;
        lxqt | other) return 1 ;;
        *) have gsettings || return 1 ;;
    esac
    before="$(cursor_now)"
    set_cursor "$CURSOR" || return 1
    if [ "$before" != "$CURSOR" ]; then
        rm -f "$STATE/before-cursor"
        keep_before cursor "$before"
    fi
    echo "cursor: programs that are open now may show the old one until you restart them or log in again"
}

pick_cursor() {
    echo "To use the cursor, pick $CURSOR:"
    case "$(desktop)" in
        kde) echo "  System Settings > Colors & Themes > Cursors" ;;
        xfce) echo "  Settings > Mouse and Touchpad > Theme" ;;
        cinnamon) echo "  System Settings > Themes > Mouse Pointer" ;;
        mate) echo "  Control Center > Appearance > Customize > Pointer" ;;
        lxqt) echo "  LXQt settings > Keyboard and Mouse > Cursor" ;;
        gnome)
            echo "  GNOME Tweaks > Appearance > Cursor, or run:"
            echo "  gsettings set org.gnome.desktop.interface cursor-theme $CURSOR" ;;
        *) echo "  in your desktop's settings, or set XCURSOR_THEME=$CURSOR where your session starts" ;;
    esac
    echo "  Programs that are open may need a restart, or log out and in once."
}

remove_cursor() {
    local before='' mine=no
    if [ "$(cursor_now)" = "$CURSOR" ]; then mine=yes; fi
    before="$(take_before cursor)" || true
    if [ "$mine" = yes ]; then
        case "$(desktop)" in
            kde) set_cursor "${before:-breeze_cursors}" || true ;;
            xfce)
                if [ -n "$before" ]; then
                    set_cursor "$before" || true
                else
                    xfconf-query -c xsettings -p /Gtk/CursorThemeName -r || true
                fi ;;
            *)
                gsettings reset "$(cursor_schema)" cursor-theme || true
                if [ -n "$before" ] && [ "$(cursor_now)" != "$before" ]; then set_cursor "$before" || true; fi ;;
        esac
    fi
    remove_cursor_files
    echo "cursor: removed"
}

# ---- terminal ---------------------------------------------------------------

# ---- all parts --------------------------------------------------------------

# The parts this version has, in order.
known() {
    local part
    for part in $PARTS; do if declare -F "install_$part" > /dev/null; then echo "$part"; fi; done
}

# "all" or a comma list, as one part per line in the order of PARTS.
parts_in() {
    local part
    if [ "$1" = all ]; then known; return; fi
    [ -n "$1" ] || fail "name the parts after the =, from: $(known | xargs)"
    for part in ${1//,/ }; do
        grep -qxF -- "$part" <<< "$(known)" || fail "I don't know the part $part, only: $(known | xargs)"
    done
    for part in $(known); do case ",$1," in *",$part,"*) echo "$part" ;; esac; done
}

main() {
    local option part only='' apply='' remove=''
    for option in "$@"; do
        case "$option" in
            --only=*) only="$(parts_in "${option#*=}")" ;;
            --apply) apply=bare ;;
            --apply=*) apply="$(parts_in "${option#*=}")" ;;
            --uninstall) remove="$(known)" ;;
            --uninstall=*) remove="$(parts_in "${option#*=}")" ;;
            --keep-logos) logos=yes ;;
            --cover-all) all=yes ;;
            --no-pinned) pinned=no ;;
            --wallpaper=*) wallpaper="$(wallpaper_named "${option#*=}")" ;;
            *) fail "I don't know the option $option" ;;
        esac
    done
    [ "$(uname -s)" = Linux ] || fail "this is for Linux"
    work="$(mktemp -d)"
    trap 'rm -rf "${work:?}"' EXIT
    if [ -n "$remove" ]; then
        for part in $remove; do "remove_$part"; done
        rmdir "$STATE" 2>/dev/null || true
        return
    fi

    # --apply alone means the icons, or the parts in --only. --apply=LIST alone installs just that list.
    if [ "$apply" = bare ]; then apply="${only:-icons}"; else only="${only:-$apply}"; fi
    fetch
    for part in ${only:-$(known)}; do "install_$part"; done
    for part in $apply; do
        if "apply_$part"; then echo "$part: your desktop now uses it"; else echo; "pick_$part"; fi
    done
    for part in ${only:-$(known)}; do
        if ! grep -qxF -- "$part" <<< "$apply"; then echo; "pick_$part"; fi
    done
}

main "$@"
