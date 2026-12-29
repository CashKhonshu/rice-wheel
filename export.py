#!/usr/bin/env python3
"""Rebuilds home/ from the files on this PC. Only what is listed here is copied, personal parts are cut out, and it stops
if anything private is left. Run it on the Liquid Glass look, then check "git diff" before you commit."""
import importlib.machinery, importlib.util, json, re, shutil, socket, subprocess, sys
from pathlib import Path

REPO, H = Path(__file__).resolve().parent, Path.home()
OUT = REPO / "home"
FILES = """
.config/hypr/hyprland.lua .config/hypr/autoclick.lua .config/hypr/liquid-glass.lua .config/hypr/rice-wheel.lua .config/hypr/ultrawhite.lua
.config/hypr/scripts/togglefloat.sh .config/hypr/dms/layout.lua .config/hypremoji/hypremoji.lua .config/hypremoji/config.json .config/hypremoji/style.css
.config/dms/settings.json .config/dms/plugin_settings.json .config/dms/themes/*/theme.json .config/dms/plugins/claudeUsage/*
.config/quickshell/rice-wheel/* .config/quickshell/autoclick/shell.qml .config/kitty/kitty.conf .config/kitty/dank-*.conf .config/kitty/liquid-glass.conf .config/kitty/ultrawhite.conf
.config/btop/btop.conf .config/btop/themes/ultrawhite.theme .config/neofetch/config.conf .config/neofetch/waifu/ascii/arch-ascii.txt .nanorc
.config/Kvantum/kvantum.kvconfig .config/Kvantum/KvGlass/* .config/Kvantum/LiquidGlass/* .config/Kvantum/Ultrawhite/* .config/qt5ct/qt5ct.conf .config/qt6ct/qt6ct.conf .config/kdeglobals .config/dolphinrc
.config/gtk-3.0/gtk.css .config/gtk-3.0/dank-colors.css .config/gtk-3.0/settings.ini .config/gtk-4.0/gtk.css .config/gtk-4.0/dank-colors.css .config/gtk-4.0/settings.ini
.config/vesktop/settings/quickCss.css .config/spotifast/themes/Glass.json .config/systemd/user/steam-icon-daemon.service
.local/bin/rice-theme .local/bin/autoclick .local/bin/dms-hide-windows.sh .local/bin/steam-icon-daemon.sh .local/bin/cpdesktop
.local/share/rice-themes/test_rice_theme.py .local/share/color-schemes/LiquidGlass.colors .local/share/color-schemes/Ultrawhite.colors .local/share/color-schemes/DankMatugen.colors
.local/share/themes/LiquidGlass/index.theme .local/share/themes/LiquidGlass/gtk-3.0/* .local/share/prism-glass/glass.css .local/share/prism-glass/prism-glass.c
.local/share/Steam/millennium/themes/LiquidGlass/* .local/share/Steam/millennium/themes/Ultrawhite/*
.local/share/dms-icons/restart-dms.svg Pictures/icons/game.png
""".split()
GENERATED = {"recolor.css", "shapes.css"}  # build.py makes these from the Steam that is installed
# apps of mine that nobody else needs: games, launchers and web apps
PRIVATE_APPS = re.compile(r"applications/(gamescope_|icon\d|steam_icon_|spotifyALT|world-monitor)")
WIDGETS = {"modernClock", "claudeUsage"}
PLUGINS = {"dankKDEConnect", "fullscreenPowerMenu", "modernClock"}

LEAKS = {"device address": r"\b(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}\b", "e-mail": r"[\w.+-]+@[\w-]+\.[a-z]{2,}\b", "IP address": r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])",
         "key": r"\b(?:gh[pousr]_\w{30,}|github_pat_\w+|sk-[\w-]{16,}|eyJ[\w-]{20,})|PRIVATE[ ]KEY", "device id": r"\b[0-9a-f]{32}\b", "home folder": r"/home/(?!user\b)[a-z]\w*"}


def leaks(text): return [f"{what}: {m[0]}" for what, rule in LEAKS.items() for m in re.finditer(rule, text)]


def own_words():  # names that only this PC knows
    monitors = json.loads(subprocess.run(["hyprctl", "monitors", "all", "-j"], capture_output=True, text=True).stdout or "[]")
    return {socket.gethostname(), *(m["serial"] for m in monitors)} - {"", "localhost"}


def cut(text, *rules):  # each part has to be there exactly once, so a changed file is noticed instead of leaking
    for rule in rules:
        text, n = re.subn(rule, "", text, flags=re.M | re.S)
        if n != 1: sys.exit(f"export.py: found {n} times instead of once: {rule}")
    return text


def hyprland(t):
    t = cut(t, r'^hl\.device\(\{\n    name = "weylus-stylus".*?^\}\)\n\n', r'^hl\.device\(\{\n    name = "weylus-touch".*?^\}\)\n\n',
            r'^hl\.on\("hyprland\.start", function \(\) \n  hl\.exec_cmd\("librepods.*?^end\)\n\n', r'^hl\.on\("hyprland\.start", function \(\)\n  hl\.exec_cmd\("gsr-ui.*?^end\)\n\n',
            r'^-- hl\.on\("hyprland\.start".*?^-- end\)\n\n', r'^hl\.window_rule\(\{\n    match = \{ class = "\^\(larp.*?^\}\)\n\n', r'^hl\.window_rule\(\{\n    match = \{ class = "\^\(victory.*?^\}\)\n\n',
            r'^--\[\[ \n\nhl\.window_rule\(\{\n    match = \{ class = "\^\(gamescope\).*?^\]\]\n\n', r"^-- Num5 opens the.*?(?=^require\(\"liquid-glass\"\))", r"^-- WORKSPACE BS\n\n--\[\[.*?^\]\]\n\n")
    t = re.sub(r"^hl\.monitor\(\{.*?^\}\)\n\n", "", t, flags=re.M | re.S)
    t = re.sub(r"^.*(?:nvidia|NVD_BACKEND|WLR_NO_HARDWARE).*\n", "", t, flags=re.M)
    return re.sub(r"sensitivity = [-\d.]+", "sensitivity = @SENSITIVITY@", re.sub(r'kb_layout = "\w+"', 'kb_layout = "@KB_LAYOUT@"', t))


def settings(t):
    s = json.loads(t)
    s["displayProfiles"] = {}
    s["desktopWidgetInstances"] = [w for w in s["desktopWidgetInstances"] if w["widgetType"] in WIDGETS]
    for w in s["desktopWidgetInstances"]: w["config"] |= {"displayPreferences": ["all"], "syncPositionAcrossScreens": True}
    for bar in s["barConfigs"]:
        for w in bar["rightWidgets"]: isinstance(w, dict) and w.pop("pciId", None)
    return json.dumps(s, indent=2, ensure_ascii=False) + "\n"


def plugin_settings(t):
    return json.dumps({k: {a: b for a, b in v.items() if a != "selectedDeviceId"} for k, v in ({"modernClock": {"enabled": True}} | json.loads(t)).items() if k in PLUGINS | WIDGETS}, indent=2) + "\n"


SPECIAL = {".config/hypr/hyprland.lua": hyprland, ".config/dms/settings.json": settings, ".config/dms/plugin_settings.json": plugin_settings,
           ".config/kdeglobals": lambda t: cut(t, r"^\[KFileDialog Settings\]\n.*?(?=^\[)")}


def clean(rel, data):
    try: text = data.decode()
    except UnicodeDecodeError: return data
    if rel in SPECIAL: text = SPECIAL[rel](text)
    return text.replace(firefox, "@FIREFOX@").replace(str(H), "@HOME@").replace(".config/DankMaterialShell/", ".config/dms/").encode()


def put(rel, data, mode=0o644):
    dst = OUT / rel.replace(firefox, "@FIREFOX@"); dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(clean(rel, data)); dst.chmod(mode)


def patch(folder): return subprocess.run(["git", "-C", str(H / folder), "diff"], capture_output=True, text=True, check=True).stdout.replace(str(H), "@HOME@")


if __name__ == "__main__":
    if (H / ".local/state/rice-theme").read_text().strip() != "glass": sys.exit("Switch to Liquid Glass first: the files in home/ are the ones of that look.")
    firefox = str(next((H / ".config/mozilla/firefox").glob("*.default-release")).relative_to(H))
    shutil.rmtree(OUT, ignore_errors=True)
    for pattern in FILES + [f"{firefox}/user.js", f"{firefox}/chrome/user*.css"]:
        found = [p for p in H.glob(pattern) if p.is_file() and p.name not in GENERATED]
        if not found: sys.exit(f"export.py: nothing found for {pattern}")
        for p in found: put(str(p.relative_to(H)), p.read_bytes(), 0o755 if p.stat().st_mode & 0o100 else 0o644)
    put(".config/hypr/dms/outputs.lua", b'-- Every monitor at its best mode. The shell writes your own setup here once you change it in its settings.\nhl.monitor({ output = "", mode = "preferred", position = "auto", scale = "auto" })\n')
    for name in ("binds", "binds-user"): put(f".config/hypr/dms/{name}.lua", b"-- key bindings from the shell's settings go here\n")

    loader = importlib.machinery.SourceFileLoader("rice_theme", str(H / ".local/bin/rice-theme")); sys.dont_write_bytecode = True
    rice = importlib.util.module_from_spec(importlib.util.spec_from_loader("rice_theme", loader)); loader.exec_module(rice)
    pictures = set()
    for f in sorted((H / ".local/share/rice-themes").glob("*.json")):
        look = json.loads(f.read_text())
        if f.stem == "glass": look = rice.capture(look)  # the look that is on has its newest values in the live files
        look["ini"] = {k: v for k, v in look["ini"].items() if not PRIVATE_APPS.search(k)}
        pictures |= {look["wallpaper"]} | {i for k, v in look["ini"].items() if k.endswith(".desktop") for i in v.values() if i and i.startswith("/")}
        put(str(f.relative_to(H)), json.dumps(look, indent=1, ensure_ascii=False).encode())
    for p in map(Path, pictures): put(str(p.relative_to(H)), p.read_bytes())

    (REPO / "patches").mkdir(exist_ok=True)
    (REPO / "patches/fullscreenPowerMenu.patch").write_text(patch(".config/dms/plugins/fullscreenPowerMenu"))
    (REPO / "patches/hyprsplit.patch").write_text(patch(".config/hypr/hyprsplit"))
    lock = json.loads((H / ".config/dms/plugins.lock.json").read_text()); lock["plugins"] = {k: v for k, v in lock["plugins"].items() if k in PLUGINS}
    (REPO / "plugins.lock.json").write_text(json.dumps(lock, indent=2) + "\n")

    words, bad = own_words(), []
    for p in [*OUT.rglob("*"), *(REPO / "patches").iterdir()]:
        if p.is_file():
            text = p.read_bytes().decode("utf8", "ignore")
            bad += [f"{p.relative_to(REPO)}: {l}" for l in (leaks(text) if p.suffix not in (".png", ".qsb") else []) + [f"name: {w}" for w in words if w in text]]
    print(sum(p.is_file() for p in OUT.rglob("*")), "files,", sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file()) // 1024, "KB")
    if bad: sys.exit("Private data left:\n  " + "\n  ".join(bad))
