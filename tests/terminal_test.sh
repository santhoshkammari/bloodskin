#!/usr/bin/env bash
# Checks the terminal colours, then installs them into a throwaway home with stand-ins for the terminals, switches to them,
# takes them out again and checks that every config file is back to what it was, byte for byte.
# shellcheck disable=SC2016 # the checks are run by ok
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
box="$(mktemp -d)"
trap 'rm -rf "${box:?}"' EXIT
real_foot="$(command -v foot || true)"
real_kitty="$(command -v kitty || true)"
python="$(command -v python3)"
export HOME="$box/my home" DISPLAY=:0 XDG_CURRENT_DESKTOP=GNOME PYTHONDONTWRITEBYTECODE=1 BOX="$box"
unset XDG_CONFIG_HOME XDG_DATA_HOME KITTY_CONFIG_DIRECTORY WEZTERM_CONFIG_FILE GSETTINGS_BACKEND
config="$HOME/.config" data="$HOME/.local/share"
mkdir -p "$config" "$data" "$box/bin" "$box/store"

ok() { if eval "$1"; then echo "ok   $2"; else echo "FAIL $2"; exit 1; fi; }

(cd "$here/src" && "$python" terminal.py --check) > "$box/check" || { grep FAIL "$box/check"; exit 1; }
echo "ok   colours: $(wc -l < "$box/check") checks of contrast and of telling them apart"
ok '(cd "$here/src" && "$python" -c "from terminal import *; assert all((OUT / n).read_text() == f() for n, f in FILES.items())")' "terminal/ is what src/terminal.py writes"

# Only basic tools and the stand-ins are on PATH, so it does not matter what is installed here.
for tool in awk basename bash cat cmp cp cut diff dirname find grep head ln ls md5sum mkdir mktemp mv paste rmdir sed sh sort tail touch tr uname wc xargs; do
    ln -s "$(command -v "$tool")" "$box/bin/$tool"
done
stand_in() { cat > "$box/bin/$1"; chmod +x "$box/bin/$1"; }
for tool in gnome-terminal tilix ptyxis kgx konsole kitty alacritty ghostty wezterm terminator xterm; do stand_in "$tool" <<< '#!/bin/sh'; done
# rm keeps the PATH from outside, because on some computers it is a wrapper that looks there for the real one.
export OUTSIDE="$PATH"
stand_in rm <<< $'#!/bin/sh\nPATH="$OUTSIDE" exec rm "$@"'
stand_in foot <<< $'#!/bin/sh\necho "foot version: $(cat "$BOX/foot-version") +pgo"'
stand_in xfce4-terminal <<< $'#!/bin/sh\necho "xfce4-terminal $(cat "$BOX/xfce-version") (Xfce 4.18)"'
stand_in gsettings <<'SHIM'
#!/usr/bin/env bash
default() {
    case "$1 $2" in
        "org.gnome.Terminal.ProfilesList list") echo "['first']" ;;
        "org.gnome.Terminal.ProfilesList default") echo "'first'" ;;
        "com.gexperts.Tilix.ProfilesList list") echo "['tilix']" ;;
        "com.gexperts.Tilix.ProfilesList default") echo "'tilix'" ;;
        "org.gnome.Ptyxis default-profile-uuid") echo "'p1'" ;;
        "org.gnome.Ptyxis.Profile:"*palette) echo "'gnome'" ;;
        "org.gnome.Console livery") echo "'kgx'" ;;
        "org.gnome.Console custom-liveries") echo "@a{sv} {}" ;;
        *) echo "'none'" ;;
    esac
}
[[ "$2" != org.xfce* && "$2" != org.mate* && "$2" != org.cinnamon* ]] || exit 1
file="$BOX/store/$(tr '/:' '__' <<< "$2")"
case "$1" in
    list-keys) printf '%s\n' list custom-liveries ;;
    get) sed -n "s/^$3 //p" "$file" 2>/dev/null | grep . || default "$2" "$3" ;;
    set | reset)
        touch "$file"
        sed -i "/^$3 /d" "$file"
        if [ "$1" = set ]; then echo "$3 $4" >> "$file"; fi
        sort -o "$file" "$file"
        [ -s "$file" ] || rm "$file" ;;
    list-recursively) if [ -f "$file" ]; then sed 's/^/schema /' "$file"; fi ;;
    reset-recursively) rm -f "$file" ;;
esac
SHIM
stand_in xfconf-query <<'SHIM'
#!/usr/bin/env bash
file="$BOX/store/xfconf"
touch "$file"
while [ $# -gt 0 ]; do
    case "$1" in -p) key="$2"; shift ;; -s) value="$2"; shift ;; -r) drop=yes ;; -c | -t) shift ;; esac
    shift
done
if [ -n "${value:-}${drop:-}" ]; then
    { grep -v "^$key " "$file" || true; } > "$file.new"
    if [ -n "${value:-}" ]; then echo "$key $value" >> "$file.new"; fi
    mv "$file.new" "$file"
else
    sed -n "s|^$key ||p" "$file" | grep .
fi
SHIM
stand_in xrdb <<'SHIM'
#!/usr/bin/env bash
file="$BOX/store/xrdb"
touch "$file"
case "$1" in
    -query) cat "$file" ;;
    -load) cat "$2" > "$file" ;;
    -merge) grep -v '^!' "$2" | sed 's/: */:\t/' | cat "$file" - | awk -F '\t' '{ v[$1] = $0 } END { for (k in v) print v[k] }' | sort > "$file.new"; mv "$file.new" "$file" ;;
esac
SHIM
export PATH="$box/bin"
echo 1.16.2 > "$box/foot-version"
echo 1.1.3 > "$box/xfce-version"

everything() { (cd "$box" && find "my home" store -type f ! -empty -exec md5sum {} + -o -type l -printf '%p -> %l\n' | sort -k 2); }
run() { "$here/install.sh" "$@"; }

# ---- a home with configs of its own, some of them awkward ----
mkdir -p "$box/dots" "$config/kitty" "$config/foot" "$config/ghostty" "$config/alacritty" "$config/wezterm" "$config/terminator" "$data/konsole"
printf 'font_size 12\nbackground #ffffff' > "$box/dots/kitty.conf"       # no line break at the end
ln -s "$box/dots/kitty.conf" "$config/kitty/kitty.conf"
printf 'font=mono\r\n[colors]\r\nbackground=ffffff\r\n[key-bindings]\r\n' > "$config/foot/foot.ini"
printf 'background = #ffffff\n\n\n' > "$config/ghostty/config"
printf '[window]\nopacity = 0.9\n' > "$config/alacritty/alacritty.toml"
printf 'local config = {}\nreturn config\n' > "$config/wezterm/wezterm.lua"
printf '[global_config]\n[profiles]\n  [[default]]\n    background_color = "#ffffff"\n' > "$config/terminator/config"
printf 'XTerm*background: white\n' > "$HOME/.Xresources"
printf '[General]\nA=1\n\n[Desktop Entry]\nDefaultProfile=Mine.profile\n\n[Z]\nB=2\n' > "$config/konsolerc"
gsettings set org.gnome.Terminal.Legacy.Profile:/org/gnome/terminal/legacy/profiles:/:first/ font "'Hack 14'"
gsettings set org.gnome.Console custom-liveries "{'other': <{'uuid': <'other'>, 'night': <{'transparency': <0.0>}>, 'day': <{'transparency': <0.0>}>}>}"
xfconf-query -c xfce4-terminal -p /color-foreground -n -t string -s '#123456'
xrdb -merge "$HOME/.Xresources"
everything > "$box/before"

run --only=terminal > "$box/out"
ok '[ "$(gsettings get org.gnome.Terminal.ProfilesList default)" = "'"'first'"'" ] && [ "$(xfconf-query -c x -p /color-foreground)" = "#123456" ]' "install: settings stay"
ok '! grep -rq ">>> bloodicons" "$config" "$box/dots" "$HOME/.Xresources" && grep -q Mine.profile "$config/konsolerc"' "install: configs stay"
ok 'gsettings get org.gnome.Terminal.ProfilesList list | grep -q "first.*b100d1c0" && grep -q "Hack 14" "$box/store/"*b100d1c0*' "install: GNOME Terminal has a new profile with the font of the old one"
ok 'grep -q "^Parent=Mine.profile" "$data/konsole/Bloodicons.profile"' "install: the Konsole profile builds on the one in use"
ok '[ -s "$config/kitty/themes/Bloodicons.conf" ] && [ -s "$config/ghostty/themes/Bloodicons" ] && [ -s "$config/wezterm/colors/Bloodicons.toml" ] && [ -s "$data/org.gnome.Ptyxis/palettes/Bloodicons.palette" ]' "install: theme files are where the terminals look"

run --apply=terminal > "$box/out"
ok 'grep -q "switched GNOME Terminal, Ptyxis, GNOME Console, Konsole, XFCE Terminal, Tilix, kitty, Alacritty, foot, Ghostty, xterm\." "$box/out"' "apply: says what it switched"
ok '[ -L "$config/kitty/kitty.conf" ] && tail -n 2 "$box/dots/kitty.conf" | grep -q "^include .*Bloodicons.conf"' "apply: a linked config is edited in place"
ok 'grep -q "WezTerm: add this line" "$box/out" && grep -q "Terminator: .* left it alone" "$box/out"' "apply: configs that can not be changed safely get a hint"
ok '[ "$(xfconf-query -c x -p /color-background)" = "#0a0a0a" ] && [ "$(gsettings get org.gnome.Ptyxis.Profile:/org/gnome/Ptyxis/Profiles/p1/ palette)" = "'"'Bloodicons'"'" ]' "apply: settings are ours"
ok 'grep -q "^DefaultProfile=Bloodicons.profile" "$config/konsolerc" && [ "$(grep -c DefaultProfile "$config/konsolerc")" = 1 ]' "apply: Konsole uses our profile"
everything > "$box/applied"
run --apply=terminal > "$box/out"
run --only=terminal > "$box/out"
everything > "$box/again"
ok 'diff "$box/applied" "$box/again"' "apply and install again: nothing changes"
ok '"$python" -c "import sys, tomllib; c = tomllib.load(open(sys.argv[1], \"rb\")); assert c[\"window\"][\"opacity\"] == .9 and c[\"colors\"][\"normal\"][\"red\"]" "$config/alacritty/alacritty.toml"' "the Alacritty config is valid"

run --uninstall=terminal > "$box/out"
everything > "$box/after"
ok 'diff "$box/before" "$box/after"' "remove: every file and setting is back, byte for byte"
run --uninstall=terminal > "$box/out"
everything > "$box/after"
ok 'diff "$box/before" "$box/after"' "remove again: nothing happens"

# ---- what the user changed since stays ----
run --apply=terminal > "$box/out"
gsettings set org.gnome.Terminal.ProfilesList default "'first'"
sed -i 's/^DefaultProfile=.*/DefaultProfile=Other.profile/' "$config/konsolerc"
echo 'font_size 20' >> "$config/kitty/kitty.conf"
run --uninstall=terminal > "$box/out"
ok 'grep -q "^DefaultProfile=Other.profile" "$config/konsolerc"' "remove: a profile picked since stays"
ok '[ "$(cat "$box/dots/kitty.conf")" = $'"'font_size 12\nbackground #ffffff\nfont_size 20'"' ]' "remove: lines added since stay"

# ---- colours in the Alacritty config, new and old versions, kitty with its own light and dark themes ----
for line in '[colors.primary]' 'colors.primary.background = "#fff"' 'colors = { }' '[ "colors".normal ]'; do
    printf '%s\n' "$line" > "$config/alacritty/alacritty.toml"
    run --apply=terminal > "$box/out"
    ok 'grep -q "Alacritty: .* left it alone" "$box/out" && [ "$(cat "$config/alacritty/alacritty.toml")" = "$line" ]' "apply: Alacritty config with $line is left alone"
done
touch "$config/kitty/dark-theme.auto.conf"
echo 1.24.0 > "$box/foot-version"
echo 1.0.4 > "$box/xfce-version"
run --uninstall=terminal > /dev/null
run --apply=terminal > "$box/out"
ok 'grep -q "^\[colors\]" "$data/bloodicons-terminal/foot.ini" && grep -q "^cursor=" "$data/bloodicons-terminal/foot.ini"' "foot 1.24 gets [colors] with the cursor in it"
ok 'grep -q "^ColorBackground=#0a0a0a" "$config/xfce4/terminal/terminalrc"' "an old XFCE Terminal is switched in terminalrc"
ok 'grep -q "kitty: your light and dark themes" "$box/out" && ! grep -q bloodicons "$box/dots/kitty.conf"' "apply: says so when kitty's own light and dark themes win"
echo 1.26.1 > "$box/foot-version"
run --only=terminal > /dev/null
ok 'grep -q "^\[colors-dark\]" "$data/bloodicons-terminal/foot.ini"' "foot 1.26 gets [colors-dark]"
run --uninstall=terminal > /dev/null
ok '[ ! -e "$config/xfce4" ]' "remove: terminalrc is gone again"

# ---- a home with no configs, and one with no terminals ----
rm -rf "${HOME:?}" "$box/store"
mkdir -p "$HOME" "$box/store"
echo 1.16.2 > "$box/foot-version"
echo 1.1.3 > "$box/xfce-version"
run --apply=terminal > "$box/out"
ok 'grep -q "WezTerm, Terminator, xterm" "$box/out" && [ -f "$config/wezterm/wezterm.lua" ]' "new home: configs are made"
if [ -n "$real_foot" ]; then
    ok 'LC_ALL=C.UTF-8 "$real_foot" --check-config 2> /dev/null || ! "$real_foot" --version | grep -q " 1\.\(1[0-9]\|2[0-2]\)\."' "the real foot takes the config"
fi
if [ -n "$real_kitty" ]; then
    ok 'LC_ALL=C.UTF-8 "$real_kitty" +runpy "from kitty.config import load_config; import sys; sys.exit(0 if load_config(sys.argv[-1]).cursor.red == 240 else 1)" "$config/kitty/kitty.conf"' "the real kitty takes the config"
fi
run --uninstall=terminal > "$box/out"
ok '[ -z "$(find "$HOME" -type f)" ] && [ -z "$(find "$box/store" -type f ! -empty)" ]' "new home: remove leaves no file"
ok '[ ! -e "$config/kitty" ] && [ ! -e "$config/wezterm" ]' "new home: remove leaves no folder"
rm "$box/bin/"{gnome-terminal,tilix,ptyxis,kgx,konsole,xfce4-terminal,kitty,alacritty,foot,ghostty,wezterm,terminator,xterm}
run --apply=terminal > "$box/out"
ok 'grep -q "found no terminal" "$box/out" && ! grep -q "desktop now uses it" "$box/out" && [ -s "$data/bloodicons-terminal/escapes.sh" ]' "no terminals: says so, and leaves a script that colours a window"
run --uninstall=terminal > "$box/out"
ok '[ ! -e "$data/bloodicons-terminal" ]' "no terminals: remove works"
