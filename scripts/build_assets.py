#!/usr/bin/env python3
"""Generate the README's design-system SVGs into assets/.

Run:  python scripts/build_assets.py
Palette follows GitHub dark: one blue accent, restrained secondary colours.
"""
import os
import textwrap
from xml.sax.saxutils import escape

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
os.makedirs(OUT, exist_ok=True)

BG, CARD, LINE = "#0d1117", "#161b22", "#30363d"
TXT, MUTED, DIM = "#e6edf3", "#8b949e", "#6e7681"
BLUE, GREEN, PURPLE, AMBER = "#58a6ff", "#3fb950", "#a371f7", "#d29922"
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


def bubble(cls, x, s, tail, visible=0, typed=None):
    """A speech bubble. tail is the side the bot is on; typed is a (start, end) in seconds."""
    tw = len(s) * 10
    w, h, y = tw + 36, 42, 330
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


def bot():
    """A pixel bot that greets, walks, types and cheers. Returns (css, svg).

    Without animation (reduced motion) it stands still, waves and says hello.
    """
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

    walks = [(GREET[1], TYPE[0]), (TYPE[1], CHEER[0]), (CHEER[1], LOOP)]
    figure = (f'<g class="legs"><g>{legs_stand}</g></g>'
              f'<g class="walk" opacity="0"><g class="fa">{step_a}</g><g class="fb" opacity="0">{step_b}</g></g>'
              f'<g class="bob">{body}'
              f'<g class="down" opacity="0">{arms_down}</g>'
              f'<g class="wave">{px(2, 10, 2, 3, shade)}<g class="fa">{wave_a}</g><g class="fb" opacity="0">{wave_b}</g></g>'
              f'<g class="up" opacity="0">{arms_up}</g></g>'
              f'<g class="lap" opacity="0">{laptop}'
              f'<g class="ka">{px(2, 13, 2, 1, shade)}</g><g class="kb">{px(12, 13, 2, 1, shade)}</g></g>')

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
        + "@keyframes on{0%{opacity:1}50%,100%{opacity:0}}@keyframes off{0%{opacity:0}50%,100%{opacity:1}}"
        ".fa{animation:on .44s step-end infinite}.fb{animation:off .44s step-end infinite}"
        ".caret{animation:on 1s step-end infinite}.lamp{animation:on 1.6s step-end infinite}"
        "@keyframes blink{0%{opacity:1}94%,100%{opacity:0}}@keyframes blinked{0%{opacity:0}94%,100%{opacity:1}}"
        ".open{animation:blink 3.4s step-end infinite}.shut{animation:blinked 3.4s step-end infinite}"
        "@keyframes bob{0%{transform:translateY(0)}50%,100%{transform:translateY(2px)}}.bob{animation:bob .88s step-end infinite}"
        "@keyframes key{0%{transform:translateY(0)}50%,100%{transform:translateY(-5px)}}"
        ".ka{animation:key .26s step-end infinite}.kb{animation:key .34s step-end infinite}"
        "@keyframes beat{0%,100%{opacity:1}50%{opacity:.35}}.heart{animation:beat 1.2s ease-in-out infinite}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    ground = f'<line x1="48" y1="{FLOOR}" x2="952" y2="{FLOOR}" stroke="{LINE}" stroke-width="2" stroke-dasharray="6 6"/>'
    svg = (ground + "".join(b for b, _ in says)
           + f'<g class="go" transform="translate({X_GREET} {top})" shape-rendering="crispEdges">'
             f'<g class="hop">{figure}</g></g>')
    return css, svg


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
    tw = len(title) * 13.5
    body = (text(0, 40, num, 13, BLUE, 600, mono=True)
            + text(34, 40, title, 24, TXT, 700, extra='letter-spacing="-0.4"')
            + (text(34 + tw + 18, 39, sub, 13, DIM) if sub else "")
            + f'<line x1="0" y1="58" x2="1000" y2="58" stroke="{LINE}"/>'
            + f'<line x1="0" y1="58" x2="64" y2="58" stroke="{BLUE}" stroke-width="2"/>')
    save(f"sec-{slug}.svg", W, H, body)


# ---------------------------------------------------------------- project cards
def card(slug, cat, color, title, desc, tags, metric=""):
    W, H = 490, 238
    body = (f'<rect x=".5" y=".5" width="489" height="237" rx="12" fill="{CARD}" stroke="{LINE}"/>'
            f'<rect x="1" y="24" width="3" height="22" rx="1.5" fill="{color}"/>'
            + f'<circle cx="26" cy="35" r="4" fill="{color}"/>'
            + text(38, 39, cat, 11, color, 600, mono=True, spacing=1.5)
            + text(466, 39, "↗", 16, DIM, anchor="end")
            + text(24, 76, title, 21, TXT, 700, extra='letter-spacing="-0.3"')
            + wrapped(24, 104, desc, 66)
            + f'<line x1="24" y1="156" x2="466" y2="156" stroke="{LINE}"/>'
            + text(24, 180, metric, 12.5, color, 600, mono=True)
            + pills(24, 198, tags))
    save(f"card-{slug}.svg", W, H, body)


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
                      "far, not yet on a live webcam or in a real home.", 105, 14, MUTED, 22)
            + text(40, 238, "Hardest test: 123 of 266 falls found (46%)  ·  false alarm in 18 of 950 other clips (2%)", 12.5, BLUE, 600, mono=True)
            + s)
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
                 + f'<line x1="{x + 24}" y1="130" x2="{x + 296}" y2="130" stroke="{LINE}"/>')
        for j, it in enumerate(items):
            body += (f'<circle cx="{x + 30}" cy="{157 + j * 26 - 4}" r="3" fill="{c}"/>'
                     + text(x + 44, 157 + j * 26, it, 14, TXT, 500))
        body += text(x + 24, 226, more, 11.5, DIM)
    save("achievements.svg", W, H, body)


def main():
    hero()
    for slug, num, title, sub in [
        ("about", "01", "About", ""),
        ("glance", "02", "GitHub at a Glance", ""),
        ("snake", "03", "Contribution Activity", "the snake is hungry"),
        ("breakdown", "04", "Detailed Profile Breakdown", ""),
        ("trophies", "05", "Trophies", ""),
        ("stack", "06", "Tech Stack", ""),
        ("work", "07", "Selected Work", "systems with evidence behind them"),
        ("achievements", "08", "Achievements", ""),
        ("quote", "09", "Dev Quote of the Day", ""),
        ("connect", "10", "Connect With Me", "say hii back"),
    ]:
        section(slug, num, title, sub)
    oculyx()
    card("callshield", "SECURITY  ·  MULTIMODAL", PURPLE, "CallShield",
         "Real-time voice authenticity and social-engineering defense. Fuses synthetic-voice, speaker and "
         "scam-language signals into an explainable risk summary.", ["LangGraph", "PyTorch", "Android"],
         "Android + Windows + web clients")
    card("graphql", "SECURITY  ·  API", PURPLE, "GraphQL Sentinel",
         "Runtime GraphQL security gateway with query-complexity controls and policy enforcement that explains "
         "why a request was blocked. Backed by a published paper.", ["FastAPI", "React", "Docker"],
         "434 B fragment bomb → 16,403 fields, blocked")
    card("nids", "SECURITY  ·  ML", PURPLE, "Hybrid AI NIDS",
         "Network intrusion detection from four fused models (RF, autoencoder, Isolation Forest, LSTM) with PSI "
         "drift monitoring and a SOC dashboard on CICIDS2017.", ["FastAPI", "React", "CICIDS2017"],
         "F1 0.9988  ·  FPR 0.0001  ·  0.23 ms/flow")
    card("robot", "ROBOTICS  ·  AGENTS", AMBER, "Language-to-Action Robot Agent",
         "A local LLM plans a 6-DOF arm task in MuJoCo, then a ground-truth verifier checks the real outcome and "
         "retries from measured error.", ["MuJoCo", "Local LLM", "IK control"],
         "Plan → execute → verify → retry")
    card("face", "PROVENANCE  ·  WEB3", GREEN, "FaceProof",
         "Evidence-first image provenance: local face analysis and reverse-image search feed a hashed record "
         "anchored by a Solidity registry. Not an identity system.", ["Solidity", "OpenCV", "FastAPI"],
         "Embeddings stay off-chain")
    card("worksthere", "DEV TOOLING  ·  TRUST", GREEN, "worksthere",
         "Does your project work on somebody else's computer? One command installs, builds and tests it in an "
         "empty container, then names what is missing.", ["Python", "Docker", "PyPI"],
         "100-project study: 41 of 41 WORKS verdicts right")
    card("taskorbit", "PRODUCT  ·  FULL-STACK", BLUE, "TaskOrbit",
         "Role-aware delivery workspace: kanban with submission and revision cycles, deadline conflict detection "
         "and versioned deliverables.", ["React", "TypeScript", "Firebase"],
         "4 roles  ·  versioned deliverables")
    card("student", "ML  ·  EXPLAINABLE", GREEN, "Student Performance Intelligence",
         "Explainable academic risk prediction with TreeSHAP, DiCE counterfactuals and Fairlearn auditing, "
         "backed by a model card and tests.", ["scikit-learn", "SHAP", "Streamlit"],
         "Fairness-audited  ·  model card")
    card("oculyx", "OCULYX  ·  LIVE DEMO", BLUE, "Try Oculyx in the browser",
         "The real dashboard, playing a recording in place of a camera. The vision model silenced 73 of the "
         "rule's 91 false alarms, and 13 of 136 real falls with them.", ["React", "TypeScript", "FastAPI"],
         "About 4 s from fall to alert  ·  RTX 4050 laptop")
    card("after-the-fall", "PORTFOLIO  ·  INTERACTIVE", AMBER, "After the Fall",
         "My portfolio, told as a hand-drawn film you scroll through. The film, the ruined city and all ten "
         "project scenes are painted live in the browser.", ["Next.js", "Three.js", "GSAP"],
         "Drawn by code  ·  no video file")
    achievements()


if __name__ == "__main__":
    main()
