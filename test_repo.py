"""python3 -m pytest: the installer never loses a file, and the exporter lets nothing private through."""
import json, os, re, subprocess, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO))


@pytest.fixture
def pc(tmp_path):
    """an empty home and stand-ins for the programs that would touch the real desktop"""
    home, fake = tmp_path / "home", tmp_path / "bin"
    home.mkdir(); fake.mkdir()
    for name, code in {"dms": 0, "hyprctl": 0, "gsettings": 0, "qs": 0, "Hyprland": 0, "systemctl": 1, "pkill": 0, "pgrep": 1, "git": 0, "vesktop": 0}.items():
        (fake / name).write_text(f"#!/bin/sh\nexit {code}\n"); (fake / name).chmod(0o755)
    for name in ("python3", "sh", "env"): (fake / name).symlink_to(f"/usr/bin/{name}")
    (home / ".config/mozilla/firefox/abc.default-release").mkdir(parents=True)
    env = {"HOME": str(home), "PATH": str(fake), "HYPRLAND_INSTANCE_SIGNATURE": "test"}
    def install(*args): return subprocess.run([sys.executable, "-B", str(REPO / "install.py"), *args], env=env, capture_output=True, text=True, timeout=60)
    return home, install


def everything(home): return {str(p.relative_to(home)): p.read_bytes() for p in home.rglob("*") if p.is_file() and "rice-wheel-backup" not in str(p)}


def test_install_puts_every_file_in_place_with_the_paths_of_this_pc(pc):
    home, install = pc
    done = install(); assert done.returncode == 0, done.stdout + done.stderr
    assert (home / ".config/quickshell/rice-wheel/shell.qml").exists()
    assert os.access(home / ".local/bin/rice-theme", os.X_OK)
    assert (home / ".config/mozilla/firefox/abc.default-release/chrome/userChrome.css").exists()
    assert (home / ".local/state/rice-theme").read_text().strip() == "glass"
    assert not [n for n, b in everything(home).items() if re.search(rb"@(HOME|FIREFOX|KB_LAYOUT|SENSITIVITY)@", b) or "@" in n]


def test_the_shell_starts_with_the_wallpaper_of_the_look(pc):
    home, install = pc
    (home / ".local/state/dms").mkdir(parents=True); (home / ".local/state/dms/session.json").write_text('{"isLightMode": true, "wallpaperPath": "/old.png", "own": 1}')
    install(); session = json.loads((home / ".local/state/dms/session.json").read_text())
    assert (session["isLightMode"], session["wallpaperPath"], session["own"]) == (False, str(home / "Pictures/Wallpapers/liquid-glass.png"), 1)


def test_undo_brings_back_exactly_what_was_there(pc):
    home, install = pc
    (home / ".config/kitty").mkdir(); (home / ".config/kitty/kitty.conf").write_text("mine\n")
    (home / ".config/Code/User").mkdir(parents=True); (home / ".config/Code/User/settings.json").write_text('{\n  "a": 1\n}')
    (home / "other").write_text("other"); (home / ".nanorc").symlink_to("other")
    before = everything(home)
    install()
    assert (home / ".config/kitty/kitty.conf").read_text() != "mine\n" and (home / "other").read_text() == "other"
    assert "colorTheme" in (home / ".config/Code/User/settings.json").read_text()
    assert install("undo").returncode == 0
    assert everything(home) == before and (home / ".nanorc").is_symlink()


VESKTOP = ".config/vesktop/settings"


def vesktop(home, running=False):
    fake = home.parent / "bin"
    (fake / "vesktop").write_text("#!/bin/sh\n"); (fake / "vesktop").chmod(0o755)
    (fake / "pgrep").write_text(f"#!/bin/sh\nexit {0 if running else 1}\n")
    return subprocess.run([sys.executable, "-B", str(REPO / "vesktop.py")], env={"HOME": str(home), "PATH": str(fake)}, capture_output=True, text=True)


def test_vesktop_gets_its_theme_switched_on_and_keeps_other_settings(pc):
    home, install = pc
    (home / VESKTOP).mkdir(parents=True); own = home / VESKTOP / "settings.json"
    own.write_text('{"useQuickCss": false, "themeLinks": ["https://example.org/a.css"], "plugins": {"X": {"enabled": true}}}')
    before = everything(home); install()
    s = json.loads(own.read_text())
    assert s["useQuickCss"] and s["transparent"] and s["plugins"] == {"X": {"enabled": True}} and len(s["themeLinks"]) == 2
    assert vesktop(home).returncode == 0 and json.loads(own.read_text()) == s  # again changes nothing
    install("undo"); assert everything(home) == before


def test_vesktop_script_brings_lost_colours_back_for_the_look_that_is_on(pc):
    home, install = pc
    install(); css = home / VESKTOP / "quickCss.css"; css.write_text("/* mine */"); (home / ".local/state/rice-theme").write_text("white\n")
    assert vesktop(home).returncode == 0
    assert "Ultrawhite" in css.read_text() and "Liquid Glass" not in css.read_text() and "--app-bg" in css.read_text()
    assert (home / VESKTOP / "quickCss.css.before-rice").read_text() == "/* mine */"


def test_vesktop_script_waits_until_vesktop_is_closed(pc):
    home, _ = pc
    assert vesktop(home, running=True).returncode != 0 and not (home / VESKTOP).exists()


def test_a_second_install_keeps_changes_made_in_between(pc):
    home, install = pc
    install(); (home / ".config/kitty/kitty.conf").write_text("tweak\n"); install()
    assert (home / ".config/kitty/kitty.conf").read_text() != "tweak\n"
    install("undo"); assert (home / ".config/kitty/kitty.conf").read_text() == "tweak\n"


def test_monitor_file_of_this_pc_stays(pc):
    home, install = pc
    (home / ".config/hypr/dms").mkdir(parents=True); (home / ".config/hypr/dms/outputs.lua").write_text("-- my monitors\n")
    install(); assert (home / ".config/hypr/dms/outputs.lua").read_text() == "-- my monitors\n"


def test_without_firefox_nothing_is_written_for_it(pc):
    home, install = pc
    (home / ".config/mozilla/firefox/abc.default-release").rmdir()
    assert install().returncode == 0
    assert not [n for n in everything(home) if "userChrome" in n or "userContent" in n]
    assert "@FIREFOX@" not in (home / ".local/share/rice-themes/white.json").read_text()


@pytest.mark.parametrize("text", ["12:34:56:78:9A:BC", "someone@example.org", "192.168.1.20", "ghp_" + "a" * 36, "sk-ant-" + "x" * 20, "0123456789abcdef" * 2, "/home/somebody/x"])
def test_leak_check_finds(text):
    import export
    assert export.leaks(f"a = {text};")


@pytest.mark.parametrize("text", ["rgba(17,17,19,0.151)", "#0a84ff", "@HOME@/Pictures", "version 1.2.0", "09:16:54"])
def test_leak_check_leaves_alone(text):
    import export
    assert not export.leaks(f"a = {text};")


def test_nothing_private_is_in_the_repo():
    import export
    names = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=REPO, capture_output=True, text=True).stdout.splitlines()
    found = {n: export.leaks((REPO / n).read_text("utf8", "ignore")) for n in names if n != "test_repo.py" and not n.endswith((".png", ".gif", ".qsb"))}
    assert not {n: f for n, f in found.items() if f}
