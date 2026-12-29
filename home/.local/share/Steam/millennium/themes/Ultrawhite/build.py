#!/usr/bin/env python3
"""Ultrawhite for Steam. Writes recolor.css (Steam's own colour rules turned from dark to white) and shapes.css (the shapes
of the Liquid Glass theme next door, whose converter this uses). Run it again when a Steam update brings dark parts back,
then restart Steam:  python3 build.py"""
import colorsys, glob, importlib.util, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("glass_build", f"{HERE}/../LiquidGlass/build.py")
glass = importlib.util.module_from_spec(spec); spec.loader.exec_module(glass)

INK, ORANGE, LINK = (17, 17, 19), (255, 98, 48), (201, 58, 0)
# lightness in Steam up to -> new colour. Light becomes dark and the other way round, so what was readable stays readable.
BACK = (.17, (255, 255, 255)), (.24, (247, 247, 248)), (.34, (238, 238, 240)), (.42, (222, 222, 226)), (.52, (190, 190, 196)), (.70, (100, 100, 107)), (.82, (58, 58, 64)), (1, INK)
TEXT = (.20, (255, 255, 255)), (.36, (160, 160, 166)), (.50, (107, 107, 114)), (.70, (85, 85, 91)), (.82, (58, 58, 64)), (1, INK)
LINE = (.52, (228, 228, 232)), (.82, (190, 190, 196)), (1, INK)


def recolor(c, kind):
    """kind: bg, sheet (background of a pop-up), text or line (borders, shadows and Steam's colour variables)"""
    r, g, b, a = glass.parse(c)
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    chroma, h = (max(r, g, b) - min(r, g, b)) / 255, h * 360
    if a == 0: return c
    if 190 <= h <= 225 and chroma > .45: return glass.show(*(LINK if kind == "text" else ORANGE), a)
    if chroma > (.45 if 195 <= h <= 235 and l < .5 else .2):  # a real colour: dark ones become a light tint, bright text gets darker
        rgb = lambda: colorsys.hls_to_rgb(h / 360, l, s)
        if kind != "text": l = .93 if l < .3 else l
        else:
            while sum(k * x ** 2.2 for k, x in zip((.21, .72, .07), rgb())) > .17: l -= .02  # until it reads well on white
        return glass.show(*(round(x * 255) for x in rgb()), a)
    if kind == "line" and l < .05 and a < 1: return glass.show(*INK, a * .3)  # shadows
    new = next(v for top, v in {"text": TEXT, "line": LINE}.get(kind, BACK) if l <= top)
    return glass.show(*new, a * .6 if new == INK and a < .5 and kind != "text" else a)


steam_declarations = glass.declarations
def declarations(body, floating):
    out = steam_declarations(body, floating)
    back, text = re.search(rf"background(?:-color)?\s*:\s*({glass.COLOR.pattern})", body), re.search(r"(?<![\w-])color\s*:\s*([^;}]+)", body)
    if back and text and glass.parse(back[1])[3] and glass.parse(recolor(back[1], "bg")) == glass.parse(back[1]): out = re.sub(r"(?<![\w-])color:[^;]+", lambda m: "color:" + text[1], out)  # a coloured badge keeps its own text
    return out


def shapes(css):  # glass.css without its own colours; white.css sets the variables
    css = re.sub(r":root \{.*?\n\}\n", "", css, count=1, flags=re.S)
    css = re.sub(r"(?<![\w-])color: (?:#fff|rgba\(255, 255, 255, [\d.]+\))", "color: var(--lg-ink)", css)
    return re.sub(r"rgba\(255, 255, 255, ([\d.]+)\)", r"rgba(17, 17, 19, \1)", css)


def check():
    assert recolor("#171d25", "bg") == "#ffffff" and recolor("#fff", "bg") == "#111113" and recolor("#fff", "text") == "#111113"
    assert recolor("#0e141b", "text") == "#ffffff" and recolor("#1a9fff", "text") == "#c93a00" and recolor("#00000080", "line") == "rgba(17,17,19,0.151)"
    assert glass.convert(":root{--x:#fff}.a{color:#fff;text-shadow:0 0 2px #000}") == ":not(_):root{--x:#111113}\n:not(_).a{color:#111113;text-shadow:0 0 2px #e4e4e8}", glass.convert(":root{--x:#fff}.a{color:#fff;text-shadow:0 0 2px #000}")
    assert glass.convert(".a{color:#000;background:#ffc82c}") == ":not(_).a{color:#000;background:#ffc82c}"
    assert glass.convert(".a{color:#fff;background:#0000}") == ":not(_).a{color:#111113;background:#0000}"
    assert shapes(":root {\n  a: b;\n}\nx { color: #fff; background: rgba(255, 255, 255, .1); }") == "x { color: var(--lg-ink); background: rgba(17, 17, 19, .1); }"


if __name__ == "__main__":
    glass.recolor, glass.declarations = recolor, declarations
    glass.PROPS = re.compile(r"--[\w-]+$|text-shadow$|" + glass.PROPS.pattern)
    check()
    files = [f for f in sorted(glob.glob(f"{glass.STEAM_CSS}/*.css")) if "KeyTheme_" not in open(f, encoding="utf8").read()]  # not the on-screen keyboard
    if not files: sys.exit(f"No Steam stylesheets in {glass.STEAM_CSS}")
    text = "/* Written by build.py, do not edit. Hand-made rules are in white.css. */\n" + "\n".join(glass.convert(open(f, encoding="utf8").read()) for f in files)
    assert text.count("{") == text.count("}")
    with open(f"{HERE}/recolor.css", "w", encoding="utf8") as f: f.write(text)
    with open(f"{HERE}/shapes.css", "w", encoding="utf8") as f: f.write("/* Written by build.py from ../LiquidGlass/glass.css, do not edit. */\n" + shapes(open(f"{HERE}/../LiquidGlass/glass.css", encoding="utf8").read()))
    print(f"recolor.css: {len(files)} Steam stylesheets, {len(text) // 1024} KB")
