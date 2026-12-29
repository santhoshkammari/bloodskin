# Bloodskin

Linux icons in the look of the [Blood](https://blood-lang.org) programming language: near-black tile, blood red, off-white, torn stamp edges, and a few drips.

Icons only. No desktop theme, no shell theme.

![Bloodskin preview](docs/preview.png)

## Install

```bash
curl -fsSL https://raw.githubusercontent.com/santhoshkammari/bloodskin/main/install.sh | bash
```

No sudo. It goes into `~/.local/share/icons/Bloodskin`. Then pick **Bloodskin**:

| Desktop | Where |
|---|---|
| GNOME, Ubuntu | GNOME Tweaks > Appearance > Icons |
| KDE Plasma | System Settings > Colors & Themes > Icons |
| XFCE | Settings > Appearance > Icons |
| Cinnamon | System Settings > Themes > Icons |
| MATE | Control Center > Appearance > Customize > Icons |

On GNOME a command does it too: `gsettings set org.gnome.desktop.interface icon-theme Bloodskin`

Run the install line again to update.

**Had it as Bloodicons?** Run the install line once. It takes the old copy out, launchers included, and puts Bloodskin on if Bloodicons was on.

## Options

Put them after `bash -s --`, like `curl ... | bash -s -- --apply`.

| Option | What it does |
|---|---|
| `--apply` | also switches the desktop to the icons (GNOME, KDE, XFCE, Cinnamon, MATE) |
| `--apply=LIST` | installs and switches to just the parts you list, or `--apply=all` |
| `--only=LIST` | installs just the parts you list, and switches nothing |
| `--cover-all` | gives every other installed app a picture by its category |
| `--keep-logos` | brand apps like Chrome and VS Code keep their own icons |
| `--no-pinned` | leaves launchers with a fixed icon file alone |
| `--uninstall` | removes everything the script added |
| `--uninstall=LIST` | removes just the parts you list |

LIST is part names with commas. The part so far is `icons`.

**Launchers with a fixed icon file.** Snap apps (Firefox on Ubuntu) and JetBrains apps name an icon file in their launcher, so no icon theme can change them. The installer makes your own copy of such a launcher in `~/.local/share/applications`, or edits the one already there, so that it follows the theme. `--uninstall` puts them back.

## What is covered

- 284 app pictures that answer to about 3,600 icon names: GNOME, KDE, XFCE, Cinnamon and MATE apps, browsers, editors, JetBrains, office, media, chat, games.
- 40 folders and the trash, 39 kinds of file, 41 devices.
- Of the apps in Ubuntu 24.04's catalogue, 44 of 45 in `main` and 913 of 1,509 non-game apps in `universe`. `--cover-all` takes the rest.
- Not covered: toolbar and top bar symbols, which come from your desktop's own theme, and the art of single games.

**Brand apps have new pictures, not recoloured logos.** Each one shows the app's name or its job: Firefox is a flame, Edge a razor blade, VLC a film reel, Docker containers on a hook.

## Wallpaper

Four wallpapers at 3840 x 2160, drawn like the icons: torn paper in near-black and deep red, with some blood.

![The four wallpapers](docs/wallpaper.png)

```bash
# install them and switch to blood-drop
curl -fsSL https://raw.githubusercontent.com/santhoshkammari/bloodicons/main/install.sh | bash -s -- --apply=wallpaper

# or to another one: blood-drip, blood-moon, blood-still
curl -fsSL https://raw.githubusercontent.com/santhoshkammari/bloodicons/main/install.sh | bash -s -- --apply=wallpaper --wallpaper=blood-moon

# remove them
curl -fsSL https://raw.githubusercontent.com/santhoshkammari/bloodicons/main/install.sh | bash -s -- --uninstall=wallpaper
```

- They go into `~/.local/share/backgrounds/bloodicons`. The wallpaper settings of GNOME, KDE and MATE list them. In XFCE and Cinnamon, add that folder.
- `--apply=wallpaper` works on GNOME, KDE, XFCE, Cinnamon and MATE. On other desktops, pick the file yourself.
- Removing them brings back the wallpaper you had, but not on KDE: there you pick another one yourself.
- The main shapes stay in view on 16:10, 3:2 and 21:9 screens.
- `python src/wallpaper.py` draws them again. It needs only numpy and Pillow.

## Change it

The icons are drawn by code in `src/`. One line in `src/apps.py` is one app, and `src/names.txt` says which icon names it answers to.

```bash
pip install -r src/requirements.txt
python src/build.py            # draws Bloodskin/
python src/preview.py          # draws docs/preview.png, needs rsvg-convert
bash tests/install_test.sh     # tests the installer in a throwaway home
```

The torn edges are part of the paths, with no SVG filter, so GTK and Qt draw them the same.

## Credits

- Colours and style follow [Blood](https://github.com/anomalyco/blood) by Anomaly (MIT). This is a fan project, not made or approved by them.
- Letters come from [Anton](https://github.com/googlefonts/AntonFont), under the [SIL Open Font License](src/anton-OFL.txt).
- Many icon names were checked against [Papirus](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme) and the freedesktop [shared-mime-info](https://gitlab.freedesktop.org/xdg/shared-mime-info) list. No artwork was taken from them.
- App names belong to their owners.

[MIT](LICENSE)
