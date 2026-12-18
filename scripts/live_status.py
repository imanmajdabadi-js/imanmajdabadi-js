#!/usr/bin/env python3
"""Generates the live status card for the profile README.

Runs in GitHub Actions every 30 minutes and publishes dist-status/live-status.svg
to the orphan `status` branch so the main branch stays clean.
Uses only the Python standard library.
"""
from __future__ import annotations

import json
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape as esc

ROOT = Path(__file__).resolve().parent.parent
USER = "imanmajdabadi-js"
TEHRAN = timezone(timedelta(hours=3, minutes=30))  # Iran has no DST since 2022

DISPLAY = "'Space Grotesk','Segoe UI',system-ui,-apple-system,sans-serif"
SANS = "'Inter','Segoe UI',system-ui,-apple-system,sans-serif"
MONO = "'JetBrains Mono',Consolas,ui-monospace,monospace"


def _ago(dt: datetime, now: datetime) -> str:
    secs = max(0, int((now - dt).total_seconds()))
    if secs < 90:
        return "just now"
    mins = secs // 60
    if mins < 60:
        return f"{mins}m ago"
    hours = mins // 60
    if hours < 24:
        return f"{hours}h ago"
    days = hours // 24
    if days < 30:
        return f"{days}d ago"
    return f"{days // 30}mo ago"


def latest_activity(now: datetime) -> str:
    try:
        req = urllib.request.Request(
            f"https://api.github.com/users/{USER}/events/public?per_page=30",
            headers={"User-Agent": "iman-profile-status", "Accept": "application/vnd.github+json"},
        )
        with urllib.request.urlopen(req, timeout=8) as r:
            events = json.loads(r.read().decode("utf-8"))
        for ev in events:
            typ = ev.get("type", "")
            repo = (ev.get("repo") or {}).get("name", "").split("/")[-1]
            created = ev.get("created_at")
            if not repo or not created:
                continue
            when = datetime.fromisoformat(created.replace("Z", "+00:00"))
            ago = _ago(when, now)
            if typ == "PushEvent":
                return f"Pushed to {repo} · {ago}"
            if typ == "CreateEvent":
                ref_type = (ev.get("payload") or {}).get("ref_type", "repo")
                return f"Created {ref_type} in {repo} · {ago}"
            if typ == "ReleaseEvent":
                return f"Released {repo} · {ago}"
            if typ == "PullRequestEvent":
                return f"Pull request in {repo} · {ago}"
            if typ == "IssuesEvent":
                return f"Updated issues in {repo} · {ago}"
        return "Shipping in public — explore the repos"
    except Exception:
        return "Shipping in public — explore the repos"


def build_svg() -> str:
    now = datetime.now(TEHRAN)
    hhmm = now.strftime("%H:%M")
    day = now.strftime("%A, %d %B %Y")
    activity = latest_activity(now)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="116" viewBox="0 0 900 116" fill="none">
<defs>
<style>
  .c1{{stop-color:#11111a}} .c2{{stop-color:#0b0b11}}
  .card{{fill:url(#card);stroke:#28283a;stroke-width:1}}
  .pill{{fill:#101a16;stroke:#22543d}} .pillT{{fill:#a7f3d0}} .dot{{fill:#34d399}}
  .title{{fill:#f5f5fb}} .time{{fill:#c9bbff}} .meta{{fill:#9b9cb6}} .dim{{fill:#77788f}}
  .tile{{fill:#13131d;stroke:#25263a}} .tileT{{fill:#e2e2f0}} .accent{{fill:#a78bfa}}
  @keyframes lspulse{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}
  @keyframes lsrise{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:translateY(0)}}}}
  @media (prefers-color-scheme: light){{
    .c1{{stop-color:#fdfbf7}} .c2{{stop-color:#f5efe4}}
    .card{{stroke:#e2d7c6}}
    .pill{{fill:#e9f8ef;stroke:#98d5b1}} .pillT{{fill:#12834b}} .dot{{fill:#0e9f6e}}
    .title{{fill:#1e192e}} .time{{fill:#5a3bd4}} .meta{{fill:#6c6481}} .dim{{fill:#8a829c}}
    .tile{{fill:#fffdf9;stroke:#e6dccb}} .tileT{{fill:#2c2540}} .accent{{fill:#6d4ae8}}
  }}
  @media (prefers-reduced-motion: reduce){{[style*="animation"]{{animation:none !important}}}}
</style>
<linearGradient id="card" x1="0" y1="0" x2="1" y2="1"><stop offset="0" class="c1"/><stop offset="1" class="c2"/></linearGradient>
</defs>
<rect x="6" y="6" width="888" height="104" rx="18" class="card"/>

<g style="animation:lsrise .6s cubic-bezier(.2,.7,.2,1) both">
  <rect x="24" y="19" width="214" height="26" rx="13" class="pill"/>
  <circle cx="40" cy="32" r="3.3" class="dot" style="animation:lspulse 1.8s ease-in-out infinite"/>
  <text x="50" y="36" font-family="{MONO}" font-size="9.6" font-weight="600" class="pillT">OPEN TO WORK · REMOTE / TEHRAN</text>

  <text x="24" y="78" font-family="{DISPLAY}" font-size="23" font-weight="700" class="title">Tehran, Iran</text>
  <text x="172" y="78" font-family="{MONO}" font-size="22" font-weight="700" class="time">{hhmm}</text>
  <text x="246" y="78" font-family="{MONO}" font-size="9.6" class="meta">IRST · UTC+3:30</text>
  <text x="24" y="97" font-family="{SANS}" font-size="11.2" class="meta">{esc(day)} · local snapshot, auto-refreshed every 30 min</text>
</g>

<g style="animation:lsrise .6s .12s cubic-bezier(.2,.7,.2,1) both">
  <rect x="552" y="18" width="324" height="80" rx="12" class="tile"/>
  <text x="568" y="36" font-family="{MONO}" font-size="8.8" letter-spacing="1.1" class="dim">LAST PUBLIC ACTIVITY</text>
  <text x="860" y="36" text-anchor="end" font-family="{MONO}" font-size="8.8" class="dim">updated {hhmm} IRST</text>
  <text x="568" y="58" font-family="{SANS}" font-size="13" font-weight="600" class="tileT">{esc(activity)}</text>
  <text x="568" y="78" font-family="{MONO}" font-size="9.4" class="accent">github.com/{USER}</text>
  <text x="860" y="78" text-anchor="end" font-family="{MONO}" font-size="8.8" class="dim">auto · 30m</text>
</g>
</svg>
'''


def main() -> None:
    svg = build_svg()
    dist = ROOT / "dist-status"
    dist.mkdir(exist_ok=True)
    (dist / "live-status.svg").write_text(svg, encoding="utf-8")
    assets = ROOT / "assets"
    if assets.exists():
        (assets / "live-status.svg").write_text(svg, encoding="utf-8")
    print("wrote live-status.svg", f"({len(svg) // 1024} KB)")


if __name__ == "__main__":
    main()
