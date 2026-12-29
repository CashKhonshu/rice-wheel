#!/usr/bin/env python3
"""Switches the Discord theme on in Vesktop: python3 vesktop.py
Quit Vesktop first, it writes its settings back when it closes."""
import json, re, shutil, subprocess, sys
from pathlib import Path

REPO, H = Path(__file__).resolve().parent, Path.home()
FOLDER, CSS = H / ".config/vesktop/settings", ".config/vesktop/settings/quickCss.css"
LINK = "https://capnkitten.github.io/Material-Discord/Material-Discord.theme.css"
TAIL = re.compile(r"^/\* === [\s\S]*?=== end of .* === \*/\n", re.M)  # the part of the look, as in rice-theme


def switch_on():
    """returns what the user has to do, or nothing"""
    if not shutil.which("vesktop"): return "Vesktop is not installed (the Flatpak does not count): yay -S vesktop"
    if subprocess.run(["pgrep", "-x", "vesktop"], stdout=subprocess.DEVNULL).returncode == 0: return "Vesktop is open. Quit it (right click on its tray icon, Quit), then run: python3 vesktop.py"
    FOLDER.mkdir(parents=True, exist_ok=True)
    def write(p, text):
        if p.exists() and p.read_text() == text: return
        if p.exists() and not (old := p.with_name(p.name + ".before-rice")).exists(): shutil.copy2(p, old)
        p.write_text(text)

    css, live = (REPO / "home" / CSS).read_text(), H / CSS
    base = TAIL.sub("", css).strip()
    if not live.exists() or base not in live.read_text():
        try: look = json.loads((H / f".local/share/rice-themes/{(H / '.local/state/rice-theme').read_text().strip()}.json").read_text())["tails"][CSS]
        except (OSError, KeyError): look = TAIL.search(css)[0]
        write(live, base + "\n" + ("\n" + look if look else ""))

    file = FOLDER / "settings.json"
    settings = json.loads(file.read_text()) if file.exists() else {}
    links = settings.get("themeLinks", [])
    settings |= {"useQuickCss": True, "transparent": True, "themeLinks": links if LINK in links else links + [LINK]}
    write(file, json.dumps(settings, indent=4, ensure_ascii=False))


if __name__ == "__main__":
    if todo := switch_on(): sys.exit(todo)
    print("Done. Start Vesktop.")
