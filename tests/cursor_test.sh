#!/usr/bin/env bash
# Tests the cursor part in a throwaway home: the files with the real libXcursor, the switch with the real
# gsettings, and KDE and XFCE with stand-ins for their tools. Checks that need a missing tool are skipped.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ "${1:-}" != inside ] && command -v dbus-run-session gsettings dconf > /dev/null; then
    box="$(mktemp -d)"
    trap 'rm -rf "${box:?}"' EXIT
    mkdir -p "$box/a home" "$box/run"
    chmod 700 "$box/run"
    env -u XCURSOR_PATH -u GSETTINGS_BACKEND BOX="$box" HOME="$box/a home" XDG_RUNTIME_DIR="$box/run" \
        XDG_CONFIG_HOME="$box/a home/.config" dbus-run-session -- bash "${BASH_SOURCE[0]}" inside
    exit
fi
if [ "${1:-}" != inside ]; then
    BOX="$(mktemp -d)"
    trap 'rm -rf "${BOX:?}"' EXIT
    export HOME="$BOX/a home" XDG_CONFIG_HOME="$BOX/a home/.config"
fi
box="$BOX"
export XDG_DATA_HOME="$HOME/.local/share" XDG_CACHE_HOME="$HOME/.cache"
theme="$XDG_DATA_HOME/icons/Bloodicons-cursor" link="$HOME/.icons/Bloodicons-cursor"
# shellcheck disable=SC2034 # used inside the checks
state="$XDG_DATA_HOME/bloodicons" dump=
mkdir -p "$HOME" "$box/bin"

ok() { if eval "$1"; then echo "ok   $2"; else echo "FAIL $2"; exit 1; fi; }
run() { "$here/install.sh" "$@" > "$box/out" 2>&1 || { cat "$box/out"; exit 1; }; }

# ---- the files ----
export XDG_CURRENT_DESKTOP=none
run --only=cursor
run --only=cursor
ok 'diff -r --no-dereference "$here/Bloodicons-cursor" "$theme"' "installed twice, whole"
ok '[ -z "$(find "$theme" -xtype l)" ]' "no broken links"
ok '[ "$(readlink "$link")" = "$theme" ]' "the link in .icons points to it"
ok '[ ! -e "$state" ]' "installing keeps no setting and changes none"
ok '[ "$(du -sm "$theme" | cut -f1)" -le 7 ]' "under 7 MB on disk"

if python3 -c 'import ctypes; ctypes.CDLL("libXcursor.so.1")' 2> /dev/null; then
    python3 - "$theme" <<'PY'
import ctypes as c, os, sys
class Image(c.Structure):
    _fields_ = [(n, c.c_uint32) for n in "version size width height xhot yhot delay".split()] + [("pixels", c.POINTER(c.c_uint32))]
class Images(c.Structure):
    _fields_ = [("count", c.c_int), ("images", c.POINTER(c.POINTER(Image))), ("name", c.c_char_p)]
lib = c.CDLL("libXcursor.so.1")
load = lib.XcursorLibraryLoadImages
load.restype, load.argtypes = c.POINTER(Images), (c.c_char_p, c.c_char_p, c.c_int)
lib.XcursorImagesDestroy.argtypes = (c.POINTER(Images),)
css = """default pointer text vertical-text wait progress help crosshair cell context-menu alias copy move no-drop
not-allowed grab grabbing all-scroll col-resize row-resize n-resize e-resize s-resize w-resize ne-resize nw-resize
se-resize sw-resize ew-resize ns-resize nesw-resize nwse-resize zoom-in zoom-out all-resize dnd-ask""".split()
names = os.listdir(sys.argv[1] + "/cursors")
assert not set(css) - set(names), set(css) - set(names)
middle = "crosshair cell move all-scroll not-allowed X_cursor text vertical-text ew-resize ns-resize nesw-resize nwse-resize col-resize row-resize".split()
frames = 0
for name in names:
    for size in (24, 32, 48, 64, 96):
        found = load(name.encode(), b"Bloodicons-cursor", size)
        assert found, (name, size)
        all_ = found.contents
        moves = os.path.basename(os.path.realpath(f"{sys.argv[1]}/cursors/{name}")) in ("wait", "progress")
        assert (all_.count > 10) == moves, (name, size, all_.count)
        shots = [all_.images[i].contents for i in range(all_.count)]
        frames += len(shots)
        if moves:
            assert sum(s.delay for s in shots) == 1200, (name, size)
        for s in shots:
            assert s.size == size and s.xhot < s.width and s.yhot < s.height, (name, size)
            assert max(s.width, s.height) <= size * 1.5, (name, size, s.width, s.height)
            assert (s.width, s.height, s.xhot, s.yhot) == (shots[0].width, shots[0].height, shots[0].xhot, shots[0].yhot)
        s = shots[0]
        alpha = lambda x, y: s.pixels[y * s.width + x] >> 24
        solid = [(x, y) for y in range(s.height) for x in range(s.width) if alpha(x, y) > 150]
        left, right = min(p[0] for p in solid), max(p[0] for p in solid)
        top, bottom = min(p[1] for p in solid), max(p[1] for p in solid)
        near = size / 24 + 1
        if name in middle:
            assert abs((left + right) / 2 - s.xhot) <= near and abs((top + bottom) / 2 - s.yhot) <= near, (name, size)
        if name in ("default", "pointer", "copy", "progress", "help", "right_ptr", "up_arrow"):
            assert alpha(s.xhot, s.yhot) > 200 and 0 <= s.yhot - top <= 2, (name, size, "tip", s.yhot, top)
        if name in ("default", "copy", "progress"):
            assert 0 <= s.xhot - left <= 2, (name, size, "side")
        if name in ("pencil", "color-picker"):
            assert 0 <= s.xhot - left <= 2 and 0 <= bottom - s.yhot <= 2, (name, size)
        lib.XcursorImagesDestroy(found)
print(f"ok   libXcursor loads {len(names)} names at 5 sizes, {frames} frames, hot spots where they belong")
PY
else
    echo "skip libXcursor or python3 is missing"
fi

run --uninstall=cursor
ok '[ ! -e "$theme" ] && [ ! -L "$link" ] && [ ! -e "$HOME/.icons" ] && [ ! -e "$state" ]' "uninstall leaves nothing"
run --uninstall=cursor
ok 'grep -qx "cursor: removed" "$box/out"' "uninstall works when nothing is there"
mkdir -p "$link"
touch "$link/theirs"
run --only=cursor
run --uninstall=cursor
ok '[ -e "$link/theirs" ]' "someone else's folder in .icons is left alone"
rm -r "$HOME/.icons"

# switching NOW SET PREVIOUS OTHER: runs the whole life of the setting. NOW prints it, SET changes it.
switching() {
    local now="$1" put="$2" previous="$3" other="$4"
    "$put" "$previous"
    run --only=cursor
    ok "[ \"\$($now)\" = '$previous' ]" "$XDG_CURRENT_DESKTOP: installing does not switch"
    run --apply=cursor
    ok "[ \"\$($now)\" = Bloodicons-cursor ]" "$XDG_CURRENT_DESKTOP: --apply switches"
    run --apply=cursor
    ok '[ "$(cat "$state/before-cursor")" = "'"$previous"'" ]' "$XDG_CURRENT_DESKTOP: a second --apply keeps the first setting"
    run --uninstall=cursor
    ok "[ \"\$($now)\" = '$previous' ] && [ ! -e \"\$state\" ]" "$XDG_CURRENT_DESKTOP: uninstall puts it back"
    run --apply=cursor
    "$put" "$other"
    run --uninstall=cursor
    ok "[ \"\$($now)\" = '$other' ] && [ ! -e \"\$state\" ]" "$XDG_CURRENT_DESKTOP: uninstall leaves a newer choice alone"
    run --apply=cursor
    "$put" "$previous"
    run --apply=cursor
    run --uninstall=cursor
    ok "[ \"\$($now)\" = '$previous' ]" "$XDG_CURRENT_DESKTOP: applied again after another choice, the newest one comes back"
}

# ---- GNOME, Cinnamon, MATE: real gsettings ----
if [ "${1:-}" = inside ]; then
    if command -v glib-compile-schemas > /dev/null; then
        mkdir -p "$box/schemas"
        for pair in org.cinnamon.desktop.interface:/org/cinnamon/desktop/interface/ org.mate.peripherals-mouse:/org/mate/desktop/peripherals/mouse/; do
            printf '<schemalist><schema id="%s" path="%s"><key name="cursor-theme" type="s"><default>"start"</default></key></schema></schemalist>' \
                "${pair%%:*}" "${pair#*:}" > "$box/schemas/${pair%%:*}.gschema.xml"
        done
        glib-compile-schemas "$box/schemas"
        export GSETTINGS_SCHEMA_DIR="$box/schemas"
    fi
    for pair in ubuntu:GNOME=org.gnome.desktop.interface X-Cinnamon=org.cinnamon.desktop.interface MATE=org.mate.peripherals-mouse; do
        export XDG_CURRENT_DESKTOP="${pair%%=*}"
        key="${pair#*=}"
        if ! gsettings get "$key" cursor-theme > /dev/null 2>&1; then echo "skip $key is missing"; continue; fi
        now() { gsettings get "$key" cursor-theme | tr -d "'"; }
        put() { gsettings set "$key" cursor-theme "$1"; }
        switching now put "Some Theme" DMZ-Black
        gsettings reset "$key" cursor-theme
        run --apply=cursor
        run --uninstall=cursor
        # shellcheck disable=SC2034 # used inside the check
        dump="$(dconf dump /)"
        ok '! grep -q cursor-theme <<< "$dump"' "$XDG_CURRENT_DESKTOP: an untouched setting is untouched again"
    done
else
    echo "skip gsettings, dconf or dbus-run-session is missing"
fi

# ---- KDE and XFCE: stand-ins that behave like the real tools ----
cat > "$box/bin/plasma-apply-cursortheme" <<'SH'
#!/bin/sh
# Like Plasma's: finds themes in ~/.icons and /usr/share/icons only, and fails on an unknown one.
case "$1" in breeze_cursors | Other | "Some Theme") ;; *) [ -e "$HOME/.icons/$1/index.theme" ] && [ -d "$HOME/.icons/$1/cursors" ] || exit 255 ;; esac
mkdir -p "$HOME/.config"
printf '[Keyboard]\nNumLock=0\n\n[Mouse]\ncursorSize=32\ncursorTheme=%s\n' "$1" > "$HOME/.config/kcminputrc"
SH
cat > "$box/bin/xfconf-query" <<'SH'
#!/bin/sh
file="$HOME/xfce-cursor"
[ "$1 $2 $3 $4" = "-c xsettings -p /Gtk/CursorThemeName" ] || exit 2
case "$5" in
    -n) [ "$6 $7 $8" = "-t string -s" ] && echo "$9" > "$file" ;;
    -r) rm "$file" ;;
    '') [ -f "$file" ] || { echo "no such property" >&2; exit 1; }; cat "$file" ;;
esac
SH
chmod +x "$box/bin/"*
export PATH="$box/bin:$PATH"

export XDG_CURRENT_DESKTOP=KDE
now() { sed -n 's/^cursorTheme=//p' "$HOME/.config/kcminputrc"; }
put() { plasma-apply-cursortheme "$1"; }
switching now put "Some Theme" Other
rm "$HOME/.config/kcminputrc"
run --apply=cursor
run --uninstall=cursor
ok '[ "$(now)" = breeze_cursors ]' "KDE: back to Breeze when nothing was set"

export XDG_CURRENT_DESKTOP=XFCE
now() { cat "$HOME/xfce-cursor"; }
put() { xfconf-query -c xsettings -p /Gtk/CursorThemeName -n -t string -s "$1"; }
switching now put "Some Theme" Other
rm "$HOME/xfce-cursor"
run --apply=cursor
run --uninstall=cursor
ok '[ ! -e "$HOME/xfce-cursor" ]' "XFCE: unset again when nothing was set"

# ---- a desktop it can't switch ----
export XDG_CURRENT_DESKTOP=sway
run --apply=cursor
ok 'grep -q "To use the cursor, pick Bloodicons-cursor" "$box/out" && [ ! -e "$state" ]' "an unknown desktop gets the steps instead"
