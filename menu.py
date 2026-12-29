"""What the installer can install, and the menu to choose from it."""
import os, re, shutil, sys, termios, tty

# name: (text in the menu, program that shows it is already there, packages with the program first, files that belong to it)
PARTS = {
    "white": ("Ultrawhite, matte white paper", None, (), (".local/share/rice-themes/white.json", "Pictures/Wallpapers/ultrawhite.png")),
    "glass": ("Liquid Glass, clear glass", None, (), (".local/share/rice-themes/glass.json", "Pictures/Wallpapers/liquid-glass.png")),
    "legacy": ("Legacy, black and simple", None, (), (".local/share/rice-themes/legacy.json", "Pictures/Wallpapers/turtle.png")),
    "kitty": ("kitty, the terminal", "kitty", ("kitty", "ttf-meslo-nerd-font-powerlevel10k"), (".config/kitty/",)),
    "neofetch": ("neofetch, system info in the terminal", "neofetch", ("neofetch",), (".config/neofetch/",)),
    "btop": ("btop, system monitor", "btop", ("btop",), (".config/btop/",)),
    "nano": ("nano, text editor", "nano", ("nano",), (".nanorc",)),
    "qt": ("Dolphin and other Qt apps", "dolphin", ("dolphin", "kvantum", "qt6ct-kde"), (".config/Kvantum/", ".config/qt5ct/", ".config/qt6ct/", ".config/kdeglobals", ".config/dolphinrc", ".local/share/color-schemes/")),
    "gtk": ("GTK apps", None, (), (".config/gtk-3.0/", ".config/gtk-4.0/", ".local/share/themes/")),
    "firefox": ("Firefox", "firefox", ("firefox",), ("@FIREFOX@/",)),
    "code": ("VS Code", "code", ("code",), (".config/Code/", ".config/Code - OSS/")),
    "vesktop": ("Vesktop (Discord)", "vesktop", ("vesktop",), (".config/vesktop/",)),
    "spotifast": ("Spotifast", "spotifast", ("spotifast-bin",), (".config/spotifast/",)),
    "steam": ("Steam with Millennium", "steam", ("steam", "millennium"), (".local/share/Steam/", ".config/millennium/")),
    "prism": ("Prism, the download manager", "prism", (), (".local/share/prism-glass/",)),
    "keys": ("Keybinds of this rice (without: yours stay)", None, ("kitty",), ()),
    "icons": ("White app icons in the dock and the launcher", None, (), ("Pictures/icons/", ".local/share/rice-themes/icons/", ".local/share/applications/", ".local/bin/cpdesktop", ".local/bin/steam-icon-daemon.sh", ".config/systemd/")),
    "clock": ("Clock on the desktop", None, (), ()),
    "claude": ("Claude card on the desktop, shows your plan limits", "claude", (), (".config/dms/plugins/claudeUsage/",)),
    "phone": ("Phone in the bar (KDE Connect)", "kdeconnect-cli", ("kdeconnect",), ()),
    "emoji": ("Emoji picker (SUPER + .)", "hypremoji", ("hypremoji",), (".config/hypremoji/",)),
    "autoclick": ("Autoclicker (F6)", "ydotool", ("ydotool", "python-evdev"), (".config/hypr/autoclick.lua", ".config/quickshell/autoclick/", ".local/bin/autoclick")),
}
LOOKS = ("white", "glass", "legacy")
HEADINGS = {"white": "Looks", "kitty": "Programs", "keys": "Extras"}


def part_of(file): return next((name for name, part in PARTS.items() if file.startswith(part[3])), None)  # None: always installed
def there(name): return not PARTS[name][1] or bool(shutil.which(PARTS[name][1]))


def choose(ticked, can_undo):
    """returns the set of ticked parts, "undo", or None if the user quits"""
    names, at, note = list(PARTS), 0, ""
    def draw():
        width, height = shutil.get_terminal_size(); rows, row = [], 0
        for i, name in enumerate(names):
            if name in HEADINGS: rows += ["", f"\x1b[1m{HEADINGS[name]}\x1b[0m"]
            if i == at: row = len(rows)
            text = f" [{'x' if name in ticked else ' '}] {PARTS[name][0]}{'' if there(name) else '  - not installed yet'}"[:width - 1]
            rows.append(f"\x1b[7m{text}\x1b[0m" if i == at else text)
        room = max(1, height - 5); top = max(0, min(row - room // 2, len(rows) - room))  # scrolls in a small window
        keys = "Space: tick   a: all or none   Enter: install   " + ("u: undo the last install   " if can_undo else "") + "q: quit"
        lines = ["\x1b[1mRice Wheel\x1b[0m: choose what to install, with the arrow keys", *rows[top:top + room], "", (note or ("more below" if top + room < len(rows) else ""))[:width - 1], keys[:width - 1]]
        sys.stdout.write("\x1b[H" + "\x1b[K\n".join(lines) + "\x1b[J"); sys.stdout.flush()

    fd = sys.stdin.fileno(); before = termios.tcgetattr(fd)
    sys.stdout.write("\x1b[?1049h\x1b[?25l")
    try:
        tty.setcbreak(fd)
        while True:
            draw(); note = ""
            typed = os.read(fd, 64).decode(errors="ignore")
            if not typed: return None  # the terminal was closed
            for key in re.findall(r"\x1b[\[O][A-Z]|[\s\S]", typed):
                if key in ("\x1b[A", "\x1bOA", "k"): at = (at - 1) % len(names)
                elif key in ("\x1b[B", "\x1bOB", "j"): at = (at + 1) % len(names)
                elif key == " ": ticked = ticked ^ {names[at]}
                elif key == "a": ticked = set() if ticked == set(names) else set(names)
                elif key == "u" and can_undo: return "undo"
                elif key == "q": return None
                elif key in "\r\n":
                    if ticked & set(LOOKS): return ticked
                    note = "Tick at least one look."
    except KeyboardInterrupt: return None
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, before); sys.stdout.write("\x1b[?25h\x1b[?1049l"); sys.stdout.flush()
