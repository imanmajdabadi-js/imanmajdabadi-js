#!/usr/bin/env python3
"""Builds the GitHub profile README and its SVG panels.

Run from anywhere:  python scripts/build.py
If assets/profile.(jpg|jpeg|png|webp) exists it is embedded in the hero avatar.
"""
from __future__ import annotations

import base64
import math
import random
from pathlib import Path
from xml.sax.saxutils import escape as esc

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS = Path(__file__).resolve().parent / "fonts"
ASSETS.mkdir(exist_ok=True)

# ------------------------------------------------------------------ palette
BG0 = "#0a0a10"
CARD_A = "#111119"
CARD_B = "#0b0b11"
STROKE = "#252536"
PILL_BG = "#171722"
PILL_STROKE = "#2e2e42"
TEXT = "#f4f4fa"
MUTED = "#9c9db3"
DIM = "#6e6f85"
PURPLE = "#7c5cff"
PURPLE_L = "#a78bfa"
PURPLE_PALE = "#c4b5fd"
GREEN = "#7ee787"

DISPLAY = "'Space Grotesk','Segoe UI','Helvetica Neue',Arial,sans-serif"
BODY = "'Inter','Segoe UI','Helvetica Neue',Arial,sans-serif"
MONO = "'JetBrains Mono',ui-monospace,Consolas,'Courier New',monospace"


def _font_face(family: str, filename: str, weight: str) -> str:
    data = base64.b64encode((FONTS / filename).read_bytes()).decode("ascii")
    return (
        f"@font-face{{font-family:'{family}';font-style:normal;font-weight:{weight};"
        f"src:url(data:font/woff2;base64,{data}) format('woff2');}}"
    )


def font_css() -> str:
    return "".join(
        [
            _font_face("Inter", "inter.woff2", "100 900"),
            _font_face("JetBrains Mono", "jetbrains-mono.woff2", "100 800"),
            _font_face("Space Grotesk", "space-grotesk.woff2", "300 700"),
        ]
    )


def svg_open(w: int, h: int, extra_defs: str = "", extra_css: str = "") -> str:
    css = font_css() + extra_css
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none">
<defs>
<style>{css}</style>
<linearGradient id="card" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{CARD_A}"/><stop offset="1" stop-color="{CARD_B}"/></linearGradient>
<linearGradient id="purple" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#8b5cf6"/><stop offset="1" stop-color="#6d4aff"/></linearGradient>
<linearGradient id="purpleText" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#f5f3ff"/><stop offset="1" stop-color="#b79cff"/></linearGradient>
<radialGradient id="glow" cx="0.5" cy="0" r="0.75"><stop offset="0" stop-color="{PURPLE}" stop-opacity="0.28"/><stop offset="1" stop-color="{PURPLE}" stop-opacity="0"/></radialGradient>
<linearGradient id="ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#c4b5fd"/><stop offset="1" stop-color="#6d4aff"/></linearGradient>
<filter id="shadow" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="#000000" flood-opacity="0.45"/></filter>
{extra_defs}
</defs>
<rect width="{w}" height="{h}" fill="none"/>
'''


# ------------------------------------------------------------------ helpers
def card_rect(w: int, h: int, rx: int = 18) -> str:
    return (
        f'<rect x="6" y="6" width="{w - 12}" height="{h - 12}" rx="{rx}" '
        f'fill="url(#card)" stroke="{STROKE}" stroke-width="1"/>'
    )


def pill(x: float, y: float, w: float, h: float, label: str, active: bool = False, size: float = 10.5) -> str:
    if active:
        fill, stroke, color = "url(#purple)", "#a78bfa", "#ffffff"
    else:
        fill, stroke, color = PILL_BG, PILL_STROKE, "#c3c4d6"
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h / 2:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1"/>'
        f'<text x="{x + w / 2:.1f}" y="{y + h / 2 + size * 0.36:.1f}" text-anchor="middle" font-family="{BODY}" font-size="{size}" font-weight="500" fill="{color}">{esc(label)}</text>'
    )


def text_width(s: str, size: float, factor: float = 0.58) -> float:
    return len(s) * size * factor


def pill_row(cx: float, y: float, labels: list[str], active: str | None = None, size: float = 10.5, h: float = 24, gap: float = 7) -> str:
    widths = [text_width(l, size) + 22 for l in labels]
    total = sum(widths) + gap * (len(labels) - 1)
    x = cx - total / 2
    out = []
    for label, w in zip(labels, widths):
        out.append(pill(x, y, w, h, label, active == label, size))
        x += w + gap
    return "".join(out)


_PHOTO_CACHE: bytes | None = None


def _photo_bytes() -> bytes | None:
    """Square, compressed JPEG for the hero avatar. Uses PIL when available."""
    global _PHOTO_CACHE
    if _PHOTO_CACHE is not None:
        return _PHOTO_CACHE
    candidates: list[Path] = []
    for folder in (ASSETS / "images", ASSETS):
        if folder.exists():
            for ext in ("jpg", "jpeg", "png", "webp"):
                candidates += sorted(folder.glob(f"profile.{ext}"))
    if not any(candidates):
        imgs = []
        for folder in (ASSETS / "images", ASSETS):
            if folder.exists():
                imgs += [p for p in sorted(folder.iterdir()) if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") and p.name not in ("profile.jpg",)]
        candidates = imgs
    if not candidates:
        return None
    src = candidates[0]
    raw = src.read_bytes()
    try:
        from io import BytesIO

        from PIL import Image

        im = Image.open(BytesIO(raw)).convert("RGB")
        w, h = im.size
        side = min(w, h)
        left = (w - side) // 2
        top = int((h - side) * 0.28)
        im = im.crop((left, top, left + side, top + side)).resize((280, 280), Image.LANCZOS)
        buf = BytesIO()
        im.save(buf, format="JPEG", quality=86, optimize=True)
        raw = buf.getvalue()
    except Exception as exc:  # PIL missing or decode issue -> embed original
        print(f"avatar: using original {src.name} ({exc})")
    _PHOTO_CACHE = raw
    return raw


def avatar(x: float, y: float, r: float) -> str:
    """Circular profile photo if a photo exists in assets, otherwise an IF monogram."""
    raw = _photo_bytes()
    cid = f"av{int(x)}{int(y)}"
    if raw is not None:
        b64 = base64.b64encode(raw).decode("ascii")
        return (
            f'<clipPath id="{cid}"><circle cx="{x}" cy="{y}" r="{r}"/></clipPath>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="#1b1631"/>'
            f'<image href="data:image/jpeg;base64,{b64}" x="{x - r}" y="{y - r}" width="{2 * r}" height="{2 * r}" '
            f'preserveAspectRatio="xMidYMid slice" clip-path="url(#{cid})"/>'
            f'<circle cx="{x}" cy="{y}" r="{r}" stroke="url(#ring)" stroke-width="2"/>'
        )
    return (
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="#1b1631"/>'
        f'<circle cx="{x}" cy="{y}" r="{r}" stroke="url(#ring)" stroke-width="2"/>'
        f'<text x="{x}" y="{y + r * 0.32:.1f}" text-anchor="middle" font-family="{DISPLAY}" font-size="{r * 0.82:.1f}" font-weight="700" fill="#e9e4ff">IF</text>'
    )


# ------------------------------------------------------------------ geometry art
def starfield(w: int, h: int, seed: int, count: int = 95, x0: int = 0, animated: bool = False) -> str:
    rnd = random.Random(seed)
    out = []
    for i in range(count):
        x = rnd.uniform(x0, w)
        y = rnd.uniform(14, h - 14)
        r = rnd.choice([0.6, 0.8, 1.0, 1.2, 1.4, 1.8])
        o = rnd.uniform(0.18, 0.85)
        c = rnd.choice(["#ffffff", "#ffffff", "#d8ccff", "#b7a6ff"])
        if animated:
            dur = rnd.uniform(2.4, 5.0)
            delay = rnd.uniform(0, 5)
            cls = ' class="tw"' if i % 3 == 0 else ""
            out.append(
                f'<circle{cls} cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}" opacity="{o:.2f}" '
                f'style="animation:twinkle {dur:.1f}s ease-in-out infinite;animation-delay:-{delay:.1f}s"/>'
            )
        else:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}" opacity="{o:.2f}"/>')
    return "".join(out)


def polyhedron(cx: float, cy: float, r: float, rot: tuple[float, float], opacity: float = 0.4) -> str:
    """Wireframe icosahedron, projected orthographically."""
    phi = (1 + math.sqrt(5)) / 2
    verts = []
    for a in (-1, 1):
        for b in (-phi, phi):
            verts += [(0, a, b), (a, b, 0), (b, 0, a)]
    # normalise to unit sphere
    verts = [(x / math.sqrt(1 + phi * phi), y / math.sqrt(1 + phi * phi), z / math.sqrt(1 + phi * phi)) for x, y, z in verts]
    rx, ry = rot
    pts = []
    for x, y, z in verts:
        # rotate around X then Y
        y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
        x, z = x * math.cos(ry) + z * math.sin(ry), -x * math.sin(ry) + z * math.cos(ry)
        pts.append((cx + x * r, cy + y * r, z))
    # edges = 30 shortest pairs
    pairs = []
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            d = math.dist(verts[i], verts[j])
            pairs.append((d, i, j))
    pairs.sort()
    lines = []
    for _, i, j in pairs[:30]:
        lines.append(
            f'<line x1="{pts[i][0]:.1f}" y1="{pts[i][1]:.1f}" x2="{pts[j][0]:.1f}" y2="{pts[j][1]:.1f}" '
            f'stroke="#a78bfa" stroke-width="0.8" opacity="{opacity}"/>'
        )
    dots = []
    for i, (px, py, _z) in enumerate(pts):
        dots.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{1.6 if i < 4 else 1.1}" fill="#ddd1ff" opacity="{min(0.9, opacity + 0.25):.2f}"/>')
    return "".join(lines + dots)


def constellation(cx: float, cy: float, scale: float) -> str:
    pts = [(-70, -10), (-30, -44), (18, -30), (52, -2), (24, 36), (-24, 42), (-52, 20)]
    pts = [(cx + x * scale, cy + y * scale) for x, y in pts]
    edges = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 0), (1, 5)]
    out = [f'<line x1="{pts[a][0]:.1f}" y1="{pts[a][1]:.1f}" x2="{pts[b][0]:.1f}" y2="{pts[b][1]:.1f}" stroke="#8b5cf6" stroke-width="0.8" opacity="0.35"/>' for a, b in edges]
    out += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2" fill="#d8ccff" opacity="0.75"/>' for x, y in pts]
    return "".join(out)


# ------------------------------------------------------------------ HERO
HERO_CSS = """
@keyframes twinkle{0%,100%{opacity:.18}50%{opacity:.95}}
@keyframes floaty{0%,100%{transform:translate(0,0)}50%{transform:translate(-3px,-7px)}}
@keyframes floaty2{0%,100%{transform:translate(0,0)}50%{transform:translate(4px,5px)}}
@keyframes blink{0%,45%{opacity:1}50%,95%{opacity:0}100%{opacity:1}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.3}}
@keyframes sweep{0%{transform:translateY(0)}100%{transform:translateY(196px)}}
@keyframes glowPulse{0%,100%{opacity:.15}50%{opacity:.7}}
"""


def build_hero() -> str:
    W, H = 1200, 470
    extras = '<linearGradient id="sweepGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8b5cf6" stop-opacity="0"/><stop offset="0.5" stop-color="#a78bfa" stop-opacity="0.16"/><stop offset="1" stop-color="#8b5cf6" stop-opacity="0"/></linearGradient>'
    s = [svg_open(W, H, extra_defs=extras, extra_css=HERO_CSS)]

    # frame + divider
    s.append(card_rect(W, H))
    s.append(f'<line x1="398" y1="22" x2="398" y2="{H - 22}" stroke="#20202f" stroke-width="1"/>')
    # faint glow
    s.append(f'<ellipse cx="770" cy="12" rx="420" ry="170" fill="url(#glow)" opacity="0.55"/>')

    # ---------------- left panel
    s.append(avatar(80, 68, 31))
    s.append(f'<text x="134" y="62" font-family="{DISPLAY}" font-size="14" font-weight="600" letter-spacing="3" fill="#ececf6">IMAN FARAHANI</text>')
    s.append(f'<text x="134" y="81" font-family="{BODY}" font-size="9.5" font-weight="500" letter-spacing="1.7" fill="{PURPLE_L}">FRONTEND DEVELOPER · TEHRAN</text>')

    s.append(f'<text x="40" y="152" font-family="{DISPLAY}" font-size="31" font-weight="700" fill="{TEXT}">Frontend Developer</text>')
    s.append(f'<text x="40" y="192" font-family="{DISPLAY}" font-size="31" font-weight="700" fill="url(#purpleText)">&amp; AI-Assisted Builder</text>')

    desc = [
        "Precise, performant interfaces with React,",
        "TypeScript &amp; Next.js — pairing clean",
        "engineering with AI-accelerated workflows",
        "to ship faster without cutting corners.",
    ]
    for i, line in enumerate(desc):
        s.append(f'<text x="40" y="{226 + i * 19}" font-family="{BODY}" font-size="13" fill="{MUTED}">{line}</text>')

    features = [
        ("Clean Architecture", 40, 328),
        ("Pixel-Perfect UI", 208, 328),
        ("Accessible &amp; Responsive", 40, 357),
        ("Performance-First", 208, 357),
        ("AI-Accelerated Workflow", 40, 386),
        ("Team-Proven Delivery", 208, 386),
    ]
    for label, fx, fy in features:
        s.append(f'<rect x="{fx}" y="{fy - 11}" width="15" height="15" rx="4" fill="#1c1735" stroke="#3d2d75" stroke-width="1"/>')
        s.append(f'<path d="M{fx + 7.5} {fy - 7.5} l3.5 4 -3.5 4 -3.5 -4 z" fill="{PURPLE_L}" opacity="0.95"/>')
        s.append(f'<text x="{fx + 23}" y="{fy + 1}" font-family="{BODY}" font-size="11.6" font-weight="500" fill="#d9d9e8">{label}</text>')

    s.append(f'<text x="40" y="436" font-family="{MONO}" font-size="9.5" fill="{DIM}">Tehran, Iran · Open to frontend roles &amp; freelance</text>')

    # ---------------- right panel
    clip = f'<clipPath id="heroRightClip"><rect x="404" y="10" width="786" height="{H - 20}" rx="14"/></clipPath>'
    s.insert(1, clip)
    # starfield + geometry behind
    s.append('<g clip-path="url(#heroRightClip)">')
    s.append(starfield(1190, 460, seed=11, count=110, x0=404, animated=True))
    s.append(constellation(690, 64, 0.62))
    s.append(f'<g style="animation:floaty 7s ease-in-out infinite">{polyhedron(752, 100, 44, (0.5, 0.35), 0.42)}</g>')
    s.append(f'<g style="animation:floaty2 9s ease-in-out infinite">{polyhedron(824, 178, 27, (0.9, 0.8), 0.36)}</g>')
    s.append('</g>')

    # nav
    s.append(f'<text x="434" y="47" font-family="{MONO}" font-size="15" font-weight="600" fill="{PURPLE_L}">&lt;/&gt;</text>')
    nav = [("About", 836), ("Skills", 894), ("Certifications", 952), ("Projects", 1062), ("Contact", 1122)]
    for label, nx in nav:
        s.append(f'<text x="{nx}" y="45" font-family="{BODY}" font-size="11.6" font-weight="500" fill="#c1c2d4">{label}</text>')
        s.append(f'<circle cx="{nx + text_width(label, 11.6) + 14:.0f}" cy="41" r="1.3" fill="#4a4a60"/>')

    # role pill
    s.append(f'<rect x="434" y="72" width="212" height="26" rx="13" fill="{PILL_BG}" stroke="{PILL_STROKE}"/>')
    s.append(f'<circle cx="449" cy="85" r="3.2" fill="{PURPLE_L}"/>')
    s.append(f'<text x="459" y="89" font-family="{BODY}" font-size="11" font-weight="500" fill="#d5d6e6">Frontend Developer · AI-Assisted</text>')

    # headline
    s.append(f'<text x="434" y="148" font-family="{DISPLAY}" font-size="37" font-weight="700" fill="{TEXT}">Frontend Developer</text>')
    s.append(f'<text x="434" y="193" font-family="{DISPLAY}" font-size="37" font-weight="700" fill="{TEXT}"><tspan fill="{PURPLE_L}">&amp;</tspan> Creative Engineer</text>')

    sub = [
        "I architect and ship accessible, high-performance",
        "interfaces — from design systems to production.",
    ]
    for i, line in enumerate(sub):
        s.append(f'<text x="434" y="{226 + i * 19}" font-family="{BODY}" font-size="13" fill="{MUTED}">{line}</text>')

    # tech pills
    tx = 434
    for label, w in [("React", 48), ("TypeScript", 77), ("Next.js", 60), ("Redux", 48), ("Tailwind", 65), ("Zustand", 60)]:
        s.append(pill(tx, 266, w, 26, label, False, 9.9))
        tx += w + 5

    # CTA buttons
    s.append('<rect x="428" y="310" width="250" height="56" rx="16" fill="none" stroke="#8b5cf6" style="animation:glowPulse 3.2s ease-in-out infinite"/>')
    s.append(f'<rect x="434" y="316" width="238" height="44" rx="11" fill="url(#purple)" filter="url(#shadow)"/>')
    s.append(f'<text x="553" y="342" text-anchor="middle" font-family="{BODY}" font-size="12.6" font-weight="600" fill="#ffffff">Visit imanfarahani.com  →</text>')
    s.append(f'<rect x="684" y="316" width="136" height="44" rx="11" fill="#14141e" stroke="#32324a"/>')
    s.append(f'<text x="752" y="342" text-anchor="middle" font-family="{BODY}" font-size="12.2" font-weight="500" fill="#e3e3f0">View projects</text>')

    # small status line under buttons
    s.append(f'<text x="434" y="388" font-family="{MONO}" font-size="9.5" fill="{DIM}">portfolio: www.imanfarahani.com  ·  status: open to work</text>')

    # terminal window
    t = []
    t.append('<rect x="856" y="70" width="310" height="252" rx="13" fill="#09090f" stroke="#2b2b40" filter="url(#shadow)"/>')
    t.append(f'<path d="M856 83 a13 13 0 0 1 13 -13 h284 a13 13 0 0 1 13 13 v13 h-310 z" fill="#12121c"/>')
    t.append('<line x1="856" y1="96" x2="1166" y2="96" stroke="#242438"/>')
    for cx, c in [(873, "#ff5f57"), (886, "#febc2e"), (899, "#28c840")]:
        t.append(f'<circle cx="{cx}" cy="83" r="3.4" fill="{c}"/>')
    t.append(f'<text x="1011" y="87" text-anchor="middle" font-family="{MONO}" font-size="10" fill="#7c7d94">iman@portfolio — zsh</text>')
    code = [
        (f'<tspan fill="{GREEN}">$</tspan> <tspan fill="#e8e8f3">whoami</tspan>', False),
        (f'<tspan fill="{PURPLE_PALE}">&gt; Frontend Developer / Creative Engineer</tspan>', False),
        (f'<tspan fill="{GREEN}">$</tspan> <tspan fill="#e8e8f3">ls -la skills/</tspan>', False),
        (f'<tspan fill="#7f8198">drwxr-xr-x</tspan>  <tspan fill="#e2e2f0">react/</tspan>          <tspan fill="#e2e2f0">next.js/</tspan>', False),
        (f'<tspan fill="#7f8198">drwxr-xr-x</tspan>  <tspan fill="#e2e2f0">typescript/</tspan>     <tspan fill="#e2e2f0">tailwind/</tspan>', False),
        (f'<tspan fill="#7f8198">drwxr-xr-x</tspan>  <tspan fill="#e2e2f0">redux-toolkit/</tspan>  <tspan fill="#e2e2f0">zustand/</tspan>', False),
        (f'<tspan fill="#7f8198">drwxr-xr-x</tspan>  <tspan fill="#e2e2f0">react-query/</tspan>    <tspan fill="#e2e2f0">framer-motion/</tspan>', False),
        (f'<tspan fill="#7f8198">drwxr-xr-x</tspan>  <tspan fill="#e2e2f0">ai-workflows/</tspan>   <tspan fill="#e2e2f0">architecture/</tspan>', False),
    ]
    cy = 119
    for txt, _ in code:
        t.append(f'<text x="870" y="{cy}" font-family="{MONO}" font-size="9.9" fill="#dcdcea" xml:space="preserve">{txt}</text>')
        cy += 17
    # prompt + cursor
    t.append(f'<text x="870" y="{cy + 8}" font-family="{MONO}" font-size="9.9" fill="{GREEN}">$</text>')
    t.append(f'<rect x="882" y="{cy - 2}" width="6" height="12" fill="{PURPLE_L}" style="animation:blink 1.1s steps(1) infinite"/>')
    # subtle scanline sweeping the terminal
    t.append('<g clip-path="url(#termClip)"><rect x="858" y="98" width="306" height="34" fill="url(#sweepGrad)" style="animation:sweep 5.5s linear infinite"/></g>')
    s.insert(1, '<clipPath id="termClip"><rect x="856" y="70" width="310" height="252" rx="13"/></clipPath>')

    # frame number tag in terminal? skip
    s.append("".join(t))
    # little "available" badge bottom right of hero
    s.append(f'<rect x="1006" y="392" width="160" height="28" rx="14" fill="#101a16" stroke="#22543d"/>')
    s.append('<circle cx="1022" cy="406" r="3" fill="#34d399" style="animation:pulse 1.8s ease-in-out infinite"/>')
    s.append(f'<text x="1032" y="410" font-family="{BODY}" font-size="10.5" font-weight="500" fill="#a7f3d0">Available for work</text>')

    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ SKILLS
SKILLS = [
    ("TS", "TypeScript", "4 years · strict, typed APIs", "#3178c6", "#10203a", "#8fc4ff"),
    ("React", "React", "4 years · hooks, patterns", "#61dafb", "#0d2731", "#7fe3ff"),
    ("N", "Next.js", "3 years · App Router, SSR", "#ffffff", "#1b1b26", "#f1f1ff"),
    ("JS", "JavaScript", "5 years · ES2023+", "#f7df1e", "#2f2c0f", "#ffe55c"),
    ("~", "Tailwind CSS", "3 years · design systems", "#38bdf8", "#102836", "#7dd3fc"),
    ("RTK", "Redux Toolkit", "3 years · RTK Query", "#a78bfa", "#221a44", "#c4b5fd"),
    ("RQ", "React Query", "2 years · server state", "#ff4154", "#361720", "#ff9aa4"),
    ("AI", "AI-Assisted Dev", "2 years · daily workflow", "#f0abfc", "#301b3b", "#f5c2ff"),
]


def skill_icon(label: str, color: str) -> str:
    if label == "React":
        return (
            f'<g stroke="{color}" stroke-width="1.2" fill="none"><ellipse cx="18" cy="18" rx="10" ry="4"/><ellipse cx="18" cy="18" rx="10" ry="4" transform="rotate(60 18 18)"/><ellipse cx="18" cy="18" rx="10" ry="4" transform="rotate(120 18 18)"/></g>'
            f'<circle cx="18" cy="18" r="2" fill="{color}"/>'
        )
    size = 11 if len(label) <= 2 else 9.2
    return f'<text x="18" y="{18 + size * 0.36:.1f}" text-anchor="middle" font-family="{DISPLAY}" font-size="{size}" font-weight="700" fill="{color}">{esc(label)}</text>'


def build_skills() -> str:
    W, H = 1200, 340
    s = [svg_open(W, H)]
    s.append(card_rect(W, H))
    s.append(f'<ellipse cx="600" cy="8" rx="520" ry="150" fill="url(#glow)" opacity="0.5"/>')
    s.append(f'<text x="600" y="52" text-anchor="middle" font-family="{DISPLAY}" font-size="24" font-weight="700" fill="{TEXT}">Tech Stack &amp; Skills</text>')
    s.append(f'<text x="600" y="75" text-anchor="middle" font-family="{BODY}" font-size="11.8" fill="{MUTED}">The tools I use every day to turn product requirements into fast, reliable interfaces — 4+ years of hands-on delivery.</text>')
    s.append(pill_row(600, 92, ["Languages", "Frontend", "State & Data", "API & Data Fetching", "AI & Tooling"], active="Languages", size=10.2, h=24))

    x0, gap_x, gap_y = 24, 12, 12
    cw = (W - 2 * x0 - 3 * gap_x) / 4
    ch = 86
    y0 = 134
    for i, (glyph, name, years, accent, tint, gcolor) in enumerate(SKILLS):
        col, row = i % 4, i // 4
        x = x0 + col * (cw + gap_x)
        y = y0 + row * (ch + gap_y)
        s.append(f'<rect x="{x:.1f}" y="{y}" width="{cw:.1f}" height="{ch}" rx="12" fill="#13131d" stroke="#25263a"/>')
        s.append(f'<rect x="{x + 14:.1f}" y="{y + 15}" width="38" height="38" rx="10" fill="{tint}" stroke="{accent}" stroke-opacity="0.35"/>')
        s.append(f'<g transform="translate({x + 31:.1f} {y + 15})">{skill_icon(glyph, gcolor)}</g>')
        s.append(f'<text x="{x + 64:.1f}" y="{y + 34}" font-family="{DISPLAY}" font-size="14" font-weight="600" fill="#f1f1fa">{esc(name)}</text>')
        s.append(f'<text x="{x + 64:.1f}" y="{y + 51}" font-family="{BODY}" font-size="10.4" fill="{MUTED}">{esc(years)}</text>')
        # tiny level bars
        lit = 4 if "4 years" in years else 3 if "3 years" in years else 2
        for b in range(5):
            bx = x + cw - 20 - (4 - b) * 7
            s.append(f'<rect x="{bx:.1f}" y="{y + ch - 18}" width="4" height="8" rx="1.5" fill="{PURPLE_L if b < lit else "#2a2a3e"}"/>')
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ PROJECTS
PROJECTS = [
    {
        "file": "project-rooz.svg",
        "slug": "Rooz",
        "glyph": "R",
        "tint": "#1c1636",
        "accent": "#3d2d75",
        "gcolor": "#c4b5fd",
        "title": "Rooz",
        "kicker": "Persian PWA Task Manager · Solo build",
        "tags": "React · TypeScript · Vite · Zustand · IndexedDB · PWA",
        "desc": [
            "A privacy-first, offline-capable Persian task manager with a Ja-",
            "lali calendar, nested tasks, tags and local-first IndexedDB",
            "storage — no backend, no tracking, installable on any device.",
        ],
        "repo": "imanmajdabadi-js/Rooz",
    },
    {
        "file": "project-peygirino.svg",
        "slug": "Peygirino Panel",
        "glyph": "P",
        "tint": "#102a3a",
        "accent": "#1e4c66",
        "gcolor": "#7dd3fc",
        "title": "Peygirino Panel",
        "kicker": "Customer Follow-up Dashboard · RTL",
        "tags": "Next.js · React · TypeScript · Redux Toolkit · RTK Query · i18n",
        "desc": [
            "A Persian RTL dashboard for service businesses — leads, follow-",
            "ups and sales opportunities in one clear view. Built with the",
            "Next.js App Router, Redux Toolkit, RTK Query and full i18n.",
        ],
        "repo": "imanmajdabadi-js/peygirino-panel",
    },
    {
        "file": "project-idicorp.svg",
        "slug": "IDICorp Console",
        "glyph": "ID",
        "tint": "#11291c",
        "accent": "#245c3a",
        "gcolor": "#86efac",
        "title": "IDICorp Service Console",
        "kicker": "Admin Console & Real-time Playground",
        "tags": "Next.js · React · TypeScript · Redux Toolkit · Tailwind · WebSocket",
        "desc": [
            "A secure service console with a debounced task workspace, per-",
            "module Error Boundaries and real-time / streaming endpoints",
            "(WebSocket, Echo, SSE) — engineered for reliability and a11y.",
        ],
        "repo": "imanmajdabadi-js/idicrop-challenge",
    },
    {
        "file": "project-sticky.svg",
        "slug": "Advanced Sticky Note",
        "glyph": "S",
        "tint": "#331a1a",
        "accent": "#6e3434",
        "gcolor": "#fca5a5",
        "title": "Advanced Sticky Note",
        "kicker": "Infinite-canvas Spatial Notes · Solo build",
        "tags": "React · TypeScript · Vite · Canvas API · Framer Motion · Zustand",
        "desc": [
            "An infinite-canvas sticky-note workspace with drag, resize, con-",
            "nectors, multi-select, zoom and pan — Canvas-rendered with a",
            "quadtree spatial index, spring physics and JSON / image export.",
        ],
        "repo": "imanmajdabadi-js/advanced-sticky-note",
    },
]


def build_projects_header() -> str:
    W, H = 1200, 132
    s = [svg_open(W, H)]
    s.append(card_rect(W, H))
    s.append(f'<ellipse cx="600" cy="4" rx="440" ry="120" fill="url(#glow)" opacity="0.45"/>')
    s.append(f'<text x="600" y="46" text-anchor="middle" font-family="{DISPLAY}" font-size="24" font-weight="700" fill="{TEXT}">Featured Projects</text>')
    s.append(f'<text x="600" y="68" text-anchor="middle" font-family="{BODY}" font-size="11.8" fill="{MUTED}">Production work, bootcamp challenges and personal products — click any card to open the live demo.</text>')
    s.append(pill_row(600, 86, ["All Projects", "Next.js", "React", "TypeScript", "PWA", "Canvas &amp; Interaction"], active="All Projects", size=10.2, h=25))
    s.append("</svg>")
    return "".join(s)


def build_project_card(p: dict) -> str:
    W, H = 592, 240
    s = [svg_open(W, H)]
    s.append(card_rect(W, H, rx=16))
    # accent glow top-left
    s.append(f'<ellipse cx="120" cy="20" rx="190" ry="80" fill="{p["accent"]}" opacity="0.22"/>')
    # icon tile
    s.append(f'<rect x="26" y="26" width="42" height="42" rx="11" fill="{p["tint"]}" stroke="{p["accent"]}"/>')
    s.append(f'<text x="47" y="53" text-anchor="middle" font-family="{DISPLAY}" font-size="16" font-weight="700" fill="{p["gcolor"]}">{esc(p["glyph"])}</text>')
    # title + kicker
    s.append(f'<text x="82" y="45" font-family="{DISPLAY}" font-size="17.5" font-weight="700" fill="{TEXT}">{esc(p["title"])}</text>')
    s.append(f'<text x="82" y="63" font-family="{BODY}" font-size="10.6" fill="{MUTED}">{esc(p["kicker"])}</text>')
    # live demo pill top-right
    s.append(f'<rect x="488" y="30" width="82" height="26" rx="13" fill="#191433" stroke="#4c3a8a"/>')
    s.append(f'<circle cx="502" cy="43" r="2.6" fill="#34d399"/>')
    s.append(f'<text x="510" y="46.5" font-family="{BODY}" font-size="9.8" font-weight="600" fill="{PURPLE_PALE}">Live demo</text>')
    # tags
    s.append(f'<text x="26" y="96" font-family="{MONO}" font-size="9.7" fill="{PURPLE_L}">{esc(p["tags"])}</text>')
    # description
    for i, line in enumerate(p["desc"]):
        s.append(f'<text x="26" y="{122 + i * 18}" font-family="{BODY}" font-size="12" fill="#a8a9bd">{esc(line)}</text>')
    # footer divider + CTA
    s.append('<line x1="26" y1="184" x2="566" y2="184" stroke="#222234"/>')
    s.append(f'<text x="26" y="209" font-family="{BODY}" font-size="12.2" font-weight="600" fill="{PURPLE_L}">View live demo  →</text>')
    s.append(f'<text x="566" y="209" text-anchor="end" font-family="{MONO}" font-size="9.4" fill="{DIM}">{esc(p["repo"])}</text>')
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ TYPING STRIP
def build_typing() -> str:
    W, H = 1200, 78
    css = "@keyframes tpulse{0%,100%{opacity:.25}50%{opacity:1}}"
    s = [svg_open(W, H, extra_css=css)]
    s.append(card_rect(W, H, rx=16))
    s.append(f'<text x="28" y="45" font-family="{MONO}" font-size="15" font-weight="500" fill="#e8e8f3"><tspan fill="{GREEN}">$</tspan> cat role.txt</text>')
    s.append(f'<line x1="196" y1="20" x2="196" y2="58" stroke="#2c2c42"/>')
    lines = [
        ("Frontend Developer building precise, performant interfaces.", "#f4f4fa", 61),
        ("React · TypeScript · Next.js · accessible &amp; responsive by default.", "#c4b5fd", 70),
        ("Pairing clean engineering with AI-accelerated workflows.", "#f4f4fa", 58),
    ]
    cw = 11.0  # JetBrains Mono advance at 18px
    for i, (txt, color, nchars) in enumerate(lines):
        width = nchars * cw
        s_id = f"tc{i}"
        s.append(f'<clipPath id="{s_id}"><rect x="206" y="16" width="0" height="48"><animate attributeName="width" dur="12s" repeatCount="indefinite" keyTimes="0;{i / 3:.4f};{i / 3 + 0.125:.4f};{i / 3 + 0.2917:.4f};{i / 3 + 0.3208:.4f};1" values="0;0;{width:.0f};{width:.0f};0;0"/></rect></clipPath>')
        s.append(f'<g clip-path="url(#{s_id})"><text x="206" y="47" font-family="{MONO}" font-size="18" font-weight="500" fill="{color}">{txt}</text></g>')
    # live indicator dots
    for k in range(3):
        s.append(f'<circle cx="{1132 + k * 10}" cy="39" r="3" fill="{PURPLE_L}" style="animation:tpulse 1.2s ease-in-out infinite;animation-delay:{k * 0.18:.2f}s"/>')
    s.append(f'<text x="1108" y="43" text-anchor="end" font-family="{MONO}" font-size="9" fill="{DIM}">live</text>')
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ FOCUS CARD
def build_focus() -> str:
    W, H = 552, 306
    s = [svg_open(W, H)]
    s.append(card_rect(W, H))
    s.append(f'<text x="26" y="46" font-family="{DISPLAY}" font-size="20" font-weight="700" fill="{TEXT}">Currently</text>')
    s.append(f'<text x="26" y="63" font-family="{MONO}" font-size="8.6" letter-spacing="1.5" fill="{PURPLE_L}">NOW &amp; NEXT</text>')
    s.append('<circle cx="458" cy="39" r="3" fill="#34d399" style="animation:tpulse 1.8s ease-in-out infinite"/>')
    s.append(f'<text x="470" y="42" font-family="{MONO}" font-size="9.5" fill="#8f90a6">online</text>')
    rows = [
        ("◆", "#1c1636", "#3d2d75", "#c4b5fd", "Building", "Precise, accessible React &amp; Next.js interfaces"),
        ("AI", "#231a3d", "#4c3a8a", "#c4b5fd", "Exploring", "AI-assisted workflows, agents &amp; prompt craft"),
        ("↗", "#102a3a", "#1e4c66", "#7dd3fc", "Growing", "Frontend architecture, performance &amp; DX"),
        ("✓", "#11291c", "#245c3a", "#86efac", "Open to", "Frontend roles &amp; freelance projects"),
    ]
    for i, (glyph, tint, accent, gcolor, title, line) in enumerate(rows):
        y = 78 + i * 49
        s.append(f'<rect x="26" y="{y}" width="356" height="43" rx="11" fill="#13131d" stroke="#232336"/>')
        s.append(f'<rect x="36" y="{y + 8}" width="27" height="27" rx="8" fill="{tint}" stroke="{accent}"/>')
        gs = 9 if len(glyph) > 1 else 13
        s.append(f'<text x="49.5" y="{y + 26}" text-anchor="middle" font-family="{DISPLAY}" font-size="{gs}" font-weight="700" fill="{gcolor}">{glyph}</text>')
        s.append(f'<text x="73" y="{y + 18}" font-family="{DISPLAY}" font-size="11.5" font-weight="600" fill="#f0f0f8">{title}</text>')
        s.append(f'<text x="73" y="{y + 33}" font-family="{BODY}" font-size="10.4" fill="{MUTED}">{line}</text>')
    # side mini terminal decoration
    s.append(f'<rect x="396" y="78" width="132" height="145" rx="11" fill="#0a0a10" stroke="#252536"/>')
    mini = [
        ("const dev = {", "#c4b5fd"),
        ("  name: 'Iman',", "#e2e2f0"),
        ("  stack: [", "#e9e9f4"),
        ("    'React', 'TS',", "#a78bfa"),
        ("    'Next.js',", "#a78bfa"),
        ("    'AI tools'", "#a78bfa"),
        ("  ],", "#e2e2f0"),
        ("  openToWork: true,", "#7ee787"),
        ("};", "#c4b5fd"),
    ]
    for j, (ln, col) in enumerate(mini):
        s.append(f'<text x="408" y="{99 + j * 14:.0f}" font-family="{MONO}" font-size="8.9" fill="{col}">{ln}</text>')
    s.append(f'<text x="26" y="290" font-family="{MONO}" font-size="9.2" fill="{DIM}">Tehran, IR · UTC+3:30 · remote-friendly</text>')
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ ACHIEVEMENTS STRIP
def build_achievements() -> str:
    W, H = 1200, 178
    s = [svg_open(W, H)]
    s.append(card_rect(W, H))
    s.append(f'<ellipse cx="600" cy="6" rx="460" ry="120" fill="url(#glow)" opacity="0.4"/>')
    s.append(f'<text x="600" y="40" text-anchor="middle" font-family="{DISPLAY}" font-size="20" font-weight="700" fill="{TEXT}">GitHub Achievements</text>')
    s.append(f'<text x="600" y="58" text-anchor="middle" font-family="{BODY}" font-size="10.8" fill="{MUTED}">A snapshot of the work behind the pixels — live numbers are refreshed by the cards below.</text>')
    tiles = [
        ("★", "#c4b5fd", "#1c1636", "#3d2d75", "299+", "Total Contributions"),
        ("▲", "#fbbf24", "#33270f", "#715a1e", "14", "Longest Streak · days"),
        ("↗", "#7dd3fc", "#102a3a", "#1e4c66", "49", "Commits · last year"),
        ("◆", "#a78bfa", "#221a44", "#46338a", "12", "Public Repositories"),
        ("✓", "#86efac", "#11291c", "#245c3a", "4", "Live Products Shipped"),
        ("1", "#f0abfc", "#301b3b", "#6a3a7a", "#1", "Bootcamp Class Rank"),
    ]
    gap = 10
    tw = (W - 48 - gap * 5) / 6
    y = 70
    for i, (glyph, gcolor, tint, accent, value, label) in enumerate(tiles):
        x = 24 + i * (tw + gap)
        cx = x + tw / 2
        s.append(f'<rect x="{x:.1f}" y="{y}" width="{tw:.1f}" height="92" rx="12" fill="#13131d" stroke="#25263a"/>')
        s.append(f'<circle cx="{cx:.1f}" cy="{y + 24}" r="14" fill="{tint}" stroke="{accent}"/>')
        s.append(f'<text x="{cx:.1f}" y="{y + 28.5}" text-anchor="middle" font-family="{DISPLAY}" font-size="12.5" font-weight="700" fill="{gcolor}">{glyph}</text>')
        s.append(f'<text x="{cx:.1f}" y="{y + 59}" text-anchor="middle" font-family="{DISPLAY}" font-size="20" font-weight="700" fill="{TEXT}">{value}</text>')
        s.append(f'<text x="{cx:.1f}" y="{y + 76}" text-anchor="middle" font-family="{BODY}" font-size="9.2" fill="{MUTED}">{label}</text>')
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ QUOTE STRIP
def build_quote() -> str:
    W, H = 1200, 112
    s = [svg_open(W, H)]
    s.append(card_rect(W, H))
    s.append(f'<text x="34" y="80" font-family="{DISPLAY}" font-size="72" font-weight="700" fill="#3b2d75">&#8220;</text>')
    s.append(f'<text x="600" y="52" text-anchor="middle" font-family="{DISPLAY}" font-size="18" font-weight="500" fill="#ececf6">I came from law to code — so I care about the rules behind the interface,</text>')
    s.append(f'<text x="600" y="78" text-anchor="middle" font-family="{DISPLAY}" font-size="18" font-weight="500" fill="#ececf6">the logic in the details, and the people using it.</text>')
    s.append(f'<text x="600" y="98" text-anchor="middle" font-family="{MONO}" font-size="9" letter-spacing="1.4" fill="{PURPLE_L}">— IMAN FARAHANI · FROM LAW TO CODE</text>')
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ ABOUT
def build_about() -> str:
    W, H = 360, 312
    s = [svg_open(W, H)]
    s.append(card_rect(W, H))
    s.append(f'<text x="26" y="44" font-family="{DISPLAY}" font-size="19" font-weight="700" fill="{TEXT}">About Me</text>')
    s.append(f'<text x="26" y="62" font-family="{MONO}" font-size="8.6" letter-spacing="1.5" fill="{PURPLE_L}">FROM LAW TO CODE</text>')
    para = [
        "Frontend developer based in Tehran with a",
        "background in law (LL.B. &amp; LL.M. in",
        "International Law). I moved into software in",
        "2023, shipped production products at Golrang,",
        "Nami Gasht and Rashin Teb Salamat, and now",
        "build precise, accessible interfaces — pairing",
        "solid engineering with AI-accelerated",
        "workflows.",
    ]
    for i, line in enumerate(para):
        s.append(f'<text x="26" y="{84 + i * 16.6:.1f}" font-family="{BODY}" font-size="11.5" fill="#a8a9bd">{line}</text>')
    # stats
    stats = [("4+", "Years Coding"), ("4", "Product Teams"), ("#1", "Bootcamp Rank")]
    bw = (W - 52 - 2 * 8) / 3
    for i, (val, label) in enumerate(stats):
        bx = 26 + i * (bw + 8)
        by = 222
        s.append(f'<rect x="{bx:.1f}" y="{by}" width="{bw:.1f}" height="62" rx="11" fill="#13131d" stroke="#25263a"/>')
        s.append(f'<text x="{bx + bw / 2:.1f}" y="{by + 28}" text-anchor="middle" font-family="{DISPLAY}" font-size="19" font-weight="700" fill="{TEXT}">{val}</text>')
        s.append(f'<text x="{bx + bw / 2:.1f}" y="{by + 46}" text-anchor="middle" font-family="{BODY}" font-size="8.8" fill="{MUTED}">{label}</text>')
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ CERTS
def cert_badge(cx: float, cy: float, color: str, tint: str, glyph: str) -> str:
    return (
        f'<circle cx="{cx}" cy="{cy}" r="21" fill="{tint}" stroke="{color}" stroke-opacity="0.5"/>'
        f'<text x="{cx}" y="{cy + 5}" text-anchor="middle" font-family="{DISPLAY}" font-size="16" font-weight="700" fill="{color}">{esc(glyph)}</text>'
    )


def build_certs() -> str:
    W, H = 460, 312
    s = [svg_open(W, H)]
    s.append(card_rect(W, H))
    s.append(f'<text x="230" y="42" text-anchor="middle" font-family="{DISPLAY}" font-size="19" font-weight="700" fill="{TEXT}">Certifications</text>')
    s.append(f'<text x="230" y="61" text-anchor="middle" font-family="{BODY}" font-size="11" fill="{MUTED}">Bootcamps &amp; training that launched my frontend career — and a top-of-class finish.</text>')

    tiles = [
        {
            "glyph": "◆", "color": PURPLE_L, "tint": "#1c1636",
            "title": ["Web Design Course"],
            "issuer": ["Seyyed Khandan", "Technical Complex"],
            "meta": "HTML · CSS · JS",
            "year": "1398 · 2019",
        },
        {
            "glyph": "1", "color": "#fbbf24", "tint": "#33270f",
            "title": ["Top Student", "Front-end Bootcamp"],
            "issuer": ["Bamdad Institute of", "Science &amp; Technology"],
            "meta": "Ranked #1 of class",
            "year": "1401 · 2023",
        },
        {
            "glyph": "✓", "color": "#34d399", "tint": "#0f2a20",
            "title": ["Front-end", "Bootcamp Certificate"],
            "issuer": ["Bamdad Institute of", "Science &amp; Technology"],
            "meta": "HTML · CSS · JS",
            "year": "1401 · 2023",
        },
    ]
    tw = 128
    gap = 10
    x0 = (W - (3 * tw + 2 * gap)) / 2
    y = 80
    th = 202
    for i, t in enumerate(tiles):
        tx = x0 + i * (tw + gap)
        cx = tx + tw / 2
        s.append(f'<rect x="{tx:.1f}" y="{y}" width="{tw}" height="{th}" rx="13" fill="#13131d" stroke="#25263a"/>')
        if i == 1:
            s.append(f'<rect x="{tx:.1f}" y="{y}" width="{tw}" height="{th}" rx="13" fill="none" stroke="#8b6d2a" stroke-opacity="0.7"/>')
        s.append(cert_badge(cx, y + 38, t["color"], t["tint"], t["glyph"]))
        ty = y + 80
        for line in t["title"]:
            s.append(f'<text x="{cx:.1f}" y="{ty}" text-anchor="middle" font-family="{DISPLAY}" font-size="11.6" font-weight="600" fill="#f0f0f8">{line}</text>')
            ty += 15
        ty += 5
        for line in t["issuer"]:
            s.append(f'<text x="{cx:.1f}" y="{ty}" text-anchor="middle" font-family="{BODY}" font-size="9.3" fill="{MUTED}">{line}</text>')
            ty += 12.5
        s.append(f'<text x="{cx:.1f}" y="{y + th - 44}" text-anchor="middle" font-family="{MONO}" font-size="8.3" fill="{t["color"]}">{esc(t["meta"])}</text>')
        s.append(f'<rect x="{cx - 36:.1f}" y="{y + th - 34}" width="72" height="21" rx="10.5" fill="#1a1530" stroke="#4c3a8a"/>')
        s.append(f'<text x="{cx:.1f}" y="{y + th - 20}" text-anchor="middle" font-family="{BODY}" font-size="9.2" font-weight="500" fill="{PURPLE_PALE}">{esc(t["year"])}</text>')
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ CONTACT
def contact_icon(kind: str, x: float, y: float) -> str:
    """22x22 icon tile at (x, y) with tiny vector glyph."""
    parts = [f'<rect x="{x}" y="{y}" width="24" height="24" rx="7" fill="#171724" stroke="#2c2c42"/>']
    g = f'<g transform="translate({x + 4} {y + 4})" stroke="{PURPLE_L}" stroke-width="1.3" fill="none" stroke-linecap="round" stroke-linejoin="round">'
    if kind == "mail":
        g += '<rect x="1" y="3" width="14" height="10" rx="2"/><path d="M1.5 4l6.5 5 6.5-5"/>'
    elif kind == "phone":
        g += '<path d="M3 2.5c-.8.8-.9 2 .1 3.6 1.6 2.7 3.6 4.7 6.3 6.3 1.6 1 2.8.9 3.6.1l1-1.4c.4-.5.3-1-.2-1.4l-2-1.4c-.5-.3-1.1-.3-1.5.2l-.6.7c-1.3-.7-2.4-1.8-3.1-3.1l.7-.6c.5-.4.5-1 .2-1.5L5.4 2.8c-.4-.5-.9-.6-1.4-.2z"/>'
    elif kind == "web":
        g += '<circle cx="8" cy="8" r="6"/><ellipse cx="8" cy="8" rx="2.6" ry="6"/><path d="M2 8h12"/>'
    elif kind == "linkedin":
        g += f'<text x="8" y="11.5" text-anchor="middle" font-family="{DISPLAY}" font-size="9.5" font-weight="700" stroke="none" fill="{PURPLE_L}">in</text>'
    elif kind == "github":
        g += f'<text x="8" y="11" text-anchor="middle" font-family="{MONO}" font-size="7.6" font-weight="700" stroke="none" fill="{PURPLE_L}">GH</text>'
    elif kind == "pin":
        g += '<path d="M8 14.5s5-4.4 5-8a5 5 0 0 0-10 0c0 3.6 5 8 5 8z"/><circle cx="8" cy="6.5" r="1.8"/>'
    g += "</g>"
    parts.append(g)
    return "".join(parts)


def build_contact() -> str:
    W, H = 400, 312
    s = [svg_open(W, H)]
    s.append(card_rect(W, H))
    s.append(f'<text x="26" y="44" font-family="{DISPLAY}" font-size="19" font-weight="700" fill="{TEXT}">Let&#39;s Connect</text>')
    s.append(f'<text x="26" y="64" font-family="{BODY}" font-size="11" fill="{MUTED}">Have a project in mind, a role to fill, or just want</text>')
    s.append(f'<text x="26" y="79" font-family="{BODY}" font-size="11" fill="{MUTED}">to say hi? I read every message personally.</text>')

    rows = [
        ("mail", "imanmajdabadifarahani@gmail.com"),
        ("phone", "+98 912 718 7925"),
        ("web", "www.imanfarahani.com"),
        ("linkedin", "/in/iman-majdabadi-farahani"),
        ("github", "@imanmajdabadi-js"),
        ("pin", "Tehran, Iran"),
    ]
    y = 96
    for kind, label in rows:
        s.append(contact_icon(kind, 26, y))
        s.append(f'<text x="60" y="{y + 16}" font-family="{BODY}" font-size="11.3" font-weight="500" fill="#dcdcea">{esc(label)}</text>')
        y += 28.5

    s.append(f'<rect x="26" y="270" width="348" height="28" rx="9" fill="url(#purple)"/>')
    s.append(f'<text x="200" y="288" text-anchor="middle" font-family="{BODY}" font-size="11.4" font-weight="600" fill="#ffffff">Send a message  →</text>')
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ README
STATS_URL = (
    "https://github-readme-stats.vercel.app/api?username=imanmajdabadi-js"
    "&amp;show_icons=true&amp;theme=midnight-purple&amp;hide_border=true&amp;bg_color=0B0B11"
    "&amp;title_color=C4B5FD&amp;text_color=9C9DB3&amp;icon_color=A78BFA&amp;rank_icon=github"
    "&amp;custom_title=GitHub+Telemetry"
)
STREAK_URL = (
    "https://streak-stats.demolab.com/?user=imanmajdabadi-js&amp;theme=midnight-purple"
    "&amp;hide_border=true&amp;background=0B0B11&amp;stroke=252536&amp;ring=A78BFA&amp;fire=C4B5FD"
    "&amp;currStreakLabel=C4B5FD&amp;sideLabels=9C9DB3&amp;dates=6E6F85&amp;currStreakNum=F4F4FA&amp;sideNums=F4F4FA"
)
ACTIVITY_URL = (
    "https://github-readme-activity-graph.ashutosh-dwivedi0710.workers.dev/graph?username=imanmajdabadi-js"
    "&amp;bg_color=0B0B11&amp;color=A78BFA&amp;line=7C5CFF&amp;point=C4B5FD&amp;title_color=C4B5FD"
    "&amp;hide_border=true&amp;area=true&amp;area_color=2a1f5e"
)
LANGS_URL = (
    "https://github-readme-stats.vercel.app/api/top-langs/?username=imanmajdabadi-js"
    "&amp;layout=compact&amp;theme=midnight-purple&amp;hide_border=true&amp;bg_color=0B0B11"
    "&amp;title_color=C4B5FD&amp;text_color=9C9DB3&amp;langs_count=8"
)
SKILLICONS_URL = (
    "https://skillicons.dev/icons?i=ts,js,react,nextjs,redux,tailwind,vite,html,css,nodejs,express,"
    "postgres,mongodb,prisma,graphql,git,github,figma,storybook,jest,vercel,linux&amp;theme=dark"
)


def build_readme() -> str:
    return f'''<div align="center">

<a href="https://www.imanfarahani.com/">
  <img src="./assets/hero.svg" width="100%" alt="Iman Majdabadi Farahani — Frontend Developer & AI-Assisted Builder. Animated starfield portfolio hero with terminal window and a link to imanfarahani.com" />
</a>

<img src="./assets/typing.svg" width="100%" alt="Typing animation: Frontend Developer building precise, performant interfaces. React, TypeScript, Next.js. Pairing clean engineering with AI-accelerated workflows." />

<br />

<p align="center">
  <a href="https://www.imanfarahani.com/"><img src="https://img.shields.io/badge/Website-imanfarahani.com-6d4aff?style=for-the-badge&amp;logo=googlechrome&amp;logoColor=white&amp;labelColor=1a1530" alt="Website" /></a>
  <a href="mailto:imanmajdabadifarahani@gmail.com"><img src="https://img.shields.io/badge/Email-Contact-c4b5fd?style=for-the-badge&amp;logo=gmail&amp;logoColor=white&amp;labelColor=1a1530" alt="Email" /></a>
  <a href="https://www.linkedin.com/in/iman-majdabadi-farahani/"><img src="https://img.shields.io/badge/LinkedIn-Connect-6d4aff?style=for-the-badge&amp;logo=linkedin&amp;logoColor=white&amp;labelColor=1a1530" alt="LinkedIn" /></a>
  <a href="https://github.com/imanmajdabadi-js"><img src="https://img.shields.io/badge/GitHub-@imanmajdabadi--js-181717?style=for-the-badge&amp;logo=github&amp;logoColor=white&amp;labelColor=1a1530" alt="GitHub" /></a>
</p>

<p align="center">
  <a href="https://github.com/imanmajdabadi-js"><img src="https://komarev.com/ghpvc/?username=imanmajdabadi-js&amp;label=PROFILE+VIEWS&amp;color=6d4aff&amp;style=for-the-badge" alt="Profile views" /></a>
  <a href="https://github.com/imanmajdabadi-js"><img src="https://img.shields.io/github/followers/imanmajdabadi-js?style=for-the-badge&amp;logo=github&amp;label=Followers&amp;labelColor=1a1530&amp;color=6d4aff" alt="GitHub followers" /></a>
  <img src="https://img.shields.io/badge/Open%20to%20Work-Available-22c55e?style=for-the-badge&amp;labelColor=1a1530" alt="Open to work" />
</p>

<br />

<img src="./assets/achievements.svg" width="100%" alt="GitHub achievements — 299+ contributions, 14-day longest streak, 49 commits last year, 12 public repositories, 4 live products, #1 bootcamp rank" />

<br /><br />

<p align="center">
  <a href="https://github.com/imanmajdabadi-js"><img src="{STATS_URL}" width="48%" alt="Iman's GitHub stats — stars, commits, PRs and rank" /></a>&nbsp;
  <a href="https://github.com/imanmajdabadi-js"><img src="{STREAK_URL}" width="48%" alt="Iman's GitHub streak — total contributions, current and longest streak" /></a>
</p>

<p align="center">
  <img src="{ACTIVITY_URL}" width="100%" alt="Contribution activity graph" />
</p>

<p align="center">
  <img src="{LANGS_URL}" width="48%" alt="Most used languages — TypeScript, CSS, JavaScript, HTML, Python" />&nbsp;
  <img src="./assets/focus.svg" width="48%" alt="Currently — building accessible React and Next.js interfaces, exploring AI-assisted workflows, open to frontend roles and freelance" />
</p>

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/imanmajdabadi-js/imanmajdabadi-js/output/github-snake-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/imanmajdabadi-js/imanmajdabadi-js/output/github-snake.svg" />
  <img src="https://raw.githubusercontent.com/imanmajdabadi-js/imanmajdabadi-js/output/github-snake-dark.svg" width="100%" alt="Snake animation eating the contribution graph" />
</picture>

<br /><br />

<img src="./assets/skills.svg" width="100%" alt="Tech Stack & Skills — TypeScript, React, Next.js, JavaScript, Tailwind CSS, Redux Toolkit, React Query, AI-Assisted Development" />

<br /><br />

<img src="{SKILLICONS_URL}" width="86%" alt="Tech stack icons — TypeScript, JavaScript, React, Next.js, Redux, Tailwind CSS, Vite, HTML, CSS, Node.js, Express, PostgreSQL, MongoDB, Prisma, GraphQL, Git, GitHub, Figma, Storybook, Jest, Vercel, Linux" />

<br /><br />

<img src="./assets/projects-header.svg" width="100%" alt="Featured Projects — click any card to open the live demo" />

<p align="center">
  <a href="https://rooz-mocha.vercel.app/"><img src="./assets/project-rooz.svg" width="48%" alt="Rooz — Persian PWA task manager. Open live demo" /></a>&nbsp;
  <a href="https://peygirino-panel.vercel.app/"><img src="./assets/project-peygirino.svg" width="48%" alt="Peygirino Panel — customer follow-up dashboard. Open live demo" /></a>
</p>

<p align="center">
  <a href="https://idicrop-challenge.vercel.app/"><img src="./assets/project-idicorp.svg" width="48%" alt="IDICorp Service Console — admin console and real-time playground. Open live demo" /></a>&nbsp;
  <a href="https://advanced-sticky-note.vercel.app/"><img src="./assets/project-sticky.svg" width="48%" alt="Advanced Sticky Note — infinite-canvas spatial notes. Open live demo" /></a>
</p>

<br />

<p align="center">
  <img src="./assets/about.svg" width="27.5%" alt="About Me — frontend developer in Tehran with a law background, 4+ years coding, 4 product teams, #1 bootcamp rank" />&nbsp;
  <img src="./assets/certifications.svg" width="35%" alt="Certifications — Seyyed Khandan Technical Complex (1398), Bamdad Institute of Science & Technology bootcamp (1401) and Top Student rank #1" />&nbsp;
  <a href="mailto:imanmajdabadifarahani@gmail.com"><img src="./assets/contact.svg" width="31%" alt="Let's Connect — email imanmajdabadifarahani@gmail.com, phone +98 912 718 7925, www.imanfarahani.com, LinkedIn, GitHub, Tehran Iran" /></a>
</p>

<br />

<img src="./assets/quote.svg" width="100%" alt="Quote: I came from law to code — so I care about the rules behind the interface, the logic in the details, and the people using it." />

<br /><br />

<p align="center">
  <a href="https://www.imanfarahani.com/"><b>Website</b></a> &nbsp;·&nbsp;
  <a href="mailto:imanmajdabadifarahani@gmail.com"><b>Email</b></a> &nbsp;·&nbsp;
  <a href="tel:+989127187925"><b>Phone</b></a> &nbsp;·&nbsp;
  <a href="https://www.linkedin.com/in/iman-majdabadi-farahani/"><b>LinkedIn</b></a> &nbsp;·&nbsp;
  <a href="https://github.com/imanmajdabadi-js"><b>GitHub</b></a>
</p>

<p align="center">
  <sub>Source code:
  <a href="https://github.com/imanmajdabadi-js/Rooz">Rooz</a> ·
  <a href="https://github.com/imanmajdabadi-js/peygirino-panel">Peygirino Panel</a> ·
  <a href="https://github.com/imanmajdabadi-js/idicrop-challenge">IDICorp</a> ·
  <a href="https://github.com/imanmajdabadi-js/advanced-sticky-note">Advanced Sticky Note</a></sub>
</p>

</div>
'''


# ------------------------------------------------------------------ main
def main() -> None:
    files = {
        "hero.svg": build_hero(),
        "typing.svg": build_typing(),
        "achievements.svg": build_achievements(),
        "focus.svg": build_focus(),
        "quote.svg": build_quote(),
        "skills.svg": build_skills(),
        "projects-header.svg": build_projects_header(),
        "about.svg": build_about(),
        "certifications.svg": build_certs(),
        "contact.svg": build_contact(),
    }
    for p in PROJECTS:
        files[p["file"]] = build_project_card(p)
    for name, content in files.items():
        (ASSETS / name).write_text(content, encoding="utf-8")
        print(f"wrote assets/{name}  ({len(content) // 1024} KB)")
    (ROOT / "README.md").write_text(build_readme(), encoding="utf-8")
    print("wrote README.md")


if __name__ == "__main__":
    main()
