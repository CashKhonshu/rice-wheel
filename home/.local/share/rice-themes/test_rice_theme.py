"""Checks for ~/.local/bin/rice-theme. They run in a throwaway home with fake desktop commands, never on the real desktop.
Run: pytest ~/.local/share/rice-themes/test_rice_theme.py"""
import json, os, pathlib, stat, subprocess, sys
import pytest

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "bin/rice-theme"
SETTINGS, KDE, HYPR = ".config/dms/settings.json", ".config/kdeglobals", ".config/hypr/hyprland.lua"
QUICKCSS, NANO, STEAM = ".config/vesktop/settings/quickCss.css", ".nanorc", ".config/millennium/config.json"
CLOCK = ["widgets", {"id": "clock"}, "enabled"]
TAIL = {"white": 'require("ultrawhite") -- Ultrawhite look, must stay last\n', "glass": 'require("liquid-glass") -- iOS Liquid Glass look, must stay last\n', "legacy": ""}


def look(name, order, bar, clock, color, tail, nano, steam, light=False):
    return {"name": name, "order": order, "wheel": {"hub": color}, "light": light, "wallpaper": f"/walls/{name}.png",
            "json": {SETTINGS: [{"path": ["bar", 0, "position"], "value": bar}, {"path": CLOCK, "value": clock}], STEAM: [{"path": ["themes", "activeTheme"], "value": steam}]},
            "ini": {KDE: {"General\nAccent": color}},
            "files": {NANO: {"text": nano} if nano else {}},
            "tails": {HYPR: tail, QUICKCSS: f"/* === {name} === */\n.x {{}}\n/* === end of {name} === */\n" if tail else ""},
            "gsettings": {"org.gnome.desktop.interface gtk-theme": f"Gtk{name}"}}


class Desk:
    """A small home folder with Liquid Glass switched on."""
    def __init__(self, home):
        self.home, self.bin = home, home / "fakebin"
        glass = look("Liquid Glass", 2, 0, True, "blue", TAIL["glass"], "glass nano\n", "Aika")
        self.write(".local/share/rice-themes/glass.json", glass)
        self.write(".local/share/rice-themes/white.json", look("Ultrawhite", 1, 2, False, "orange", TAIL["white"], "white nano\n", "Ultrawhite", light=True))
        self.write(".local/share/rice-themes/legacy.json", look("Legacy", 3, 0, True, "grey", TAIL["legacy"], None, "Aika"))
        self.write(".local/state/rice-theme", "glass\n")
        self.write(".local/state/dms/session.json", {"wallpaperPath": "/walls/Liquid Glass.png"})
        self.write(SETTINGS, {"bar": [{"position": 0, "mine": "keep"}], "widgets": [{"id": "photo", "enabled": True}, {"id": "clock", "enabled": True}], "mine": "keep"})
        self.write(KDE, "[General]\nAccent=blue\nMine=keep\n")
        self.write(HYPR, 'hl.bind("mine")\n\n' + TAIL["glass"])
        self.write(QUICKCSS, "/* mine */\n\n" + glass["tails"][QUICKCSS])
        self.write(NANO, "glass nano\n")
        self.write(STEAM, {"themes": {"activeTheme": "Aika", "mine": "keep"}})
        self.bin.mkdir()
        self.gtk = home / "gtk"; self.gtk.write_text("GtkLiquid Glass")
        log = f'echo "$(basename "$0") $*" >> {home}/log\n'
        for cmd, body in {"dms": log, "hyprctl": log, "pkill": log, "spotifast": log, "pgrep": f'for a; do :; done; [ -e "{home}/open-$a" ]\n',
                          "gsettings": f'if [ "$1" = get ]; then echo "\'$(cat {self.gtk})\'"; else printf %s "$4" > {self.gtk}; fi\n'}.items():
            f = self.bin / cmd; f.write_text("#!/bin/sh\nPATH=/usr/bin\n" + body); f.chmod(f.stat().st_mode | stat.S_IXUSR)

    def write(self, rel, content):
        p = self.home / rel; p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content if isinstance(content, str) else json.dumps(content))
    def text(self, rel): return (self.home / rel).read_text()
    def json(self, rel): return json.loads(self.text(rel))
    def run(self, *args):
        return subprocess.run([sys.executable, SCRIPT, *args], env={"HOME": str(self.home), "PATH": str(self.bin)}, capture_output=True, text=True, timeout=20)
    def go(self, *args):
        r = self.run(*args); assert r.returncode == 0, r.stderr; return r.stdout
    def commands(self): return self.text("log").splitlines() if (self.home / "log").exists() else []
    def snapshot(self): return {str(p): p.read_text() for p in self.home.rglob("*") if p.is_file() and "rice-themes" not in str(p) and p.name != "log"}


@pytest.fixture
def desk(tmp_path): return Desk(tmp_path)


def test_list_gives_the_wheel_every_look_in_order(desk):
    looks = json.loads(desk.go("list"))
    assert [(l["id"], l["name"], l["active"], l["wallpaper"]) for l in looks] == [
        ("white", "Ultrawhite", False, "/walls/Ultrawhite.png"), ("glass", "Liquid Glass", True, "/walls/Liquid Glass.png"), ("legacy", "Legacy", False, "/walls/Legacy.png")]
    assert looks[0]["wheel"] == {"hub": "orange"}


def test_a_copied_look_file_is_a_fourth_look(desk):
    copy = desk.json(".local/share/rice-themes/white.json"); copy["name"], copy["order"] = "Mine", 4
    desk.write(".local/share/rice-themes/mine.json", copy)
    assert [l["id"] for l in json.loads(desk.go("list"))] == ["white", "glass", "legacy", "mine"]
    desk.go("mine")
    assert desk.text(".local/state/rice-theme").strip() == "mine" and desk.json(SETTINGS)["bar"][0]["position"] == 2


def test_switching_changes_look_settings_and_nothing_else(desk):
    desk.go("white")
    assert desk.json(SETTINGS) == {"bar": [{"position": 2, "mine": "keep"}], "widgets": [{"id": "photo", "enabled": True}, {"id": "clock", "enabled": False}], "mine": "keep"}
    assert desk.text(KDE) == "[General]\nAccent=orange\nMine=keep\n"
    assert desk.text(HYPR) == 'hl.bind("mine")\n\n' + TAIL["white"]
    assert desk.text(QUICKCSS) == "/* mine */\n\n/* === Ultrawhite === */\n.x {}\n/* === end of Ultrawhite === */\n"
    assert desk.text(NANO) == "white nano\n" and desk.gtk.read_text() == "GtkUltrawhite"
    assert desk.text(".local/state/rice-theme") == "white\n"
    desk.go("legacy")
    assert desk.text(HYPR) == 'hl.bind("mine")\n' and not (desk.home / NANO).exists()


def test_a_round_trip_through_every_look_restores_everything(desk):
    before = desk.snapshot()
    for name in ("white", "legacy", "white", "glass"): desk.go(name)
    after = desk.snapshot()
    assert {k: json.loads(v) if k.endswith(".json") else v for k, v in after.items()} == {k: json.loads(v) if k.endswith(".json") else v for k, v in before.items()}


def test_tweaks_made_in_a_look_come_back(desk):
    desk.go("white")
    s = desk.json(SETTINGS); s["bar"][0]["position"] = 3; desk.write(SETTINGS, s)
    desk.write(NANO, "my white nano\n"); desk.gtk.write_text("MyGtk")
    desk.write(".local/state/dms/session.json", {"wallpaperPath": "/walls/new.png", "isLightMode": True})
    desk.go("glass"); desk.go("white")
    assert desk.json(SETTINGS)["bar"][0]["position"] == 3 and desk.text(NANO) == "my white nano\n" and desk.gtk.read_text() == "MyGtk"
    assert "dms ipc call wallpaper set /walls/new.png" in desk.commands()


def test_a_widget_is_found_by_its_id_after_others_were_removed(desk):
    s = desk.json(SETTINGS); s["widgets"] = [{"id": "clock", "enabled": True}, {"id": "new", "enabled": True}]; desk.write(SETTINGS, s)
    desk.go("white")
    assert desk.json(SETTINGS)["widgets"] == [{"id": "clock", "enabled": False}, {"id": "new", "enabled": True}]


def test_a_missing_or_broken_app_config_does_not_stop_the_switch(desk):
    (desk.home / KDE).unlink(); (desk.home / QUICKCSS).unlink(); desk.write(STEAM, "{ broken")
    desk.go("white")
    assert desk.json(SETTINGS)["bar"][0]["position"] == 2 and not (desk.home / KDE).exists() and desk.text(STEAM) == "{ broken"
    desk.go("glass"); desk.write(KDE, "[General]\nAccent=x\n"); desk.go("white")
    assert desk.text(KDE) == "[General]\nAccent=orange\n"  # the look still knows its colour


def test_light_and_dark_looks_set_the_shell_mode(desk):
    desk.go("white"); assert "dms ipc call theme light" in desk.commands()
    desk.go("legacy"); assert desk.commands().index("dms ipc call theme dark") > desk.commands().index("dms ipc call theme light")


def test_vesktop_style_is_rewritten_in_place(desk):  # Vesktop watches this very file and loses it when it is replaced
    inode = os.stat(desk.home / QUICKCSS).st_ino
    desk.go("white")
    assert os.stat(desk.home / QUICKCSS).st_ino == inode


def test_steam_theme_waits_until_steam_is_closed(desk):  # Steam writes this file back while it runs
    steam = desk.home / "open-steam"; steam.touch()
    desk.go("white"); assert desk.json(STEAM)["themes"] == {"activeTheme": "Aika", "mine": "keep"}
    desk.go("legacy"); desk.go("white")  # leaving white must not record Aika as white's Steam theme
    steam.unlink(); desk.go("sync")
    assert desk.json(STEAM)["themes"] == {"activeTheme": "Ultrawhite", "mine": "keep"}


def test_a_steam_theme_picked_by_hand_belongs_to_the_look(desk):
    desk.write(STEAM, {"themes": {"activeTheme": "MontBlack", "mine": "keep"}})
    desk.go("white"); assert desk.json(STEAM)["themes"]["activeTheme"] == "Ultrawhite"
    desk.go("glass"); assert desk.json(STEAM)["themes"]["activeTheme"] == "MontBlack"


def test_without_a_name_it_goes_to_the_next_look(desk):
    desk.go(); assert desk.text(".local/state/rice-theme") == "legacy\n"
    desk.go(); assert desk.text(".local/state/rice-theme") == "white\n"


def test_an_unknown_name_changes_nothing(desk):
    before = desk.snapshot(); r = desk.run("../glass")
    assert r.returncode != 0 and desk.snapshot() == before and desk.commands() == []


def test_open_apps_that_keep_the_old_look_are_named(desk):
    assert "Reopen" not in desk.go("white")
    (desk.home / "open-dolphin").touch(); steam = desk.home / "open-steam"; steam.touch()
    assert desk.go("glass").splitlines() == ["Liquid Glass", "Reopen to update: Dolphin, Steam"]
    assert desk.go("legacy").splitlines() == ["Legacy", "Reopen to update: Dolphin"]  # Steam has the same theme in both
    steam.unlink()


def test_open_terminals_and_btop_are_told_to_read_their_colours_again(desk):
    desk.go("white")
    assert {"pkill -USR1 -x kitty", "pkill -USR2 -x btop"} <= set(desk.commands())
