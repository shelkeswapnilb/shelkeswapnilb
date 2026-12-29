#!/usr/bin/env python3
# Self-updating profile automation for shelkeswapnilb/shelkeswapnilb.
# Uses only Python 3 standard library (zero external dependencies) to:
#   1. Fetch live public repository stats & top language distribution via GitHub REST API.
#   2. Render matched Slate & Burnt Sienna Dark/Light telemetry SVGs (assets/metrics-*.svg).
#   3. Refresh the <!-- RELEASES:START --> ... <!-- RELEASES:END --> block in README.md.
import json
import os
import re
import urllib.request
from datetime import datetime, timezone

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "shelkeswapnilb")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

THEMES = {
    "dark": {
        "bg": "#132631",
        "card": "#1B3644",
        "border": "#2E5062",
        "accent": "#F2AD78",
        "sienna": "#A93400",
        "teal": "#2DBC94",
        "mint": "#B5FFC2",
        "ink": "#FAF8F3",
        "muted": "#A9C0CB",
        "track": "#0D1A22",
    },
    "light": {
        "bg": "#FAF8F3",
        "card": "#FFFFFF",
        "border": "#D9D2C4",
        "accent": "#A93400",
        "sienna": "#A93400",
        "teal": "#1E8E70",
        "mint": "#146B53",
        "ink": "#1B3644",
        "muted": "#506773",
        "track": "#EAE4D7",
    },
}

LANG_COLORS = ["#A93400", "#2DBC94", "#F2AD78", "#4F8FE6", "#8A6FD1", "#6C838F"]


def gh_get(path: str):
    url = f"https://api.github.com{path}"
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", f"{USER}-profile-updater")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def esc(s: str) -> str:
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def render_metrics_svg(mode: str, stats: dict) -> str:
    t = THEMES[mode]
    langs = stats["languages"][:5] or [("Rust", 42.0), ("Python", 28.0), ("SQL", 16.0), ("R", 9.0), ("TypeScript", 5.0)]
    bar_x = 468.0
    bar_w = 342.0
    segs = []
    cx = bar_x
    for idx, (lname, pct) in enumerate(langs):
        w = max(4.0, (bar_w * pct) / 100.0)
        if cx + w > bar_x + bar_w:
            w = max(0.0, (bar_x + bar_w) - cx)
        col = LANG_COLORS[idx % len(LANG_COLORS)]
        segs.append(f'<rect x="{cx:.1f}" y="66" width="{w:.1f}" height="12" fill="{col}" />')
        cx += w

    legend_rows = []
    for idx, (lname, pct) in enumerate(langs):
        col = LANG_COLORS[idx % len(LANG_COLORS)]
        y = 104 + idx * 20
        legend_rows.append(
            f'<circle cx="474" cy="{y - 4}" r="4.5" fill="{col}" />'
            f'<text x="486" y="{y}" font-size="12" font-weight="600" fill="{t["ink"]}">{esc(lname)}</text>'
            f'<text x="810" y="{y}" text-anchor="end" font-family="Consolas,monospace" font-size="11.5" font-weight="700" fill="{t["muted"]}">{pct:.1f}%</text>'
        )

    updated_str = stats["updated"]
    svg_lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 220" width="840" height="220" role="img" aria-label="GitHub engineering telemetry for {esc(USER)}">',
        f'  <rect x="0.75" y="0.75" width="838.5" height="218.5" rx="10" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1.5"/>',
        f'  <rect x="0.75" y="0.75" width="838.5" height="4" rx="2" fill="{t["sienna"]}"/>',
        f'  <rect x="20" y="22" width="416" height="176" rx="8" fill="{t["card"]}" stroke="{t["border"]}" stroke-width="1.2"/>',
        f'  <text x="36" y="46" font-family="Consolas,monospace" font-size="11" font-weight="700" letter-spacing="0.8" fill="{t["accent"]}">PUBLIC REPOSITORY TELEMETRY</text>',
        f'  <line x1="36" y1="56" x2="420" y2="56" stroke="{t["border"]}" stroke-width="1"/>',
        f'  <text x="36" y="88" font-family="Segoe UI,Arial,sans-serif" font-size="13" font-weight="600" fill="{t["muted"]}">Public Repositories</text>',
        f'  <text x="420" y="88" text-anchor="end" font-family="Consolas,monospace" font-size="15" font-weight="700" fill="{t["ink"]}">{stats["public_repos"]}</text>',
        f'  <text x="36" y="116" font-family="Segoe UI,Arial,sans-serif" font-size="13" font-weight="600" fill="{t["muted"]}">Total Stars Earned</text>',
        f'  <text x="420" y="116" text-anchor="end" font-family="Consolas,monospace" font-size="15" font-weight="700" fill="{t["accent"]}">{stats["total_stars"]}</text>',
        f'  <text x="36" y="144" font-family="Segoe UI,Arial,sans-serif" font-size="13" font-weight="600" fill="{t["muted"]}">Latest Flagship Release</text>',
        f'  <text x="420" y="144" text-anchor="end" font-family="Consolas,monospace" font-size="13.5" font-weight="700" fill="{t["teal"]}">{esc(stats["latest_release"])}</text>',
        f'  <text x="36" y="172" font-family="Segoe UI,Arial,sans-serif" font-size="13" font-weight="600" fill="{t["muted"]}">Auto-Synced (UTC)</text>',
        f'  <text x="420" y="172" text-anchor="end" font-family="Consolas,monospace" font-size="12" font-weight="700" fill="{t["muted"]}">{esc(updated_str)}</text>',
        f'  <rect x="452" y="22" width="368" height="176" rx="8" fill="{t["card"]}" stroke="{t["border"]}" stroke-width="1.2"/>',
        f'  <text x="468" y="46" font-family="Consolas,monospace" font-size="11" font-weight="700" letter-spacing="0.8" fill="{t["teal"]}">PUBLIC CODEBASE MIX</text>',
        f'  <rect x="468" y="66" width="342" height="12" rx="4" fill="{t["track"]}"/>',
        '  <clipPath id="barClip"><rect x="468" y="66" width="342" height="12" rx="4"/></clipPath>',
        f'  <g clip-path="url(#barClip)">{"".join(segs)}</g>',
        f'  <g font-family="Segoe UI,Arial,sans-serif">{"".join(legend_rows)}</g>',
        '</svg>',
    ]
    return "\n".join(svg_lines) + "\n"


def main():
    user_data = gh_get(f"/users/{USER}")
    repos = gh_get(f"/users/{USER}/repos?type=owner&sort=updated&per_page=100")

    public_repos = user_data.get("public_repos", len(repos))
    total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos if not r.get("fork"))

    lang_bytes = {}
    releases = []
    for r in repos:
        if r.get("fork") or r.get("name", "").lower() == USER.lower():
            continue
        rname = r["name"]
        try:
            ldata = gh_get(f"/repos/{USER}/{rname}/languages")
            for k, v in ldata.items():
                lang_bytes[k] = lang_bytes.get(k, 0) + int(v)
        except Exception:
            pass
        try:
            rel = gh_get(f"/repos/{USER}/{rname}/releases/latest")
            if rel and rel.get("tag_name"):
                releases.append({
                    "repo": rname,
                    "tag": rel["tag_name"],
                    "name": rel.get("name") or f"{rname} {rel['tag_name']}",
                    "url": rel.get("html_url") or f"https://github.com/{USER}/{rname}/releases/latest",
                    "date": (rel.get("published_at") or "")[:10],
                })
        except Exception:
            pass

    releases.sort(key=lambda x: x["date"], reverse=True)
    total_b = sum(lang_bytes.values()) or 1
    top_langs = sorted(
        [(k, (v / total_b) * 100.0) for k, v in lang_bytes.items()],
        key=lambda x: x[1],
        reverse=True,
    )[:5]

    latest_label = f"{releases[0]['repo']} {releases[0]['tag']}" if releases else "HyperPull v12.8.2"
    stats = {
        "public_repos": public_repos,
        "total_stars": total_stars,
        "latest_release": latest_label,
        "languages": top_langs,
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }

    for mode in ("dark", "light"):
        out_p = os.path.join(ROOT, "assets", f"metrics-{mode}.svg")
        with open(out_p, "w", encoding="utf-8") as fh:
            fh.write(render_metrics_svg(mode, stats))

    readme_p = os.path.join(ROOT, "README.md")
    if os.path.exists(readme_p):
        with open(readme_p, "r", encoding="utf-8") as fh:
            rd = fh.read()
        if releases:
            lines = [
                f"* **[{r['name']}]({r['url']})** — `{r['repo']}` · published `{r['date']}`"
                for r in releases[:5]
            ]
        else:
            lines = [
                f"* **[HyperPull v12.8.2](https://github.com/{USER}/HyperPull/releases/latest)** — `HyperPull` · Windows x64 Portable Release"
            ]
        block = "<!-- RELEASES:START -->\n" + "\n".join(lines) + "\n<!-- RELEASES:END -->"
        updated_rd = re.sub(
            r"<!-- RELEASES:START -->.*?<!-- RELEASES:END -->",
            block,
            rd,
            flags=re.S,
        )
        if updated_rd != rd:
            with open(readme_p, "w", encoding="utf-8") as fh:
                fh.write(updated_rd)


if __name__ == "__main__":
    main()
