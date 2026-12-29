"""python3 -m pytest: the installer never loses a file, and the exporter lets nothing private through."""
import json, os, pty, re, select, shutil, subprocess, sys, time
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
    def install(*args): return subprocess.run([sys.executable, "-B", str(REPO / "install.py"), *(args or ["all"])], stdin=subprocess.DEVNULL, env=env, capture_output=True, text=True, timeout=60)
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


def write(home, files):
    for rel, text in files.items(): (home / rel).parent.mkdir(parents=True, exist_ok=True); (home / rel).write_text(text)


def switch(home, look): return subprocess.run([sys.executable, "-B", str(home / ".local/bin/rice-theme"), look], env={"HOME": str(home), "PATH": str(home.parent / "bin")}, capture_output=True, text=True)


OTHERS = {".config/btop/btop.conf": 'color_theme = "mine"\n', ".config/gtk-3.0/settings.ini": "[Settings]\ngtk-theme-name=Mine\n", ".config/gtk-4.0/gtk.css": "/* mine */", ".nanorc": "set mouse\n",
          ".config/Code/User/settings.json": '{"a": 1}', ".config/vesktop/settings/quickCss.css": "/* mine */", ".config/dolphinrc": "[General]\nmine=1\n", ".local/share/applications/firefox.desktop": "[Desktop Entry]\nIcon=mine\n",
          ".config/spotifast/themes/Glass.json": "{}", ".config/mozilla/firefox/abc.default-release/chrome/userContent.css": "/* mine */"}


def test_apps_that_were_not_chosen_stay_as_they_are_also_after_a_switch(pc):
    home, install = pc
    write(home, OTHERS | {".config/kitty/kitty.conf": "mine\n"}); before = everything(home)
    done = install("white", "glass", "kitty", "keys"); assert done.returncode == 0, done.stdout + done.stderr
    assert (home / ".config/kitty/kitty.conf").read_text() != "mine\n"
    assert switch(home, "white").stdout == "Ultrawhite\n" and "ultrawhite" in (home / ".config/kitty/kitty.conf").read_text()
    assert {k: v for k, v in everything(home).items() if k in OTHERS} == {k: v for k, v in before.items() if k in OTHERS}
    new = {n.split("/")[1] for n in everything(home).keys() - before.keys() if n.startswith(".config/")}
    assert new == {"dms", "hypr", "kitty", "quickshell"}, new
    env = (home / ".config/hypr/hyprland.lua").read_text(); assert "kvantum" not in env and "hypremoji\")" not in env and "kdeconnect" not in env
    settings = json.loads((home / ".config/dms/settings.json").read_text()); assert settings["desktopWidgetInstances"] == [] and "dankKDEConnect" not in json.dumps(settings["barConfigs"])
    install("undo"); assert everything(home) == before


def test_only_the_chosen_look_is_there_and_on(pc):
    home, install = pc
    assert install("white", "kitty", "keys").returncode == 0
    assert [f.name for f in (home / ".local/share/rice-themes").glob("*.json")] == ["white.json"] and (home / ".local/state/rice-theme").read_text() == "white\n"
    assert [f.name for f in (home / "Pictures/Wallpapers").iterdir()] == ["ultrawhite.png"]
    assert json.loads((home / ".local/state/dms/session.json").read_text())["wallpaperPath"].endswith("ultrawhite.png")


HYPR, OLD_KEYS = ".config/hypr/hyprland.lua", ".config/hypr/my-old-hyprland.lua"


def test_own_keybinds_are_kept_when_those_of_the_rice_are_not_chosen(pc):
    home, install = pc
    write(home, {HYPR: 'hl.bind("SUPER + T", hl.dsp.exec_cmd("foot"))\n'}); before = everything(home)
    install("glass"); text = (home / HYPR).read_text()
    assert not re.search(r"^\s*(hl\.bind\(|for i = 1, 10)", re.sub(r"--\[\[.*?\]\]", "", text, flags=re.S), re.M) and text.count('require("my-keybinds")') == 1
    assert (home / OLD_KEYS).read_bytes() == before[HYPR] and (home / ".config/hypr/my-keybinds.lua").exists()
    install("glass"); assert (home / OLD_KEYS).read_bytes() == before[HYPR]  # an update does not take the rice for the old config
    install("undo"); install("undo"); assert everything(home) == before


def test_own_keybinds_come_back_from_the_backup_if_the_rice_had_replaced_them(pc):
    home, install = pc
    write(home, {HYPR: 'hl.bind("SUPER + T", hl.dsp.exec_cmd("foot"))\n'}); own = (home / HYPR).read_bytes()
    install("all"); assert not (home / OLD_KEYS).exists()
    install("glass"); assert (home / OLD_KEYS).read_bytes() == own


def test_undo_also_removes_plugin_downloads_into_a_folder_that_was_there(pc):
    home, install = pc
    (home / ".config/dms/plugins/.repos/old").mkdir(parents=True); write(home, {".config/dms/plugins/.repos/old/a": "a"}); before = everything(home)
    (home.parent / "bin/dms").write_text('#!/bin/sh\n[ "$2" = restore ] && /usr/bin/mkdir -p "$HOME/.config/dms/plugins/.repos/new" && echo b > "$HOME/.config/dms/plugins/.repos/new/b"\nexit 0\n')
    install("all"); assert (home / ".config/dms/plugins/.repos/new/b").exists()
    install("undo"); assert everything(home) == before


SPOTIFAST = ".config/spotifast/settings.json"


def test_spotifast_gets_the_glass_theme_and_keeps_other_settings(pc):
    home, install = pc
    install("glass", "spotifast"); assert json.loads((home / SPOTIFAST).read_text()) == {"custom_theme": "Glass.json"}  # never started before
    install("undo"); write(home, {SPOTIFAST: '{"theme": "light", "custom_theme": "Nord.json", "volume": 33}'}); before = everything(home)
    out = install("glass", "spotifast").stdout
    assert json.loads((home / SPOTIFAST).read_text()) == {"theme": "light", "custom_theme": "Glass.json", "volume": 33} and "Spotifast" not in out
    install("undo"); assert everything(home) == before
    install("glass"); assert (home / SPOTIFAST).read_bytes() == before[SPOTIFAST]


@pytest.mark.parametrize("text, running", [('{"volume": 33}', True), ("broken", False)])
def test_spotifast_settings_stay_when_they_cannot_be_changed(pc, text, running):
    home, install = pc
    write(home, {SPOTIFAST: text}); (home.parent / "bin/pgrep").write_text(f'#!/bin/sh\n[ "$2" = spotifast ] && exit {0 if running else 1}\nexit 1\n')
    (home.parent / "bin/spotifast").write_text("#!/bin/sh\n"); (home.parent / "bin/spotifast").chmod(0o755)
    assert "Glass" in install("glass", "spotifast").stdout and (home / SPOTIFAST).read_text() == text


def test_undo_leaves_apps_alone_that_were_not_chosen(pc):
    home, install = pc
    write(home, {VESKTOP + "/settings.json": "{}"}); install("glass"); write(home, {VESKTOP + "/settings.json": '{"changed": 1}'})
    install("undo"); assert (home / VESKTOP / "settings.json").read_text() == '{"changed": 1}'


def test_without_own_keybinds_those_of_the_rice_are_installed(pc):
    home, install = pc
    done = install("glass"); assert 'hl.bind("SUPER + Q"' in (home / HYPR).read_text() and "my-keybinds" not in (home / HYPR).read_text() and "keybinds" in done.stdout


@pytest.mark.parametrize("args", [["kitty"], ["glass", "nonsense"], ["--help"]])
def test_a_wrong_choice_changes_nothing(pc, args):
    home, install = pc
    before = everything(home); assert install(*args).returncode != 0 and everything(home) == before


def in_terminal(home, keys, more=()):
    """runs the installer in a real terminal and types: a text is awaited first, then its keys are sent"""
    pid, fd = pty.fork()
    if not pid: os.execve(sys.executable, [sys.executable, "-B", str(REPO / "install.py")], {"HOME": str(home), "PATH": str(home.parent / "bin"), "HYPRLAND_INSTANCE_SIGNATURE": "test", "TERM": "xterm", "LINES": "24", "COLUMNS": "100"})
    seen, new, end = "", "", time.time() + 40
    steps = [*keys]
    while time.time() < end:
        if steps and steps[0][0] in new: os.write(fd, steps.pop(0)[1].encode()); new = ""
        if not select.select([fd], [], [], .2)[0]: continue
        try: part = os.read(fd, 65536).decode("utf8", "ignore")
        except OSError: break
        seen += part; new += part
    return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]), seen


def test_the_menu_installs_what_is_ticked_and_remembers_it(pc):
    home, _ = pc
    write(home, OTHERS); before = everything(home)
    code, seen = in_terminal(home, [("Ultrawhite", "a"), ("Enter", "a"), ("Enter", "\r"), ("at least one look", " "), ("Enter", "\r")])  # all, none, refused, first look, go
    assert code == 0, seen
    assert [f.name for f in (home / ".local/share/rice-themes").glob("*.json")] == ["white.json"] and not (home / ".config/kitty").exists()
    assert {k: v for k, v in everything(home).items() if k in OTHERS} == {k: v for k, v in before.items() if k in OTHERS}
    after = everything(home); code, seen = in_terminal(home, [("Enter", "q")])
    assert everything(home) == after and "[x] Ultrawhite" in seen and "[ ] Liquid Glass" in seen and "more below" in seen


def test_undo_in_the_menu_asks_first(pc):
    home, install = pc
    before = everything(home); install("all"); after = everything(home)
    in_terminal(home, [("undo the last", "u"), ("[y/N]", "\n")]); assert everything(home) == after
    in_terminal(home, [("undo the last", "u"), ("[y/N]", "y\n")]); assert everything(home) == before


def test_missing_programs_are_only_installed_after_a_yes(pc):
    home, install = pc
    fake = home.parent / "bin"; log = home.parent / "log"
    (fake / "pacman").write_text("#!/bin/sh\nfor p in \"$@\"; do [ $p = kitty ] && echo kitty; done; exit 127\n"); (fake / "yay").write_text(f'#!/bin/sh\necho "$@" >> {log}\n')
    for f in ("pacman", "yay"): (fake / f).chmod(0o755)
    assert "yay -S --needed kitty" in install("glass", "kitty", "keys").stdout and not log.exists()
    for answer in ("n", "y"):
        code, seen = in_terminal(home, [("Enter", "\r"), ("[Y/n]", answer + "\n")]); assert code == 0, seen
        assert log.exists() == (answer == "y")
    assert log.read_text() == "-S --needed kitty\n"


def test_steam_does_not_stop_the_other_programs_when_multilib_is_off(pc):
    home, install = pc
    fake = home.parent / "bin"; (fake / "pacman").write_text('#!/bin/sh\n[ $1 = -T ] || exit 1\nshift; echo "$@"\n'); (fake / "pacman").chmod(0o755)
    out = install("glass", "kitty", "steam").stdout
    assert "multilib" in out and " kitty " in out and " millennium" in out and " steam" not in re.search("yay -S .*", out)[0]


def test_every_part_owns_files_and_no_app_file_is_left_over():
    import menu
    names = [str(p.relative_to(REPO / "home")) for p in (REPO / "home").rglob("*") if p.is_file()]
    looks = [json.loads(p.read_text()) for p in (REPO / "home/.local/share/rice-themes").glob("*.json")]
    names += [k for look in looks for part in ("json", "ini", "files", "tails") for k in look[part]]
    for name, part in menu.PARTS.items():
        for start in part[3]: assert any(menu.part_of(n) == name and n.startswith(start) for n in names), (name, start)
    always = {"/".join(n.split("/")[:2]) for n in names if not menu.part_of(n)}
    assert always == {".config/dms", ".config/hypr", ".config/quickshell", ".local/bin", ".local/share"}, always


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
