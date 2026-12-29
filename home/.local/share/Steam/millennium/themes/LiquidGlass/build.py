#!/usr/bin/env python3
"""Writes recolor.css: Steam's own colour rules again, with its dark blue-greys turned into clear glass.
Run it again when a Steam update brings unthemed parts back, then restart Steam:  python3 build.py"""
import colorsys, glob, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STEAM_CSS = os.path.expanduser("~/.local/share/Steam/steamui/css")
# shortcut: class ids of pop-ups, taken from Millennium's name table; a new id shows as a see-through pop-up until added
FLOATING = set(open(f"{HERE}/floating.txt").read().split())

ACCENT, ACCENT_TEXT, GREEN, SHEET = (10, 132, 255), (100, 210, 255), (48, 209, 88), (28, 28, 33, .90)
PROPS = re.compile(r"(background(-color|-image|-size|-position|-repeat|-clip|-origin|-attachment|-blend-mode|-position-[xy])?|color|fill|stroke|box-shadow"
                   r"|(border|outline)(-(top|right|bottom|left|inline|block)(-(start|end))?)?(-(color|width|style))?)$")
COLOR = re.compile(r"#[0-9a-fA-F]{3,8}\b|rgba?\([\d.,%\s/]+\)")


URL = r"""url\((?:"[^"]*"|'[^']*'|[^)]*)\)"""


def parse(c):
    if c[0] == "#":
        h = c[1:] if len(c) > 5 else "".join(x * 2 for x in c[1:])
        v = [int(h[i:i + 2], 16) for i in range(0, len(h), 2)]
        return (*v[:3], v[3] / 255 if len(v) > 3 else 1)
    n = [float(x.strip("%")) / (100 if x.endswith("%") else 1) for x in re.findall(r"[\d.]+%?", c)]
    return (*n[:3], n[3] if len(n) > 3 else 1)


def show(r, g, b, a=1): return f"rgba({r:g},{g:g},{b:g},{round(a, 3):g})" if a < 1 else f"#{int(r):02x}{int(g):02x}{int(b):02x}"
def white(a): return show(255, 255, 255, a)


def recolor(c, kind):
    """kind: bg, sheet (background of a pop-up), text or line. Colours that are not Steam's grey, blue or green stay."""
    r, g, b, a = parse(c)
    h, l, _ = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    chroma, h = (max(r, g, b) - min(r, g, b)) / 255, h * 360
    if a == 0: return c
    if 190 <= h <= 225 and chroma > .45: return show(*(ACCENT_TEXT if kind == "text" else ACCENT), a)
    if 80 <= h <= 150 and chroma > .28 and l > .2 and kind == "bg": return show(*GREEN, a)
    if chroma > (.45 if 195 <= h <= 235 and l < .5 else .2) or r == g == b == 0: return c
    if kind == "text": return c if l < .2 or l > .8 else white(a * (.45 if l < .36 else .70 if l < .5 else .84))
    if l > .5: return c
    if kind == "line": return white(a * (.06 if l < .17 else .14))
    if kind == "sheet" and l < .3: return show(*SHEET[:3], a * SHEET[3])
    return "transparent" if l < .17 else white(a * (.07 if l < .22 else .10 if l < .32 else .16 if l < .42 else .22))


def split(sel):  # commas outside brackets
    out, depth, start = [], 0, 0
    for i, ch in enumerate(sel):
        depth += (ch in "([") - (ch in ")]")
        if ch == "," and not depth: out.append(sel[start:i]); start = i + 1
    return out + [sel[start:]]


def boost(sel):  # one element more specific than Steam's rule, so it wins no matter which file loads last
    m = re.match(r"\s*([\w*-]*)", sel)
    return m[1] + ":not(_)" + sel[m.end():]


def declarations(body, floating):
    out = []
    body = re.sub(r"[^;{}]*\{[^{}]*\}", "", body)  # nested rules
    for d in re.findall(rf"((?:{URL}|\"[^\"]*\"|'[^']*'|[^;\"'])+)", body):
        prop, _, value = d.partition(":")
        prop = prop.strip()
        if not PROPS.match(prop): continue
        kind = "text" if prop in ("color", "fill", "stroke") else ("sheet" if floating else "bg") if prop.startswith("background") else "line"
        value = COLOR.sub(lambda m: recolor(m[0], kind), value)
        value = re.sub(r"url\((['\"]?)(?!['\"]?(?:data:|https?:|/|#))", r"url(\1https://steamloopback.host/css/", value)
        out.append(f"{prop}:{value}")
    return ";".join(out)


def convert(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out, stack, start = [], [], 0
    for m in re.finditer(rf"\\.|{URL}|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|[{{}};]", css):
        t = m[0]
        if t == "{":
            head = css[start:m.start()].strip()
            group = head.startswith(("@media", "@container", "@supports", "@layer"))
            stack.append((group, head, m.end()))
            if group: out.append((head + "{") if not head.startswith("@layer") else "@media all{")
            start = m.end()
        elif t == "}":
            group, head, at = stack.pop()
            if group:
                if out[-1].endswith("{") and out[-1][0] == "@": out.pop()
                else: out.append("}")
            elif head[0] != "@" and all(g for g, *_ in stack):
                body = declarations(css[at:m.start()], any(c in FLOATING for c in re.findall(r"\.([\w-]+)", head)))
                if body: out.append(",".join(map(boost, split(head))) + "{" + body + "}")
            start = m.end()
        elif t == ";" and (not stack or stack[-1][0]): start = m.end()
    return "\n".join(out)


def check():
    assert recolor("#171d25", "bg") == "transparent" and recolor("#1a9fff", "bg") == "#0a84ff" and recolor("#fff", "bg") == "#fff"
    assert recolor("#171d25", "sheet") == "rgba(28,28,33,0.9)" and recolor("#8b929a", "text") == "rgba(255,255,255,0.84)"
    assert convert(r".a\;{color:#1a9fff}") == r":not(_).a\;{color:#64d2ff}"
    got = convert('@media (x){.a,div.b:is(.c,.d){color:#1a9fff;width:1px}.e{width:1px}}@keyframes k{0%{color:#000}}.f{background:url(../i.png) #3d4450}')
    assert got == "@media (x){\n:not(_).a,div:not(_).b:is(.c,.d){color:#64d2ff}\n}\n:not(_).f{background:url(https://steamloopback.host/css/../i.png) rgba(255,255,255,0.1)}", got


if __name__ == "__main__":
    check()
    files = [f for f in sorted(glob.glob(f"{STEAM_CSS}/*.css")) if "KeyTheme_" not in open(f, encoding="utf8").read()]  # not the on-screen keyboard
    if not files: sys.exit(f"No Steam stylesheets in {STEAM_CSS}")
    text = "/* Written by build.py, do not edit. Hand-made rules are in glass.css. */\n" + "\n".join(convert(open(f, encoding="utf8").read()) for f in files)
    assert text.count("{") == text.count("}")
    for part in ("d6lC1DgobB8-", "txLryFC2Jig-"): print(f"{part}: {'ok' if ':not(_).' + part + '{' in text else 'MISSING'}")  # top bar, What's New
    with open(f"{HERE}/recolor.css", "w", encoding="utf8") as f: f.write(text)
    print(f"recolor.css: {len(files)} Steam stylesheets, {len(text) // 1024} KB")
