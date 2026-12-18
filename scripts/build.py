#!/usr/bin/env python3
"""Builds the GitHub profile README and its SVG panels.

Run from anywhere:  python scripts/build.py
Every panel is sized for the GitHub README column (900px) so text renders crisp at 1:1.
If a photo exists in assets/images/ or assets/ it is embedded in the hero avatar.
"""
from __future__ import annotations

import base64
import math
import random
import re
from pathlib import Path
from xml.sax.saxutils import escape as esc

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS = Path(__file__).resolve().parent / "fonts"
ASSETS.mkdir(exist_ok=True)

# ------------------------------------------------------------------ palette
CARD_A = "#11111a"
CARD_B = "#0b0b11"
STROKE = "#28283a"
PILL_BG = "#171722"
PILL_STROKE = "#30304a"
TEXT = "#f5f5fb"
BODY = "#c4c5d8"
MUTED = "#9b9cb6"
DIM = "#77788f"
PURPLE = "#7c5cff"
PURPLE_L = "#a78bfa"
PURPLE_PALE = "#c9bbff"
GREEN = "#7ee787"

DISPLAY = "'Space Grotesk','Segoe UI','Helvetica Neue',Arial,sans-serif"
SANS = "'Inter','Segoe UI','Helvetica Neue',Arial,sans-serif"
MONO = "'JetBrains Mono',ui-monospace,Consolas,'Courier New',monospace"

FONT_FACES = [
    ("Inter", "inter.woff2", "100 900"),
    ("JetBrains Mono", "jetbrains-mono.woff2", "100 800"),
    ("Space Grotesk", "space-grotesk.woff2", "300 700"),
]

_FONT_SUBSET_CACHE: dict[tuple[str, str], str] = {}
try:  # optional: subset fonts per SVG to keep each asset tiny
    from fontTools import subset as _ft_subset
    from fontTools.ttLib import TTFont as _TTFont

    _HAVE_FONTTOOLS = True
except Exception:  # pragma: no cover
    _HAVE_FONTTOOLS = False


def _font_bytes_subset(filename: str, chars: str) -> bytes:
    from io import BytesIO

    font = _TTFont(FONTS / filename)
    opts = _ft_subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga", "calt"]
    opts.hinting = False
    opts.desubroutinize = True
    sub = _ft_subset.Subsetter(options=opts)
    sub.populate(text=chars)
    sub.subset(font)
    font.flavor = "woff2"
    buf = BytesIO()
    font.save(buf)
    return buf.getvalue()


def _font_face_css(chars: str) -> str:
    out = []
    for family, filename, weight in FONT_FACES:
        ck = (filename, chars)
        if ck not in _FONT_SUBSET_CACHE:
            if _HAVE_FONTTOOLS:
                raw = _font_bytes_subset(filename, chars)
            else:
                raw = (FONTS / filename).read_bytes()
            _FONT_SUBSET_CACHE[ck] = base64.b64encode(raw).decode("ascii")
        data = _FONT_SUBSET_CACHE[ck]
        out.append(
            f"@font-face{{font-family:'{family}';font-style:normal;font-weight:{weight};"
            f"src:url(data:font/woff2;base64,{data}) format('woff2');}}"
        )
    return "".join(out)


def _svg_chars(svg: str) -> str:
    import html as _html

    body = re.sub(r"<style>.*?</style>", "", svg, flags=re.S)
    body = _html.unescape(re.sub(r"<[^>]+>", " ", body))
    chars = {c for c in body if c >= " " and c != "\x7f"}
    chars |= set(" 0123456789")
    return "".join(sorted(chars))


BASE_CSS = """
@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:translateY(0)}}
@keyframes fadeIn{from{opacity:0}to{opacity:1}}
@keyframes bounceY{0%,100%{transform:translateY(0)}50%{transform:translateY(4px)}}
@media (prefers-reduced-motion: reduce){[style*="animation"]{animation:none !important}}
"""


def keep(inner: str) -> str:
    """Semantic wrapper: blocks that must stay dark regardless of viewer theme."""
    return inner


def finalize_svg(svg: str) -> str:
    """Embeds the per-SVG subset fonts. The cosmic palette is theme-independent by design."""
    fcss = _font_face_css(_svg_chars(svg))
    return svg.replace("/*__FONTS__*/", fcss).replace("/*__THEME_CSS__*/", "")


def svg_open(w: int, h: int, extra_defs: str = "", extra_css: str = "") -> str:
    css = BASE_CSS + extra_css
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none">
<defs>
<style>{css}/*__FONTS__*//*__THEME_CSS__*/</style>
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
def card_rect(w: int, h: int, rx: int = 20) -> str:
    return (
        f'<rect x="6" y="6" width="{w - 12}" height="{h - 12}" rx="{rx}" '
        f'fill="url(#card)" stroke="{STROKE}" stroke-width="1"/>'
    )


def text_width(s: str, size: float, factor: float = 0.61) -> float:
    return len(s) * size * factor


def pill(x: float, y: float, w: float, h: float, label: str, active: bool = False, size: float = 11.2) -> str:
    if active:
        fill, stroke, color = "url(#purple)", "#a78bfa", "#ffffff"
    else:
        fill, stroke, color = PILL_BG, PILL_STROKE, "#cfd0e2"
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h / 2:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1"/>'
        f'<text x="{x + w / 2:.1f}" y="{y + h / 2 + size * 0.36:.1f}" text-anchor="middle" font-family="{SANS}" font-size="{size}" font-weight="500" fill="{color}">{esc(label)}</text>'
    )


def pill_row(cx: float, y: float, labels: list[str], active: str | None = None, size: float = 11, h: float = 26, gap: float = 7) -> str:
    widths = [text_width(l, size) + 22 for l in labels]
    total = sum(widths) + gap * (len(labels) - 1)
    x = cx - total / 2
    out = []
    for label, w in zip(labels, widths):
        out.append(pill(x, y, w, h, label, active == label, size))
        x += w + gap
    return "".join(out)


_PHOTO_CACHE: dict[int, bytes] = {}


def _photo_bytes(size: int = 320) -> bytes | None:
    """Square, compressed JPEG for the avatars. Uses PIL when available."""
    if size in _PHOTO_CACHE:
        return _PHOTO_CACHE[size]
    candidates: list[Path] = []
    for folder in (ASSETS / "images", ASSETS):
        if folder.exists():
            for ext in ("jpg", "jpeg", "png", "webp"):
                candidates += sorted(folder.glob(f"profile.{ext}"))
    if not candidates:
        imgs = []
        for folder in (ASSETS / "images", ASSETS):
            if folder.exists():
                imgs += [p for p in sorted(folder.iterdir()) if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")]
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
        im = im.crop((left, top, left + side, top + side)).resize((size, size), Image.LANCZOS)
        buf = BytesIO()
        im.save(buf, format="JPEG", quality=86, optimize=True)
        raw = buf.getvalue()
    except Exception as exc:  # PIL missing or decode issue -> embed original
        print(f"avatar: using original {src.name} ({exc})")
    _PHOTO_CACHE[size] = raw
    return raw


def avatar(x: float, y: float, r: float) -> str:
    raw = _photo_bytes(max(72, min(320, int(r * 4))))
    cid = f"av{int(x)}{int(y)}"
    if raw is not None:
        b64 = base64.b64encode(raw).decode("ascii")
        return (
            f'<clipPath id="{cid}"><circle cx="{x}" cy="{y}" r="{r}"/></clipPath>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="#1b1631"/>'
            f'<image href="data:image/jpeg;base64,{b64}" x="{x - r}" y="{y - r}" width="{2 * r}" height="{2 * r}" '
            f'preserveAspectRatio="xMidYMid slice" clip-path="url(#{cid})"/>'
            f'<circle cx="{x}" cy="{y}" r="{r}" stroke="url(#ring)" stroke-width="2.5"/>'
        )
    return (
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="#1b1631"/>'
        f'<circle cx="{x}" cy="{y}" r="{r}" stroke="url(#ring)" stroke-width="2.5"/>'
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
            out.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}" opacity="{o:.2f}" '
                f'style="animation:twinkle {dur:.1f}s ease-in-out infinite;animation-delay:-{delay:.1f}s"/>'
            )
        else:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}" opacity="{o:.2f}"/>')
    return "".join(out)


def polyhedron(cx: float, cy: float, r: float, rot: tuple[float, float], opacity: float = 0.4) -> str:
    phi = (1 + math.sqrt(5)) / 2
    verts = []
    for a in (-1, 1):
        for b in (-phi, phi):
            verts += [(0, a, b), (a, b, 0), (b, 0, a)]
    n = math.sqrt(1 + phi * phi)
    verts = [(x / n, y / n, z / n) for x, y, z in verts]
    rx, ry = rot
    pts = []
    for x, y, z in verts:
        y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
        x, z = x * math.cos(ry) + z * math.sin(ry), -x * math.sin(ry) + z * math.cos(ry)
        pts.append((cx + x * r, cy + y * r, z))
    pairs = []
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            pairs.append((math.dist(verts[i], verts[j]), i, j))
    pairs.sort()
    lines = []
    for _, i, j in pairs[:30]:
        lines.append(
            f'<line x1="{pts[i][0]:.1f}" y1="{pts[i][1]:.1f}" x2="{pts[j][0]:.1f}" y2="{pts[j][1]:.1f}" '
            f'stroke="#a78bfa" stroke-width="0.8" opacity="{opacity}"/>'
        )
    dots = []
    for i, (px, py, _z) in enumerate(pts):
        dots.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{1.5 if i < 4 else 1.0}" fill="#ddd1ff" opacity="{min(0.9, opacity + 0.25):.2f}"/>')
    return "".join(lines + dots)


def constellation(cx: float, cy: float, scale: float) -> str:
    pts = [(-70, -10), (-30, -44), (18, -30), (52, -2), (24, 36), (-24, 42), (-52, 20)]
    pts = [(cx + x * scale, cy + y * scale) for x, y in pts]
    edges = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 0), (1, 5)]
    out = [f'<line x1="{pts[a][0]:.1f}" y1="{pts[a][1]:.1f}" x2="{pts[b][0]:.1f}" y2="{pts[b][1]:.1f}" stroke="#8b5cf6" stroke-width="0.8" opacity="0.35"/>' for a, b in edges]
    out += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.8" fill="#d8ccff" opacity="0.75"/>' for x, y in pts]
    return "".join(out)


# ------------------------------------------------------------------ INTRO / FUSION BOOT (900 x 400)
def build_preloader() -> str:
    """Cinematic four-core fusion intro: LAW x FRONTEND x AI x MOTION -> one engineer."""
    W, H = 900, 400
    T = 6.4  # master timeline (s) — after this the scene settles into ambient loop

    css: list[str] = [
        "@keyframes inRise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:translateY(0)}}",
        "@keyframes inFade{from{opacity:0}to{opacity:1}}",
        "@keyframes inPop{0%{opacity:0;transform:scale(.35)}70%{opacity:1;transform:scale(1.12)}100%{opacity:1;transform:scale(1)}}",
        (
            "@keyframes inStamp{0%{opacity:0;transform:scale(2.05) rotate(-15deg)}"
            "55%{opacity:1;transform:scale(.94) rotate(-5deg)}78%{transform:scale(1.05) rotate(-5deg)}"
            "100%{opacity:1;transform:scale(1) rotate(-5deg)}}"
        ),
        "@keyframes inFlash{0%{opacity:0}35%{opacity:.62}100%{opacity:0}}",
        "@keyframes inScan{0%{transform:translateY(-60px)}100%{transform:translateY(440px)}}",
        "@keyframes inDraw{from{stroke-dashoffset:130}to{stroke-dashoffset:0}}",
        "@keyframes inDraw40{from{stroke-dashoffset:40}to{stroke-dashoffset:0}}",
        "@keyframes nucFuse{0%{transform:scale(1)}45%{transform:scale(1.3)}100%{transform:scale(1)}}",
        "@keyframes dotPulse{0%,100%{opacity:1}50%{opacity:.35}}",
        "@keyframes glowPulse{0%,100%{opacity:.35}50%{opacity:.75}}",
        "@keyframes driftA{0%{transform:translate(0,0)}100%{transform:translate(-40px,24px)}}",
        "@keyframes driftB{0%{transform:translate(0,0)}100%{transform:translate(30px,-22px)}}",
    ]

    def swap(name: str, t0: float, t1: float | None) -> str:
        p0 = t0 / T * 100
        p1 = min(100.0, (t0 + 0.05) / T * 100)
        if t1 is None:
            return f"@keyframes {name}{{0%,{p0:.2f}%{{opacity:0}}{p1:.2f}%,100%{{opacity:1}}}}"
        p2 = max(0.0, (t1 - 0.05) / T * 100)
        p3 = min(100.0, t1 / T * 100)
        return (
            f"@keyframes {name}{{0%,{p0:.2f}%{{opacity:0}}{p1:.2f}%,{p2:.2f}%{{opacity:1}}"
            f"{p3:.2f}%,100%{{opacity:0}}}}"
        )

    # stage caption slots above the progress bar
    stages = [
        ("stg0", 0.95, 1.95, "parsing law — LL.B &amp; LL.M"),
        ("stg1", 1.95, 3.00, "compiling interfaces — React · TS · Next.js"),
        ("stg2", 3.00, 3.95, "warming agents — LLM workflows"),
        ("stg3", 3.95, 4.70, "rendering motion — 3D &amp; WebGL"),
        ("stg4", 4.70, 5.40, "issuing verdict — case 1402"),
        ("stg5", 5.40, None, "fusion complete — ready"),
    ]
    for name, t0, t1, _ in stages:
        css.append(swap(name, t0, t1))

    # percentage counter slots (single visible at a time)
    pcts = [("0%", 1.0), ("23%", 1.9), ("45%", 2.8), ("68%", 3.6), ("86%", 4.5), ("100%", 5.4)]
    for i, (label, t0) in enumerate(pcts):
        t1 = pcts[i + 1][1] if i < len(pcts) - 1 else None
        css.append(swap(f"pct{i}", t0, t1))
    css = "".join(css)

    extras = (
        '<radialGradient id="auroraA"><stop offset="0" stop-color="#7c5cff" stop-opacity="0.32"/><stop offset="1" stop-color="#7c5cff" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="auroraP"><stop offset="0" stop-color="#f0abfc" stop-opacity="0.18"/><stop offset="1" stop-color="#f0abfc" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="scanG" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#a78bfa" stop-opacity="0"/><stop offset="0.5" stop-color="#c9bbff" stop-opacity="0.13"/>'
        '<stop offset="1" stop-color="#a78bfa" stop-opacity="0"/></linearGradient>'
    )

    s = [svg_open(W, H, extra_defs=extras, extra_css=css)]
    s.append(card_rect(W, H, rx=18))
    s.append('<g style="animation:driftA 14s ease-in-out infinite alternate"><ellipse cx="700" cy="80" rx="260" ry="120" fill="url(#auroraA)"/></g>')
    s.append('<g style="animation:driftB 17s ease-in-out infinite alternate"><ellipse cx="170" cy="330" rx="230" ry="110" fill="url(#auroraP)"/></g>')
    s.append(starfield(W - 16, H - 12, seed=23, count=74, x0=8, animated=True))

    # HUD corner brackets (draw in)
    hud = (
        '<path d="M18 36 V18 H36" stroke-dasharray="40" stroke-dashoffset="0" style="animation:inDraw40 .5s .1s ease-out both"/>'
        '<path d="M864 18 H882 V36" stroke-dasharray="40" stroke-dashoffset="0" style="animation:inDraw40 .5s .2s ease-out both"/>'
        '<path d="M882 364 V382 H864" stroke-dasharray="40" stroke-dashoffset="0" style="animation:inDraw40 .5s .3s ease-out both"/>'
        '<path d="M36 382 H18 V364" stroke-dasharray="40" stroke-dashoffset="0" style="animation:inDraw40 .5s .4s ease-out both"/>'
    )
    s.append(f'<g stroke="#3d2d75" stroke-width="1.5" fill="none">{hud}</g>')

    # header
    s.append('<g style="animation:inRise .6s .15s cubic-bezier(.2,.7,.2,1) both">')
    s.append(f'<text x="40" y="46" font-family="{DISPLAY}" font-size="21" font-weight="700" fill="{TEXT}">IMAN.OS</text>')
    s.append(f'<text x="164" y="45" font-family="{MONO}" font-size="10" fill="{MUTED}">// fusion boot v3.0</text>')
    s.append("</g>")
    s.append(
        f'<text x="40" y="66" font-family="{MONO}" font-size="9.3" letter-spacing="1.6" fill="{PURPLE_PALE}" '
        'style="animation:inRise .6s .3s cubic-bezier(.2,.7,.2,1) both">fusing LAW &#215; FRONTEND &#215; AI &#215; MOTION</text>'
    )

    # availability pill
    s.append('<g style="animation:inFade .5s .5s both">')
    s.append('<rect x="726" y="30" width="150" height="26" rx="13" fill="#101a16" stroke="#22543d"/>')
    s.append('<circle cx="742" cy="43" r="3.2" fill="#34d399" style="animation:dotPulse 1.8s ease-in-out infinite"/>')
    s.append('<text x="752" y="46.6" font-family="' + MONO + '" font-size="9.4" font-weight="600" fill="#a7f3d0">AVAILABLE FOR WORK</text>')
    s.append("</g>")

    # ---------------- left boot log (lines persist, terminal history)
    logs = [
        (0.35, f'<tspan fill="{GREEN}">$</tspan> <tspan fill="#e2e2f0">./iman.os --boot --profile</tspan>'),
        (1.00, f'<tspan fill="{GREEN}">[ OK ]</tspan> <tspan fill="#fbbf24">core:LAW</tspan> <tspan fill="#cfd0e2">&#183; LL.B &amp; LL.M — International Law</tspan> <tspan fill="{GREEN}">&#10003;</tspan>'),
        (1.55, f'<tspan fill="{GREEN}">[ OK ]</tspan> <tspan fill="#7dd3fc">core:FRONTEND</tspan> <tspan fill="#cfd0e2">&#183; React &#183; TypeScript &#183; Next.js</tspan> <tspan fill="{GREEN}">&#10003;</tspan>'),
        (2.10, f'<tspan fill="{GREEN}">[ OK ]</tspan> <tspan fill="#c4b5fd">core:AI</tspan> <tspan fill="#cfd0e2">&#183; agents &#183; LLM &#183; RAG pipelines</tspan> <tspan fill="{GREEN}">&#10003;</tspan>'),
        (2.65, f'<tspan fill="{GREEN}">[ OK ]</tspan> <tspan fill="#f0abfc">core:MOTION</tspan> <tspan fill="#cfd0e2">&#183; 3D &#183; WebGL &#183; motion design</tspan> <tspan fill="{GREEN}">&#10003;</tspan>'),
        (4.50, f'<tspan fill="{GREEN}">$</tspan> <tspan fill="{PURPLE_PALE}">verdict --issue</tspan> <tspan fill="#cfd0e2">&#8594;</tspan> <tspan fill="#86efac">APPROVED &#183; open to work</tspan>'),
    ]
    for i, (t0, content) in enumerate(logs):
        s.append(
            f'<text x="40" y="{108 + i * 21}" font-family="{MONO}" font-size="10.2" fill="{BODY}" '
            f'style="animation:inRise .45s {t0}s cubic-bezier(.2,.7,.2,1) both">{content}</text>'
        )

    # ---------------- fusion diagram (right stage)
    NX, NY = 660, 206
    cores = [
        # cx, cy, name, detail, ring color, tint, mount time
        (556, 128, "LAW", "LL.B &#183; LL.M", "#fbbf24", "#33270f", "#715a1e", 0.90),
        (764, 128, "FRONTEND", "React &#183; TS &#183; Next.js", "#7dd3fc", "#102a3a", "#1e4c66", 1.45),
        (556, 284, "AI", "agents &#183; LLM", "#c4b5fd", "#1c1636", "#4c3a8a", 2.00),
        (764, 284, "MOTION", "3D &#183; WebGL", "#f0abfc", "#301b3b", "#6a3a7a", 2.55),
    ]
    label_pos = [556, 88], [764, 88], [556, 324], [764, 324]

    # link lines (under the rest of the diagram, drawn core -> nucleus)
    s_lines = []
    for idx, (cx, cy, name, detail, gcol, tint, accent, t0) in enumerate(cores):
        s_lines.append(
            f'<line x1="{cx}" y1="{cy}" x2="{NX}" y2="{NY}" stroke="#4c3a8a" stroke-width="1.1" stroke-dasharray="130" '
            'stroke-dashoffset="0" stroke-opacity="0.55" '
            f'style="animation:inDraw .5s {t0 + 0.42:.2f}s ease-out both"/>'
        )
    s.append("".join(s_lines))

    for idx, (cx, cy, name, detail, gcol, tint, accent, t0) in enumerate(cores):
        lx, ly = label_pos[idx]
        g = [f'<g style="transform-box:fill-box;transform-origin:center;animation:inPop .5s {t0}s cubic-bezier(.2,1.4,.4,1) both">']
        g.append(f'<circle cx="{cx}" cy="{cy}" r="30" fill="{tint}" stroke="none" opacity="0.55"/>')
        g.append(f'<circle cx="{cx}" cy="{cy}" r="22" fill="{tint}" stroke="{accent}" stroke-width="1.2"/>')
        g.append(
            f'<g><animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" '
            f'dur="7s" repeatCount="indefinite"/><circle cx="{cx}" cy="{cy}" r="22" stroke="{gcol}" stroke-width="2" '
            'stroke-linecap="round" stroke-dasharray="26 112" fill="none" opacity="0.85"/></g>'
        )
        # glyph (centered on core)
        gl = [f'<g transform="translate({cx} {cy})" style="transform-box:fill-box;transform-origin:center;animation:inFade .4s {t0 + 0.18:.2f}s both">']
        if name == "LAW":
            gl.append('<g stroke="#fbbf24" stroke-width="1.5" fill="none" stroke-linecap="round">'
                      '<path d="M0 -9 V8"/><path d="M-9 -6 H9"/>'
                      '<path d="M-9 -6 L-12.5 2 M-9 -6 L-5.5 2"/><path d="M9 -6 L5.5 2 M9 -6 L12.5 2"/>'
                      '<path d="M-12.5 2 A3.5 3.5 0 0 0 -5.5 2"/><path d="M5.5 2 A3.5 3.5 0 0 0 12.5 2"/>'
                      '<path d="M-4 8 H4"/></g>')
        elif name == "FRONTEND":
            gl.append('<g stroke="#7dd3fc" stroke-width="1.35" fill="none">'
                      '<ellipse rx="10" ry="4.1"/><ellipse rx="10" ry="4.1" transform="rotate(60)"/>'
                      '<ellipse rx="10" ry="4.1" transform="rotate(120)"/></g>'
                      '<circle r="1.9" fill="#7dd3fc"/>')
        elif name == "AI":
            gl.append('<path d="M-8 -6 L0 0 L-8 6 M0 0 L8 -5 M0 0 L8 5" stroke="#c4b5fd" stroke-width="1.1" fill="none"/>'
                      '<g fill="#c4b5fd"><circle cx="-8" cy="-6" r="1.8"/><circle cx="-8" cy="6" r="1.8"/>'
                      '<circle cx="0" cy="0" r="2.1"/><circle cx="8" cy="-5" r="1.8"/><circle cx="8" cy="5" r="1.8"/></g>')
        else:
            gl.append('<path d="M0 -10 L8.7 -5 L8.7 5 L0 10 L-8.7 5 L-8.7 -5 Z M8.7 -5 L0 0 L-8.7 -5 M0 0 L0 10" '
                      'stroke="#f0abfc" stroke-width="1.3" fill="none" stroke-linejoin="round"/>')
        gl.append("</g>")
        g.append("".join(gl))
        # verified tick (outer group positions, inner group animates)
        g.append(
            f'<g transform="translate({cx + 17} {cy + 17})"><g style="transform-box:fill-box;transform-origin:center;'
            f'animation:inPop .4s {t0 + 0.6:.2f}s cubic-bezier(.2,1.5,.4,1) both">'
            '<circle r="6.5" fill="#11291c" stroke="#245c3a" stroke-width="1.2"/>'
            '<path d="M-3 0.2 L-0.8 2.4 L3 -2.6" stroke="#86efac" stroke-width="1.7" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g></g>'
        )
        g.append("</g>")
        s.append("".join(g))
        # label capsule
        cap = [f'<g style="animation:inRise .45s {t0 + 0.3:.2f}s cubic-bezier(.2,.7,.2,1) both">']
        cap.append(f'<rect x="{lx - 59}" y="{ly - 13}" width="118" height="26" rx="13" fill="#13131d" stroke="#25263a"/>')
        cap.append(f'<text x="{lx}" y="{ly - 2.5}" text-anchor="middle" font-family="{MONO}" font-size="8.8" font-weight="700" letter-spacing="1.2" fill="{gcol}">{name}</text>')
        cap.append(f'<text x="{lx}" y="{ly + 9}" text-anchor="middle" font-family="{SANS}" font-size="8" fill="#9b9cb6">{detail}</text>')
        cap.append("</g>")
        s.append("".join(cap))

    # ---------------- nucleus (fusion target)
    s.append('<g style="transform-box:fill-box;transform-origin:center;animation:inFade .5s .9s both, nucFuse .9s 3.25s cubic-bezier(.2,.8,.3,1) both">')
    s.append(f'<circle cx="{NX}" cy="{NY}" r="34" fill="url(#glow)" style="animation:glowPulse 3.4s ease-in-out infinite"/>')
    s.append(
        f'<g><animateTransform attributeName="transform" type="rotate" from="0 {NX} {NY}" to="360 {NX} {NY}" dur="16s" repeatCount="indefinite"/>'
        f'<circle cx="{NX}" cy="{NY}" r="34" stroke="#4c3a8a" stroke-width="1" stroke-dasharray="3 7" fill="none"/></g>'
    )
    s.append(f'<circle cx="{NX}" cy="{NY}" r="21" fill="#1b1631" stroke="#4c3a8a" stroke-width="1.2"/>')
    s.append(f'{polyhedron(NX, NY, 15, (0.5, 0.35), 0.6)}')
    s.append(f'<g style="animation:inFade .7s 3.35s both">{avatar(NX, NY, 16)}</g>')
    s.append("</g>")

    # fusion shockwaves (SMIL, one-shot, end frozen at opacity 0)
    for begin in ("3.3s", "3.48s"):
        s.append(
            f'<circle cx="{NX}" cy="{NY}" r="24" stroke="#a78bfa" stroke-width="1.6" fill="none" opacity="0">'
            f'<animate attributeName="r" values="24;165" begin="{begin}" dur="0.9s" fill="freeze"/>'
            f'<animate attributeName="opacity" values="0.8;0" begin="{begin}" dur="0.9s" fill="freeze"/>'
            "</circle>"
        )

    # fusion flash
    s.append(f'<rect width="{W}" height="{H}" fill="#c9bbff" opacity="0" style="animation:inFlash .5s 3.3s both"/>')

    # verdict stamp (lands on the nucleus)
    st = ['<g transform="translate(660 206)"><g style="transform-box:fill-box;transform-origin:center;animation:inStamp .55s 4.75s cubic-bezier(.25,1,.3,1) both">']
    st.append('<rect x="-105" y="-26" width="210" height="52" rx="9" fill="#11291c" opacity="0.93" stroke="#34d399" stroke-width="1.8"/>')
    st.append('<rect x="-99" y="-20" width="198" height="40" rx="6" fill="none" stroke="#245c3a" stroke-width="1" stroke-dasharray="4 3"/>')
    st.append(f'<text x="0" y="-3" text-anchor="middle" font-family="{DISPLAY}" font-size="13.5" font-weight="700" letter-spacing="1.5" fill="#86efac">VERDICT: APPROVED</text>')
    st.append(f'<text x="0" y="14" text-anchor="middle" font-family="{MONO}" font-size="8.6" fill="#a7f3d0">frontend engineer &#183; ai builder</text>')
    st.append("</g></g>")
    s.append("".join(st))

    # scanline sweep
    s.append(f'<rect x="0" y="-60" width="{W}" height="36" fill="url(#scanG)" style="animation:inScan 6.5s linear infinite"/>')

    # progress: stage caption + bar + percent
    for i, (name, t0, _t1, label) in enumerate(stages):
        base = "1" if i == len(stages) - 1 else "0"
        s.append(
            f'<text x="40" y="344" font-family="{MONO}" font-size="8.8" letter-spacing="1.4" fill="{DIM}" opacity="{base}" '
            f'style="animation:{name} {T}s linear both">// {label}</text>'
        )
    s.append('<rect x="40" y="352" width="560" height="6" rx="3" fill="#25263a"/>')
    s.append(
        '<rect x="40" y="352" width="0" height="6" rx="3" fill="url(#purple)">'
        '<animate attributeName="width" values="0;560" keyTimes="0;1" calcMode="spline" keySplines="0.3 0.1 0.3 1" '
        'begin="0.9s" dur="4.5s" fill="freeze"/></rect>'
    )
    for i, (label, t0) in enumerate(pcts):
        t1 = pcts[i + 1][1] if i < len(pcts) - 1 else None
        base = "1" if t1 is None else "0"
        s.append(
            f'<text x="610" y="359" font-family="{MONO}" font-size="11" font-weight="600" fill="{PURPLE_PALE}" opacity="{base}" '
            f'style="animation:pct{i} {T}s linear both">{label}</text>'
        )

    # corners + scroll hint
    s.append(f'<text x="40" y="381" font-family="{MONO}" font-size="8.8" fill="{DIM}">Tehran, IR &#183; UTC+3:30 &#183; github.com/imanmajdabadi-js</text>')
    s.append(
        f'<g style="animation:inRise .5s 5.8s cubic-bezier(.2,.7,.2,1) both"><text x="838" y="371" text-anchor="end" '
        f'font-family="{MONO}" font-size="9.6" letter-spacing="2" fill="{PURPLE_PALE}">SCROLL TO BEGIN</text></g>'
    )
    s.append(
        '<g style="animation:inRise .5s 5.9s both"><g style="animation:bounceY 1.8s ease-in-out infinite">'
        '<path d="M845 366 l5 5 5 -5" stroke="' + PURPLE_L + '" stroke-width="1.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g></g>'
    )

    s.append("</svg>")
    return "".join(s)

# ------------------------------------------------------------------ HERO (900 x 520)
HERO_CSS = """
@keyframes twinkle{0%,100%{opacity:.18}50%{opacity:.95}}
@keyframes floaty{0%,100%{transform:translate(0,0)}50%{transform:translate(-3px,-7px)}}
@keyframes blink{0%,45%{opacity:1}50%,95%{opacity:0}100%{opacity:1}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.3}}
@keyframes sweep{0%{transform:translateY(0)}100%{transform:translateY(216px)}}
@keyframes glowPulse{0%,100%{opacity:.15}50%{opacity:.65}}
@keyframes tpulse{0%,100%{opacity:.25}50%{opacity:1}}
@keyframes driftA{0%{transform:translate(0,0)}100%{transform:translate(-46px,26px)}}
@keyframes driftB{0%{transform:translate(0,0)}100%{transform:translate(36px,-30px)}}
@keyframes driftC{0%{transform:translate(0,0)}100%{transform:translate(-24px,-22px)}}
"""


def build_hero() -> str:
    W, H = 900, 520
    extras = (
        '<linearGradient id="sweepGrad" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#8b5cf6" stop-opacity="0"/><stop offset="0.5" stop-color="#a78bfa" stop-opacity="0.15"/>'
        '<stop offset="1" stop-color="#8b5cf6" stop-opacity="0"/></linearGradient>'
        '<radialGradient id="auroraA"><stop offset="0" stop-color="#7c5cff" stop-opacity="0.36"/><stop offset="1" stop-color="#7c5cff" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="auroraB"><stop offset="0" stop-color="#38bdf8" stop-opacity="0.22"/><stop offset="1" stop-color="#38bdf8" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="auroraC"><stop offset="0" stop-color="#f0abfc" stop-opacity="0.2"/><stop offset="1" stop-color="#f0abfc" stop-opacity="0"/></radialGradient>'
        '<clipPath id="heroRightClip"><rect x="300" y="10" width="590" height="500" rx="16"/></clipPath>'
        '<clipPath id="termClip"><rect x="628" y="204" width="242" height="252" rx="13"/></clipPath>'
    )
    s = [svg_open(W, H, extra_defs=extras, extra_css=HERO_CSS)]
    s.append(card_rect(W, H))
    s.append(f'<line x1="300" y1="26" x2="300" y2="{H - 26}" stroke="#222234" stroke-width="1"/>')
    s.append(f'<ellipse cx="610" cy="10" rx="360" ry="170" fill="url(#glow)" opacity="0.55"/>')

    # ---------------- left rail
    s.append('<circle cx="58" cy="58" r="37" stroke="#3d2d75" stroke-width="1" stroke-dasharray="2 6" opacity="0.7"/>')
    s.append('<g><animateTransform attributeName="transform" type="rotate" from="0 58 58" to="360 58 58" dur="10s" repeatCount="indefinite"/><circle cx="58" cy="21" r="2.3" fill="#a78bfa"/></g>')
    s.append(avatar(58, 58, 30))
    s.append(f'<text x="102" y="53" font-family="{DISPLAY}" font-size="14.5" font-weight="600" letter-spacing="2.2" fill="#f0f0f8">IMAN FARAHANI</text>')
    s.append(f'<text x="102" y="72" font-family="{SANS}" font-size="10" font-weight="500" letter-spacing="1.3" fill="{PURPLE_L}">FRONTEND DEV · TEHRAN</text>')

    s.append(f'<text x="26" y="140" font-family="{DISPLAY}" font-size="37" font-weight="700" fill="{TEXT}" style="animation:rise .7s cubic-bezier(.2,.7,.2,1) both">Frontend</text>')
    s.append(f'<text x="26" y="183" font-family="{DISPLAY}" font-size="37" font-weight="700" fill="{TEXT}" style="animation:rise .7s .07s cubic-bezier(.2,.7,.2,1) both">Developer &amp;</text>')
    s.append(f'<text x="26" y="226" font-family="{DISPLAY}" font-size="37" font-weight="700" fill="url(#purpleText)" style="animation:rise .7s .14s cubic-bezier(.2,.7,.2,1) both">AI Builder</text>')

    desc = [
        "Precise, performant interfaces",
        "with React, TypeScript &amp; Next.js —",
        "clean engineering, accelerated",
        "by AI-powered workflows.",
    ]
    for i, line in enumerate(desc):
        s.append(f'<text x="26" y="{266 + i * 21}" font-family="{SANS}" font-size="13.6" fill="{BODY}">{line}</text>')

    features = ["Clean Architecture", "Pixel-Perfect UI", "Accessible &amp; Responsive", "AI-Accelerated Workflow"]
    for i, label in enumerate(features):
        fy = 372 + i * 26
        s.append(f'<rect x="26" y="{fy - 12}" width="17" height="17" rx="5" fill="#1c1735" stroke="#3d2d75"/>')
        s.append(f'<path d="M34.5 {fy - 8.5} l4 4.5 -4 4.5 -4 -4.5 z" fill="{PURPLE_L}"/>')
        s.append(f'<text x="53" y="{fy + 1}" font-family="{SANS}" font-size="13.2" font-weight="500" fill="#dedeec">{label}</text>')

    s.append(f'<text x="26" y="489" font-family="{MONO}" font-size="10.5" fill="{DIM}">Tehran, IR · Remote-friendly</text>')

    # ---------------- right stage
    s.append('<g clip-path="url(#heroRightClip)">')
    s.append('<g style="animation:driftA 13s ease-in-out infinite alternate"><ellipse cx="700" cy="132" rx="240" ry="140" fill="url(#auroraA)"/></g>')
    s.append('<g style="animation:driftB 16s ease-in-out infinite alternate"><ellipse cx="830" cy="360" rx="220" ry="150" fill="url(#auroraB)"/></g>')
    s.append('<g style="animation:driftC 19s ease-in-out infinite alternate"><ellipse cx="470" cy="430" rx="200" ry="120" fill="url(#auroraC)"/></g>')
    s.append(starfield(890, 510, seed=11, count=92, x0=300, animated=True))
    s.append(constellation(612, 46, 0.44))
    s.append(f'<g style="animation:floaty 7s ease-in-out infinite">{polyhedron(812, 112, 38, (0.5, 0.35), 0.42)}</g>')
    s.append('</g>')

    # top bar
    s.append(f'<text x="322" y="45" font-family="{MONO}" font-size="16" font-weight="600" fill="{PURPLE_L}">&lt;/&gt;</text>')
    s.append(f'<rect x="322" y="56" width="250" height="28" rx="14" fill="{PILL_BG}" stroke="{PILL_STROKE}"/>')
    s.append(f'<circle cx="338" cy="70" r="3.2" fill="{PURPLE_L}"/>')
    s.append(f'<text x="348" y="74" font-family="{SANS}" font-size="11.6" font-weight="500" fill="#d9daeb">Frontend Developer · AI-Assisted</text>')

    s.append('<rect x="738" y="28" width="132" height="28" rx="14" fill="#101a16" stroke="#22543d"/>')
    s.append('<circle cx="754" cy="42" r="3.2" fill="#34d399" style="animation:pulse 1.8s ease-in-out infinite"/>')
    s.append(f'<text x="764" y="46" font-family="{SANS}" font-size="11" font-weight="500" fill="#a7f3d0">Available for work</text>')

    # headline
    s.append(f'<text x="322" y="142" font-family="{DISPLAY}" font-size="40" font-weight="700" fill="{TEXT}" style="animation:rise .75s .12s cubic-bezier(.2,.7,.2,1) both">Frontend Developer</text>')
    s.append(f'<text x="322" y="190" font-family="{DISPLAY}" font-size="40" font-weight="700" fill="{TEXT}" style="animation:rise .75s .2s cubic-bezier(.2,.7,.2,1) both"><tspan fill="{PURPLE_L}">&amp;</tspan> Creative Engineer</text>')

    sub = [
        "I architect and ship accessible,",
        "high-performance interfaces — from",
        "design systems to production.",
    ]
    for i, line in enumerate(sub):
        s.append(f'<text x="322" y="{226 + i * 20}" font-family="{SANS}" font-size="13.8" fill="{BODY}">{line}</text>')

    # tech pills (2 rows)
    rows = [
        [("React", 50), ("TypeScript", 78), ("Next.js", 62), ("Redux", 50)],
        [("Tailwind", 68), ("Zustand", 62), ("React Query", 84), ("+ AI", 38)],
    ]
    for ri, row in enumerate(rows):
        px = 322
        for label, w in row:
            s.append(pill(px, 282 + ri * 32, w, 26, label, False, 11.2))
            px += w + 6

    # CTA buttons
    s.append('<rect x="318" y="348" width="296" height="50" rx="15" fill="none" stroke="#8b5cf6" style="animation:glowPulse 3.2s ease-in-out infinite"/>')
    s.append(f'<rect x="322" y="352" width="288" height="42" rx="11" fill="url(#purple)" filter="url(#shadow)"/>')
    s.append(f'<text x="466" y="378" text-anchor="middle" font-family="{SANS}" font-size="13.6" font-weight="600" fill="#ffffff">Visit imanfarahani.com  →</text>')
    s.append(f'<text x="322" y="425" font-family="{SANS}" font-size="11.8" font-weight="500" fill="{MUTED}"><tspan fill="{PURPLE_PALE}" font-weight="700">4</tspan> live products &#160;·&#160; <tspan fill="{PURPLE_PALE}" font-weight="700">4</tspan> teams &#160;·&#160; <tspan fill="{PURPLE_PALE}" font-weight="700">#1</tspan> bootcamp</text>')
    s.append(f'<text x="322" y="470" font-family="{MONO}" font-size="10.5" fill="{DIM}">portfolio: www.imanfarahani.com</text>')

    # terminal window
    t = []
    t.append('<rect x="628" y="204" width="242" height="252" rx="13" fill="#09090f" stroke="#2c2c42" filter="url(#shadow)"/>')
    t.append('<path d="M628 217 a13 13 0 0 1 13 -13 h216 a13 13 0 0 1 13 13 v13 h-242 z" fill="#12121c"/>')
    t.append('<line x1="628" y1="230" x2="870" y2="230" stroke="#242438"/>')
    for cx, c in [(643, "#ff5f57"), (655, "#febc2e"), (667, "#28c840")]:
        t.append(f'<circle cx="{cx}" cy="217" r="3.2" fill="{c}"/>')
    t.append(f'<text x="749" y="221" text-anchor="middle" font-family="{MONO}" font-size="10" fill="#7c7d94">iman@portfolio — zsh</text>')
    code = [
        (f'<tspan fill="{GREEN}">$</tspan> <tspan fill="#e8e8f3">whoami</tspan>'),
        (f'<tspan fill="{PURPLE_PALE}">&gt; Frontend Developer</tspan>'),
        (f'<tspan fill="{PURPLE_PALE}">&gt; &amp; Creative Engineer</tspan>'),
        (f'<tspan fill="{GREEN}">$</tspan> <tspan fill="#e8e8f3">ls -la skills/</tspan>'),
        (f'<tspan fill="#80829a">drwxr-xr-x</tspan>  <tspan fill="#e2e2f0">react/</tspan>    <tspan fill="#e2e2f0">next.js/</tspan>'),
        (f'<tspan fill="#80829a">drwxr-xr-x</tspan>  <tspan fill="#e2e2f0">typescript/</tspan> <tspan fill="#e2e2f0">tailwind/</tspan>'),
        (f'<tspan fill="#80829a">drwxr-xr-x</tspan>  <tspan fill="#e2e2f0">redux/</tspan>   <tspan fill="#e2e2f0">zustand/</tspan>'),
        (f'<tspan fill="#80829a">drwxr-xr-x</tspan>  <tspan fill="#e2e2f0">ai-tools/</tspan> <tspan fill="#e2e2f0">clean-code/</tspan>'),
        (f'<tspan fill="{GREEN}">#</tspan> <tspan fill="#a7f3d0">open to work ✓</tspan>'),
    ]
    cy = 252
    for txt in code:
        t.append(f'<text x="640" y="{cy}" font-family="{MONO}" font-size="10.6" fill="#dcdcea" xml:space="preserve">{txt}</text>')
        cy += 16.5
    t.append(f'<text x="640" y="{cy}" font-family="{MONO}" font-size="10.6" fill="{GREEN}">$</text>')
    t.append(f'<rect x="651" y="{cy - 10}" width="6" height="12" fill="{PURPLE_L}" style="animation:blink 1.1s steps(1) infinite"/>')
    t.append('<g clip-path="url(#termClip)"><rect x="630" y="232" width="238" height="32" fill="url(#sweepGrad)" style="animation:sweep 5.5s linear infinite"/></g>')
    s.append(keep("".join(t)))

    s.append(f'<text x="749" y="482" text-anchor="middle" font-family="{MONO}" font-size="9.2" letter-spacing="1.6" fill="{DIM}">SCROLL TO EXPLORE</text>')
    s.append(f'<g style="animation:bounceY 1.8s ease-in-out infinite"><path d="M743 490l6 6 6-6" stroke="{PURPLE_L}" stroke-width="1.8" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>')
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ TYPING STRIP (900 x 64)
def build_typing() -> str:
    W, H = 900, 64
    s = [svg_open(W, H, extra_css="@keyframes tpulse{0%,100%{opacity:.25}50%{opacity:1}}")]
    s.append(card_rect(W, H, rx=16))
    s.append(f'<text x="24" y="38" font-family="{MONO}" font-size="14" font-weight="500" fill="#e8e8f3"><tspan fill="{GREEN}">$</tspan> cat role.txt</text>')
    s.append('<line x1="180" y1="16" x2="180" y2="48" stroke="#2c2c42"/>')
    lines = [
        ("Frontend Developer crafting precise, performant UIs.", "#f4f4fa", 53),
        ("React · TypeScript · Next.js · accessible by default.", "#c9bbff", 54),
        ("Clean engineering, supercharged with AI workflows.", "#f4f4fa", 50),
    ]
    cw = 9.6
    for i, (txt, color, nchars) in enumerate(lines):
        width = nchars * cw
        cid = f"tc{i}"
        s.append(f'<clipPath id="{cid}"><rect x="194" y="12" width="0" height="40"><animate attributeName="width" dur="12s" repeatCount="indefinite" keyTimes="0;{i / 3:.4f};{i / 3 + 0.125:.4f};{i / 3 + 0.2917:.4f};{i / 3 + 0.3208:.4f};1" values="0;0;{width:.0f};{width:.0f};0;0"/></rect></clipPath>')
        s.append(f'<g clip-path="url(#{cid})"><text x="194" y="39" font-family="{MONO}" font-size="16" font-weight="500" fill="{color}">{txt}</text></g>')
    for k in range(3):
        s.append(f'<circle cx="{852 + k * 10}" cy="32" r="3" fill="{PURPLE_L}" style="animation:tpulse 1.2s ease-in-out infinite;animation-delay:{k * 0.18:.2f}s"/>')
    s.append(f'<text x="838" y="36" text-anchor="end" font-family="{MONO}" font-size="10" fill="{DIM}">live</text>')
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ ACHIEVEMENTS (900 x 166)
def build_achievements() -> str:
    W, H = 900, 166
    s = [svg_open(W, H)]
    s.append(card_rect(W, H))
    s.append('<ellipse cx="450" cy="6" rx="380" ry="110" fill="url(#glow)" opacity="0.4"/>')
    s.append(f'<text x="450" y="37" text-anchor="middle" font-family="{DISPLAY}" font-size="22" font-weight="700" fill="{TEXT}">GitHub Achievements</text>')
    s.append(f'<text x="450" y="55" text-anchor="middle" font-family="{SANS}" font-size="12" fill="{MUTED}">A snapshot of the work behind the pixels — live numbers are refreshed by the cards below.</text>')
    tiles = [
        ("★", "#c9bbff", "#1c1636", "#3d2d75", "299+", "Total Contributions"),
        ("▲", "#fbbf24", "#33270f", "#715a1e", "14", "Longest Streak · days"),
        ("↗", "#7dd3fc", "#102a3a", "#1e4c66", "94", "Commits · last year"),
        ("◆", "#a78bfa", "#221a44", "#46338a", "17", "Public Repositories"),
        ("✓", "#86efac", "#11291c", "#245c3a", "4", "Live Products Shipped"),
        ("1", "#f0abfc", "#301b3b", "#6a3a7a", "#1", "Bootcamp Class Rank"),
    ]
    gap = 8
    tw = (W - 40 - gap * 5) / 6
    y = 68
    for i, (glyph, gcolor, tint, accent, value, label) in enumerate(tiles):
        x = 20 + i * (tw + gap)
        cx = x + tw / 2
        tb = [f'<rect x="{x:.1f}" y="{y}" width="{tw:.1f}" height="86" rx="12" fill="#13131d" stroke="#25263a"/>']
        tb.append(f'<circle cx="{cx:.1f}" cy="{y + 21}" r="12" fill="{tint}" stroke="{accent}"/>')
        tb.append(f'<text x="{cx:.1f}" y="{y + 25}" text-anchor="middle" font-family="{DISPLAY}" font-size="11.5" font-weight="700" fill="{gcolor}">{glyph}</text>')
        tb.append(f'<text x="{cx:.1f}" y="{y + 52}" text-anchor="middle" font-family="{DISPLAY}" font-size="20" font-weight="700" fill="{TEXT}">{value}</text>')
        tb.append(f'<text x="{cx:.1f}" y="{y + 70}" text-anchor="middle" font-family="{SANS}" font-size="9.8" fill="{MUTED}">{label}</text>')
        s.append(f'<g style="animation:rise .55s cubic-bezier(.2,.7,.2,1) {i * 0.07:.2f}s both">{"".join(tb)}</g>')
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ FOCUS CARD (440 x 242 — matches top-langs aspect)
def build_focus() -> str:
    W, H = 440, 242
    s = [svg_open(W, H, extra_css="@keyframes tpulse{0%,100%{opacity:.25}50%{opacity:1}}")]
    s.append(card_rect(W, H))
    s.append(f'<text x="22" y="37" font-family="{DISPLAY}" font-size="21" font-weight="700" fill="{TEXT}">Currently</text>')
    s.append(f'<text x="22" y="53" font-family="{MONO}" font-size="9" letter-spacing="1.4" fill="{PURPLE_L}">NOW &amp; NEXT</text>')
    s.append('<circle cx="386" cy="31" r="3" fill="#34d399" style="animation:tpulse 1.8s ease-in-out infinite"/>')
    s.append(f'<text x="395" y="34.5" font-family="{MONO}" font-size="9.6" fill="#9596ad">online</text>')
    rows = [
        ("◆", "#1c1636", "#3d2d75", "#c9bbff", "Building", "React &amp; Next.js interfaces"),
        ("AI", "#231a3d", "#4c3a8a", "#c9bbff", "Exploring", "AI workflows &amp; prompt craft"),
        ("↗", "#102a3a", "#1e4c66", "#7dd3fc", "Growing", "architecture &amp; performance"),
        ("✓", "#11291c", "#245c3a", "#86efac", "Open to", "frontend roles &amp; freelance"),
    ]
    for i, (glyph, tint, accent, gcolor, title, line) in enumerate(rows):
        y = 64 + i * 34
        s.append(f'<rect x="22" y="{y}" width="260" height="31" rx="9" fill="#13131d" stroke="#232336"/>')
        s.append(f'<rect x="30" y="{y + 5}" width="21" height="21" rx="6" fill="{tint}" stroke="{accent}"/>')
        gs = 7.4 if len(glyph) > 1 else 10
        s.append(f'<text x="40.5" y="{y + 19}" text-anchor="middle" font-family="{DISPLAY}" font-size="{gs}" font-weight="700" fill="{gcolor}">{glyph}</text>')
        s.append(f'<text x="59" y="{y + 13}" font-family="{DISPLAY}" font-size="11.4" font-weight="600" fill="#f0f0f8">{title}</text>')
        s.append(f'<text x="59" y="{y + 25.5}" font-family="{SANS}" font-size="10.2" fill="{MUTED}">{line}</text>')
    s.append(f'<text x="22" y="222" font-family="{MONO}" font-size="9.6" fill="{DIM}">Tehran, IR · UTC+3:30 · remote-friendly</text>')
    # mini code card (always dark ink in both themes)
    mini_svg = ['<rect x="294" y="64" width="124" height="146" rx="10" fill="#0a0a10" stroke="#252536"/>']
    mini = [
        ("const dev = {", "#c9bbff"),
        ("  name: 'Iman',", "#e2e2f0"),
        ("  stack: [", "#e9e9f4"),
        ("    'React',", "#a78bfa"),
        ("    'Next.js',", "#a78bfa"),
        ("    'AI tools'", "#a78bfa"),
        ("  ],", "#e2e2f0"),
        ("  openToWork: true,", "#7ee787"),
        ("};", "#c9bbff"),
    ]
    for j, (ln, col) in enumerate(mini):
        mini_svg.append(f'<text x="304" y="{81 + j * 13.4:.1f}" font-family="{MONO}" font-size="8.4" fill="{col}">{ln}</text>')
    s.append(keep("".join(mini_svg)))
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ SKILLS (900 x 372)
SKILLS = [
    ("TS", "TypeScript", "4 years", "strict, typed APIs", "#3178c6", "#10203a", "#8fc4ff"),
    ("React", "React", "4 years", "hooks, patterns", "#61dafb", "#0d2731", "#7fe3ff"),
    ("N", "Next.js", "3 years", "App Router, SSR", "#ffffff", "#1b1b26", "#f1f1ff"),
    ("JS", "JavaScript", "5 years", "ES2023+", "#f7df1e", "#2f2c0f", "#ffe55c"),
    ("TW", "Tailwind CSS", "3 years", "design systems", "#38bdf8", "#102836", "#7dd3fc"),
    ("RTK", "Redux Toolkit", "3 years", "RTK Query, slices", "#a78bfa", "#221a44", "#c4b5fd"),
    ("RQ", "React Query", "2 years", "server state", "#ff4154", "#361720", "#ff9aa4"),
    ("AI", "AI-Assisted Dev", "2 years", "daily AI workflow", "#f0abfc", "#301b3b", "#f5c2ff"),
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
    W, H = 900, 372
    s = [svg_open(W, H)]
    s.append(card_rect(W, H))
    s.append('<ellipse cx="450" cy="8" rx="420" ry="150" fill="url(#glow)" opacity="0.5"/>')
    s.append(f'<text x="450" y="46" text-anchor="middle" font-family="{DISPLAY}" font-size="26" font-weight="700" fill="{TEXT}">Tech Stack &amp; Skills</text>')
    s.append(f'<text x="450" y="68" text-anchor="middle" font-family="{SANS}" font-size="12.6" fill="{MUTED}">The tools I use every day to turn product requirements into fast, reliable interfaces — 4+ years of hands-on delivery.</text>')
    s.append(pill_row(450, 86, ["Languages", "Frontend", "State & Data", "API & Fetching", "AI & Tooling"], active="Languages", size=11, h=26))

    x0, gap_x, gap_y = 20, 10, 10
    cw = (W - 2 * x0 - 3 * gap_x) / 4
    ch = 104
    y0 = 128
    for i, (glyph, name, years, desc, accent, tint, gcolor) in enumerate(SKILLS):
        col, row = i % 4, i // 4
        x = x0 + col * (cw + gap_x)
        y = y0 + row * (ch + gap_y)
        tb = [f'<rect x="{x:.1f}" y="{y}" width="{cw:.1f}" height="{ch}" rx="13" fill="#13131d" stroke="#25263a"/>']
        tb.append(f'<rect x="{x + 14:.1f}" y="{y + 16}" width="42" height="42" rx="11" fill="{tint}" stroke="{accent}" stroke-opacity="0.35"/>')
        tb.append(f'<g transform="translate({x + 35:.1f} {y + 37}) scale(1.17) translate(-18 -18)">{skill_icon(glyph, gcolor)}</g>')
        tb.append(f'<text x="{x + 68:.1f}" y="{y + 35}" font-family="{DISPLAY}" font-size="15" font-weight="600" fill="#f1f1fa">{esc(name)}</text>')
        tb.append(f'<text x="{x + 68:.1f}" y="{y + 53}" font-family="{SANS}" font-size="12" font-weight="500" fill="#b9bacd">{esc(years)}</text>')
        tb.append(f'<text x="{x + 68:.1f}" y="{y + 71}" font-family="{SANS}" font-size="10.8" fill="#8a8ba2">{esc(desc)}</text>')
        lit = 4 if years.startswith("4") else 3 if years.startswith("3") else 2
        for b in range(5):
            bx = x + cw - 16 - (4 - b) * 7
            tb.append(f'<rect x="{bx:.1f}" y="{y + ch - 16}" width="4" height="8" rx="1.5" fill="{PURPLE_L if b < lit else "#2a2a3e"}"/>')
        s.append(f'<g style="animation:rise .58s cubic-bezier(.2,.7,.2,1) {i * 0.06:.2f}s both">{"".join(tb)}</g>')
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ PROJECTS
PROJECTS = [
    {
        "file": "project-rooz.svg",
        "glyph": "R",
        "tint": "#1c1636",
        "accent": "#3d2d75",
        "gcolor": "#c9bbff",
        "title": "Rooz",
        "kicker": "Persian PWA Task Manager · Solo build",
        "tags": "React · TypeScript · Vite · Zustand · IndexedDB · PWA",
        "desc": [
            "A privacy-first, offline Persian task manager with a",
            "Jalali calendar, nested tasks and local-first storage —",
            "no backend, no tracking, installable PWA.",
        ],
        "repo": "imanmajdabadi-js/Rooz",
    },
    {
        "file": "project-peygirino.svg",
        "glyph": "P",
        "tint": "#102a3a",
        "accent": "#1e4c66",
        "gcolor": "#7dd3fc",
        "title": "Peygirino Panel",
        "kicker": "Customer Follow-up Dashboard · RTL",
        "tags": "Next.js · TypeScript · Redux Toolkit · RTK Query · i18n",
        "desc": [
            "A Persian RTL dashboard for service businesses — leads,",
            "follow-ups and sales opportunities in one clear view.",
            "Next.js App Router, Redux Toolkit, RTK Query &amp; i18n.",
        ],
        "repo": "imanmajdabadi-js/peygirino-panel",
    },
    {
        "file": "project-idicorp.svg",
        "glyph": "ID",
        "tint": "#11291c",
        "accent": "#245c3a",
        "gcolor": "#86efac",
        "title": "IDICorp Service Console",
        "kicker": "Admin Console & Real-time Playground",
        "tags": "Next.js · TypeScript · Redux · Tailwind · WebSocket",
        "desc": [
            "A secure service console with a debounced task",
            "workspace, per-module Error Boundaries and real-time",
            "WebSocket, Echo &amp; SSE endpoints. Built to stay reliable.",
        ],
        "repo": "imanmajdabadi-js/idicrop-challenge",
    },
    {
        "file": "project-sticky.svg",
        "glyph": "S",
        "tint": "#331a1a",
        "accent": "#6e3434",
        "gcolor": "#fca5a5",
        "title": "Advanced Sticky Note",
        "kicker": "Infinite-canvas Spatial Notes · Solo build",
        "tags": "React · TypeScript · Canvas API · Framer Motion · Zustand",
        "desc": [
            "An infinite-canvas sticky-note workspace with drag,",
            "resize, connectors and multi-select — Canvas-rendered",
            "with quadtree hit-testing and spring physics.",
        ],
        "repo": "imanmajdabadi-js/advanced-sticky-note",
    },
]


def build_projects_header() -> str:
    W, H = 900, 122
    s = [svg_open(W, H)]
    s.append(card_rect(W, H))
    s.append('<ellipse cx="450" cy="4" rx="400" ry="110" fill="url(#glow)" opacity="0.45"/>')
    s.append(f'<text x="450" y="44" text-anchor="middle" font-family="{DISPLAY}" font-size="26" font-weight="700" fill="{TEXT}">Featured Projects</text>')
    s.append(f'<text x="450" y="65" text-anchor="middle" font-family="{SANS}" font-size="12.4" fill="{MUTED}">Production work, bootcamp challenges and personal products — click any card to open the live demo.</text>')
    s.append(pill_row(450, 82, ["All Projects", "Next.js", "React", "TypeScript", "PWA", "Canvas & Interaction"], active="All Projects", size=10.8, h=26))
    s.append("</svg>")
    return "".join(s)


def build_project_card(p: dict) -> str:
    W, H = 440, 262
    s = [svg_open(W, H)]
    s.append(card_rect(W, H, rx=16))
    s.append('<g style="animation:rise .6s cubic-bezier(.2,.7,.2,1) both">')
    s.append(f'<ellipse cx="100" cy="14" rx="150" ry="62" fill="{p["accent"]}" opacity="0.24"/>')
    # icon tile
    s.append(f'<rect x="22" y="22" width="44" height="44" rx="12" fill="{p["tint"]}" stroke="{p["accent"]}"/>')
    s.append(f'<text x="44" y="50" text-anchor="middle" font-family="{DISPLAY}" font-size="17" font-weight="700" fill="{p["gcolor"]}">{esc(p["glyph"])}</text>')
    # title + kicker
    s.append(f'<text x="78" y="42" font-family="{DISPLAY}" font-size="19" font-weight="700" fill="{TEXT}">{esc(p["title"])}</text>')
    s.append(f'<text x="78" y="60" font-family="{SANS}" font-size="11.6" fill="{MUTED}">{esc(p["kicker"])}</text>')
    # live pill
    s.append('<rect x="318" y="22" width="94" height="28" rx="14" fill="#191433" stroke="#4c3a8a"/>')
    s.append('<circle cx="333" cy="36" r="2.8" fill="#34d399"/>')
    s.append(f'<text x="341" y="39.8" font-family="{SANS}" font-size="10.8" font-weight="600" fill="{PURPLE_PALE}">Live Demo</text>')
    # tags + description
    s.append(f'<text x="22" y="96" font-family="{MONO}" font-size="10.4" fill="{PURPLE_L}">{esc(p["tags"])}</text>')
    for i, line in enumerate(p["desc"]):
        s.append(f'<text x="22" y="{124 + i * 20}" font-family="{SANS}" font-size="13.4" fill="#b9bacd">{line}</text>')
    s.append("</g>")
    # footer
    s.append('<line x1="22" y1="198" x2="418" y2="198" stroke="#232336"/>')
    s.append(f'<text x="22" y="228" font-family="{SANS}" font-size="13.6" font-weight="600" fill="{PURPLE_L}">View live demo  →</text>')
    s.append(f'<text x="418" y="228" text-anchor="end" font-family="{MONO}" font-size="10.2" fill="{DIM}">{esc(p["repo"])}</text>')
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ CERTIFICATIONS (header + clickable cards)
CERTS = [
    {
        "file": "cert-mft.svg",
        "title": ["Web Design", "Course"],
        "issuer": "Seyyed Khandan Technical Complex",
        "meta": "2019 · HTML · CSS · JS",
        "site": "mftplus.com",
        "href": "https://mftplus.com/",
        "logo": ("Tehran Institute of Technology Emblem.png", (265, 10, 1025, 770)),
        "tint": "#0f2333", "accent": "#1f4d70", "gcolor": "#7dd3fc",
    },
    {
        "file": "cert-bamdad.svg",
        "title": ["HTML · CSS · JS", "Bootcamp"],
        "issuer": "Bamdad Institute of Science & Technology",
        "meta": "2023 · TOP STUDENT · RANKED #1",
        "site": "bamdad.co",
        "href": "https://www.bamdad.co/",
        "logo": ("Futuristic BAAMDAD Institute Logo.png", (1040, 130, 1660, 750)),
        "tint": "#11291c", "accent": "#2c6a52", "gcolor": "#86efac",
    },
]

_LOGO_CACHE: dict[str, str] = {}


def logo_data(name: str, box: tuple[int, int, int, int], size: int = 300) -> str:
    key = f"{name}:{box}:{size}"
    if key in _LOGO_CACHE:
        return _LOGO_CACHE[key]
    from io import BytesIO

    from PIL import Image

    im = Image.open(ASSETS / "logos" / name).convert("RGB").crop(box).resize((size, size), Image.LANCZOS)
    buf = BytesIO()
    im.save(buf, format="JPEG", quality=86, optimize=True)
    data = base64.b64encode(buf.getvalue()).decode("ascii")
    _LOGO_CACHE[key] = data
    return data


def build_certs() -> str:
    W, H = 900, 104
    s = [svg_open(W, H)]
    s.append(card_rect(W, H))
    s.append('<ellipse cx="450" cy="4" rx="380" ry="100" fill="url(#glow)" opacity="0.4"/>')
    s.append(f'<text x="450" y="46" text-anchor="middle" font-family="{DISPLAY}" font-size="26" font-weight="700" fill="{TEXT}">Certifications</text>')
    s.append(f'<text x="450" y="69" text-anchor="middle" font-family="{SANS}" font-size="12.4" fill="{MUTED}">Courses that launched my frontend path — click either card to visit the institute&#39;s website.</text>')
    s.append("</svg>")
    return "".join(s)


def build_cert_card(c: dict) -> str:
    W, H = 440, 224
    logo_name, box = c["logo"]
    b64 = logo_data(logo_name, box)
    clip = f"cert{c['file'].replace('.svg', '').replace('-', '')}Clip"
    extra_defs = f'<clipPath id="{clip}"><rect x="22" y="24" width="116" height="116" rx="18"/></clipPath>'
    s = [svg_open(W, H, extra_defs=extra_defs)]
    s.append(card_rect(W, H, rx=16))
    s.append(f'<rect x="22" y="24" width="116" height="116" rx="18" fill="{c["tint"]}"/>')
    s.append(f'<image href="data:image/jpeg;base64,{b64}" x="22" y="24" width="116" height="116" preserveAspectRatio="xMidYMid slice" clip-path="url(#{clip})"/>')
    s.append(f'<rect x="22" y="24" width="116" height="116" rx="18" fill="none" stroke="{c["accent"]}" stroke-width="1.4"/>')
    s.append(f'<text x="156" y="52" font-family="{DISPLAY}" font-size="21" font-weight="700" fill="{TEXT}">{esc(c["title"][0])}</text>')
    s.append(f'<text x="156" y="77" font-family="{DISPLAY}" font-size="21" font-weight="700" fill="{TEXT}">{esc(c["title"][1])}</text>')
    s.append(f'<text x="156" y="101" font-family="{SANS}" font-size="12" fill="{MUTED}">{esc(c["issuer"])}</text>')
    s.append(f'<text x="156" y="123" font-family="{MONO}" font-size="10" fill="{c["gcolor"]}">{esc(c["meta"])}</text>')
    s.append('<line x1="22" y1="158" x2="418" y2="158" stroke="#232336"/>')
    s.append(f'<text x="22" y="190" font-family="{SANS}" font-size="13.2" font-weight="600" fill="{c["gcolor"]}">Visit {esc(c["site"])}</text>')
    s.append(f'<circle cx="396" cy="184" r="14" fill="#14141e" stroke="{c["accent"]}"/>')
    s.append(f'<path d="M392 188l8-8M394 180h6v6" stroke="{c["gcolor"]}" stroke-width="1.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    s.append("</svg>")
    return "".join(s)


def cert_cards_html() -> str:
    cards = "&nbsp;\n  ".join(
        f'<a href="{c["href"]}"><img src="./assets/{c["file"]}" width="48%" '
        f'alt="Certification — {esc(" ".join(c["title"]))}, {esc(c["issuer"])} ({esc(c["meta"])}) — visit {esc(c["site"])}" /></a>'
        for c in CERTS
    )
    return f'<p align="center">\n  {cards}\n</p>'


# ------------------------------------------------------------------ ABOUT (900 x 232)
def build_about() -> str:
    W, H = 900, 232
    s = [svg_open(W, H)]
    s.append(card_rect(W, H))
    s.append('<ellipse cx="450" cy="4" rx="380" ry="110" fill="url(#glow)" opacity="0.4"/>')
    s.append(f'<text x="28" y="44" font-family="{DISPLAY}" font-size="26" font-weight="700" fill="{TEXT}">About Me</text>')
    s.append(f'<text x="28" y="62" font-family="{MONO}" font-size="10" letter-spacing="1.4" fill="{PURPLE_L}">FROM LAW TO CODE</text>')
    para = [
        "Frontend developer based in Tehran with a background in law",
        "(LL.B. &amp; LL.M. in International Law). I moved into software",
        "in 2023 and have since shipped products with teams at Golrang,",
        "Nami Gasht and Rashin Teb Salamat — building precise,",
        "accessible interfaces powered by AI-accelerated workflows.",
    ]
    for i, line in enumerate(para):
        s.append(f'<text x="28" y="{94 + i * 21}" font-family="{SANS}" font-size="13.8" fill="#b9bacd">{line}</text>')
    s.append('<line x1="592" y1="78" x2="592" y2="180" stroke="#232336"/>')
    stats = [("4+", "Years Coding"), ("4", "Product Teams"), ("#1", "Bootcamp Rank")]
    bw = (870 - 608 - 16) / 3
    for i, (val, label) in enumerate(stats):
        bx = 608 + i * (bw + 8)
        by = 78
        s.append(f'<g style="animation:rise .6s cubic-bezier(.2,.7,.2,1) {0.12 + i * 0.09:.2f}s both">')
        s.append(f'<rect x="{bx:.1f}" y="{by}" width="{bw:.1f}" height="102" rx="12" fill="#13131d" stroke="#25263a"/>')
        s.append(f'<text x="{bx + bw / 2:.1f}" y="{by + 48}" text-anchor="middle" font-family="{DISPLAY}" font-size="23" font-weight="700" fill="{TEXT}">{val}</text>')
        s.append(f'<text x="{bx + bw / 2:.1f}" y="{by + 68}" text-anchor="middle" font-family="{SANS}" font-size="9.6" fill="{MUTED}">{label}</text>')
        s.append("</g>")
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ CONTACT (header + clickable tiles)
def contact_glyph(kind: str, color: str) -> str:
    if kind == "mail":
        return '<rect x="1" y="3" width="14" height="10" rx="2"/><path d="M1.5 4l6.5 5 6.5-5"/>'
    if kind == "phone":
        return '<path d="M3 2.5c-.8.8-.9 2 .1 3.6 1.6 2.7 3.6 4.7 6.3 6.3 1.6 1 2.8.9 3.6.1l1-1.4c.4-.5.3-1-.2-1.4l-2-1.4c-.5-.3-1.1-.3-1.5.2l-.6.7c-1.3-.7-2.4-1.8-3.1-3.1l.7-.6c.5-.4.5-1 .2-1.5L5.4 2.8c-.4-.5-.9-.6-1.4-.2z"/>'
    if kind == "web":
        return '<circle cx="8" cy="8" r="6"/><ellipse cx="8" cy="8" rx="2.6" ry="6"/><path d="M2 8h12"/>'
    if kind == "linkedin":
        return f'<text x="8" y="11.5" text-anchor="middle" font-family="{DISPLAY}" font-size="9.5" font-weight="700" stroke="none" fill="{color}">in</text>'
    if kind == "github":
        return f'<text x="8" y="11" text-anchor="middle" font-family="{MONO}" font-size="7.6" font-weight="700" stroke="none" fill="{color}">GH</text>'
    if kind == "pin":
        return '<path d="M8 14.5s5-4.4 5-8a5 5 0 0 0-10 0c0 3.6 5 8 5 8z"/><circle cx="8" cy="6.5" r="1.8"/>'
    return ""


CONTACTS = [
    {"key": "website", "kind": "web", "tint": "#1c1636", "accent": "#3d2d75", "gcolor": "#c9bbff", "label": "WEBSITE", "value": "www.imanfarahani.com", "href": "https://www.imanfarahani.com/"},
    {"key": "email", "kind": "mail", "tint": "#102a3a", "accent": "#1e4c66", "gcolor": "#7dd3fc", "label": "EMAIL", "value": "imanmajdabadifarahani@gmail.com", "href": "mailto:imanmajdabadifarahani@gmail.com"},
    {"key": "linkedin", "kind": "linkedin", "tint": "#101f3a", "accent": "#2b4f8a", "gcolor": "#93c5fd", "label": "LINKEDIN", "value": "/in/iman-majdabadi-farahani", "href": "https://www.linkedin.com/in/iman-majdabadi-farahani/"},
    {"key": "github", "kind": "github", "tint": "#1b1b26", "accent": "#3a3a55", "gcolor": "#e2e2f0", "label": "GITHUB", "value": "@imanmajdabadi-js", "href": "https://github.com/imanmajdabadi-js"},
    {"key": "phone", "kind": "phone", "tint": "#11291c", "accent": "#245c3a", "gcolor": "#86efac", "label": "WHATSAPP · PHONE", "value": "+98 912 718 7925", "href": "https://wa.me/989127187925"},
    {"key": "location", "kind": "pin", "tint": "#301b3b", "accent": "#6a3a7a", "gcolor": "#f0abfc", "label": "LOCATION", "value": "Tehran, Iran", "href": "https://maps.google.com/?q=Tehran,+Iran"},
]


def build_contact_header() -> str:
    W, H = 900, 122
    s = [svg_open(W, H)]
    s.append(card_rect(W, H))
    s.append('<ellipse cx="450" cy="4" rx="400" ry="110" fill="url(#glow)" opacity="0.45"/>')
    s.append(f'<text x="450" y="44" text-anchor="middle" font-family="{DISPLAY}" font-size="26" font-weight="700" fill="{TEXT}">Let&#39;s Connect</text>')
    s.append(f'<text x="450" y="65" text-anchor="middle" font-family="{SANS}" font-size="12.4" fill="{MUTED}">Have a project, a role, or just want to say hi? Every card below is a direct link — pick your channel.</text>')
    s.append(pill_row(450, 82, ["All Channels", "Website", "Email", "LinkedIn", "GitHub", "Phone"], active="All Channels", size=10.8, h=26))
    s.append("</svg>")
    return "".join(s)


def build_contact_card(c: dict) -> str:
    W, H = 440, 94
    s = [svg_open(W, H)]
    s.append(card_rect(W, H, rx=16))
    s.append(f'<rect x="22" y="24" width="38" height="38" rx="11" fill="{c["tint"]}" stroke="{c["accent"]}"/>')
    s.append(
        f'<g transform="translate(30.4 32.4) scale(1.32)" stroke="{c["gcolor"]}" stroke-width="1.4" fill="none" '
        f'stroke-linecap="round" stroke-linejoin="round">{contact_glyph(c["kind"], c["gcolor"])}</g>'
    )
    s.append(f'<text x="74" y="37" font-family="{MONO}" font-size="9.4" letter-spacing="1.3" fill="{c["gcolor"]}">{esc(c["label"])}</text>')
    s.append(f'<text x="74" y="61" font-family="{SANS}" font-size="15.4" font-weight="600" fill="#f3f3fb">{esc(c["value"])}</text>')
    s.append(f'<circle cx="398" cy="43" r="14" fill="#14141e" stroke="{c["accent"]}"/>')
    s.append(f'<path d="M394 47l8-8M396 39h6v6" stroke="{c["gcolor"]}" stroke-width="1.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    s.append("</svg>")
    return "".join(s)


def contact_cards_html() -> str:
    out = []
    for i in range(0, len(CONTACTS), 2):
        pair = CONTACTS[i:i + 2]
        imgs = "&nbsp;\n  ".join(
            f'<a href="{c["href"]}"><img src="./assets/contact-{c["key"]}.svg" width="48%" '
            f'alt="{esc(c["label"].title())} — {esc(c["value"])} (click to open)" /></a>'
            for c in pair
        )
        out.append(f'<p align="center">\n  {imgs}\n</p>')
    return "\n\n".join(out)


# ------------------------------------------------------------------ QUOTE (900 x 108)
def build_quote() -> str:
    W, H = 900, 108
    s = [svg_open(W, H)]
    s.append(card_rect(W, H))
    s.append(f'<text x="28" y="76" font-family="{DISPLAY}" font-size="60" font-weight="700" fill="#3b2d75">&#8220;</text>')
    s.append(f'<text x="450" y="46" text-anchor="middle" font-family="{DISPLAY}" font-size="17.5" font-weight="500" fill="#ececf6">I came from law to code — so I care about the rules behind the interface,</text>')
    s.append(f'<text x="450" y="70" text-anchor="middle" font-family="{DISPLAY}" font-size="17.5" font-weight="500" fill="#ececf6">the logic in the details, and the people using it.</text>')
    s.append(f'<text x="450" y="92" text-anchor="middle" font-family="{MONO}" font-size="9.8" letter-spacing="1.3" fill="{PURPLE_L}">— IMAN FARAHANI · FROM LAW TO CODE</text>')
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
LIVE_STATUS_URL = (
    "https://raw.githubusercontent.com/imanmajdabadi-js/imanmajdabadi-js/status/live-status.svg"
)


def pic(src: str, alt: str, width: str | None = None) -> str:
    """Static image wrapped in <picture> so GitHub does not auto-link it to the file blob."""
    w = f' width="{width}"' if width else ""
    return f'<picture><img src="{src}"{w} alt="{esc(alt)}" /></picture>'


def case_file_html() -> str:
    return '''<details>
<summary><b>📂 Open Case File Nº 1402 — why a lawyer became a frontend engineer</b></summary>
<br />

> **Case Nº 1402 · Tehran District of Code**  
> *Plaintiff:* Curiosity &nbsp;·&nbsp; *Defendant:* Iman Majdabadi Farahani  
> *Charge:* abandoning a law career for `{ }`

**Exhibit A — The Law Years.** LL.B. and LL.M. in International Law. Trained to read dense rules, spot the edge case, and argue a clear case — a surprisingly transferable toolkit for architecture decisions, accessibility requirements, and debugging.

**Exhibit B — First Contact (2019).** Web Design course at Seyyed Khandan Technical Complex: HTML, CSS and JavaScript. The first time a blank page answered back.

**Exhibit C — The Switch (2023).** HTML · CSS · JS Bootcamp at Bamdad Institute of Science &amp; Technology — graduated **Top Student, Ranked #1**. Turned curiosity into a full-time craft.

**Exhibit D — Evidence of Shipping.** Frontend work with product teams at Golrang/Golpakhsh Aval (Nov 2023 – Nov 2024), Nami Gasht Iranian (Nov 2024 – Nov 2025) and Rashin Teb Salamat (Apr 2026 – Oct 2026) — plus 4 live products built with React, Next.js and TypeScript, shipped faster with AI-assisted workflows.

**The Verdict.** Guilty of caring too much about accessible, performant interfaces. Sentence: keep shipping clean code with teams that care about the details.

</details>

<details>
<summary><b>🎯 Choose your angle — what I bring to your team</b></summary>
<br />

| If you need a… | You get | Proof |
| :-- | :-- | :-- |
| **Frontend Engineer** | Production-ready React / Next.js / TypeScript interfaces — accessible, responsive and fast by default | 4 live products · 4+ years coding · 4 product teams |
| **AI-Accelerated Builder** | Faster delivery without sacrificing architecture — AI workflows folded into a clean engineering process | Daily AI-assisted development, shipped across multiple teams |
| **Product-minded Teammate** | A law-trained eye for rules, edge cases and clear communication — plus frontend craft | Law degree → self-driven switch → #1 bootcamp rank |

</details>'''


def build_readme() -> str:
    return f'''<div align="center">

<a name="top"></a>

{pic("./assets/preloader.svg", "IMAN.OS fusion boot — four cores fuse into one engineer: Law (LL.B & LL.M), Frontend (React, TypeScript, Next.js), AI agents, and 3D Motion. Verdict: approved — open to work.", "100%")}

<a href="https://www.imanfarahani.com/">
  <img src="./assets/hero.svg" width="100%" alt="Iman Majdabadi Farahani — Frontend Developer &amp; AI Builder. Animated aurora starfield hero with terminal window and a link to imanfarahani.com" />
</a>

{pic("./assets/typing.svg", "Typing animation: Frontend Developer crafting precise, performant UIs. React, TypeScript, Next.js. Clean engineering, supercharged with AI workflows.", "100%")}

<p align="center">
  <a href="#user-content-nav-projects"><kbd>01 · Projects</kbd></a>&nbsp;
  <a href="#user-content-nav-stack"><kbd>02 · Stack</kbd></a>&nbsp;
  <a href="#user-content-nav-case"><kbd>03 · Case File</kbd></a>&nbsp;
  <a href="#user-content-nav-certs"><kbd>04 · Certs</kbd></a>&nbsp;
  <a href="#user-content-nav-contact"><kbd>05 · Contact</kbd></a>
</p>

<br />

<p align="center">
  <a href="https://www.imanfarahani.com/"><img src="https://img.shields.io/badge/Website-imanfarahani.com-6d4aff?style=for-the-badge&amp;logo=googlechrome&amp;logoColor=white&amp;labelColor=1a1530" alt="Website" /></a>
  <a href="mailto:imanmajdabadifarahani@gmail.com"><img src="https://img.shields.io/badge/Email-Contact-c4b5fd?style=for-the-badge&amp;logo=gmail&amp;logoColor=white&amp;labelColor=1a1530" alt="Email" /></a>
  <a href="https://www.linkedin.com/in/iman-majdabadi-farahani/"><img src="https://img.shields.io/badge/LinkedIn-Connect-6d4aff?style=for-the-badge&amp;logo=linkedin&amp;logoColor=white&amp;labelColor=1a1530" alt="LinkedIn" /></a>
  <a href="https://github.com/imanmajdabadi-js"><img src="https://img.shields.io/badge/GitHub-@imanmajdabadi--js-181717?style=for-the-badge&amp;logo=github&amp;logoColor=white&amp;labelColor=1a1530" alt="GitHub" /></a>
</p>

<p align="center">
  {pic("https://komarev.com/ghpvc/?username=imanmajdabadi-js&amp;label=PROFILE+VIEWS&amp;color=6d4aff&amp;style=for-the-badge", "Profile views")}
  {pic("https://img.shields.io/github/followers/imanmajdabadi-js?style=for-the-badge&amp;logo=github&amp;label=Followers&amp;labelColor=1a1530&amp;color=6d4aff", "GitHub followers")}
  {pic("https://img.shields.io/badge/Open%20to%20Work-Available-22c55e?style=for-the-badge&amp;labelColor=1a1530", "Open to work")}
</p>

{pic(LIVE_STATUS_URL, "Live status — Tehran local time, open to work, and latest public activity; auto-refreshed every 30 minutes", "100%")}

<br />

{pic("./assets/achievements.svg", "GitHub achievements — 299+ contributions, 14-day longest streak, 94 commits last year, 17 public repositories, 4 live products, #1 bootcamp rank", "100%")}

<br /><br />

<p align="center">
  {pic(STATS_URL, "Iman's GitHub stats — stars, commits, PRs and rank", "48%")}&nbsp;
  {pic(STREAK_URL, "Iman's GitHub streak — total contributions, current and longest streak", "48%")}
</p>

<p align="center">
  {pic(ACTIVITY_URL, "Contribution activity graph", "100%")}
</p>

<p align="center">
  {pic(LANGS_URL, "Most used languages — TypeScript, CSS, JavaScript, HTML, Python", "48%")}&nbsp;
  {pic("./assets/focus.svg", "Currently — building React and Next.js interfaces, exploring AI workflows, open to frontend roles and freelance", "48%")}
</p>

<br />

{pic("https://raw.githubusercontent.com/imanmajdabadi-js/imanmajdabadi-js/output/github-snake-dark.svg", "Snake animation eating the contribution graph", "100%")}

<br /><br />

<a name="nav-stack"></a>

{pic("./assets/skills.svg", "Tech Stack & Skills — TypeScript, React, Next.js, JavaScript, Tailwind CSS, Redux Toolkit, React Query, AI-Assisted Development", "100%")}

<br /><br />

{pic(SKILLICONS_URL, "Tech stack icons — TypeScript, JavaScript, React, Next.js, Redux, Tailwind CSS, Vite, HTML, CSS, Node.js, Express, PostgreSQL, MongoDB, Prisma, GraphQL, Git, GitHub, Figma, Storybook, Jest, Vercel, Linux", "92%")}

<br /><br />

<a name="nav-projects"></a>

{pic("./assets/projects-header.svg", "Featured Projects — click any card to open the live demo", "100%")}

<p align="center">
  <a href="https://rooz-mocha.vercel.app/"><img src="./assets/project-rooz.svg" width="48%" alt="Rooz — Persian PWA task manager. Open live demo" /></a>&nbsp;
  <a href="https://peygirino-panel.vercel.app/"><img src="./assets/project-peygirino.svg" width="48%" alt="Peygirino Panel — customer follow-up dashboard. Open live demo" /></a>
</p>

<p align="center">
  <a href="https://idicrop-challenge.vercel.app/"><img src="./assets/project-idicorp.svg" width="48%" alt="IDICorp Service Console — admin console and real-time playground. Open live demo" /></a>&nbsp;
  <a href="https://advanced-sticky-note.vercel.app/"><img src="./assets/project-sticky.svg" width="48%" alt="Advanced Sticky Note — infinite-canvas spatial notes. Open live demo" /></a>
</p>

<br />

<a name="nav-certs"></a>

{pic("./assets/certifications.svg", "Certifications — two courses that launched my frontend path. Click either card below to visit the institute's website.", "100%")}

{cert_cards_html()}

<br /><br />

{pic("./assets/about.svg", "About Me — frontend developer in Tehran with a law background, 4+ years coding, 4 product teams, #1 bootcamp rank", "100%")}

<br /><br />

<a name="nav-case"></a>

{case_file_html()}

<br /><br />

<a name="nav-contact"></a>

{pic("./assets/contact-header.svg", "Let's Connect — every card below is a direct link to that channel", "100%")}

{contact_cards_html()}

<br />

{pic("./assets/quote.svg", "Quote: I came from law to code — so I care about the rules behind the interface, the logic in the details, and the people using it.", "100%")}

<br /><br />

<p align="center">
  <sub>Built from scratch with <b>Python → SVG</b> — no templates, no page builders; every pixel is code.<br />
  <a href="#">↑ Back to top</a></sub>
</p>

</div>
'''


# ------------------------------------------------------------------ main
def main() -> None:
    files = {
        "preloader.svg": build_preloader(),
        "hero.svg": build_hero(),
        "typing.svg": build_typing(),
        "achievements.svg": build_achievements(),
        "focus.svg": build_focus(),
        "skills.svg": build_skills(),
        "projects-header.svg": build_projects_header(),
        "certifications.svg": build_certs(),
        "about.svg": build_about(),
        "contact-header.svg": build_contact_header(),
        "quote.svg": build_quote(),
    }
    for p in PROJECTS:
        files[p["file"]] = build_project_card(p)
    for c in CERTS:
        files[c["file"]] = build_cert_card(c)
    for c in CONTACTS:
        files[f"contact-{c['key']}.svg"] = build_contact_card(c)
    total = 0
    for name, content in files.items():
        out = finalize_svg(content)
        (ASSETS / name).write_text(out, encoding="utf-8")
        total += len(out)
        print(f"wrote assets/{name}  ({len(out) // 1024} KB)")
    (ROOT / "README.md").write_text(build_readme(), encoding="utf-8")
    print(f"wrote README.md · assets total {total / 1024:.0f} KB")


if __name__ == "__main__":
    main()
