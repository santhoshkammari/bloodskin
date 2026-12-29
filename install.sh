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
PARTS="icons wallpaper cursor terminal browser"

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

CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"
COLOURS="$DATA/bloodskin-terminal"
KITTY="${KITTY_CONFIG_DIRECTORY:-$CONFIG/kitty}"
FLATPAKS="$HOME/.var/app"
SWITCHED="$STATE/before-terminal"                # what the settings were before: kind, where, key, ours, theirs
PROFILE=b100d1c0-0a0a-4a0a-8a0a-dc1f3af4f2ee     # as in src/terminal.py

# The terminals on this computer, one per line.
terminals() {
    has_schema org.gnome.Terminal.ProfilesList && have gnome-terminal && echo gnome-terminal
    if have ptyxis || [ -d "$FLATPAKS/app.devsuite.Ptyxis" ]; then echo ptyxis; fi
    if have kgx || have gnome-console; then echo gnome-console; fi
    if have konsole || have yakuake || [ -d "$FLATPAKS/org.kde.konsole" ]; then echo konsole; fi
    have xfce4-terminal && echo xfce4-terminal
    has_schema com.gexperts.Tilix.ProfilesList && have tilix && echo tilix
    if have kitty || [ -d "$KITTY" ]; then echo kitty; fi
    if have alacritty || [ -d "$CONFIG/alacritty" ]; then echo alacritty; fi
    if have foot || [ -d "$CONFIG/foot" ]; then echo foot; fi
    if have ghostty || [ -d "$CONFIG/ghostty" ]; then echo ghostty; fi
    if have wezterm || [ -d "$CONFIG/wezterm" ] || [ -e "$HOME/.wezterm.lua" ]; then echo wezterm; fi
    if have terminator || [ -d "$CONFIG/terminator" ]; then echo terminator; fi
    have xterm && echo xterm
    return 0
}

title() {
    case "$1" in
        gnome-terminal) echo "GNOME Terminal" ;;
        ptyxis) echo Ptyxis ;;
        gnome-console) echo "GNOME Console" ;;
        konsole) echo Konsole ;;
        xfce4-terminal) echo "XFCE Terminal" ;;
        tilix) echo Tilix ;;
        ghostty) echo Ghostty ;;
        alacritty) echo Alacritty ;;
        wezterm) echo WezTerm ;;
        terminator) echo Terminator ;;
        *) echo "$1" ;;
    esac
}

# "a, b, c" from lines.
listed() { paste -sd , - | sed 's/,/, /g'; }

has_schema() { have gsettings && gsettings list-keys "$1" > /dev/null 2>&1; }
has_key() { have gsettings && gsettings list-keys "$1" 2>/dev/null | grep -qx "$2"; }

put() {
    mkdir -p "$(dirname "$2")"
    cp "$from/terminal/$1" "$2"
}

# Settings, wherever they live. KIND is gsettings, xfconf or ini, WHERE is a schema, a channel or FILE|SECTION.
setting() { # get|set|reset KIND WHERE KEY [VALUE]
    local type=string
    case "$2" in
        gsettings)
            case "$1" in
                get) gsettings get "$3" "$4" 2>/dev/null ;;
                set) gsettings set "$3" "$4" "$5" 2>/dev/null ;;
                reset) gsettings reset "$3" "$4" 2>/dev/null ;;
            esac ;;
        xfconf)
            case "$1" in
                get) xfconf-query -c "$3" -p "$4" 2>/dev/null ;;
                set)
                    case "$5" in true | false) type=bool ;; esac
                    xfconf-query -c "$3" -p "$4" -n -t "$type" -s "$5" 2>/dev/null ;;
                reset) xfconf-query -c "$3" -p "$4" -r 2>/dev/null ;;
            esac ;;
        ini) ini "$1" "${3%|*}" "${3##*|}" "$4" "${5:-}" ;;
    esac
}

ini() { # get|set|reset FILE SECTION KEY [VALUE]
    if [ ! -e "$2" ]; then
        if [ "$1" != set ] || [ -L "$2" ]; then return 0; fi
        mkdir -p "$(dirname "$2")"
        : > "$2"
    fi
    if [ "$1" != get ] && [ ! -w "$2" ]; then return 1; fi
    # shellcheck disable=SC2094 # the file is read whole before it is written
    DO="$1" SECTION="[$3]" KEY="$4" VALUE="${5:-}" awk '
        BEGIN { act = ENVIRON["DO"]; key = ENVIRON["KEY"]; new = key "=" ENVIRON["VALUE"] }
        /^\[/ { inside = ($0 == ENVIRON["SECTION"]); if (inside && !head) head = NR }
        inside && index($0, key "=") == 1 { if (!at) at = NR; if (act == "get") { print substr($0, length(key) + 2); exit } }
        { line[NR] = $0 }
        END {
            if (act == "get") exit
            alone = head && at == head + 1 && (at == NR || line[at + 1] == "")
            for (i = 1; i <= NR; i++) {
                if (act == "set" && i == at) { print new; continue }
                if (act == "reset" && alone && (i == head || (i == head - 1 && line[i] == ""))) continue
                if (act == "reset" && i == at) continue
                print line[i]
                if (act == "set" && !at && i == head) print new
            }
            if (act == "set" && !head) { if (NR) print ""; print ENVIRON["SECTION"]; print new }
        }' "$2" > "$work/ini" || return 1
    if [ "$1" = get ]; then cat "$work/ini"; return; fi
    cat "$work/ini" > "$2"
    if [ "$1" = reset ] && [ ! -s "$2" ] && [ ! -L "$2" ]; then
        rm -f "$2"
        tidy "$(dirname "$2")" "$(dirname "$(dirname "$2")")"
    fi
}

# Changes a setting and keeps what it was, unless it is ours already: switch KIND WHERE KEY VALUE
switch() {
    local place="$1"$'\t'"$2"$'\t'"$3" now kept='' ours=''
    now="$(setting get "$1" "$2" "$3")" || now=''
    if [ -f "$SWITCHED" ]; then
        kept="$(awk -F '\t' -v place="$place" '$1 FS $2 FS $3 == place' "$SWITCHED")"
        ours="$(cut -f 4 <<< "$kept")"
    fi
    if [ -n "$kept" ] && [ "$now" = "$ours" ]; then now="$(cut -f 5- <<< "$kept")"; fi
    setting set "$1" "$2" "$3" "$4" || return 1
    ours="$(setting get "$1" "$2" "$3")" || return 1
    [ "$ours" = "$4" ] || return 1
    mkdir -p "$STATE"
    if [ -n "$kept" ]; then
        awk -F '\t' -v place="$place" '$1 FS $2 FS $3 != place' "$SWITCHED" > "$work/switched"
        cat "$work/switched" > "$SWITCHED"
    fi
    printf '%s\t%s\t%s\n' "$place" "$ours" "$now" >> "$SWITCHED"
}

# Puts back every setting that is still ours.
switch_back() {
    local kind where key ours theirs
    [ -f "$SWITCHED" ] || return 0
    while IFS=$'\t' read -r kind where key ours theirs <&3; do
        [ "$(setting get "$kind" "$where" "$key")" = "$ours" ] || continue
        if [ -z "$theirs" ]; then setting reset "$kind" "$where" "$key" || true; continue; fi
        if [ "$kind" = gsettings ]; then
            setting reset "$kind" "$where" "$key" || true
            [ "$(setting get "$kind" "$where" "$key")" != "$theirs" ] || continue
        fi
        setting set "$kind" "$where" "$key" "$theirs" || true
    done 3< "$SWITCHED"
    rm -f "$SWITCHED"
}

# Lines of ours at the end of a config file, between two marks: block_add FILE COMMENT_SIGN TEXT
# The first mark says when the file is ours too, or when the last line had no line break, so that block_drop can undo it.
block_add() {
    local note=
    block_drop "$1" || return 1
    if [ ! -e "$1" ]; then
        if [ -L "$1" ]; then return 1; fi
        mkdir -p "$(dirname "$1")"
        note=", new file"
    elif [ ! -w "$1" ] || [ ! -f "$1" ]; then
        return 1
    elif [ -n "$(tail -c 1 "$1" | tr -d '\0')" ]; then
        note=", line break added"
        echo >> "$1"
    fi
    printf '%s >>> bloodskin%s >>>\n%s\n%s <<< bloodskin <<<\n' "$2" "$note" "$3" "$2" >> "$1"
}

# In CSS a mark is a comment, so it ends in */
FIRST_MARK='>>> bloodskin.* >>>( \*/)?$'
LAST_MARK='<<< bloodskin <<<( \*/)?$'
has_block() { [ -f "$1" ] && grep -Eaq "$FIRST_MARK" "$1"; }

block_drop() {
    local first last mark
    has_block "$1" || return 0
    first="$(grep -Ean "$FIRST_MARK" "$1" | head -n 1 | cut -d : -f 1)"
    last="$(grep -Ean "$LAST_MARK" "$1" | head -n 1 | cut -d : -f 1)"
    if [ ! -w "$1" ] || [ "${last:-0}" -le "$first" ]; then
        echo "I can't take my lines out of $1, please delete the ones marked bloodskin"
        return 1
    fi
    mark="$(sed -n "${first}p" "$1")"
    head -n "$((first - 1))" "$1" > "$work/config"
    tail -n "+$((last + 1))" "$1" > "$work/rest"
    if [ ! -s "$work/rest" ]; then
        case "$mark" in
            *", line break added"*) head -c "$(($(wc -c < "$work/config") - 1))" "$work/config" > "$work/rest"; : > "$work/config" ;;
            *", new file"*)
                if [ ! -s "$work/config" ]; then
                    rm -f "$1"
                    tidy "$(dirname "$1")"
                    return
                fi ;;
        esac
    fi
    cat "$work/config" "$work/rest" > "$1"
}

# Removes folders that are empty now.
tidy() { rmdir -- "$@" 2>/dev/null || true; }

# GNOME Terminal and Tilix keep profiles the same way. These print the schema of the list and of one profile.
profile_list() { case "$1" in tilix) echo com.gexperts.Tilix.ProfilesList ;; *) echo org.gnome.Terminal.ProfilesList ;; esac; }
profile_place() {
    case "$1" in
        tilix) echo "com.gexperts.Tilix.Profile:/com/gexperts/Tilix/profiles/$2/" ;;
        *) echo "org.gnome.Terminal.Legacy.Profile:/org/gnome/terminal/legacy/profiles:/:$2/" ;;
    esac
}

# Adds the Bloodskin profile. A new one gets the font, size and so on of the profile in use.
profile_add() {
    local all mine used key value
    all="$(gsettings get "$(profile_list "$1")" list)"
    mine="$(profile_place "$1" "$PROFILE")"
    if [[ "$all" != *"'$PROFILE'"* ]]; then
        used="$(gsettings get "$(profile_list "$1")" default | tr -d "'")"
        gsettings list-recursively "$(profile_place "$1" "$used")" > "$work/used"
        gsettings list-recursively "$mine" > "$work/mine"
        while read -r _ key value <&3; do
            case "$key" in *color* | palette | visible-name | shortcut | automatic-switch) continue ;; esac
            gsettings set "$mine" "$key" "$value" 2>/dev/null || true
        done 3< <(grep -vxFf "$work/mine" "$work/used" || true)
    fi
    while IFS=$'\t' read -r key value <&3; do gsettings set "$mine" "$key" "$value" 2>/dev/null || true; done 3< "$from/terminal/gnome-terminal.tsv"
    if [[ "$all" != *"'$PROFILE'"* ]]; then
        case "$all" in *"[]") all="['$PROFILE']" ;; *) all="${all%]}, '$PROFILE']" ;; esac
        gsettings set "$(profile_list "$1")" list "$all" 2>/dev/null || true
    fi
}

profile_drop() {
    local list all first
    list="$(profile_list "$1")"
    has_schema "$list" || return 0
    all="$(gsettings get "$list" list)"
    [[ "$all" == *"'$PROFILE'"* ]] || return 0
    all="$(sed "s/, '$PROFILE'//; s/'$PROFILE', //; s/'$PROFILE'//" <<< "$all")"
    if [ "$(gsettings get "$list" default)" = "'$PROFILE'" ]; then
        first="$(sed -n "s/^\[\('[^']*'\).*/\1/p" <<< "$all")"
        if [ -n "$first" ]; then gsettings set "$list" default "$first" || true; else gsettings reset "$list" default || true; fi
    fi
    gsettings reset "$list" list 2>/dev/null || true
    if [ "$(gsettings get "$list" list)" != "$all" ] && [ "$all" != "[]" ]; then gsettings set "$list" list "$all" || true; fi
    gsettings reset-recursively "$(profile_place "$1" "$PROFILE")" 2>/dev/null || true
}

# Newer versions of GNOME Console keep colours of your own in one setting, a dictionary. Older ones have none.
console_drop() {
    local all
    has_key org.gnome.Console custom-liveries || return 0
    all="$(gsettings get org.gnome.Console custom-liveries)"
    [[ "$all" == *"'$PROFILE'"* ]] || return 0
    all="$(sed -E "s/'$PROFILE': <\{[^{}]*\{[^{}]*\}>[^{}]*\}>//; s/, , /, /; s/\{, /{/; s/, \}\$/}/" <<< "$all")"
    if [ "$all" = "{}" ]; then gsettings reset org.gnome.Console custom-liveries || true
    else gsettings set org.gnome.Console custom-liveries "$all" 2>/dev/null || true; fi
}

console_add() {
    local all
    has_key org.gnome.Console custom-liveries || return 0
    console_drop
    all="$(gsettings get org.gnome.Console custom-liveries)"
    case "$all" in *"{}") all="{" ;; *) all="${all%\}}, " ;; esac
    gsettings set org.gnome.Console custom-liveries "$all$(cat "$from/terminal/gnome-console.txt")}" 2>/dev/null || true
}

# Our Konsole profile builds on the one in use, so font and size stay.
konsole_profile() {
    local parent mine="$DATA/konsole/$NAME.profile"
    parent="$(ini get "$CONFIG/konsolerc" "Desktop Entry" DefaultProfile)"
    if [ "$parent" = "$NAME.profile" ]; then parent="$(ini get "$mine" General Parent)"; fi
    put konsole.profile "$mine"
    if [ -n "$parent" ]; then ini set "$mine" General Parent "$parent"; fi
}

# foot renamed its colour settings in 1.23 and 1.26 and refuses names it does not know.
foot_ini() {
    local version
    put foot.ini "$COLOURS/foot.ini"
    version="$(foot --version 2>/dev/null | sed -n 's/^foot version: \([0-9]*\)\.\([0-9]*\).*/\1 \2/p')"
    [ -n "$version" ] || return 0
    version=$((${version% *} * 1000 + ${version#* }))
    if [ "$version" -lt 1026 ]; then sed -i 's/^\[colors-dark\]/[colors]/' "$COLOURS/foot.ini"; fi
    if [ "$version" -lt 1023 ]; then
        printf '\n[cursor]\n%s\n' "$(sed -n 's/^cursor=/color=/p' "$COLOURS/foot.ini")" >> "$COLOURS/foot.ini"
        sed -i '/^cursor=/d' "$COLOURS/foot.ini"
    fi
}

install_terminal() {
    local one found
    found="$(terminals)"
    put escapes.sh "$COLOURS/escapes.sh"
    for one in $found; do
        case "$one" in
            gnome-terminal) profile_add "$one" ;;
            tilix)
                put tilix.json "$CONFIG/tilix/schemes/$NAME.json"
                profile_add "$one" ;;
            ptyxis)
                if have ptyxis; then put ptyxis.palette "$DATA/org.gnome.Ptyxis/palettes/$NAME.palette"; fi
                if [ -d "$FLATPAKS/app.devsuite.Ptyxis" ]; then put ptyxis.palette "$FLATPAKS/app.devsuite.Ptyxis/data/org.gnome.Ptyxis/palettes/$NAME.palette"; fi ;;
            gnome-console) console_add ;;
            konsole)
                put konsole.colorscheme "$DATA/konsole/$NAME.colorscheme"
                konsole_profile
                if [ -d "$FLATPAKS/org.kde.konsole" ]; then put konsole.colorscheme "$FLATPAKS/org.kde.konsole/data/konsole/$NAME.colorscheme"; fi ;;
            xfce4-terminal) put xfce4-terminal.theme "$DATA/xfce4/terminal/colorschemes/$NAME.theme" ;;
            kitty) put kitty.conf "$KITTY/themes/$NAME.conf" ;;
            ghostty) put ghostty "$CONFIG/ghostty/themes/$NAME" ;;
            wezterm) put wezterm.toml "$CONFIG/wezterm/colors/$NAME.toml" ;;
            foot) foot_ini ;;
            alacritty) put alacritty.toml "$COLOURS/alacritty.toml" ;;
            terminator) put terminator.conf "$COLOURS/terminator.conf" ;;
            xterm) put xterm.Xresources "$COLOURS/xterm.Xresources" ;;
        esac
    done
    if [ -n "$found" ]; then
        echo "terminal: installed in $COLOURS and for $(for one in $found; do title "$one"; done | listed)"
    else
        echo "terminal: installed in $COLOURS, but I found no terminal that I know"
    fi
}

use_xfce4_terminal() {
    local key value rc="$CONFIG/xfce4/terminal/terminalrc" old=no
    case "$(xfce4-terminal --version 2>/dev/null | head -n 1)" in "xfce4-terminal 0."* | "xfce4-terminal 1.0."*) old=yes ;; esac
    if [ "$old" = no ] && ! have xfconf-query; then echo "XFCE Terminal: I need xfconf-query for this"; return 1; fi
    while IFS='=' read -r key value <&3; do
        case "$key" in Color* | Tab*) ;; *) continue ;; esac
        if [ "$old" = yes ]; then
            switch ini "$rc|Configuration" "$key" "$value" || return 1
        else
            case "$value" in TRUE | FALSE) value="${value,,}" ;; esac
            switch xfconf xfce4-terminal "/$(sed 's/\([A-Z]\)/-\l\1/g; s/^-//' <<< "$key")" "$value" || return 1
        fi
    done 3< <(cat "$from/terminal/xfce4-terminal.theme"; echo ColorUseTheme=FALSE; echo ColorBackgroundVary=FALSE)
}

use_alacritty() {
    local file=
    for file in "$CONFIG/alacritty/alacritty.toml" "$CONFIG/alacritty.toml" "$HOME/.config/alacritty/alacritty.toml" "$HOME/.alacritty.toml" ''; do
        if [ -e "$file" ]; then break; fi
    done
    if [ -z "$file" ]; then
        file="$CONFIG/alacritty/alacritty.toml"
        if [ -e "$CONFIG/alacritty/alacritty.yml" ] || [ -e "$HOME/.alacritty.yml" ]; then
            echo "Alacritty: your config is the old .yml kind. Run \"alacritty migrate\", then this again"
            return 1
        fi
    fi
    block_drop "$file" || return 1
    # A second [colors] table would break the whole file, and colours in it win over an imported file.
    if [ -e "$file" ] && grep -Eq "^[[:space:]]*\[*[[:space:]]*[\"']?colors[\"']?[[:space:]]*[].=]" "$file"; then
        echo "Alacritty: $file has its own colours, so I left it alone. Take its [colors] parts out and add this to its import list:"
        echo "  \"$COLOURS/alacritty.toml\""
        return 1
    fi
    block_add "$file" '#' "$(cat "$from/terminal/alacritty.toml")"
}

use_ghostty() {
    local file="$CONFIG/ghostty/config"
    # Newer versions also read config.ghostty, after config.
    if [ -e "$file.ghostty" ]; then
        block_drop "$file" || return 1
        file="$file.ghostty"
    fi
    # Not "theme =", because colours set in the config itself would win over a theme.
    block_add "$file" '#' "config-file = $CONFIG/ghostty/themes/$NAME"
}

use_wezterm() {
    local file
    for file in "${WEZTERM_CONFIG_FILE:-}" "$HOME/.wezterm.lua" "$CONFIG/wezterm/wezterm.lua"; do
        if [ -e "$file" ]; then break; fi
    done
    if [ -e "$file" ] && ! has_block "$file"; then
        if grep -Eq "^[^-]*color_scheme[^_].*$NAME" "$file"; then return 0; fi
        echo "WezTerm: add this line to $file, before its last \"return\":"
        echo "  config.color_scheme = '$NAME'"
        return 1
    fi
    block_add "$file" '--' "return { color_scheme = '$NAME' }"
}

use_terminator() {
    local file="$CONFIG/terminator/config"
    block_drop "$file" || return 1
    if [ -e "$file" ] && grep -Eq '^[[:space:]]*\[[[:space:]]*profiles' "$file"; then
        echo "Terminator: $file has its own profiles, so I left it alone. Put the colours from $COLOURS/terminator.conf in the profile you use"
        return 1
    fi
    block_add "$file" '#' "$(cat "$from/terminal/terminator.conf")"
}

use_xterm() {
    local file="$HOME/.Xresources"
    if [ ! -e "$file" ] && [ -e "$HOME/.Xdefaults" ]; then file="$HOME/.Xdefaults"; fi
    block_add "$file" '!' "$(cat "$from/terminal/xterm.Xresources")" || return 1
    if [ "$file" = "$HOME/.Xresources" ] && [ -n "${DISPLAY:-}" ] && have xrdb; then xrdb -merge "$file" 2>/dev/null || true; fi
}

# Switches one terminal. Says why when it can't.
use_terminal() {
    local uuid
    case "$1" in
        gnome-terminal | tilix) switch gsettings "$(profile_list "$1")" default "'$PROFILE'" ;;
        ptyxis)
            uuid="$(gsettings get org.gnome.Ptyxis default-profile-uuid 2>/dev/null | tr -d "'")" || uuid=
            if [ -z "$uuid" ]; then
                echo "Ptyxis: pick $NAME in Preferences > Appearance > Palette"
                return 1
            fi
            switch gsettings "org.gnome.Ptyxis.Profile:/org/gnome/Ptyxis/Profiles/$uuid/" palette "'$NAME'" ;;
        gnome-console)
            if ! has_key org.gnome.Console custom-liveries; then
                echo "GNOME Console: this version can't change its colours. \"sh $COLOURS/escapes.sh\" colours one window"
                return 1
            fi
            switch gsettings org.gnome.Console livery "'$PROFILE'" ;;
        konsole) switch ini "$CONFIG/konsolerc|Desktop Entry" DefaultProfile "$NAME.profile" ;;
        xfce4-terminal) use_xfce4_terminal ;;
        kitty)
            if compgen -G "$KITTY/*-theme.auto.conf" > /dev/null; then
                echo "kitty: your light and dark themes win over kitty.conf. Run \"kitten themes\" and pick $NAME"
                return 1
            fi
            block_add "$KITTY/kitty.conf" '#' "include $KITTY/themes/$NAME.conf" ;;
        alacritty) use_alacritty ;;
        foot) block_add "$CONFIG/foot/foot.ini" '#' "[main]"$'\n'"include=$COLOURS/foot.ini" ;;
        ghostty) use_ghostty ;;
        wezterm) use_wezterm ;;
        terminator) use_terminator ;;
        xterm) use_xterm ;;
    esac
}

apply_terminal() {
    local one said switched=''
    for one in $(terminals); do
        if said="$(use_terminal "$one")"; then
            switched+="$(title "$one")"$'\n'
        else
            echo "${said:-$(title "$one"): I could not change its settings}"
        fi
    done
    [ -n "$switched" ] || return 1
    echo "terminal: switched $(printf %s "$switched" | listed). Open a new terminal window to see it"
}

pick_terminal() {
    local one found
    found="$(terminals)"
    if [ -z "$found" ]; then
        echo "To colour a terminal window by hand: sh \"$COLOURS/escapes.sh\""
        return
    fi
    echo "To use the terminal colours, install with --apply=terminal, or pick $NAME yourself:"
    for one in $found; do
        case "$one" in
            gnome-terminal | tilix) echo "  $(title "$one"): Preferences > Profiles, set $NAME as default" ;;
            ptyxis) echo "  Ptyxis: Preferences > Appearance > Palette" ;;
            gnome-console) if has_key org.gnome.Console custom-liveries; then echo "  GNOME Console: Preferences"; fi ;;
            konsole) echo "  Konsole: Settings > Manage Profiles" ;;
            xfce4-terminal) echo "  XFCE Terminal: Preferences > Colors > Presets" ;;
            kitty) echo "  kitty: kitten themes" ;;
        esac
    done
}

remove_terminal() {
    local file
    switch_back
    if [ "$(ini get "$CONFIG/konsolerc" "Desktop Entry" DefaultProfile)" = "$NAME.profile" ]; then
        ini reset "$CONFIG/konsolerc" "Desktop Entry" DefaultProfile || true
    fi
    profile_drop gnome-terminal
    profile_drop tilix
    console_drop
    if [ -n "${DISPLAY:-}" ] && have xrdb && [ -f "$COLOURS/xterm.Xresources" ]; then
        sed 's/: /:\t/' "$COLOURS/xterm.Xresources" > "$work/xterm"
        if xrdb -query 2>/dev/null | grep -qxFf "$work/xterm"; then
            { xrdb -query | grep -vxFf "$work/xterm" || true; } > "$work/xrdb"
            xrdb -load "$work/xrdb" 2>/dev/null || true
        else
            rm -f "$work/xterm"
        fi
    fi
    for file in "$KITTY/kitty.conf" "$CONFIG/foot/foot.ini" "$CONFIG/ghostty/config" "$CONFIG/ghostty/config.ghostty" \
        "$CONFIG/alacritty/alacritty.toml" "$CONFIG/alacritty.toml" "$HOME/.config/alacritty/alacritty.toml" "$HOME/.alacritty.toml" \
        "${WEZTERM_CONFIG_FILE:-}" "$HOME/.wezterm.lua" "$CONFIG/wezterm/wezterm.lua" "$CONFIG/terminator/config" "$HOME/.Xresources" "$HOME/.Xdefaults"; do
        block_drop "$file" || true
    done
    if [ -f "$work/xterm" ] && [ -f "$HOME/.Xresources" ]; then xrdb -merge "$HOME/.Xresources" 2>/dev/null || true; fi
    for file in "$KITTY/themes/$NAME.conf" "$CONFIG/ghostty/themes/$NAME" "$CONFIG/wezterm/colors/$NAME.toml" "$CONFIG/tilix/schemes/$NAME.json" \
        "$DATA/konsole/$NAME.colorscheme" "$DATA/konsole/$NAME.profile" "$FLATPAKS/org.kde.konsole/data/konsole/$NAME.colorscheme" \
        "$DATA/xfce4/terminal/colorschemes/$NAME.theme" \
        "$DATA/org.gnome.Ptyxis/palettes/$NAME.palette" "$FLATPAKS/app.devsuite.Ptyxis/data/org.gnome.Ptyxis/palettes/$NAME.palette"; do
        [ -f "$file" ] || continue
        rm -f "$file"
        tidy "$(dirname "$file")" "$(dirname "$(dirname "$file")")"
    done
    rm -rf "${COLOURS:?}"
    echo "terminal: removed"
}

# ---- browser ----------------------------------------------------------------

BROWSER="$DATA/bloodskin-browser"
# Chrome from Snap can't read hidden folders, and file windows hide them, so its theme goes where you can see it.
CHROME_THEME="$HOME/Bloodskin-chrome"
STYLED="$STATE/browser-profiles"                 # the Firefox profiles that were switched
STYLES_PREF=toolkit.legacyUserProfileCustomizations.stylesheets

# Where each kind of Firefox keeps its profiles: name, tab, folder. Firefox 147 and later use ~/.config for new ones.
firefoxes() {
    local name folder
    while IFS='|' read -r name folder; do
        if [ -f "$folder/profiles.ini" ]; then printf '%s\t%s\n' "$name" "$folder"; fi
    done << END
Firefox|$HOME/.mozilla/firefox
Firefox|$CONFIG/mozilla/firefox
Firefox (Snap)|$HOME/snap/firefox/common/.mozilla/firefox
Firefox (Snap)|$HOME/snap/firefox/common/.config/mozilla/firefox
Firefox (Flatpak)|$FLATPAKS/org.mozilla.firefox/.mozilla/firefox
Firefox (Flatpak)|$FLATPAKS/org.mozilla.firefox/config/mozilla/firefox
LibreWolf|$HOME/.librewolf
LibreWolf|$CONFIG/librewolf/librewolf
LibreWolf (Flatpak)|$FLATPAKS/io.gitlab.librewolf-community/.librewolf
END
}

# The profiles in a folder of firefoxes: firefox_profiles FOLDER [all]
# Each installed Firefox names the one it opens in an [Install...] section. Default=1 is what versions before 67 went by.
firefox_profiles() {
    local path
    { cat "$1/profiles.ini" <(echo; echo '[Installs]') "$1/installs.ini" 2>/dev/null || true; } | tr -d '\r' | awk -F '=' -v all="${2:-}" '
        /^\[/ { if ($0 == "[Installs]") rest = 1; kind = rest || /^\[Install/ ? "install" : /^\[Profile/ ? "profile" : ""; next }
        { value = substr($0, length($1) + 2) }
        kind == "install" && $1 == "Default" { opened[++n] = value }
        kind == "profile" && $1 == "Path" { path[++m] = value }
        kind == "profile" && $1 == "Default" && value == 1 { old = m }
        END {
            for (i = 1; i <= n; i++) print opened[i]
            if (all) for (i = 1; i <= m; i++) print path[i]
            else if (!n && m) print path[old ? old : 1]
        }' | awk '!seen[$0]++' | while IFS= read -r path; do
            case "$path" in /*) ;; *) path="$1/$path" ;; esac
            if [ -d "$path" ]; then printf '%s\n' "$path"; fi
        done
}

# The browsers here that take a Chrome theme, one per line.
chromes() {
    if have google-chrome || have google-chrome-stable || [ -d "$FLATPAKS/com.google.Chrome" ]; then echo "Google Chrome"; fi
    if have chromium || have chromium-browser || [ -d "$HOME/snap/chromium" ] || [ -d "$FLATPAKS/org.chromium.Chromium" ]; then echo Chromium; fi
    if have brave-browser || have brave || [ -d "$HOME/snap/brave" ] || [ -d "$FLATPAKS/com.brave.Browser" ]; then echo Brave; fi
    if have microsoft-edge || have microsoft-edge-stable || [ -d "$FLATPAKS/com.microsoft.Edge" ]; then echo "Microsoft Edge"; fi
}

is_our_theme() { grep -qs '"name": "Bloodskin"' "$1/manifest.json"; }

chrome_folder() { if is_our_theme "$CHROME_THEME"; then echo "$CHROME_THEME"; else echo "$BROWSER/chrome"; fi; }

# Like block_add, but at the top, because in CSS an @import only counts before all other rules. The rules below it win.
block_top() {
    local note='' skip=0
    block_drop "$1" || return 1
    if [ ! -e "$1" ]; then
        if [ -L "$1" ]; then return 1; fi
        mkdir -p "$(dirname "$1")"
        : > "$1"
        note=", new file"
    elif [ ! -w "$1" ] || [ ! -f "$1" ]; then
        return 1
    elif head -n 1 "$1" | grep -aq '^@charset ' && [ "$(wc -l < "$1")" -gt 0 ]; then
        skip=1   # this one has to stay the very first
    fi
    {
        head -n "$skip" "$1"
        printf '/* >>> bloodskin%s >>> */\n%s\n/* <<< bloodskin <<< */\n' "$note" "$2"
        tail -n "+$((skip + 1))" "$1"
    } > "$work/styles"
    cat "$work/styles" > "$1"
}

style_files() {
    mkdir -p "$1/chrome/bloodskin" && cp "$from/browser/firefox/userChrome.css" "$from/browser/firefox/userContent.css" "$1/chrome/bloodskin/"
}

# The styles are copied into the profile, because Firefox from Snap or Flatpak can't read ~/.local/share.
style_firefox() {
    if [ -w "$1" ] && style_files "$1" 2>/dev/null \
        && block_top "$1/chrome/userChrome.css" '@import url("bloodskin/userChrome.css");' \
        && block_top "$1/chrome/userContent.css" '@import url("bloodskin/userContent.css");' \
        && block_add "$1/user.js" '//' "user_pref(\"$STYLES_PREF\", true);"; then
        mkdir -p "$STATE"
        if ! grep -qsxF -- "$1" "$STYLED"; then printf '%s\n' "$1" >> "$STYLED"; fi
        return
    fi
    unstyle_firefox "$1"
    return 1
}

unstyle_firefox() {
    local file
    for file in "$1/chrome/userChrome.css" "$1/chrome/userContent.css" "$1/user.js"; do block_drop "$file" || true; done
    rm -f "$1/chrome/bloodskin/userChrome.css" "$1/chrome/bloodskin/userContent.css"
    tidy "$1/chrome/bloodskin" "$1/chrome"
    mkdir -p "$1"
}

is_styled() { [ -d "$1/chrome/bloodskin" ] || has_block "$1/user.js"; }

install_browser() {
    local folder name place
    rm -rf "${BROWSER:?}"
    mkdir -p "$BROWSER"
    cp -R "$from/browser/firefox" "$BROWSER/firefox"
    folder="$BROWSER/chrome"
    if is_our_theme "$CHROME_THEME" || { [ -n "$(chromes)" ] && [ ! -e "$CHROME_THEME" ]; }; then folder="$CHROME_THEME"; fi
    mkdir -p "$folder"
    cp -R "$from/browser/chrome/." "$folder/"
    rm -f "$folder/Cached Theme.pak"   # Chrome packs the theme into this, and packs it again when it is gone
    while IFS=$'\t' read -r name place <&3; do
        while IFS= read -r folder <&4; do
            if is_styled "$folder"; then style_files "$folder"; fi
        done 4< <(firefox_profiles "$place" all)
    done 3< <(firefoxes)
    echo "browser: installed in $BROWSER, with the Chrome theme in $(chrome_folder)"
}

apply_browser() {
    local name place folder switched=''
    while IFS=$'\t' read -r name place <&3; do
        while IFS= read -r folder <&4; do
            if style_firefox "$folder"; then
                switched+="$name"$'\n'
            else
                echo "$name: I could not change the styles in $folder"
            fi
        done 4< <(firefox_profiles "$place")
    done 3< <(firefoxes)
    [ -n "$switched" ] || return 1
    echo "browser: switched $(printf %s "$switched" | sort -u | listed). Close all its windows and start it again to see it"
    if [ -n "$(chromes)" ]; then echo; chrome_steps; fi
}

chrome_steps() {
    local id
    echo "$(chromes | listed): only you can switch a theme on here. Do this once in each:"
    echo "  1. Type chrome://extensions in the address bar and press Enter"
    echo "  2. Turn on Developer mode, at the top right"
    echo "  3. Click Load unpacked, press Ctrl+L, type this folder and open it:"
    echo "     $(chrome_folder)"
    echo "  4. Leave Developer mode on and the folder where it is, or the theme may go away"
    for id in com.google.Chrome org.chromium.Chromium com.brave.Browser com.microsoft.Edge; do
        if [ -d "$FLATPAKS/$id" ]; then
            echo "  From Flatpak, let it see the folder first: flatpak override --user --filesystem=\"$(chrome_folder)\":ro $id"
        fi
    done
}

pick_browser() {
    if [ -n "$(firefoxes)" ]; then echo "To use the theme in Firefox, install with --apply=browser"; fi
    if [ -n "$(chromes)" ]; then chrome_steps; fi
    if [ -z "$(firefoxes)$(chromes)" ]; then
        echo "I found no Firefox profile and no Chrome. Start your browser once, then run this again with --apply=browser"
    fi
}

remove_browser() {
    local name place folder styled=no
    { while IFS=$'\t' read -r name place <&3; do firefox_profiles "$place" all; done 3< <(firefoxes); } > "$work/profiles"
    if [ -f "$STYLED" ]; then cat "$STYLED" >> "$work/profiles"; fi
    while IFS= read -r folder <&3; do
        if [ -d "$folder" ] && is_styled "$folder"; then
            unstyle_firefox "$folder"
            styled=yes
        fi
    done 3< "$work/profiles"
    if [ "$styled" = yes ]; then
        echo "Firefox has its own look again after a restart. It keeps the setting $STYLES_PREF on, which does nothing without style files. Reset it in about:config if you like"
    fi
    if [ -n "$(chromes)" ] && [ -d "$(chrome_folder)" ]; then
        echo "$(chromes | listed): if the theme is on there, go to Settings > Appearance > Theme > Reset to default"
    fi
    if is_our_theme "$CHROME_THEME"; then rm -rf "${CHROME_THEME:?}"; fi
    rm -rf "${BROWSER:?}"
    rm -f "$STYLED"
    echo "browser: removed"
}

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
        if ! "apply_$part"; then echo; "pick_$part"
        elif [ "$part" != browser ]; then echo "$part: your desktop now uses it"; fi
    done
    for part in ${only:-$(known)}; do
        if ! grep -qxF -- "$part" <<< "$apply"; then echo; "pick_$part"; fi
    done
}

main "$@"
