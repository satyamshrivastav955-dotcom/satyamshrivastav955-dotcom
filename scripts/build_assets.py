#!/usr/bin/env python3
"""Generate the README's design-system SVGs into assets/.

Run:  python scripts/build_assets.py
Palette follows GitHub dark: one blue accent, restrained secondary colours.
"""
import math
import os
import random
import textwrap
from xml.sax.saxutils import escape

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
os.makedirs(OUT, exist_ok=True)

BG, CARD, LINE = "#0d1117", "#161b22", "#30363d"
TXT, MUTED, DIM = "#e6edf3", "#8b949e", "#6e7681"
BLUE, GREEN, PURPLE, AMBER, RED = "#58a6ff", "#3fb950", "#a371f7", "#d29922", "#f85149"
SANS = "'Segoe UI', -apple-system, 'Helvetica Neue', Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Consolas, Menlo, monospace"


def save(name, w, h, body, defs=""):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
           f'font-family="{SANS}"><defs>{defs}</defs>{body}</svg>')
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(svg)


def text(x, y, s, size=14, fill=TXT, weight=400, mono=False, anchor="start", spacing=0, extra=""):
    fam = f' font-family="{MONO}"' if mono else ""
    sp = f' letter-spacing="{spacing}"' if spacing else ""
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}"'
            f' text-anchor="{anchor}"{fam}{sp} {extra}>{escape(s)}</text>')


def wrapped(x, y, s, chars, size=13, fill=MUTED, lh=20):
    out = []
    for i, line in enumerate(textwrap.wrap(s, chars)):
        out.append(text(x, y + i * lh, line, size, fill))
    return "".join(out)


def pills(x, y, tags, color=MUTED):
    out, cx = [], x
    for t in tags:
        w = len(t) * 6.6 + 18
        out.append(f'<rect x="{cx}" y="{y}" width="{w}" height="22" rx="11" fill="{BG}" stroke="{LINE}"/>')
        out.append(text(cx + w / 2, y + 15, t, 11, color, mono=True, anchor="middle"))
        cx += w + 8
    return "".join(out)


# ---------------------------------------------------------------- animation helpers
def loop(attr, values, dur, times=None, mode=None, begin=0):
    """An endless <animate>. times are fractions of dur; mode 'discrete' jumps between values."""
    return (f'<animate attributeName="{attr}" values="{";".join(map(str, values))}" dur="{dur}s"'
            + (f' keyTimes="{";".join(f"{t:.4g}" for t in times)}"' if times else "")
            + (f' calcMode="{mode}"' if mode else "") + (f' begin="{begin}s"' if begin else "")
            + ' repeatCount="indefinite"/>')


def turn(kind, values, dur, times=None, mode=None):
    """An endless <animateTransform>; kind is translate, rotate or scale."""
    return (loop("transform", values, dur, times, mode)
            .replace("<animate ", "<animateTransform ").replace(' values=', f' type="{kind}" values=', 1))


def during(a, b, dur):
    """Opacity 1 between seconds a and b of a loop, 0 otherwise."""
    vals, times = ([1], [0]) if a == 0 else ([0, 1], [0, a / dur])
    if b < dur:
        vals, times = vals + [0], times + [b / dur]
    return loop("opacity", vals, dur, times, "discrete")


def rect(x, y, w, h, fill, rx=0, stroke="", inner="", extra=""):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"' + (f' rx="{rx}"' if rx else "")
            + (f' stroke="{stroke}"' if stroke else "") + f' {extra}>{inner}</rect>')


def dot(x, y, r, fill, inner="", extra=""):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" {extra}>{inner}</circle>'


def line(x1, y1, x2, y2, stroke, w=1.5, extra=""):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{w}" {extra}/>'


def sprite(rows, colors, x, y, s):
    """Pixel art from strings: each letter is looked up in colors, '.' is empty."""
    return f'<g shape-rendering="crispEdges">' + "".join(
        rect(x + i * s, y + j * s, s, s, colors[c])
        for j, row in enumerate(rows) for i, c in enumerate(row) if c != ".") + "</g>"


# ---------------------------------------------------------------- the greeting bot
PX = 6            # one bot pixel, in SVG units
LOOP = 32         # seconds for one full round
FLOOR = 408
# where the bot stands, and when (seconds)
GREET, TYPE, CHEER = (0, 6), (9, 17), (20, 25.5)
X_GREET, X_TYPE, X_CHEER = 48, 350, 856


def px(x, y, w, h, fill):
    return f'<rect x="{x * PX}" y="{y * PX}" width="{w * PX}" height="{h * PX}" fill="{fill}"/>'


def pct(t):
    return f"{100 * t / LOOP:.3f}%"


def shown(name, windows):
    """Keyframes that show an element only during the given (start, end) windows."""
    marks = {0: 0, LOOP: 0}
    for a, b in windows:
        marks[a] = 1
        marks.setdefault(b, 0)
    if any(b == LOOP for _, b in windows):
        marks[LOOP] = 1
    rows = "".join(f"{pct(t)}{{opacity:{v}}}" for t, v in sorted(marks.items()))
    return f"@keyframes {name}{{{rows}}}.{name}{{animation:{name} {LOOP}s step-end infinite}}"


def faded(name, a, b):
    """Keyframes that fade an element in at a and out at b."""
    return (f"@keyframes {name}{{0%{{opacity:0}}{pct(a + .01)}{{opacity:0}}{pct(a + .3)}{{opacity:1}}"
            f"{pct(b - .3)}{{opacity:1}}{pct(b)}{{opacity:0}}100%{{opacity:0}}}}"
            f".{name}{{animation:{name} {LOOP}s linear infinite}}")


def bubble(cls, x, s, tail, visible=0, typed=None, y=330):
    """A speech bubble. tail is the side the bot is on; typed is a (start, end) in seconds."""
    tw = len(s) * 10
    w, h = tw + 36, 42
    if tail == "right":
        x -= w
    tx = x if tail == "left" else x + w
    d = -1 if tail == "left" else 1
    out = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{CARD}" stroke="{LINE}"/>'
           f'<path d="M{tx} {y + 14} l{9 * d} 7 l{-9 * d} 7" fill="{CARD}" stroke="{LINE}"/>'
           f'<rect x="{tx - 2 if d == 1 else tx + .5}" y="{y + 14.5}" width="1.5" height="13" fill="{CARD}"/>'
           # textLength pins the width, so the typing stays in step with any fallback font
           + text(x + 18, y + 27, s, 16.5, TXT, 500, mono=True, extra=f'textLength="{tw}"'))
    css = ""
    if typed:
        a, b = typed
        out += (f'<clipPath id="{cls}c"><rect x="{x + 1}" y="{y + 4}" width="{w - 2}" height="{h - 8}"/></clipPath>'
                f'<g clip-path="url(#{cls}c)"><g class="{cls}t" transform="translate({tw})">'
                f'<rect x="{x + 18}" y="{y + 5}" width="{w}" height="{h - 10}" fill="{CARD}"/>'
                f'<rect class="caret" x="{x + 20}" y="{y + 13}" width="8" height="17" fill="{BLUE}"/></g></g>')
        css = (f"@keyframes {cls}t{{0%,{pct(a)}{{transform:translateX(0);animation-timing-function:steps({len(s)})}}"
               f"{pct(b)},100%{{transform:translateX({tw}px)}}}}.{cls}t{{animation:{cls}t {LOOP}s linear infinite}}")
    return f'<g class="{cls}" opacity="{visible}">{out}</g>', css


# blinking, breathing, waving arms: what the bot always does
BOT_LIFE = (
    "@keyframes on{0%{opacity:1}50%,100%{opacity:0}}@keyframes off{0%{opacity:0}50%,100%{opacity:1}}"
    ".fa{animation:on .44s step-end infinite}.fb{animation:off .44s step-end infinite}"
    ".caret{animation:on 1s step-end infinite}.lamp{animation:on 1.6s step-end infinite}"
    "@keyframes blink{0%{opacity:1}94%,100%{opacity:0}}@keyframes blinked{0%{opacity:0}94%,100%{opacity:1}}"
    ".open{animation:blink 3.4s step-end infinite}.shut{animation:blinked 3.4s step-end infinite}"
    "@keyframes bob{0%{transform:translateY(0)}50%,100%{transform:translateY(2px)}}.bob{animation:bob .88s step-end infinite}"
    "@keyframes key{0%{transform:translateY(0)}50%,100%{transform:translateY(-5px)}}"
    ".ka{animation:key .26s step-end infinite}.kb{animation:key .34s step-end infinite}"
    "@keyframes beat{0%,100%{opacity:1}50%{opacity:.35}}.heart{animation:beat 1.2s ease-in-out infinite}"
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")


def bot_parts():
    """The bot's drawings, on a grid of 16 by 15 bot pixels."""
    shell, shade, screen, glow, pink = BLUE, "#1f6feb", "#0b1526", "#a5d6ff", "#ff7b9c"

    legs_stand = px(5, 13, 2, 2, shade) + px(9, 13, 2, 2, shade)
    step_a = px(4, 13, 2, 2, shade) + px(9, 13, 2, 1, shade)
    step_b = px(5, 13, 2, 1, shade) + px(10, 13, 2, 2, shade)
    arms_down = px(2, 10, 2, 3, shade) + px(12, 10, 2, 3, shade)
    wave_a = px(12, 10, 2, 1, shade) + px(14, 8, 2, 2, shade) + px(15, 6, 2, 2, shell)
    wave_b = px(12, 10, 2, 1, shade) + px(14, 8, 2, 2, shade) + px(16, 6, 2, 2, shell)
    arms_up = (px(2, 9, 2, 2, shade) + px(0, 7, 2, 2, shade) + px(-1, 5, 2, 2, shell)
               + px(12, 9, 2, 2, shade) + px(14, 7, 2, 2, shade) + px(15, 5, 2, 2, shell))
    laptop = (px(3, 10, 10, 5, "#8b949e") + px(4, 11, 8, 3, "#6e7681") + px(7, 12, 2, 1, TXT) + px(2, 14, 12, 1, "#c9d1d9"))

    body = (
        px(7, 0, 2, 1, AMBER).replace("<rect", '<rect class="lamp"') + px(7, 1, 2, 1, DIM)
        + px(2, 2, 12, 7, shell) + px(1, 4, 1, 3, shade) + px(14, 4, 1, 3, shade)
        + px(3, 3, 10, 5, screen)
        + f'<g class="open">{px(5, 4, 1, 2, glow)}{px(10, 4, 1, 2, glow)}</g>'
        + f'<g class="shut" opacity="0">{px(4.5, 5, 2, .5, glow)}{px(9.5, 5, 2, .5, glow)}</g>'
        + px(4, 6, 1, 1, pink) + px(11, 6, 1, 1, pink) + px(7, 6, 2, 1, glow)
        + px(4, 9, 8, 4, shell) + px(7, 10, 2, 1, pink).replace("<rect", '<rect class="heart"'))
    waving = (px(2, 10, 2, 3, shade) + f'<g class="fa">{wave_a}</g><g class="fb" opacity="0">{wave_b}</g>')
    hands = f'<g class="ka">{px(2, 13, 2, 1, shade)}</g><g class="kb">{px(12, 13, 2, 1, shade)}</g>'
    return body, legs_stand, step_a, step_b, arms_down, waving, arms_up, laptop + hands


def bot():
    """A pixel bot that greets, walks, types and cheers. Returns (css, svg).

    Without animation (reduced motion) it stands still, waves and says hello.
    """
    body, legs_stand, step_a, step_b, arms_down, waving, arms_up, laptop = bot_parts()
    walks = [(GREET[1], TYPE[0]), (TYPE[1], CHEER[0]), (CHEER[1], LOOP)]
    figure = (f'<g class="legs"><g>{legs_stand}</g></g>'
              f'<g class="walk" opacity="0"><g class="fa">{step_a}</g><g class="fb" opacity="0">{step_b}</g></g>'
              f'<g class="bob">{body}'
              f'<g class="down" opacity="0">{arms_down}</g>'
              f'<g class="wave">{waving}</g>'
              f'<g class="up" opacity="0">{arms_up}</g></g>'
              f'<g class="lap" opacity="0">{laptop}</g>')

    hop, hops, t = "", 5, CHEER[0]
    each = (CHEER[1] - CHEER[0]) / hops
    for i in range(hops):
        hop += (f"{pct(t + i * each)}{{transform:translateY(0);animation-timing-function:ease-out}}"
                f"{pct(t + (i + .5) * each)}{{transform:translateY(-20px);animation-timing-function:ease-in}}")
    path = [(0, X_GREET), (GREET[1], X_GREET), (TYPE[0], X_TYPE), (TYPE[1], X_TYPE),
            (CHEER[0], X_CHEER), (CHEER[1], X_CHEER), (LOOP, X_GREET)]
    top = FLOOR - 15 * PX

    says = [bubble("b1", 172, "hiiee! helllo :)", "left", 1),
            bubble("b2", 172, "welcome to my human's page", "left"),
            bubble("b3", X_TYPE + 116, "building oculyx, one sec...", "left", typed=(TYPE[0] + .5, TYPE[0] + 3.6)),
            bubble("b4", X_CHEER - 28, "scroll down, the snake is hungry!", "right")]
    css = (
        "@keyframes go{" + "".join(f"{pct(s)}{{transform:translate({x}px,{top}px)}}" for s, x in path) + "}"
        f".go{{animation:go {LOOP}s linear infinite}}"
        f"@keyframes hop{{0%{{transform:translateY(0)}}{hop}{pct(CHEER[1])},100%{{transform:translateY(0)}}}}"
        f".hop{{animation:hop {LOOP}s linear infinite}}"
        + shown("walk", walks) + shown("legs", [GREET, CHEER]) + shown("down", walks)
        + shown("wave", [GREET]) + shown("up", [CHEER]) + shown("lap", [TYPE])
        + f"@keyframes b1{{0%{{opacity:1}}{pct(2.9)}{{opacity:1}}{pct(3.2)}{{opacity:0}}{pct(LOOP - .3)}{{opacity:0}}100%{{opacity:1}}}}"
        f".b1{{animation:b1 {LOOP}s linear infinite}}"
        + faded("b2", 3.2, GREET[1]) + faded("b3", *TYPE) + faded("b4", *CHEER)
        + "".join(c for _, c in says)
        + BOT_LIFE)
    ground = f'<line x1="48" y1="{FLOOR}" x2="952" y2="{FLOOR}" stroke="{LINE}" stroke-width="2" stroke-dasharray="6 6"/>'
    svg = (ground + "".join(b for b, _ in says)
           + f'<g class="go" transform="translate({X_GREET} {top})" shape-rendering="crispEdges">'
             f'<g class="hop">{figure}</g></g>')
    return css, svg


def goodbye():
    """The same bot at the bottom of the page, waving goodbye."""
    W, H, x, top = 1000, 140, 300, 28
    body, legs, _, _, _, waving, _, _ = bot_parts()
    bye, _ = bubble("s1", x + 124, "byeee! come back soon :)", "left", 1, y=top + 12)
    psst, _ = bubble("s2", x + 124, "psst, say hii to my human", "left", 1, y=top + 12)
    svg = (rect(0, 0, W, H, BG, 12)
           + line(48, top + 90, 952, top + 90, LINE, 2, 'stroke-dasharray="6 6"')
           + f'<g>{during(0, 5, 10)}{bye}</g><g opacity="0">{during(5, 10, 10)}{psst}</g>'
           + f'<g transform="translate({x} {top})" shape-rendering="crispEdges">{legs}<g class="bob">{body}{waving}</g></g>')
    save("bye.svg", W, H, svg, f"<style>{BOT_LIFE}</style>")


# ---------------------------------------------------------------- hero
def hero():
    W, H = 1000, 430
    bot_css, bot_svg = bot()
    nodes = [(700, 70), (790, 120), (880, 60), (940, 150), (850, 200), (740, 190), (660, 140), (800, 40), (920, 230)]
    edges = [(0, 1), (1, 2), (2, 3), (1, 4), (4, 3), (4, 5), (5, 6), (6, 0), (0, 7), (7, 2), (3, 8), (4, 8), (1, 5)]
    g = ""
    for a, b in edges:
        g += (f'<line x1="{nodes[a][0]}" y1="{nodes[a][1]}" x2="{nodes[b][0]}" y2="{nodes[b][1]}" '
              f'stroke="{BLUE}" stroke-opacity="0.22"/>')
    for i, (x, y) in enumerate(nodes):
        g += f'<circle cx="{x}" cy="{y}" r="4" fill="{BG}" stroke="{BLUE}" stroke-opacity="0.8"/>'
        g += (f'<circle cx="{x}" cy="{y}" r="4" fill="none" stroke="{BLUE}" stroke-opacity="0.6">'
              f'<animate attributeName="r" values="4;16;4" dur="{3 + i % 3}s" begin="{i * 0.4}s" repeatCount="indefinite"/>'
              f'<animate attributeName="stroke-opacity" values="0.6;0;0.6" dur="{3 + i % 3}s" begin="{i * 0.4}s" repeatCount="indefinite"/>'
              f'</circle>')
    stats = [("2×", "National hackathon\n1st prize"), ("4", "Peer-reviewed\npublications"),
             ("10", "Systems designed\nand shipped"), ("199", "Tests passing in\nGraphQL Sentinel")]
    s = ""
    for i, (n, l) in enumerate(stats):
        x = 48 + i * 170
        if i:
            s += f'<line x1="{x - 24}" y1="244" x2="{x - 24}" y2="288" stroke="{LINE}"/>'
        s += text(x, 268, n, 30, TXT, 700)
        for j, ln in enumerate(l.split("\n")):
            s += text(x + 7 + 17 * len(n), 258 + j * 16, ln, 11.5, MUTED)
    body = (
        '<rect x=".5" y=".5" width="999" height="429" rx="16" fill="url(#bg)" stroke="#30363d"/>'
        '<rect x=".5" y=".5" width="999" height="429" rx="16" fill="url(#dots)"/>'
        + g
        + text(48, 74, "SATYAM SHRIVASTAV  ·  AI & SECURITY ENGINEER", 12, BLUE, 600, mono=True, spacing=2.5)
        + text(48, 138, "hii, i am Satyam", 60, TXT, 700, extra='letter-spacing="-1.5"').replace(
            "Satyam<", f'<tspan fill="{BLUE}">Satyam</tspan><')
        + text(48, 178, "I build intelligent systems that perceive, reason, and prove they work.", 18, MUTED)
        + text(48, 204, "Edge AI  ·  Computer Vision  ·  Cybersecurity  ·  Robotics", 13, DIM, mono=True)
        + f'<line x1="48" y1="226" x2="620" y2="226" stroke="{LINE}"/>'
        + s + bot_svg)
    defs = (f'<style>{bot_css}</style><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0d1117"/>'
            f'<stop offset="1" stop-color="#14233a"/></linearGradient>'
            f'<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">'
            f'<circle cx="2" cy="2" r="1" fill="#ffffff" fill-opacity="0.05"/></pattern>')
    save("hero.svg", W, H, body, defs)


# ---------------------------------------------------------------- section headers
def section(slug, num, title, sub=""):
    W, H = 1000, 64
    # the dark background keeps the light title readable for visitors on GitHub's light theme
    body = (rect(0, 0, W, H, BG, 8)
            + text(8, 40, num, 14, BLUE, 600, mono=True)
            + f'<text x="42" y="40" font-size="25" fill="{TXT}" font-weight="700" letter-spacing="-0.4">{escape(title)}'
            + (f'<tspan dx="14" font-size="14" font-weight="400" letter-spacing="0" fill="{MUTED}">{escape(sub)}</tspan>' if sub else "")
            + '</text>'
            + line(8, 58, 992, 58, LINE, 1) + line(8, 58, 72, 58, BLUE, 2)
            + f'<g opacity="0">{loop("opacity", [0, 1, 1, 0, 0], 7, [0, .06, .5, .62, 1])}'
            + f'<rect x="0" y="57" width="70" height="2" fill="url(#p)">{loop("x", [40, 922, 922], 7, [0, .62, 1])}</rect></g>')
    save(f"sec-{slug}.svg", W, H, body,
         f'<linearGradient id="p"><stop offset="0" stop-color="{BLUE}" stop-opacity="0"/>'
         f'<stop offset="1" stop-color="#a5d6ff"/></linearGradient>')


# ---------------------------------------------------------------- card scenes
# Each scene is a small looping illustration, 490 by 132, drawn in the card's colour.
SW, SH = 490, 132


def scene_voice(c):
    """A noisy voice goes through a shield and comes out calm."""
    rnd, out, mid = random.Random(7), "", 82
    for i in range(38):
        x = 24 + i * 11.7
        if 206 < x < 284:
            continue
        noisy = x < 245
        hs = [rnd.randint(8, 66) if noisy else rnd.randint(5, 18) for _ in range(5)]
        hs.append(hs[0])
        dur = round(rnd.uniform(1.3, 2.2) * (1 if noisy else 1.8), 2)
        out += rect(round(x, 1), mid - hs[0] / 2, 5, hs[0], c if noisy else GREEN, 2.5, extra='opacity=".85"',
                    inner=loop("height", hs, dur) + loop("y", [mid - h / 2 for h in hs], dur))
    shield = "M245 44 l30 11 v24 c0 20 -13 33 -30 41 c-17 -8 -30 -21 -30 -41 v-24 z"
    return (out + f'<path d="{shield}" fill="{c}" fill-opacity=".14" stroke="{c}" stroke-width="2"/>'
            f'<path d="{shield}" fill="none" stroke="{c}" stroke-width="2">{loop("stroke-width", [2, 12], 2.4)}{loop("stroke-opacity", [.5, 0], 2.4)}</path>'
            f'<path d="M233 81 l9 9 l16 -18" fill="none" stroke="{TXT}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>')


def scene_query(c):
    """A query fans out; the gate stops the flood and lets one request through."""
    out, kids, leaves = "", [(128, 54), (128, 84), (128, 114)], []
    for i, (kx, ky) in enumerate(kids):
        out += line(62, 84, kx, ky, c, 1.5, 'stroke-opacity=".45"')
        for k in range(3):
            leaf = (196, 48 + (i * 3 + k) * 9)
            leaves.append(leaf)
            out += line(kx, ky, *leaf, c, 1.2, 'stroke-opacity=".35"')
    out += "".join(dot(*q, 5, c) for q in kids) + dot(62, 84, 9, c) + "".join(dot(*q, 3, c) for q in leaves)
    for i, (lx, ly) in enumerate(leaves):
        good = i == 4
        dur = 2.8
        end = 392 if good else 262
        out += (f'<circle cy="{ly}" r="3.5" fill="{GREEN if good else RED}" opacity="0">'
                + loop("cx", [lx, end, end], dur, [0, .7 if good else .4, 1], begin=round(i * .23, 2))
                + loop("opacity", [0, 1, 1, 0, 0], dur, [0, .05, .66 if good else .36, .74 if good else .46, 1], begin=round(i * .23, 2)) + '</circle>')
    out += rect(268, 42, 7, 82, c, 3.5) + rect(268, 42, 7, 82, c, 3.5, inner=loop("opacity", [.6, 0, .6], 1.4), stroke=c, extra='stroke-width="6"')
    for i in range(3):
        out += (rect(400, 50 + i * 23, 62, 18, BG, 4, LINE) + line(422, 59 + i * 23, 454, 59 + i * 23, LINE, 2)
                + dot(411, 59 + i * 23, 3, GREEN, loop("opacity", [1, .3, 1], 1.6 + i * .3)))
    return out


def scene_traffic(c):
    """Network traffic scrolls by; the odd spike is flagged."""
    rnd, step = random.Random(3), 14
    n = SW // step
    ys = [96 + rnd.randint(-9, 9) for _ in range(n)]
    at = 21
    ys[at - 1], ys[at], ys[at + 1] = 92, 48, 94
    pts = [(i * step, ys[i % n]) for i in range(2 * n + 1)]
    path = " ".join(f"{x},{y}" for x, y in pts)
    marks = "".join(
        dot(x, y, 4.5, RED) + dot(x, y, 5, "none", loop("r", [5, 17], 1.3) + loop("stroke-opacity", [.9, 0], 1.3), f'stroke="{RED}" stroke-width="2"')
        for x, y in pts if y == 48)
    grid = "".join(line(0, y, SW, y, LINE, 1, 'stroke-opacity=".5"') for y in (58, 80, 102, 124))
    return (grid + f'<g>{turn("translate", ["0 0", f"-{n * step} 0"], 14)}'
            f'<polygon points="0,132 {path} {pts[-1][0]},132" fill="{c}" fill-opacity=".12"/>'
            f'<polyline points="{path}" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round"/>{marks}</g>')


def scene_arm(c):
    """A two-joint arm moves a cube. The joint angles come from inverse kinematics."""
    bx, by, l1, l2 = 170, 92, 85, 78
    a, b, up = (246, 104), (322, 104), 66
    way = [(0, (284, 56)), (.12, (a[0], up)), (.22, a), (.28, a), (.38, (a[0], up)), (.52, (b[0], up)), (.62, b),
           (.68, b), (.78, (b[0], up)), (1, (284, 56))]
    a1s, a2s, cubes, ts = [], [], [], []
    for i in range(61):
        t = i / 60
        (t0, p0), (t1, p1) = next((u, v) for u, v in zip(way, way[1:]) if u[0] <= t <= v[0])
        f = (t - t0) / (t1 - t0)
        x, y = p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f
        d = math.hypot(x - bx, y - by)
        th = math.atan2(y - by, x - bx) - math.acos((l1 ** 2 + d ** 2 - l2 ** 2) / (2 * l1 * d))
        ex, ey = bx + l1 * math.cos(th), by + l1 * math.sin(th)
        a1s.append(f"{math.degrees(th):.1f} {bx} {by}")
        a2s.append(f"{math.degrees(math.atan2(y - ey, x - ex) - th):.1f} {bx + l1} {by}")
        cubes.append(f"{x:.1f} {y:.1f}" if .25 <= t <= .65 else (f"{a[0]} {a[1]}" if t < .25 else f"{b[0]} {b[1]}"))
        ts.append(t)
    dur = 7
    return (line(60, 118, 430, 118, LINE, 2)
            + rect(a[0] - 22, 120, 44, 3, DIM, 1.5) + rect(b[0] - 22, 120, 44, 3, GREEN, 1.5)
            + f'<g><g>{loop("opacity", [0, 1, 1, 0, 0], dur, [0, .08, .9, .97, 1])}<g>{turn("translate", cubes, dur, ts)}{rect(-9, -4, 18, 18, c, 3)}</g></g></g>'
            + rect(bx - 20, by + 6, 40, 20, "#484f58", 4)
            + f'<g>{turn("rotate", a1s, dur, ts)}{line(bx, by, bx + l1, by, TXT, 10, "stroke-linecap=\"round\"")}'
            + f'<g>{turn("rotate", a2s, dur, ts)}{line(bx + l1, by, bx + l1 + l2 - 6, by, "#c9d1d9", 8, "stroke-linecap=\"round\"")}'
            + dot(bx + l1 + l2 - 4, by, 5, c) + '</g>' + dot(bx + l1, by, 7, c) + '</g>' + dot(bx, by, 9, c)
            + f'<g opacity="0">{during(4.9, 6.6, dur)}{dot(372, 74, 15, GREEN, "", "fill-opacity=\".18\"")}'
            + f'<path d="M365 74 l5 6 l10 -12" fill="none" stroke="{GREEN}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></g>')


def scene_chain(c):
    """A picture is scanned, then its record is linked block by block."""
    x, y, w, h = 36, 44, 104, 76
    out = (f'<clipPath id="pic"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/></clipPath>'
           f'<g clip-path="url(#pic)">{rect(x, y, w, h, "#13263a")}{dot(114, 62, 8, AMBER)}'
           f'<path d="M36 120 L70 78 L92 102 L108 86 L140 120 Z" fill="#2b5d4a"/><path d="M36 120 L70 78 L82 91 L58 120 Z" fill="#357a5e"/>'
           f'<rect x="{x}" y="{y}" width="{w}" height="3" fill="{c}">{loop("y", [y, y + h, y], 3.6)}</rect></g>'
           + rect(x, y, w, h, "none", 6, c, extra='stroke-width="1.5"'))
    for i, tag in enumerate(["9f2c", "a81e", "07bd"]):
        bx = 184 + i * 100
        out += (line(bx - 36 + (0 if i else -4), 82, bx, 82, c, 2, 'stroke-dasharray="5 4"').replace("/>", f'>{loop("stroke-dashoffset", [18, 0], 1.2)}</line>')
                + rect(bx, 58, 64, 48, BG, 8, LINE)
                + rect(bx, 58, 64, 48, c, 8, c, loop("opacity", [0, 0, 1, 1, 0], 6, [0, .12 + i * .2, .18 + i * .2, .92, 1]), 'fill-opacity=".16" stroke-width="2" opacity="0"')
                + text(bx + 32, 87, tag, 15, TXT, 600, mono=True, anchor="middle"))
    return out


def person(x, y, dur, t0, t1, color=TXT):
    """A stick figure standing on (x, y) that falls between seconds t0 and t1."""
    limbs = [(0, -56, 0, -28), (0, -28, -9, 0), (0, -28, 9, 0), (0, -48, -13, -34), (0, -48, 13, -34)]
    times = [0, t0 / dur, t1 / dur, .97, 1]
    return (f'<g transform="translate({x} {y})"><g>'
            + turn("translate", ["0 0", "0 0", "-6 -14", "-6 -14", "0 0"], dur, times) + "<g>"
            + turn("rotate", ["0 0 0", "0 0 0", "86 0 0", "86 0 0", "0 0 0"], dur, times)
            + dot(0, -65, 9, color) + "".join(line(*l, color, 5, 'stroke-linecap="round"') for l in limbs) + "</g></g></g>")


def scene_player(c):
    """The demo: a recording plays, and the alarm band appears at the fall."""
    dur, x, w = 8, 105, 280
    return (rect(x, 38, w, 88, BG, 8, LINE) + rect(x + 1, 39, w - 2, 14, "#21262d", 7)
            + "".join(dot(x + 12 + i * 10, 46, 2.6, k) for i, k in enumerate((RED, AMBER, GREEN)))
            + f'<g transform="translate(245 104) scale(.62)">{person(-30, 0, dur, 3.4, 4)}</g>'
            + line(x + 14, 106, x + w - 14, 106, LINE, 1.5)
            + f'<g opacity="0">{during(4.8, 7.7, dur)}{rect(x + 1, 53, w - 2, 15, RED, extra="fill-opacity=\".9\"")}'
            + text(245, 64.5, "somebody fell", 11, "#fff", 700, anchor="middle") + "</g>"
            + rect(x + 14, 114, w - 28, 4, LINE, 2)
            + rect(x + 14, 114, 0, 4, c, 2, inner=loop("width", [0, w - 28], dur))
            + dot(x + 14 + (w - 28) * 3.7 / 8, 116, 4, RED)
            + dot(x + 14, 116, 5.5, TXT, loop("cx", [x + 14, x + w - 14], dur)))


def scene_terminal(c):
    """The command is typed, three steps pass, and the verdict appears."""
    dur, cmd = 7, "uvx worksthere"
    n = len(cmd)
    x, tw = 84, n * 9
    typed = [i * 9 for i in range(n + 1)]
    times = [.05 + .25 * i / n for i in range(n + 1)]
    out = (rect(48, 38, 394, 88, BG, 8, LINE) + rect(49, 39, 392, 14, "#21262d", 7)
           + "".join(dot(60 + i * 10, 46, 2.6, k) for i, k in enumerate((RED, AMBER, GREEN)))
           + text(66, 76, "$", 15, c, 700, mono=True) + text(x, 76, cmd, 15, TXT, 500, mono=True, extra=f'textLength="{tw}"')
           + f'<g>{turn("translate", ["0 0"] + [f"{v} 0" for v in typed], dur, [0] + times, "discrete")}'
           + rect(x, 62, tw + 12, 19, BG) + rect(x + 1, 63, 8, 16, c, inner=loop("opacity", [1, 0], 1, [0, .5], "discrete")) + "</g>")
    for i, step in enumerate(["install", "build", "test"]):
        sx = 66 + i * 86
        out += (f'<g opacity="0">{during(2.6 + i * .7, dur, dur)}'
                f'<path d="M{sx} 104 l4 5 l8 -10" fill="none" stroke="{c}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
                + text(sx + 18, 109, step, 13.5, MUTED, mono=True) + "</g>")
    return (out + f'<g opacity="0">{during(4.8, dur, dur)}{rect(338, 90, 88, 27, c, 6)}'
            + text(382, 109, "WORKS", 15, BG, 700, mono=True, anchor="middle") + "</g>")


def scene_kanban(c):
    """A task card travels across the board."""
    out, dur = "", 8
    for i, (color, cards) in enumerate([(DIM, 2), (AMBER, 1), (GREEN, 2)]):
        x = 52 + i * 134
        out += rect(x, 40, 118, 88, BG, 8, LINE) + rect(x + 10, 49, 40, 5, color, 2.5)
        for k in range(cards):
            y = 82 + k * 21 if i != 1 else 103
            out += rect(x + 9, y, 100, 17, CARD, 4, LINE) + rect(x + 16, y + 7, 46 + 14 * k, 3, DIM, 1.5)
    stops = [61, 61, 195, 195, 329, 329]
    out += (f'<g>{turn("translate", [f"{v} 60" for v in stops], dur, [0, .2, .32, .55, .67, 1])}'
            f'<g>{loop("opacity", [0, 1, 1, 0], dur, [0, .06, .93, 1])}'
            + rect(0, 0, 100, 18, c, 4) + rect(7, 8, 52, 3, "#fff", 1.5) + dot(89, 9, 4, "#fff") + "</g></g>")
    return out


def scene_shap(c):
    """Feature contributions push a prediction up or down."""
    out = line(245, 40, 245, 126, DIM, 1.5, 'stroke-dasharray="3 3"')
    for i, w in enumerate([150, -112, 86, -58, 34]):
        y, a = 43 + i * 17, abs(w)
        t = [0, .12 + i * .05, .85, 1]
        grow = loop("width", [0, a, a, 0], 6, t)
        if w < 0:
            grow += loop("x", [245, 245 - a, 245 - a, 245], 6, t)
        out += rect(245 if w > 0 else 245 - a, y, a, 11, c if w > 0 else RED, 3, inner=grow)
        out += rect(24 if w > 0 else 410, y + 4, 56 - i * 6, 3, LINE, 1.5)
    return out


def scene_city(c):
    """The ruined city of the portfolio at dusk: a giant wakes, two people carry a lamp."""
    rnd = random.Random(12)

    def skyline(seed, lo, hi, fill):
        r, x, d = random.Random(seed), 0, "M0 132"
        while x < SW:
            w, top = r.randint(18, 40), 132 - r.randint(lo, hi)
            d += f" L{x} {top} L{x + w * .6:.0f} {top - r.randint(0, 7)} L{x + w} {top + r.randint(0, 6)}"
            x += w
        return f'<path d="{d} L{SW} 132 Z" fill="{fill}"/>'

    giant = "M318 132 V84 h10 V66 h9 V54 h30 v12 h9 v18 h10 v48 h-13 v-24 h-42 v24 z"
    eyes = "".join(rect(x, 60, 7, 4, RED, inner=loop("opacity", [1, 1, .15, 1], 4, [0, .8, .9, 1])) for x in (341, 356))
    embers = ""
    for i in range(12):
        x, dur = rnd.randint(20, 470), round(rnd.uniform(4, 8), 1)
        embers += (f'<circle cx="{x}" cy="130" r="1.6" fill="#ffc46b" opacity="0">{loop("cy", [128, rnd.randint(36, 60)], dur, begin=round(i * .6, 1))}'
                   f'{loop("opacity", [0, .9, 0], dur, begin=round(i * .6, 1))}{loop("cx", [x, x + rnd.randint(-24, 24)], dur, begin=round(i * .6, 1))}</circle>')
    folk = "".join(dot(x, 113, 3, "#05080d") + rect(x - 2.5, 116, 5, 12, "#05080d", 2) for x in (150, 163))
    lamp = dot(172, 119, 15, "#ffc46b", loop("opacity", [.35, .2, .35], 2.2), 'opacity=".3"') + dot(172, 119, 2.6, "#ffe2ad")
    return (f'<linearGradient id="dusk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#151b2b"/>'
            f'<stop offset=".6" stop-color="#5b3424"/><stop offset="1" stop-color="{c}"/></linearGradient>'
            + rect(0, 0, SW, SH, "url(#dusk)") + dot(236, 92, 30, "#ffb454", extra='opacity=".85"')
            + skyline(4, 26, 62, "#33262a") + f'<path d="{giant}" fill="#1c1a22"/>' + eyes
            + skyline(9, 8, 30, "#10131b") + rect(0, 126, SW, 6, "#0a0d13") + lamp + folk + embers)


def camera_view(x, y):
    """Oculyx's own scene: somebody falls, the box changes, a second look, the alarm."""
    w, h, dur, floor = 250, 192, 9, 158
    states = [(0, 3.4, BLUE, "person"), (3.4, 5.2, AMBER, "possible fall"),
              (5.2, 6.8, PURPLE, "second look"), (6.8, dur, RED, "alarm raised")]
    out = (f'<g transform="translate({x} {y})">' + rect(0, 0, w, h, "#0a0f16", 12, LINE)
           + rect(12, 34, 58, 48, "#101a28", 4, "#1f2b3d") + line(41, 34, 41, 82, "#1f2b3d")
           + line(1, floor, w - 1, floor, "#26364d", 2)
           + rect(172, 122, 66, 13, "#1c2a3f", 3) + rect(176, 135, 5, 23, "#1c2a3f") + rect(229, 135, 5, 23, "#1c2a3f")
           + person(74, floor - 2, dur, 3, 3.6))
    t = [0, 3 / dur, 3.6 / dur, .97, 1]
    for a, b, color, label in states:
        chip = len(label) * 7.4 + 16
        box = (loop("x", [50, 50, 64, 64, 50], dur, t) + loop("y", [76, 76, 124, 124, 76], dur, t)
               + loop("width", [48, 48, 92, 92, 48], dur, t) + loop("height", [84, 84, 36, 36, 84], dur, t))
        out += (f'<g opacity="{int(a == 0)}">{during(a, b, dur)}'
                + rect(50, 76, 48, 84, color, 4, color, box, 'fill-opacity=".08" stroke-width="2"')
                + rect(w - chip - 10, 10, chip, 22, color, 5)
                + text(w - 10 - chip / 2, 25.5, label, 12, BG, 700, mono=True, anchor="middle") + "</g>")
    return (out + dot(18, 20, 4, RED, loop("opacity", [1, .2, 1], 1.6)) + text(29, 24.5, "LIVE VIEW", 10.5, MUTED, 600, mono=True, spacing=1)
            + text(w / 2, 180, "illustration", 10.5, DIM, anchor="middle") + "</g>")


ICONS = [
    (["..XXXXXXX..", "XXXoXXXXXXX", "X.XoXXXXX.X", "X.XoXXXXX.X", ".XXXXXXXXX.", "...XXXXX...",
      "....XXX....", ".....X.....", "....XXX....", "...YYYYY..."], {"X": "#e3b341", "o": "#fff3c4", "Y": "#8b6a1f"}),
    ([".WWWWWWW...", ".WWWWWWWW..", ".WWBBBBWWW.", ".WWWWWWWWW.", ".WWBBBBBWW.", ".WWWWWWWWW.",
      ".WWBBBBBWW.", ".WWWWWWWWW.", ".WWBBBWWWW.", ".WWWWWWWWW."], {"W": "#e6edf3", "B": PURPLE}),
    ([".BB.....BB.", "..BB...BB..", "...BB.BB...", "....GGG....", "...GGGGG...", "..GGGYGGG..",
      "..GGYYYGG..", "..GGGYGGG..", "...GGGGG...", "....GGG...."], {"B": BLUE, "G": GREEN, "Y": "#d2ffd9"}),
]


# ---------------------------------------------------------------- project cards
def card(slug, cat, color, title, desc, tags, metric, scene):
    W, H = 490, 326
    body = (f'<clipPath id="top"><path d="M1 13 a12 12 0 0 1 12 -12 h464 a12 12 0 0 1 12 12 v119 h-488 z"/></clipPath>'
            + rect(.5, .5, 489, 325, CARD, 12, LINE)
            + f'<g clip-path="url(#top)">{rect(0, 0, SW, SH, BG)}{rect(0, 0, SW, SH, "url(#dots)")}{rect(0, 0, SW, SH, "url(#glow)")}'
            + scene(color) + '</g>'
            + line(1, SH, 489, SH, LINE, 1)
            + rect(14, 10, len(cat) * 8.1 + 32, 22, BG, 11, extra='fill-opacity=".82"')
            + dot(27, 21, 3.5, color) + text(37, 25, cat, 11, color, 600, mono=True, spacing=1.5)
            + text(466, 27, "↗", 17, MUTED, anchor="end")
            + text(24, 166, title, 23, TXT, 700, extra='letter-spacing="-0.3"')
            + wrapped(24, 192, desc, 64, 14.5, "#9da7b3", 21)
            + text(24, 268, metric, 13, color, 600, mono=True)
            + pills(24, 286, tags))
    defs = (f'<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#fff" fill-opacity=".05"/></pattern>'
            f'<radialGradient id="glow" cx=".5" cy="1" r=".8"><stop offset="0" stop-color="{color}" stop-opacity=".16"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>')
    save(f"card-{slug}.svg", W, H, body, defs)


def now(slug, color, label, title, desc):
    """A small link card for the About section."""
    W, H = 326, 128
    body = (rect(.5, .5, 325, 127, CARD, 12, LINE) + rect(20, 0, 60, 3, color, 1.5)
            + dot(26, 30, 4, color) + dot(26, 30, 4, "none", loop("r", [4, 11], 2) + loop("stroke-opacity", [.8, 0], 2), f'stroke="{color}"')
            + text(42, 34.5, label, 12, color, 600, mono=True, spacing=1.2) + text(306, 35, "↗", 16, MUTED, anchor="end")
            + text(20, 68, title, 23, TXT, 700, extra='letter-spacing="-0.3"')
            + wrapped(20, 92, desc, 41, 14.5, "#9da7b3", 20))
    save(f"now-{slug}.svg", W, H, body)


# ---------------------------------------------------------------- Oculyx flagship
def oculyx():
    W, H = 1000, 362
    stages = [("CAMERA", "Webcam · network · video", BLUE), ("NOTICE", "RF-DETR Nano · fall rule", BLUE),
              ("LOOK TWICE", "Qwen3-VL-2B in 4 bits", PURPLE), ("ALERT", "Dashboard · phone", GREEN)]
    s = ""
    for i, (a, b, c) in enumerate(stages):
        x = 40 + i * 240
        s += (f'<rect x="{x}" y="258" width="200" height="64" rx="10" fill="{BG}" stroke="{LINE}"/>'
              f'<rect x="{x}" y="258" width="200" height="3" rx="1.5" fill="{c}"/>'
              + text(x + 16, 286, a, 11, c, 600, mono=True, spacing=1.5)
              + text(x + 16, 306, b, 12.5, MUTED))
        if i < 3:
            ax = x + 208
            s += (f'<line x1="{ax}" y1="290" x2="{ax + 24}" y2="290" stroke="{BLUE}" stroke-width="1.5" '
                  f'stroke-dasharray="4 4"><animate attributeName="stroke-dashoffset" from="16" to="0" '
                  f'dur="1.2s" repeatCount="indefinite"/></line>'
                  f'<path d="M{ax + 24} 285 l7 5 l-7 5" fill="none" stroke="{BLUE}" stroke-width="1.5"/>')
    body = (f'<rect x=".5" y=".5" width="999" height="361" rx="16" fill="url(#g)" stroke="{LINE}"/>'
            + text(40, 54, "FLAGSHIP BUILD  ·  IN ACTIVE DEVELOPMENT", 11.5, BLUE, 600, mono=True, spacing=2)
            + text(40, 104, "Oculyx", 46, TXT, 700, extra='letter-spacing="-1"')
            + text(40, 134, "A private fall monitor that runs on your own computer", 17, MUTED)
            + wrapped(40, 164, "Notices when somebody seems to fall, takes a second look with a vision-language model, then raises "
                      "the alarm. No cloud, no telemetry, no face recognition. Tested only on recorded, acted clips so "
                      "far, not yet on a live webcam or in a real home.", 98, 14, MUTED, 22)
            + text(40, 238, "Hardest test: 123 of 266 falls found (46%)  ·  false alarm in 18 of 950 other clips (2%)", 12.5, BLUE, 600, mono=True)
            + camera_view(712, 40) + s)
    defs = ('<linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0d1117"/>'
            '<stop offset="1" stop-color="#152238"/></linearGradient>')
    save("oculyx.svg", W, H, body, defs)


# ---------------------------------------------------------------- achievements
def achievements():
    W, H = 1000, 250
    panels = [
        (BLUE, "HACKATHONS", "2×", "National 1st prize", ["CIH '26", "Ikigai '26"],
         "Also: ISRO, Vicodathon, ET AI, StudAI, InnovaHack"),
        (PURPLE, "RESEARCH", "4", "Peer-reviewed papers", ["NASA journal", "GraphQL AI security"],
         "Also: MediSmart, Finance OCR"),
        (GREEN, "CERTIFICATIONS", "2", "Completed certifications", ["AWS Cloud Technology Consultant", "Fintech Innovations Consultant"],
         "AWS and Fintech, both completed"),
    ]
    body = ""
    for i, (c, lab, big, cap, items, more) in enumerate(panels):
        x = i * 340
        body += (f'<rect x="{x + .5}" y=".5" width="319" height="249" rx="12" fill="{CARD}" stroke="{LINE}"/>'
                 f'<rect x="{x + 1}" y="24" width="3" height="22" rx="1.5" fill="{c}"/>'
                 + text(x + 26, 40, lab, 11, c, 600, mono=True, spacing=2)
                 + text(x + 24, 106, big, 54, TXT, 700, extra='letter-spacing="-2"')
                 + text(x + 24 + len(big) * 33 + 14, 100, cap, 13, MUTED)
                 + f'<line x1="{x + 24}" y1="130" x2="{x + 296}" y2="130" stroke="{LINE}"/>'
                 + f'<g>{turn("translate", ["0 0", "0 -5", "0 0"], 3 + i * .4)}'
                 + sprite(*ICONS[i], x + 248, 30, 4) + '</g>')
        for j, it in enumerate(items):
            body += (f'<circle cx="{x + 30}" cy="{157 + j * 26 - 4}" r="3" fill="{c}"/>'
                     + text(x + 44, 157 + j * 26, it, 14, TXT, 500))
        body += text(x + 24, 226, more, 11.5, DIM)
    save("achievements.svg", W, H, body)


def main():
    hero()
    goodbye()
    for slug, num, title, sub in [
        ("about", "01", "About", ""),
        ("work", "02", "Selected Work", "systems with evidence behind them"),
        ("opensource", "03", "Open Source", "fixes merged into projects other people use"),
        ("achievements", "04", "Achievements", ""),
        ("stack", "05", "Tech Stack", ""),
        ("glance", "06", "GitHub at a Glance", ""),
        ("snake", "07", "Contribution Activity", "the snake is hungry"),
        ("breakdown", "08", "Detailed Profile Breakdown", ""),
        ("trophies", "09", "Trophies", ""),
        ("quote", "10", "Dev Quote of the Day", ""),
        ("connect", "11", "Connect With Me", "say hii back"),
    ]:
        section(slug, num, title, sub)
    now("building", BLUE, "BUILDING NOW", "Oculyx", "A private fall monitor that runs on your own computer")
    now("shipped", GREEN, "JUST SHIPPED", "worksthere v1.0.0", "Does your project run on somebody else's computer?")
    now("portfolio", AMBER, "PORTFOLIO", "After the Fall", "A hand-drawn film that you can scroll through")
    oculyx()
    card("callshield", "SECURITY · MULTIMODAL", PURPLE, "CallShield",
         "Real-time defense against fake voices and phone scams. Fuses voice, speaker and language signals into "
         "a risk summary you can read.", ["LangGraph", "PyTorch", "Android"],
         "Android + Windows + web clients", scene_voice)
    card("graphql", "SECURITY · API", PURPLE, "GraphQL Sentinel",
         "A security gateway that limits query complexity, enforces policy and explains why a request was "
         "blocked. Backed by a published paper.", ["FastAPI", "React", "Docker"],
         "434 B fragment bomb → 16,403 fields, blocked", scene_query)
    card("nids", "SECURITY · ML", PURPLE, "Hybrid AI NIDS",
         "Network intrusion detection from four fused models, with drift monitoring and a SOC dashboard, "
         "measured on CICIDS2017.", ["FastAPI", "React", "CICIDS2017"],
         "F1 0.9988 · FPR 0.0001 · 0.23 ms/flow", scene_traffic)
    card("robot", "ROBOTICS · AGENTS", AMBER, "Language-to-Action Robot Agent",
         "A local LLM plans a task for a 6-DOF arm in MuJoCo. A verifier checks the real outcome and retries "
         "from the measured error.", ["MuJoCo", "Local LLM", "IK control"],
         "Plan → execute → verify → retry", scene_arm)
    card("face", "PROVENANCE · WEB3", GREEN, "FaceProof",
         "Evidence-first image provenance: local analysis and reverse-image search feed a hashed record in a "
         "Solidity registry. Not an identity system.", ["Solidity", "OpenCV", "FastAPI"],
         "Embeddings stay off-chain", scene_chain)
    card("oculyx", "OCULYX · LIVE DEMO", BLUE, "Try Oculyx in the browser",
         "The real dashboard, playing a recording. The vision model silenced 73 of the rule's 91 false alarms, "
         "and 13 of 136 real falls with them.", ["React", "TypeScript", "FastAPI"],
         "About 4 s from fall to alert · RTX 4050 laptop", scene_player)
    card("worksthere", "DEV TOOLING · TRUST", GREEN, "worksthere",
         "Does your project work on somebody else's computer? One command tries it in an empty container and "
         "names what is missing.", ["Python", "Docker", "PyPI"],
         "100-project study: 41 of 41 WORKS verdicts right", scene_terminal)
    card("taskorbit", "PRODUCT · FULL-STACK", BLUE, "TaskOrbit",
         "Role-aware delivery workspace: kanban with submission and revision cycles, deadline conflict "
         "detection and versioned deliverables.", ["React", "TypeScript", "Firebase"],
         "4 roles · versioned deliverables", scene_kanban)
    card("student", "ML · EXPLAINABLE", GREEN, "Student Performance Intelligence",
         "Explainable academic risk prediction with TreeSHAP, DiCE counterfactuals and Fairlearn auditing.",
         ["scikit-learn", "SHAP", "Streamlit"],
         "Fairness-audited · model card", scene_shap)
    card("after-the-fall", "PORTFOLIO · INTERACTIVE", AMBER, "After the Fall",
         "My portfolio as a hand-drawn film you scroll through. The film, the ruined city and all ten project "
         "scenes are painted live.", ["Next.js", "Three.js", "GSAP"],
         "Drawn by code · no video file", scene_city)
    achievements()


if __name__ == "__main__":
    main()
