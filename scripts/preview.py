#!/usr/bin/env python3
"""Builds preview.html — a local approximation of how the README renders on GitHub.

Run after `python scripts/build.py`:  python scripts/preview.py
Open preview.html in a browser (it follows the OS light/dark preference).
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIVE_STATUS_URL = "https://raw.githubusercontent.com/imanmajdabadi-js/imanmajdabadi-js/status/live-status.svg"

STYLE = """
:root{color-scheme:light dark}
body{margin:0;background:#ffffff;color:#1f2328;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;font-size:16px;line-height:1.5}
@media (prefers-color-scheme: dark){body{background:#0d1117;color:#e6edf3}}
.wrap{max-width:896px;margin:0 auto;padding:16px 16px 64px}
img{max-width:100%;height:auto;display:inline-block;vertical-align:top}
p{margin:10px 0}
a{color:#0969da;text-decoration:none}
@media (prefers-color-scheme: dark){a{color:#4493f8}}
details{margin:12px 0;padding:10px 14px;border:1px solid rgba(128,128,128,.28);border-radius:10px}
summary{cursor:pointer;font-size:15px}
details h1,details h2,details h3{font-size:16px}
details table{border-collapse:collapse;width:100%;font-size:14px}
details th,details td{border:1px solid rgba(128,128,128,.3);padding:6px 10px;text-align:left;vertical-align:top}
details th{background:rgba(128,128,128,.12)}
details blockquote{margin:10px 0;padding:2px 12px;border-left:4px solid rgba(128,128,128,.35);color:inherit}
code{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:90%;background:rgba(128,128,128,.15);padding:1px 4px;border-radius:4px}
kbd{display:inline-block;padding:3px 7px;font:600 11px ui-monospace,SFMono-Regular,Consolas,monospace;line-height:11px;color:#1f2328;background:#f6f8fa;border:1px solid rgba(175,184,193,.25);border-bottom-color:rgba(175,184,193,.4);border-radius:6px;box-shadow:inset 0 -1px 0 rgba(175,184,193,.2)}
@media (prefers-color-scheme: dark){kbd{color:#e6edf3;background:#21262d;border-color:#3d444d;border-bottom-color:#6e7681;box-shadow:inset 0 -1px 0 #3d444d}}
sub{color:inherit;font-size:80%}
"""


def _render_markdown(md_text: str) -> str:
    """Renders README markdown like GitHub (needs optional `pip install markdown`)."""
    try:
        import markdown
    except ImportError:
        print("note: `pip install markdown` for a fully rendered preview (showing raw markdown)")
        return md_text
    md_text = md_text.replace('<div align="center">', '<div align="center" markdown="1">')
    md_text = md_text.replace("<details>", '<details markdown="1">')
    html = markdown.markdown(md_text, extensions=["tables", "md_in_html"])
    # GitHub's sanitizer prefixes anchor names with `user-content-`; mirror that for in-page nav
    return re.sub(r'<a name="([^"]+)"></a>', r'<a name="user-content-\1"></a>', html)


def main() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    # use the locally generated status card so the preview works offline
    readme = readme.replace(LIVE_STATUS_URL, "./assets/live-status.svg")
    body = _render_markdown(readme)
    html = (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>GitHub Profile Preview</title><style>" + STYLE + "</style></head><body>"
        '<div class="wrap">' + body + "</div></body></html>"
    )
    (ROOT / "preview.html").write_text(html, encoding="utf-8")
    print("wrote preview.html")


if __name__ == "__main__":
    main()
