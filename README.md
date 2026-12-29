# Rice Wheel

My Hyprland desktop with three looks and a round button in the middle of it. Click the button, pick a look, and the whole desktop changes in one move: the screen freezes for a moment, then the new look opens as a circle across all monitors.

![The wheel switching between all three looks](pictures/wheel.webp)

It is not only the desktop. The bar, dock, menus, terminal, browser, file manager, chat, music player and Steam change with it.

## The looks

| | Desktop | Terminal | Power menu |
|---|---|---|---|
| **Ultrawhite**<br>matte white paper, black, one orange | ![](pictures/white-wheel.webp) | ![](pictures/white-kitty.webp) | ![](pictures/white-menu.webp) |
| **Liquid Glass**<br>clear glass that bends what is behind it | ![](pictures/glass-wheel.webp) | ![](pictures/glass-kitty.webp) | ![](pictures/glass-menu.webp) |
| **Legacy**<br>black and simple | ![](pictures/legacy-wheel.webp) | ![](pictures/legacy-kitty.webp) | ![](pictures/legacy-menu.webp) |

## What you need

Made on Arch Linux with these versions. Older ones may not work, because the config is written in Lua.

- [Hyprland](https://hypr.land) 0.57
- [Dux Material Shell](https://github.com/duxlabs-dev/dux-shell) (DMS) 2.1
- [Quickshell](https://quickshell.org) 0.3

```sh
sudo pacman -S --needed hyprland quickshell git python
yay -S --needed dux-shell-git
```

The installer offers to get everything else with `yay` or `paru`.

For the icons in the pictures, also install the [Colloid icon theme](https://github.com/vinceliuice/Colloid-icon-theme).

## Install

Run this inside a running Hyprland session:

```sh
git clone https://github.com/CashKhonshu/rice-wheel
cd rice-wheel
python3 install.py
```

A menu opens. Move with the arrow keys, tick with `Space`, press `a` for everything and `Enter` to start:

- **Looks**: one, two or all three. The wheel only shows the ones you ticked.
- **Programs**: kitty, neofetch, btop, nano, Qt apps, GTK apps, Firefox, VS Code, Vesktop, Spotifast, Steam, Prism. A program you leave out keeps its own look, also when you switch. If a ticked one is missing, the installer asks before it installs it. Steam needs the multilib repository.
- **Extras**: the keybinds, white app icons, clock, Claude card, phone in the bar, emoji picker, autoclicker.

Then log out and in once. To change your choice or to update, run `git pull` and `python3 install.py` again. It remembers what you ticked.

- **It replaces your Hyprland and DMS config and the theme files of everything you tick.** The old ones are kept in `~/.local/share/rice-wheel-backup`.
- `u` in the menu or `python3 install.py undo` puts them back. Leaving out something that you had ticked before does not: its files stay as they are.
- **Without the keybinds of this rice** your own stay. They are read from your old `hyprland.lua`, which is now `~/.config/hypr/my-old-hyprland.lua`. Other things in it, such as programs that start with the desktop, are not taken over. An old `hyprland.conf` can't be read, so then you get the keybinds of the rice.
- Without the menu: `python3 install.py all`, or name the parts, for example `python3 install.py white kitty keys`.
- Your keyboard layout, mouse speed and monitor setup stay as they are.
- It downloads up to four add-ons from their own projects: hyprsplit, the power menu, the clock and the KDE Connect plugin.

## Keys

`SUPER` is the Windows key. If you come from Windows, start with these:

![Same as Windows: Win opens the search, Win+E files, Win+V clipboard history, Win+L locks the screen, Win+Shift+S screenshot, Win+N notifications, Win+. emoji, Ctrl+Alt+Del task manager](pictures/keys-same.webp)

![Different from Windows: Win+C closes a window, Win+Q terminal, Win+F Firefox, Win+Shift+F full screen, Win+X power menu, Win+X then T changes the look. Careful: Alt+Tab floats the window and does not switch, Win+Shift+M shuts down immediately](pictures/keys-different.webp)

![Windows and workspaces: Win and the left mouse button moves a window, the right one resizes it, Win+Shift+arrows moves it in the layout, Win+1 to 0 goes to workspace 1 to 10, Win+Shift+1 to 0 sends the window there](pictures/keys-windows.webp)

And these belong to the wheel and the rest:

| Key | What it does |
|---|---|
| Click the round button | Open the wheel, then click a look |
| `SUPER` `X`, then `T` | Open the wheel on top of windows |
| Arrow keys, `Enter`, `Esc` | Choose, switch, close |
| `SUPER` | App launcher |
| `SUPER` `Q` / `E` / `F` | Terminal / files / Firefox |
| `SUPER` `C` | Close the window |
| `SUPER` `1`…`0` | Workspaces, each monitor has its own ten |
| `F6` | Autoclicker window |

All other keys are in [hyprland.lua](home/.config/hypr/hyprland.lua).

## Apps

| App | What you have to do |
|---|---|
| kitty, btop, nano, neofetch | Nothing |
| Dolphin and other Qt or GTK apps | Nothing. Reopen a window that was open during the switch. |
| VS Code | Nothing. It needs to have been started once before the install. |
| Firefox | Restart it once after the install |
| [Spotifast](https://github.com/crmne/spotifast) | Choose the theme "Glass" in its settings once |
| [Vesktop](https://github.com/Vencord/Vesktop) | Nothing, if it was installed and closed during the install. Otherwise quit it (right click on its tray icon) and run `python3 vesktop.py`. The Flatpak version is not supported. |
| Steam | Install [Millennium](https://github.com/SteamClientHomebrew/Millennium). Ultrawhite has its own theme. Liquid Glass and Legacy use [Aika](https://github.com/hatewxb/Aika), so install that too. A clear glass theme is included as well: choose "Liquid Glass" in Millennium. Steam changes when it is started the next time. |
| Prism (the download manager) | Build the small add-on with the command at the top of [prism-glass.c](home/.local/share/prism-glass/prism-glass.c), then start Prism with `LD_PRELOAD` set to the `.so` file |
| Icons for games in the dock | `systemctl --user enable --now steam-icon-daemon` |
| Claude card on the desktop | Shows your plan limits if you use Claude Code. It asks Anthropic for them with the login Claude Code saved on your PC ([usage.sh](home/.config/dms/plugins/claudeUsage/usage.sh)). Leave it out in the menu if you don't want it. |
| Autoclicker (`F6`) | It needs access to `/dev/uinput`: `sudo pacman -S ydotool` brings the rule for that, then `sudo usermod -aG input $USER` and log in again. Programs you run can then also read your keyboard and mouse directly. |

After a Steam update, run `python3 build.py` in `~/.local/share/Steam/millennium/themes/LiquidGlass` and then in `Ultrawhite`.

## Add your own look

The wheel divides itself: four looks make quarters, five make fifths.

1. Copy a file in `~/.local/share/rice-themes`, for example `glass.json` to `mine.json`.
2. Change its `name`, `order`, `wallpaper` and the colours under `wheel`.
3. Switch to it and change your settings as you like. When you switch away, they are saved into that look.

`rice-theme list` shows all looks, `rice-theme NAME` switches without the wheel.

## How it works

- [`rice-wheel`](home/.config/quickshell/rice-wheel) is a small Quickshell program of its own, so it keeps moving while the shell changes underneath.
- [`rice-theme`](home/.local/bin/rice-theme) does the switch. A look only holds the settings that belong to it, everything else in your files is left alone.
- `export.py` rebuilds `home/` from my own PC. It cuts out personal parts and stops if it finds an address, a key or a device ID.
- `python3 -m pytest test_repo.py` checks the installer and the export.

## Good to know

- The lock screen looks grey in Ultrawhite, because the shell always darkens it.
- Steam's store pages stay dark in Ultrawhite.
- With an NVIDIA card, add the variables from the [Hyprland wiki](https://wiki.hypr.land/Nvidia/) yourself.

## Credits

- [hyprsplit](https://github.com/shezdy/hyprsplit) by shezdy, [Fullscreen Power Menu](https://github.com/JDKamalakar/DMS-Fullscreen_Power_Menu) by JDKamalakar, [Modern Clock](https://github.com/beefsizzle/ModernClockDMS) by beefsizzle and the [official DMS plugins](https://github.com/AvengeMedia/dms-plugins). They are downloaded, not copied. My changes to the first two are in [patches](patches).
- The Kvantum themes LiquidGlass and Ultrawhite are based on [MacTahoe](https://github.com/vinceliuice/MacTahoe-kde) by Vince Liuice ([LGPL-3.0](licenses/MacTahoe-kde-LGPL-3.0.txt)). KvGlass is by Victor Calles. The DMS theme Amoled Black is by acup.
- The white and the glass wallpaper were made for this setup. `turtle.png` has no artist noted in the file. If it is yours, open an issue and it will be credited or removed.
- App logos belong to their owners.
