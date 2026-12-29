#!/usr/bin/env python3
"""Installs this rice for the current user. Run it inside a running Hyprland session.

  python3 install.py         install, or install again after an update
  python3 install.py undo    put back everything the last install replaced

Every file it replaces is kept in ~/.local/share/rice-wheel-backup."""
import json, os, re, shutil, subprocess, sys, tempfile, time
from datetime import datetime
from pathlib import Path

import vesktop

REPO, H = Path(__file__).resolve().parent, Path.home()
BACKUPS = H / ".local/share/rice-wheel-backup"
LOOKS, SESSION = ".local/share/rice-themes", ".local/state/dms/session.json"
PLUGINS, HYPRSPLIT = ".config/dms/plugins", ".config/hypr/hyprsplit"
MINE = {f".config/hypr/dms/{f}.lua" for f in ("outputs", "binds", "binds-user")}  # monitors and keys of this PC, only created when missing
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
        else:
            with open(self.new, "a") as f: f.write(rel + "\n")


def put(rel, data, mode):
    p = H / rel; p.parent.mkdir(parents=True, exist_ok=True)
    if p.is_symlink(): p.unlink()  # a link keeps its target as it is
    p.write_bytes(data); p.chmod(mode)


def shell(on):  # stopped while its files change, because it writes them back
    service = run("systemctl", "--user", "is-enabled", "-q", "dms").returncode == 0
    if not on: run("systemctl", "--user", "stop", "dms") if service else run("dms", "kill"); return time.sleep(.5)
    if service: run("systemctl", "--user", "start", "dms")
    else: subprocess.Popen(["dms", "run"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(40):
        if run("dms", "ipc", "call", "theme", "getMode").returncode == 0: return
        time.sleep(.25)
    print("The shell has not answered yet. If the bar is missing, run: dms run")


def install():
    if missing := [p for p in ("Hyprland", "hyprctl", "dms", "qs", "git", "gsettings", "pgrep") if not shutil.which(p)]: sys.exit("Install these first (see README): " + ", ".join(missing))
    if "HYPRLAND_INSTANCE_SIGNATURE" not in os.environ: sys.exit("Run this inside a running Hyprland session.")
    with tempfile.TemporaryDirectory() as split:  # the only download that Hyprland cannot start without, so it comes before any change
        for cmd in (["clone", "-q", HYPRSPLIT_SOURCE[0], split], ["-C", split, "checkout", "-q", HYPRSPLIT_SOURCE[1]], ["-C", split, "apply", str(REPO / "patches/hyprsplit.patch")]):
            if (done := run("git", *cmd)).returncode: sys.exit("Nothing was changed, hyprsplit could not be downloaded:\n" + done.stdout)

        profile, backup = firefox(), Backup(BACKUPS / datetime.now().strftime("%Y-%m-%d-%H%M%S-%f"))
        words = {"@HOME@": str(H), "@FIREFOX@": profile, "@KB_LAYOUT@": option("input:kb_layout", "str", "us"), "@SENSITIVITY@": f"{option('input:sensitivity', 'float', 0):g}"}
        def fill(text): return re.sub("|".join(words), lambda m: words[m[0]] or m[0], text)

        looks = {f.stem: json.loads(fill(f.read_text())) for f in (REPO / "home" / LOOKS).glob("*.json")}
        if not profile:
            for look in looks.values(): look["files"] = {k: v for k, v in look["files"].items() if "@FIREFOX@" not in k}
        backup.files.mkdir(parents=True); backup.new.touch()
        (backup.files.parent / "gtk-theme.txt").write_text(run("gsettings", "get", "org.gnome.desktop.interface", "gtk-theme").stdout.strip().strip("'"))
        shell(False)

        for rel in [k for part in ("json", "ini", "files", "tails") for k in looks["glass"][part]]:  # a switch writes to these, also to files of apps that are not in home/
            if (H / rel).exists(): backup.save(rel)
        for rel in (SESSION, f"{LOOKS}/lock", ".local/state/rice-theme", ".local/state/rice-theme-steam", *(f".config/vesktop/settings/{f}" for f in ("settings.json", "settings.json.before-rice"))): backup.save(rel)

        for src in sorted((REPO / "home").rglob("*")):
            rel = fill(str(src.relative_to(REPO / "home")))
            if not src.is_file() or "@FIREFOX@" in rel or (rel in MINE and (H / rel).exists()): continue
            data = src.read_bytes()
            if src.parent.name == "rice-themes" and src.suffix == ".json": data = json.dumps(looks[src.stem], indent=1, ensure_ascii=False).encode()
            else:
                try: data = fill(data.decode()).encode()
                except UnicodeDecodeError: pass  # a picture
            backup.save(rel); put(rel, data, src.stat().st_mode & 0o777)

        if not (H / HYPRSPLIT).exists(): backup.save(HYPRSPLIT)
        elif not (H / HYPRSPLIT).is_symlink(): shutil.copytree(H / HYPRSPLIT, backup.files / HYPRSPLIT, symlinks=True)
        shutil.copytree(split, H / HYPRSPLIT, symlinks=True, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git"))

    for app in [k for k in looks["glass"]["ini"] if k.endswith(".desktop")]:  # own copies of the menu entries, for the white icons
        for folder in ("/usr/share/applications", "/var/lib/flatpak/exports/share/applications"):
            if (system := Path(folder, Path(app).name)).exists() and not (H / app).exists(): backup.save(app); put(app, system.read_bytes(), 0o644)

    menu = f"{PLUGINS}/fullscreenPowerMenu"
    for made in (*json.loads((REPO / "plugins.lock.json").read_text())["plugins"], ".repos", "dankKDEConnect.meta", "../plugins.lock.json"):
        if not (H / PLUGINS / made).exists(): backup.save(os.path.normpath(f"{PLUGINS}/{made}"))
    if (H / menu).exists(): backup.save(f"{menu}/PowerMenu.qml"); run("git", "-C", str(H / menu), "checkout", "-q", "--", "PowerMenu.qml")
    done = run("dms", "plugins", "restore", str(REPO / "plugins.lock.json"))
    if done.returncode == 0: done = run("git", "-C", str(H / menu), "apply", str(REPO / "patches/fullscreenPowerMenu.patch")) if (H / menu).exists() else done
    if done.returncode: print("The power menu (SUPER+X) or another plugin could not be installed:\n" + done.stdout)
    if (qml := H / menu / "PowerMenu.qml").exists(): qml.write_text(fill(qml.read_text()))

    if (H / ".local/share/Steam/steamui/css").is_dir():
        for theme in ("LiquidGlass", "Ultrawhite"):  # Ultrawhite uses files of the other one
            folder = f".local/share/Steam/millennium/themes/{theme}"
            for made in ("recolor.css", "shapes.css"): backup.save(f"{folder}/{made}")
            if (done := run(sys.executable, "-B", str(H / folder / "build.py"))).returncode: print(f"The Steam theme {theme} could not be built:\n{done.stdout}")

    try: session = json.loads((H / SESSION).read_text())
    except (OSError, ValueError): session = {}
    session |= {"isLightMode": False, "wallpaperPath": looks["glass"]["wallpaper"]}
    session.setdefault("desktopWidgetInstancePositions", {}).update({k: {"_synced": v | {"anchorX": "center", "anchorY": "center"}} for k, v in PLACES.items()})
    put(SESSION, json.dumps(session, indent=2).encode(), 0o644)
    shell(True)

    put(".local/state/rice-theme", b"none\n", 0o644)  # so that the switch below applies the whole look
    done = run(sys.executable, "-B", str(H / ".local/bin/rice-theme"), "glass")
    if done.returncode: sys.exit(f"The look could not be switched on:\n{done.stdout}\nTo go back: python3 install.py undo")
    if todo := vesktop.switch_on(): print(f"The Discord theme is not on yet. {todo}")
    run("qs", "kill", "-c", "rice-wheel"); run("qs", "-d", "-c", "rice-wheel")
    print("Installed. Click the round button in the middle of the desktop, or press SUPER+X and then T.\nLog out and in once, so that Hyprland and all apps start with the new files.\nTo go back: python3 install.py undo")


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


if __name__ == "__main__":
    if sys.argv[1:] == ["undo"]: undo()
    elif sys.argv[1:]: sys.exit(__doc__)
    else: install()
