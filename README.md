# Bloodskin

<a href="https://github.com/santhoshkammari/bloodskin/stargazers"><img src="https://img.shields.io/github/stars/santhoshkammari/bloodskin?style=flat" alt="Stars"></a>
<a href="https://hits.sh/github.com/santhoshkammari/bloodskin/"><img src="https://hits.sh/github.com/santhoshkammari/bloodskin.svg?label=visits&color=dc1f3a" alt="Visits"></a>

A skin for your Linux desktop in the look of the [Blood](https://blood-lang.org) programming language: near-black, blood red, off-white, torn stamp edges, and a few drips.

![The icons](docs/preview.png)

| Part | What you get |
|---|---|
| [`icons`](#icons) | 284 app pictures for about 3,600 icon names, folders, files, devices |
| [`wallpaper`](#wallpaper) | four 4K wallpapers |
| [`cursor`](#cursor) | a red mouse pointer, 42 cursors in five sizes |
| [`terminal`](#terminal-colours) | colours for thirteen terminals |
| [`browser`](#browser) | themes for Firefox and for Chrome, Chromium, Brave and Edge |

No GTK, window or shell theme.

## Install

Put everything on your computer, and switch nothing yet:

```bash
curl -fsSL https://raw.githubusercontent.com/santhoshkammari/bloodskin/main/install.sh | bash
```

Install and switch to all of it:

```bash
curl -fsSL https://raw.githubusercontent.com/santhoshkammari/bloodskin/main/install.sh | bash -s -- --apply=all
```

No sudo, everything goes into your home folder. The installer says what it switched and what is left for you to pick. Run the same line again to update.

**Had it as Bloodicons?** Run the install line once. It takes the old copy out, launchers included, and puts Bloodskin on if Bloodicons was on.

## Options

Put them after `bash -s --`. LIST is one or more of `icons,wallpaper,cursor,terminal,browser`, or `all`.

| Option | What it does |
|---|---|
| `--apply=LIST` | installs and switches to just these parts |
| `--only=LIST` | installs just these parts, and switches nothing |
| `--uninstall` | removes everything the script added |
| `--uninstall=LIST` | removes just these parts |
| `--wallpaper=NAME` | which wallpaper `--apply=wallpaper` switches to |
| `--apply` | installs everything and switches the icons |
| `--cover-all` | icons: gives every other installed app a picture by its category |
| `--keep-logos` | icons: brand apps like Chrome and VS Code keep their own icons |
| `--no-pinned` | icons: leaves launchers with a fixed icon file alone |

## Icons

`--apply=icons` switches them on GNOME, KDE, XFCE, Cinnamon and MATE. By hand, pick **Bloodskin**:

| Desktop | Where |
|---|---|
| GNOME, Ubuntu | GNOME Tweaks > Appearance > Icons |
| KDE Plasma | System Settings > Colors & Themes > Icons |
| XFCE | Settings > Appearance > Icons |
| Cinnamon | System Settings > Themes > Icons |
| MATE | Control Center > Appearance > Customize > Icons |

On GNOME a command does it too: `gsettings set org.gnome.desktop.interface icon-theme Bloodskin`

- 284 app pictures that answer to about 3,600 icon names: GNOME, KDE, XFCE, Cinnamon and MATE apps, browsers, editors, JetBrains, office, media, chat, games.
- 40 folders and the trash, 39 kinds of file, 41 devices.
- Of the apps in Ubuntu 24.04's catalogue, 44 of 45 in `main` and 913 of 1,509 non-game apps in `universe`. `--cover-all` takes the rest.
- Not covered: toolbar and top bar symbols, which come from your desktop's own theme, and the art of single games.

**Brand apps have new pictures, not recoloured logos.** Each one shows the app's name or its job: Firefox is a flame, Edge a razor blade, VLC a film reel, Docker containers on a hook.

**Launchers with a fixed icon file.** Snap apps (Firefox on Ubuntu) and JetBrains apps name an icon file in their launcher, so no icon theme can change them. The installer makes your own copy of such a launcher in `~/.local/share/applications`, or edits the one already there, so that it follows the theme. `--uninstall` puts them back.

## Wallpaper

Four wallpapers at 3840 x 2160, drawn like the icons: torn paper in near-black and deep red, with some blood.

![The four wallpapers](docs/wallpaper.png)

```bash
# install them and switch to blood-drop
curl -fsSL https://raw.githubusercontent.com/santhoshkammari/bloodskin/main/install.sh | bash -s -- --apply=wallpaper

# or to another one: blood-drip, blood-moon, blood-still
curl -fsSL https://raw.githubusercontent.com/santhoshkammari/bloodskin/main/install.sh | bash -s -- --apply=wallpaper --wallpaper=blood-moon

# remove them
curl -fsSL https://raw.githubusercontent.com/santhoshkammari/bloodskin/main/install.sh | bash -s -- --uninstall=wallpaper
```

- They go into `~/.local/share/backgrounds/bloodskin`. The wallpaper settings of GNOME, KDE and MATE list them. In XFCE and Cinnamon, add that folder.
- `--apply=wallpaper` works on GNOME, KDE, XFCE, Cinnamon and MATE. On other desktops, pick the file yourself.
- Removing them brings back the wallpaper you had, but not on KDE: there you pick another one yourself.
- The main shapes stay in view on 16:10, 3:2 and 21:9 screens.
- `python src/wallpaper.py` draws them again. It needs only numpy and Pillow.

## Cursor

![The cursors](docs/cursor.png)

A blood red mouse pointer with an off-white rim, so you can see it on dark, light and red. Install it and switch to it:

```bash
curl -fsSL https://raw.githubusercontent.com/santhoshkammari/bloodskin/main/install.sh | bash -s -- --apply=cursor
```

`--only=cursor` installs it and switches nothing. `--uninstall=cursor` removes it and puts your old cursor back.

- `--apply` works on GNOME, KDE Plasma, XFCE, Cinnamon and MATE. On other desktops the installer says where to pick **Bloodskin-cursor**.
- Programs that are open may show the old cursor until you restart them. Log out and in once and it is everywhere. Some Snap and Flatpak apps can't see themes in your home folder and keep their own.
- 42 cursors that answer to 171 names: all of CSS, the old X11 names and the ones Qt, GTK and Firefox use. Wait is a drop that fills up.
- Drawn for sizes 24, 32, 48, 64 and 96. The files are in `~/.local/share/icons/Bloodskin-cursor`, with a link in `~/.icons`. `python src/cursor.py` draws them.

The installer leaves the size alone. To change it:

| Desktop | Where |
|---|---|
| GNOME, Ubuntu | Settings > Accessibility > Seeing > Cursor Size, or `gsettings set org.gnome.desktop.interface cursor-size 32` |
| KDE Plasma | System Settings > Colors & Themes > Cursors > Size |
| XFCE | Settings > Mouse and Touchpad > Theme > Cursor size |
| Cinnamon | `gsettings set org.cinnamon.desktop.interface cursor-size 32` |
| MATE | `gsettings set org.mate.peripherals-mouse cursor-size 32` |

## Terminal colours

![Terminal colours](docs/terminal.png)

Colours for the terminal you already have: near-black, off-white text, a blood red cursor, and a real green, yellow, blue, magenta and cyan, so that `git diff`, errors and code stay easy to read.

```bash
# install, and switch every terminal it finds
curl -fsSL https://raw.githubusercontent.com/santhoshkammari/bloodskin/main/install.sh | bash -s -- --apply=terminal

# install only, then pick Bloodskin in the terminal's settings
curl -fsSL https://raw.githubusercontent.com/santhoshkammari/bloodskin/main/install.sh | bash -s -- --only=terminal

# remove, and put your old colours back
curl -fsSL https://raw.githubusercontent.com/santhoshkammari/bloodskin/main/install.sh | bash -s -- --uninstall=terminal
```

Open a new terminal window to see it.

| Terminal | How it is switched |
|---|---|
| GNOME Terminal, Tilix | a new profile, Bloodskin, becomes the default. Yours stays |
| Ptyxis, Konsole, XFCE Terminal | through their own settings |
| GNOME Console | through its settings, in versions that have custom colours |
| kitty, Alacritty, foot, Ghostty, xterm | a few marked lines at the end of the config file |
| WezTerm, Terminator | the same if you have no config yet, else you get the line to add |
| Flatpak versions of Ptyxis and Konsole | only installed, you pick it |

For any other terminal, `sh ~/.local/share/bloodskin-terminal/escapes.sh` colours the window it runs in.

A config that already sets its own colours in a way that would clash is left alone, and the installer says so. The colours are in `src/terminal.py`, which writes the files in `terminal/`.

## Browser

![The Firefox and Chrome themes](docs/browser.png)

This is a drawing made from the themes' real colours and pictures, not a screenshot. Your browser's own layout can look a little different.

### Firefox

```bash
curl -fsSL https://raw.githubusercontent.com/santhoshkammari/bloodskin/main/install.sh | bash -s -- --apply=browser
```

Then close all Firefox windows and start it again.

- The files are in your profile, so it stays after a restart and after Firefox updates.
- Firefox only takes themes that Mozilla has signed, so this uses Firefox's own way for personal styles: `userChrome.css` and `userContent.css` in your profile, and one setting in `user.js`. Your own lines in those files stay, and win over these.
- It covers tabs, toolbar, address bar, menus, sidebar and the new tab page. It is written for Firefox 153 and later. Mozilla sometimes renames a colour, and then that spot goes back to Firefox's own look until this theme is updated.
- It switches the profile that Firefox opens by default. Snap, Flatpak and LibreWolf are covered too.

### Chrome, Chromium, Brave, Edge

A script can't switch these. Install first:

```bash
curl -fsSL https://raw.githubusercontent.com/santhoshkammari/bloodskin/main/install.sh | bash -s -- --only=browser
```

Then, once in each browser:

1. Type `chrome://extensions` in the address bar and press Enter.
2. Turn on **Developer mode**, at the top right.
3. Click **Load unpacked**, press Ctrl+L, type the folder that the installer printed, and open it. That is `Bloodskin-chrome` in your home folder.
4. Leave Developer mode on. Newer versions of Chrome turn off extensions loaded this way when it is off, and it isn't confirmed that themes are spared.

- It should stay after a restart and after updates, as long as the folder stays where it is. If it goes away, look at Developer mode first.
- It covers tabs, toolbar, bookmarks, address bar and the new tab page. A Chrome theme can't colour menus. Brave and Edge may use only some of the colours.
- Vivaldi and Opera have their own kind of themes and can't use this one.

### Update and remove

Run the same line again to update, then restart the browser.

To remove it, first go to Settings > Appearance > Theme > **Reset to default** in Chrome, then:

```bash
curl -fsSL https://raw.githubusercontent.com/santhoshkammari/bloodskin/main/install.sh | bash -s -- --uninstall=browser
```

This puts your Firefox files back as they were.

**One-click install** would need the stores: a Chrome Web Store developer account with a one-time fee, and a Mozilla add-ons account to have the Firefox theme signed. Both themes are ready for that in `browser/`. `python src/browser.py` makes them and needs numpy and Pillow.

## Change it

Everything is drawn by code in `src/`: `build.py` the icons, `wallpaper.py`, `cursor.py`, `terminal.py` and `browser.py` the rest. One line in `src/apps.py` is one app, and `src/names.txt` says which icon names it answers to.

```bash
pip install -r src/requirements.txt
python src/build.py            # draws Bloodskin/
python src/preview.py          # draws docs/preview.png, needs rsvg-convert
for t in tests/*_test.sh; do bash "$t"; done     # tests the installer in throwaway homes
```

The torn edges are part of the paths, with no SVG filter, so GTK and Qt draw them the same.

## Credits

- Colours and style follow [Blood](https://github.com/anomalyco/blood) by Anomaly (MIT). This is a fan project, not made or approved by them.
- Letters come from [Anton](https://github.com/googlefonts/AntonFont), under the [SIL Open Font License](src/anton-OFL.txt).
- Many icon names were checked against [Papirus](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme) and the freedesktop [shared-mime-info](https://gitlab.freedesktop.org/xdg/shared-mime-info) list. No artwork was taken from them.
- App names belong to their owners.

[MIT](LICENSE)
