#!/usr/bin/env bash
# Checks the browser themes, then installs them into a throwaway home with made-up Firefox profiles, switches them on,
# takes them out again and checks that every file is back to what it was, byte for byte. No browser is needed or started.
# shellcheck disable=SC2016,SC2034 # the checks are run by ok
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
box="$(mktemp -d)"
trap 'rm -rf "${box:?}"' EXIT
python="$(command -v python3)"
export HOME="$box/my home" XDG_CURRENT_DESKTOP=GNOME PYTHONDONTWRITEBYTECODE=1
unset XDG_CONFIG_HOME XDG_DATA_HOME
data="$HOME/.local/share"

ok() { if eval "$1"; then echo "ok   $2"; else echo "FAIL $2"; exit 1; fi; }

# ---- the themes ----
(cd "$here/src" && "$python" browser.py --check) > "$box/check" || { grep FAIL "$box/check"; exit 1; }
echo "ok   colours and keys: $(wc -l < "$box/check") checks"
cat > "$box/files.py" <<'PY'
import base64, json, re, struct, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1] + "/src")
import browser as b
chrome, firefox = b.OUT / "chrome", b.OUT / "firefox"
made = json.loads((chrome / "manifest.json").read_text())
assert made == json.loads(json.dumps(b.chrome_manifest())) and (firefox / "userChrome.css").read_text() == b.user_chrome()
assert json.loads((firefox / "manifest.json").read_text()) == b.firefox_manifest()
assert made["manifest_version"] == 3 and re.fullmatch(r"\d+(\.\d+){0,3}", made["version"]) and len(made["description"]) <= 132
assert not {"permissions", "background", "content_scripts", "action"} & set(made), "a theme has no code"
assert all(len(c) == 3 and all(type(v) is int and 0 <= v <= 255 for v in c) for c in made["theme"]["colors"].values())
for name in [*made["theme"]["images"].values(), *made["icons"].values()]:
    head = (chrome / name).read_bytes()[:24]
    assert head[:8] == b"\x89PNG\r\n\x1a\n", name + " has to be a PNG"
    print(name, struct.unpack(">II", head[16:]))
assert struct.unpack(">II", (chrome / "images/icon-128.png").read_bytes()[16:24]) == (128, 128)
content = (firefox / "userContent.css").read_text()
picture = base64.b64decode(re.search(r"base64,([^\"]+)", content)[1])
assert picture[:4] == b"RIFF" and picture[8:12] == b"WEBP" and content == b.user_content(picture)
for css in (content, b.user_chrome()):
    bare = re.sub(r'/\*.*?\*/|"[^"]*"', "", css, flags=re.S)
    assert bare.count("{") == bare.count("}") and "@import" not in bare
    assert all(d.strip().endswith("!important") for d in re.findall(r"[^{};]+(?=;)", bare)), "Firefox's own rules win without it"
size = sum(f.stat().st_size for f in b.OUT.rglob("*") if f.is_file())
assert size < 300_000, size
PY
ok '"$python" "$box/files.py" "$here" > "$box/files"' "files: manifests, pictures and styles are whole, and are what src/browser.py writes"

# ---- a home with every kind of Firefox ----
# Only basic tools and the stand-ins are on PATH, so it does not matter which browsers are installed here.
mkdir "$box/bin"
for tool in awk basename bash cat cmp cp cut diff dirname find grep head ln ls md5sum mkdir mktemp mv paste rmdir sed sh sort tail touch tr uname wc xargs; do
    ln -s "$(command -v "$tool")" "$box/bin/$tool"
done
export OUTSIDE="$PATH"
printf '#!/bin/sh\nPATH="$OUTSIDE" exec rm "$@"\n' > "$box/bin/rm"
printf '#!/bin/sh\n' > "$box/bin/google-chrome"
chmod +x "$box/bin/rm" "$box/bin/google-chrome"
export PATH="$box/bin"

old="$HOME/.mozilla/firefox" xdg="$HOME/.config/mozilla/firefox"
snap="$HOME/snap/firefox/common/.mozilla/firefox" flat="$HOME/.var/app/org.mozilla.firefox/.mozilla/firefox"
profile() { mkdir -p "$1"; echo 'user_pref("a.b", 1);' > "$1/prefs.js"; }
# Two profiles: the old default flag is on one, but this Firefox opens the other.
profile "$old/aaa.default"; profile "$old/bbb.default-release"
printf '[Profile1]\nName=default\nIsRelative=1\nPath=aaa.default\nDefault=1\n\n[Profile0]\nName=default-release\nIsRelative=1\nPath=bbb.default-release\n\n[General]\nStartWithLastProfile=1\nVersion=2\n\n[Install4F96D1932A9F858E]\nDefault=bbb.default-release\nLocked=1\n' > "$old/profiles.ini"
printf '[4F96D1932A9F858E]\nDefault=bbb.default-release\nLocked=1\n\n' > "$old/installs.ini"
mkdir "$old/bbb.default-release/chrome"
printf '@charset "utf-8";\n@import url("mine.css");\n@namespace url("http://www.mozilla.org/keymaster/gatekeeper/there.is.only.xul");\n#TabsToolbar { color: green !important }' > "$old/bbb.default-release/chrome/userChrome.css"
printf 'user_pref("browser.startup.page", 3);' > "$old/bbb.default-release/user.js"
# A profile outside of the folder, with a linked userChrome.css.
profile "$box/far away/ccc"; mkdir "$box/far away/ccc/chrome" "$box/dots"
printf '@namespace html url("http://www.w3.org/1999/xhtml");\r\nhtml|a { color: red }\r\n' > "$box/dots/userChrome.css"
ln -s "$box/dots/userChrome.css" "$box/far away/ccc/chrome/userChrome.css"
mkdir -p "$xdg"
printf '[Profile0]\nName=x\nIsRelative=0\nPath=%s\n' "$box/far away/ccc" > "$xdg/profiles.ini"
# Snap: the section is only in installs.ini, and the lines end the Windows way. An empty userContent.css is there.
profile "$snap/ddd"; profile "$snap/eee"; mkdir "$snap/eee/chrome"; : > "$snap/eee/chrome/userContent.css"
printf '[Profile0]\r\nPath=ddd\r\nIsRelative=1\r\nDefault=1\r\n[Profile1]\r\nPath=eee\r\nIsRelative=1\r\n' > "$snap/profiles.ini"
printf '[AB12]\r\nDefault=eee\r\n' > "$snap/installs.ini"
# Flatpak: from before 67, with the default flag alone.
profile "$flat/fff"; profile "$flat/ggg"
printf '[Profile0]\nPath=fff\nIsRelative=1\n[Profile1]\nPath=ggg\nIsRelative=1\nDefault=1\n' > "$flat/profiles.ini"

everything() { (cd "$box" && find "my home" "far away" dots \( -type f -exec md5sum {} + \) -o \( -type l -printf '%p -> %l\n' \) -o \( -type d -printf '%p/\n' \) | sort -k 2); }
run() { "$here/install.sh" "$@"; }
mkdir -p "$data"
everything > "$box/before"

run --only=browser > "$box/out"
ok 'diff <(everything | grep -v "Bloodskin-chrome\|bloodskin-browser") "$box/before"' "install: touches no browser profile"
ok 'cmp -s "$HOME/Bloodskin-chrome/manifest.json" "$here/browser/chrome/manifest.json" && [ -s "$HOME/Bloodskin-chrome/images/drop.png" ]' "install: the Chrome theme is in a folder you can see"
ok 'grep -q "with --apply=browser" "$box/out" && grep -q "chrome://extensions" "$box/out" && grep -qF "     $HOME/Bloodskin-chrome" "$box/out"' "install: says how to switch both"

run --apply=browser > "$box/out"
styled="$(cd "$box" && find . -path "*/chrome/bloodskin/userChrome.css" | sort | paste -sd ' ')"
ok '[ "$styled" = "./far away/ccc/chrome/bloodskin/userChrome.css ./my home/.mozilla/firefox/bbb.default-release/chrome/bloodskin/userChrome.css ./my home/.var/app/org.mozilla.firefox/.mozilla/firefox/ggg/chrome/bloodskin/userChrome.css ./my home/snap/firefox/common/.mozilla/firefox/eee/chrome/bloodskin/userChrome.css" ]' "apply: the profile that each Firefox opens, and no other"
mine="$old/bbb.default-release"
ok '[ "$(head -n 4 "$mine/chrome/userChrome.css")" = $'"'@charset \"utf-8\";\n/* >>> bloodskin >>> */\n@import url(\"bloodskin/userChrome.css\");\n/* <<< bloodskin <<< */'"' ]' "apply: our import stands before all rules, after @charset"
ok '[ "$(head -n 2 "$snap/eee/chrome/userContent.css" | tail -n 1)" = "@import url(\"bloodskin/userContent.css\");" ]' "apply: the new tab page too"
ok 'grep -qx "user_pref(\"toolkit.legacyUserProfileCustomizations.stylesheets\", true);" "$mine/user.js" && grep -qx "user_pref(\"browser.startup.page\", 3);" "$mine/user.js"' "apply: the setting is on a line of its own in user.js"
ok '[ -L "$box/far away/ccc/chrome/userChrome.css" ] && grep -q "bloodskin/userChrome.css" "$box/dots/userChrome.css"' "apply: a linked file is edited in place"
ok 'grep -q "switched Firefox, Firefox (Flatpak), Firefox (Snap)\. .*start it again" "$box/out" && grep -q "Load unpacked" "$box/out" && ! grep -q "desktop now uses it" "$box/out"' "apply: says what it switched, and what to click in Chrome"
ok '[ "$(cat "$mine/prefs.js")" = "user_pref(\"a.b\", 1);" ]' "apply: leaves prefs.js alone"

everything > "$box/applied"
run --apply=browser > /dev/null
run --only=browser > /dev/null
ok 'diff "$box/applied" <(everything)' "apply and install again: nothing changes"
echo old > "$mine/chrome/bloodskin/userChrome.css"
echo old > "$HOME/Bloodskin-chrome/manifest.json.bak"
echo '{ "name": "Bloodskin", "version": "0.1" }' > "$HOME/Bloodskin-chrome/manifest.json"
echo old > "$HOME/Bloodskin-chrome/Cached Theme.pak"
run --only=browser > /dev/null
rm "$HOME/Bloodskin-chrome/manifest.json.bak"
ok 'diff "$box/applied" <(everything)' "update: new files reach the profiles and the Chrome folder, and Chrome's old copy goes"

run --uninstall=browser > "$box/out"
ok 'diff "$box/before" <(everything)' "remove: every file and folder is back, byte for byte"
ok 'grep -q "Reset it in about:config" "$box/out" && grep -q "Reset to default" "$box/out"' "remove: says what is left to do"
run --uninstall=browser > "$box/out"
ok 'diff "$box/before" <(everything) && ! grep -q about:config "$box/out"' "remove again: nothing happens"

# ---- what the user changed since stays ----
run --apply=browser > /dev/null
echo '#nav-bar { color: blue }' >> "$snap/eee/chrome/userChrome.css"
echo 'user_pref("c.d", 2);' >> "$snap/eee/user.js"
printf '[Profile0]\nPath=ddd\nIsRelative=1\n' > "$snap/profiles.ini"
printf '[AB12]\nDefault=ddd\n' > "$snap/installs.ini"
run --uninstall=browser > /dev/null
ok '[ "$(cat "$snap/eee/chrome/userChrome.css")" = "#nav-bar { color: blue }" ] && [ "$(cat "$snap/eee/user.js")" = "user_pref(\"c.d\", 2);" ]' "remove: lines added since stay, in a profile that Firefox no longer lists"
ok '[ -z "$(find "$box" -name bloodskin -o -name browser-profiles)" ]' "remove: nothing of ours is left"

# ---- a file that can't be changed ----
ln -s "$box/nowhere/user.js" "$flat/ggg/user.js"
everything > "$box/before"
run --apply=browser > "$box/out"
ok 'grep -q "Firefox (Flatpak): I could not change" "$box/out" && [ ! -e "$flat/ggg/chrome" ] && grep -q "switched Firefox, Firefox (Snap)" "$box/out"' "apply: a broken link stops that profile only, with nothing half done"
run --uninstall=browser > /dev/null
ok 'diff "$box/before" <(everything)' "remove: all back"

# ---- only Chrome, a folder of that name that is not ours, and no browser ----
rm -rf "${HOME:?}"; mkdir -p "$HOME/Bloodskin-chrome" "$HOME/.var/app/com.google.Chrome"
echo mine > "$HOME/Bloodskin-chrome/manifest.json"
run --apply=browser > "$box/out"
ok '[ "$(cat "$HOME/Bloodskin-chrome/manifest.json")" = mine ] && grep -qF "     $data/bloodskin-browser/chrome" "$box/out" && [ -s "$data/bloodskin-browser/chrome/manifest.json" ]' "a folder that is not ours is left alone, and the steps name the other one"
ok '[ "$(grep -c "Load unpacked" "$box/out")" = 1 ] && grep -q "flatpak override --user" "$box/out"' "only Chrome: prints the steps once, with the Flatpak line"
run --uninstall=browser > /dev/null
ok '[ "$(cat "$HOME/Bloodskin-chrome/manifest.json")" = mine ] && [ ! -e "$data/bloodskin-browser" ]' "remove: leaves it alone too"
rm -rf "${HOME:?}" "$box/bin/google-chrome"; mkdir -p "$HOME"
run --apply=browser > "$box/out"
ok 'grep -q "found no Firefox profile and no Chrome" "$box/out" && [ ! -e "$HOME/Bloodskin-chrome" ] && [ -s "$data/bloodskin-browser/chrome/manifest.json" ]' "no browser: says so, and puts nothing in plain sight"
run --uninstall=browser > /dev/null
ok '[ -z "$(find "$HOME" -type f)" ]' "no browser: remove works"
