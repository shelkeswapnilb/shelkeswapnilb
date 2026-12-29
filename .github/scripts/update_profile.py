#!/usr/bin/env python3
# Self-updating profile automation for shelkeswapnilb/shelkeswapnilb (Python 3 stdlib only).
import html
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
        "panel": "#111C25", "border": "#243947", "accent": "#F2AD78",
        "teal": "#2DBC94", "mint": "#B5FFC2", "ink": "#FAF8F3",
        "muted": "#98AEBC", "track": "#162430",
    },
    "light": {
        "panel": "#F7F4EC", "border": "#DDD6C8", "accent": "#A93400",
        "teal": "#1A7F64", "mint": "#146B53", "ink": "#1B3644",
        "muted": "#506773", "track": "#E6DFD2",
    },
}
LANG_COLORS = ["#A93400", "#2DBC94", "#F2AD78", "#4F8FE6", "#8A6FD1", "#6C838F"]


def gh_get(path: str):
    req = urllib.request.Request(f"https://api.github.com{path}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", f"{USER}-profile-updater")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def render_telemetry_svg(mode: str, stats: dict) -> str:
    t = THEMES[mode]
    langs = stats["languages"][:4] or [("Rust", 48.0), ("Python", 26.0), ("SQL", 16.0), ("R", 10.0)]
    bar_x, bar_w = 452.0, 366.0
    segs, cx = [], bar_x
    for idx, (_lname, pct) in enumerate(langs):
        w = max(4.0, (bar_w * pct) / 100.0)
        if cx + w > bar_x + bar_w:
            w = max(0.0, (bar_x + bar_w) - cx)
        segs.append(f'<rect x="{cx:.1f}" y="44" width="{w:.1f}" height="10" fill="{LANG_COLORS[idx % len(LANG_COLORS)]}"/>')
        cx += w

    legend = []
    for idx, (lname, pct) in enumerate(langs):
        col = LANG_COLORS[idx % len(LANG_COLORS)]
        lx = 452 + (idx % 2) * 190
        ly = 82 + (idx // 2) * 24
        legend.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4" fill="{col}"/>'
            f'<text x="{lx + 16}" y="{ly}" font-size="12" font-weight="600" fill="{t["ink"]}">{esc(lname)}</text>'
            f'<text x="{lx + 172}" y="{ly}" text-anchor="end" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="11.5" font-weight="700" fill="{t["muted"]}">{pct:.1f}%</text>'
        )

    if int(stats.get("total_stars", 0)) >= 5:
        r2_lbl, r2_val, r2_col = "Community Stars", str(stats["total_stars"]), t["accent"]
    else:
        r2_lbl, r2_val, r2_col = "Public Repositories", str(stats["public_repos"]), t["ink"]

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 128" width="840" height="128" role="img" aria-label="Engineering snapshot and public codebase mix for {esc(USER)}">',
        f'  <rect x="0.5" y="0.5" width="410" height="127" rx="8" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="1"/>',
        f'  <rect x="430" y="0.5" width="409.5" height="127" rx="8" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="1"/>',
        f'  <text x="20" y="26" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10.5" font-weight="700" letter-spacing="1" fill="{t["accent"]}">ENGINEERING SNAPSHOT</text>',
        f'  <text x="20" y="54" font-family="-apple-system,Segoe UI,Arial,sans-serif" font-size="12.5" font-weight="600" fill="{t["muted"]}">Latest Release</text>',
        f'  <text x="390" y="54" text-anchor="end" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="12.5" font-weight="700" fill="{t["teal"]}">{esc(stats["latest_release"])}</text>',
        f'  <text x="20" y="78" font-family="-apple-system,Segoe UI,Arial,sans-serif" font-size="12.5" font-weight="600" fill="{t["muted"]}">{esc(r2_lbl)}</text>',
        f'  <text x="390" y="78" text-anchor="end" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="12.5" font-weight="700" fill="{r2_col}">{esc(r2_val)}</text>',
        f'  <text x="20" y="102" font-family="-apple-system,Segoe UI,Arial,sans-serif" font-size="12.5" font-weight="600" fill="{t["muted"]}">Quality Gate</text>',
        f'  <text x="390" y="102" text-anchor="end" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="12" font-weight="700" fill="{t["mint"]}">177 Tests · -D warnings</text>',
        f'  <text x="452" y="26" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10.5" font-weight="700" letter-spacing="1" fill="{t["teal"]}">PUBLIC CODEBASE MIX</text>',
        f'  <rect x="{bar_x}" y="44" width="{bar_w}" height="10" rx="5" fill="{t["track"]}"/>',
        f'  <clipPath id="langBar"><rect x="{bar_x}" y="44" width="{bar_w}" height="10" rx="5"/></clipPath>',
        f'  <g clip-path="url(#langBar)">{"".join(segs)}</g>',
        f'  <g font-family="-apple-system,Segoe UI,Arial,sans-serif">{"".join(legend)}</g>',
        '</svg>',
    ]
    return "\n".join(lines) + "\n"


def main():
    user_data = gh_get(f"/users/{USER}")
    repos = gh_get(f"/users/{USER}/repos?type=owner&sort=pushed&per_page=100")
    public_repos = user_data.get("public_repos", len(repos))
    total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos if not r.get("fork"))

    lang_bytes, releases = {}, []
    for r in repos:
        if r.get("fork") or r.get("name", "").lower() == USER.lower():
            continue
        rname = r["name"]
        try:
            for k, v in gh_get(f"/repos/{USER}/{rname}/languages").items():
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
    top_langs = sorted([(k, (v / total_b) * 100.0) for k, v in lang_bytes.items()], key=lambda x: x[1], reverse=True)[:4]
    latest_label = f"{releases[0]['repo']} {releases[0]['tag']}" if releases else "HyperPull v12.8.2"
    stats = {
        "public_repos": public_repos,
        "total_stars": total_stars,
        "latest_release": latest_label,
        "languages": top_langs,
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }

    for mode in ("dark", "light"):
        with open(os.path.join(ROOT, "assets", f"telemetry-{mode}.svg"), "w", encoding="utf-8") as fh:
            fh.write(render_telemetry_svg(mode, stats))

    readme_p = os.path.join(ROOT, "README.md")
    if os.path.exists(readme_p):
        rd = open(readme_p, encoding="utf-8").read()
        if releases:
            rel_lines = [
                f"- **[{r['name']}]({r['url']})** &middot; `{r['repo']}` &middot; `{r['date']}`"
                for r in releases[:4]
            ]
        else:
            rel_lines = [f"- **[HyperPull v12.8.2](https://github.com/{USER}/HyperPull/releases/latest)** &middot; Windows x64 Portable Release"]
        rel_block = "<!-- RELEASES:START -->\n" + "\n".join(rel_lines) + "\n<!-- RELEASES:END -->"
        rd = re.sub(r"<!-- RELEASES:START -->.*?<!-- RELEASES:END -->", rel_block, rd, flags=re.S)
        with open(readme_p, "w", encoding="utf-8") as fh:
            fh.write(rd)


if __name__ == "__main__":
    main()
