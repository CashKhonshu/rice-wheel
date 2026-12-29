#!/usr/bin/env python3
"""Installs this rice for the current user. Run it inside a running Hyprland session.

  python3 install.py                     choose what to install in a menu, also for an update
  python3 install.py all                 install everything without the menu
  python3 install.py white kitty keys    install only these parts without the menu
  python3 install.py undo                put back everything the last install replaced

Every file it replaces is kept in ~/.local/share/rice-wheel-backup."""
import json, os, re, shutil, subprocess, sys, tempfile, time
from datetime import datetime
from pathlib import Path

import menu, vesktop

REPO, H = Path(__file__).resolve().parent, Path.home()
BACKUPS = H / ".local/share/rice-wheel-backup"
LOOKS, SESSION = ".local/share/rice-themes", ".local/state/dms/session.json"
SPOTIFAST = ".config/spotifast/settings.json"
PLUGINS, HYPRSPLIT = ".config/dms/plugins", ".config/hypr/hyprsplit"
MINE = {f".config/hypr/dms/{f}.lua" for f in ("outputs", "binds", "binds-user")}  # monitors and keys of this PC, only created when missing
CHOICE = ".local/state/rice-wheel-parts"  # what was ticked the last time
HYPR, KEYS, OLD = (f".config/hypr/{f}.lua" for f in ("hyprland", "my-keybinds", "my-old-hyprland"))
WIDGETS = {"clock": "modernClock", "claude": "claudeUsage", "phone": "dankKDEConnect"}
HYPR_LINES = {"qt": r"QT_(QPA_PLATFORMTHEME|STYLE_OVERRIDE)", "phone": "kdeconnectd", "emoji": r'hypremoji("\)|/\?)'}  # lines in hyprland.lua that belong to a part
HYPRSPLIT_SOURCE = "https://github.com/shezdy/hyprsplit", "6b00b677d8905fb38779c91e12d6294e0e586a44"
# the wheel is in the middle of the screen: the Claude card goes below it, the clock above. x and y are fractions of the screen.
PLACES = {"dw_1797622766850_fm204gcob": {"width": 440, "height": 200, "x": 0, "y": .333}, "dw_1794056710642_0ljqpsgms": {"width": 640, "height": 170, "x": 0, "y": -.273}}


def run(*cmd, **more): return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, **more)
def option(name, kind, default):
    try: return json.loads(run("hyprctl", "getoption", name, "-j").stdout)[kind]
    except (ValueError, KeyError): return default


def firefox():  # the profile Firefox starts with
    for base in (".config/mozilla/firefox", ".mozilla/firefox"):
        ini = H / base / "profiles.ini"
        named = re.search(r"^\[Install[^\n]*\n(?:[^\[]*\n)?Default=(.+)$", ini.read_text(), re.M) if ini.exists() else None
        found = [H / base / named[1]] if named else sorted((H / base).glob("*.default-release")) + sorted((H / base).glob("*.default"))
        if found and found[0].is_dir() and found[0].is_relative_to(H): return str(found[0].relative_to(H))


class Backup:
    """the files as they were before this run, and a list of the ones that did not exist"""
    def __init__(self, folder): self.files, self.new = folder / "files", folder / "new.txt"
    def save(self, rel):
        old = self.files / rel
        if os.path.lexists(old) or rel in self.new.read_text().splitlines(): return
        if os.path.lexists(H / rel): old.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(H / rel, old, follow_symlinks=False)
        else: self.add(rel)
    def add(self, rel):
        with open(self.new, "a") as f: f.write(rel + "\n")


def put(rel, data, mode):
    p = H / rel; p.parent.mkdir(parents=True, exist_ok=True)
    if p.is_symlink(): p.unlink()  # a link keeps its target as it is
    p.write_bytes(data); p.chmod(mode)


def drop(tree, gone):
    """leaves out the widgets in gone, wherever they are named"""
    if isinstance(tree, dict): return {k: drop(v, gone) for k, v in tree.items() if k not in gone}
    if isinstance(tree, list): return [drop(v, gone) for v in tree if not (isinstance(v, dict) and (v.get("id") in gone or v.get("widgetType") in gone))]
    return tree


def own_config():  # the hyprland.lua from before the rice, also if an earlier install has replaced it
    for f in (H / HYPR, H / OLD, *sorted(BACKUPS.glob(f"*/files/{HYPR}"), reverse=True)):
        if f.is_file() and 'require("rice-wheel")' not in f.read_text(): return f.read_bytes()


def hyprland(text, parts, own):
    for name, lines in HYPR_LINES.items():
        if name not in parts: text = re.sub(rf"^.*{lines}.*\n", "", text, flags=re.M)
    if "neofetch" not in parts: text = text.replace("kitty --hold neofetch", "kitty")
    if own: text = re.sub(r"^for i = 1, 10 do\n[\s\S]*?^end\n|^hl\.bind\(.*\n", "", text, flags=re.M).replace('require("dms.binds")\n', 'require("my-keybinds") -- the keys of my-old-hyprland.lua\nrequire("dms.binds")\n')
    return text


def packages(parts):  # the ones that are missing
    if not shutil.which("pacman"): return []
    wanted = ["jq", "socat", "adwaita-fonts"] + [p for name in menu.PARTS if name in parts for i, p in enumerate(menu.PARTS[name][2]) if i or not menu.PARTS[name][1] or not menu.there(name)]
    missing = run("pacman", "-T", *wanted).stdout.split()
    if "steam" in missing and run("pacman", "-Si", "steam").returncode: missing.remove("steam"); print("Steam can't be installed yet: switch on the multilib repository in /etc/pacman.conf first.")
    return [p for p in dict.fromkeys(wanted) if p in missing]


def shell(on):  # stopped while its files change, because it writes them back
    service = run("systemctl", "--user", "is-enabled", "-q", "dms").returncode == 0
    if not on: run("systemctl", "--user", "stop", "dms") if service else run("dms", "kill"); return time.sleep(.5)
    if service: run("systemctl", "--user", "start", "dms")
    else: subprocess.Popen(["dms", "run"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(40):
        if run("dms", "ipc", "call", "theme", "getMode").returncode == 0: return
        time.sleep(.25)
    print("The shell has not answered yet. If the bar is missing, run: dms run")


def spotifast():
    """switches the theme on, returns whether that worked"""
    file = H / SPOTIFAST
    if run("pgrep", "-x", "spotifast").returncode == 0: return False  # it writes its settings back when it closes
    try: settings = json.loads(file.read_text()) if file.exists() else {}
    except ValueError: return False
    put(SPOTIFAST, json.dumps(settings | {"custom_theme": "Glass.json"}, indent=2, ensure_ascii=False).encode(), file.stat().st_mode & 0o777 if file.exists() else 0o644)
    return True


def check():
    if missing := [p for p in ("Hyprland", "hyprctl", "dms", "qs", "git", "gsettings", "pgrep") if not shutil.which(p)]: sys.exit("Install these first (see README): " + ", ".join(missing))
    if "HYPRLAND_INSTANCE_SIGNATURE" not in os.environ: sys.exit("Run this inside a running Hyprland session.")


def install(parts):
    own, start = None if "keys" in parts else own_config(), "glass" if "glass" in parts else next(n for n in menu.LOOKS if n in parts)
    gone = {w for name, w in WIDGETS.items() if name not in parts}
    def wanted(file): return menu.part_of(file) in (None, *parts)
    with tempfile.TemporaryDirectory() as split:  # the only download that Hyprland cannot start without, so it comes before any change
        for cmd in (["clone", "-q", HYPRSPLIT_SOURCE[0], split], ["-C", split, "checkout", "-q", HYPRSPLIT_SOURCE[1]], ["-C", split, "apply", str(REPO / "patches/hyprsplit.patch")]):
            if (done := run("git", *cmd)).returncode: sys.exit("Nothing was changed, hyprsplit could not be downloaded:\n" + done.stdout)

        profile, backup = firefox(), Backup(BACKUPS / datetime.now().strftime("%Y-%m-%d-%H%M%S-%f"))
        words = {"@HOME@": str(H), "@FIREFOX@": profile, "@KB_LAYOUT@": option("input:kb_layout", "str", "us"), "@SENSITIVITY@": f"{option('input:sensitivity', 'float', 0):g}"}
        def fill(text): return re.sub("|".join(words), lambda m: words[m[0]] or m[0], text)

        looks = {}
        for name in menu.LOOKS:
            if name not in parts: continue
            look = json.loads((REPO / "home" / LOOKS / f"{name}.json").read_text())
            for part in ("json", "ini", "files", "tails"): look[part] = {k: v for k, v in look[part].items() if wanted(k) and (profile or "@FIREFOX@" not in k)}
            if "gtk" not in parts: look["gsettings"] = {}
            looks[name] = json.loads(fill(json.dumps(look, ensure_ascii=False)))
        backup.files.mkdir(parents=True); backup.new.touch()
        (backup.files.parent / "gtk-theme.txt").write_text(run("gsettings", "get", "org.gnome.desktop.interface", "gtk-theme").stdout.strip().strip("'"))
        shell(False)

        for rel in [k for part in ("json", "ini", "files", "tails") for k in looks[start][part]]:  # a switch writes to these, also to files of apps that are not in home/
            if (H / rel).exists(): backup.save(rel)
        for rel in (SESSION, CHOICE, f"{LOOKS}/lock", ".local/state/rice-theme", ".local/state/rice-theme-steam", *(f".config/vesktop/settings/{f}" for f in ("settings.json", "settings.json.before-rice")), SPOTIFAST):
            if wanted(rel): backup.save(rel)

        for name in set(menu.LOOKS) - parts:  # from an earlier install, so that the wheel does not show it any more
            if (H / LOOKS / f"{name}.json").exists(): backup.save(f"{LOOKS}/{name}.json"); (H / LOOKS / f"{name}.json").unlink()
        if own:
            for rel, data in ((OLD, own), (KEYS, (REPO / "my-keybinds.lua").read_bytes())): backup.save(rel); put(rel, data, 0o644)

        for src in sorted((REPO / "home").rglob("*")):
            name = str(src.relative_to(REPO / "home")); rel = fill(name)
            if not src.is_file() or not wanted(name) or "@FIREFOX@" in rel or (rel in MINE and (H / rel).exists()): continue
            data = src.read_bytes()
            if src.parent.name == "rice-themes" and src.suffix == ".json": data = json.dumps(looks[src.stem], indent=1, ensure_ascii=False).encode()
            else:
                try: data = fill(data.decode()).encode()
                except UnicodeDecodeError: pass  # a picture
            if rel == HYPR: data = hyprland(data.decode(), parts, own).encode()
            if rel in (".config/dms/settings.json", ".config/dms/plugin_settings.json"): data = json.dumps(drop(json.loads(data), gone), indent=2, ensure_ascii=False).encode()
            backup.save(rel); put(rel, data, src.stat().st_mode & 0o777)

        if not (H / HYPRSPLIT).exists(): backup.save(HYPRSPLIT)
        elif not (H / HYPRSPLIT).is_symlink(): shutil.copytree(H / HYPRSPLIT, backup.files / HYPRSPLIT, symlinks=True)
        shutil.copytree(split, H / HYPRSPLIT, symlinks=True, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git"))

    for app in [k for k in looks[start]["ini"] if k.endswith(".desktop")]:  # own copies of the menu entries, for the white icons
        for folder in ("/usr/share/applications", "/var/lib/flatpak/exports/share/applications"):
            if (system := Path(folder, Path(app).name)).exists() and not (H / app).exists(): backup.save(app); put(app, system.read_bytes(), 0o644)

    power, plugins = f"{PLUGINS}/fullscreenPowerMenu", drop(json.loads((REPO / "plugins.lock.json").read_text()), gone)
    for made in (*plugins["plugins"], ".repos", "dankKDEConnect.meta", "../plugins.lock.json"):
        if not (H / PLUGINS / made).exists(): backup.save(os.path.normpath(f"{PLUGINS}/{made}"))
    clones = H / PLUGINS / ".repos"; had = set(clones.glob("*"))
    if (H / power).exists(): backup.save(f"{power}/PowerMenu.qml"); run("git", "-C", str(H / power), "checkout", "-q", "--", "PowerMenu.qml")
    with tempfile.NamedTemporaryFile("w", suffix=".json") as lock:
        json.dump(plugins, lock); lock.flush()
        done = run("dms", "plugins", "restore", lock.name)
    for clone in set(clones.glob("*")) - had: backup.add(str(clone.relative_to(H)))
    if done.returncode == 0: done = run("git", "-C", str(H / power), "apply", str(REPO / "patches/fullscreenPowerMenu.patch")) if (H / power).exists() else done
    if done.returncode: print("The power menu (SUPER+X) or another plugin could not be installed:\n" + done.stdout)
    if (qml := H / power / "PowerMenu.qml").exists(): qml.write_text(fill(qml.read_text()))

    if "steam" in parts and (H / ".local/share/Steam/steamui/css").is_dir():
        for theme in ("LiquidGlass", "Ultrawhite"):  # Ultrawhite uses files of the other one
            folder = f".local/share/Steam/millennium/themes/{theme}"
            for made in ("recolor.css", "shapes.css"): backup.save(f"{folder}/{made}")
            if (done := run(sys.executable, "-B", str(H / folder / "build.py"))).returncode: print(f"The Steam theme {theme} could not be built:\n{done.stdout}")

    try: session = json.loads((H / SESSION).read_text())
    except (OSError, ValueError): session = {}
    session |= {"isLightMode": looks[start]["light"], "wallpaperPath": looks[start]["wallpaper"]}
    session.setdefault("desktopWidgetInstancePositions", {}).update({k: {"_synced": v | {"anchorX": "center", "anchorY": "center"}} for k, v in PLACES.items()})
    put(SESSION, json.dumps(session, indent=2).encode(), 0o644)
    shell(True)

    put(CHOICE, " ".join(sorted(parts)).encode(), 0o644)
    put(".local/state/rice-theme", b"none\n", 0o644)  # so that the switch below applies the whole look
    done = run(sys.executable, "-B", str(H / ".local/bin/rice-theme"), start)
    if done.returncode: sys.exit(f"The look could not be switched on:\n{done.stdout}\nTo go back: python3 install.py undo")
    if "vesktop" in parts and (todo := vesktop.switch_on()): print(f"The Discord theme is not on yet. {todo}")
    if "spotifast" in parts and not spotifast(): print('The theme of Spotifast is there but not on yet. Choose "Glass" in its settings, or quit Spotifast and install again.')
    run("qs", "kill", "-c", "rice-wheel"); run("qs", "-d", "-c", "rice-wheel")
    if own: print(f"Your own keybinds stay. They are read from ~/{OLD}, change them there.")
    elif "keys" not in parts: print("No hyprland.lua with your own keybinds was found, so the keybinds of the rice were installed.")
    print(f"Installed. Click the round button in the middle of the desktop{'' if own else ', or press SUPER+X and then T'}.\nLog out and in once, so that Hyprland and all apps start with the new files.\nTo go back: python3 install.py undo")


def undo():
    runs = sorted(d for d in BACKUPS.glob("*") if not d.name.endswith("-undone"))
    if not runs: sys.exit(f"There is no backup in {BACKUPS}")
    last, aside = runs[-1], runs[-1].with_name(runs[-1].name + "-undone")  # what is there now moves to aside, so nothing is lost
    run("qs", "kill", "-c", "rice-wheel"); shell(False)
    old = [str(p.relative_to(last / "files")) for p in sorted((last / "files").rglob("*")) if p.is_symlink() or p.is_file()]
    for rel in (last / "new.txt").read_text().splitlines() + old:
        if os.path.lexists(H / rel): (aside / rel).parent.mkdir(parents=True, exist_ok=True); shutil.move(H / rel, aside / rel)
    for rel in old: (H / rel).parent.mkdir(parents=True, exist_ok=True); shutil.move(last / "files" / rel, H / rel)
    if gtk := (last / "gtk-theme.txt").read_text(): run("gsettings", "set", "org.gnome.desktop.interface", "gtk-theme", gtk)
    shutil.rmtree(last); shell(True); run("hyprctl", "reload")
    if len(runs) > 1: run("qs", "-d", "-c", "rice-wheel")
    print(f"Everything is back as it was before the last install. The replaced files are in {aside}\nLog out and in once to finish.")


def main(args):
    if args == ["undo"]: return undo()
    if args and args != ["all"] and (set(args) - set(menu.PARTS) or not set(args) & set(menu.LOOKS)): sys.exit(f"{__doc__}\n\nParts, at least one of the first three: {' '.join(menu.PARTS)}")
    if not args and not (sys.stdin.isatty() and sys.stdout.isatty()): sys.exit("The menu needs a terminal. Without one: python3 install.py all")
    check(); parts = set(menu.PARTS) if args == ["all"] else set(args)
    if not args:
        ticked = set((H / CHOICE).read_text().split()) & set(menu.PARTS) if (H / CHOICE).exists() else {n for n in menu.PARTS if menu.there(n)}
        parts = menu.choose(ticked, any(not d.name.endswith("-undone") for d in BACKUPS.glob("*")))
        if not parts: return print("Nothing was changed.")
        if parts == "undo": return undo() if input("Put everything back as it was before the last install? [y/N] ").strip().lower() in ("y", "yes") else print("Nothing was changed.")
    if missing := packages(parts):
        helper = next(filter(shutil.which, ("yay", "paru")), None); cmd = [helper or "yay", "-S", "--needed", *missing]
        if args or not helper: print("Not installed yet, get them with:", " ".join(cmd))
        elif input(f"These are not installed yet: {' '.join(missing)}\nInstall them now with {helper}? [Y/n] ").strip().lower() in ("", "y", "yes"):
            if subprocess.run(cmd).returncode: print("Not all of them were installed. The rice works without them, try again later with:", " ".join(cmd))
    install(parts)


if __name__ == "__main__": main(sys.argv[1:])
