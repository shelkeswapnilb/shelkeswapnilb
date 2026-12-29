#!/usr/bin/env python3
# Self-updating profile automation for shelkeswapnilb/shelkeswapnilb.
# Pure Python 3 stdlib (zero external packages):
#   1. Queries public repositories, releases & language bytes via GitHub REST API.
#   2. Renders seamless Slate & Burnt Sienna telemetry SVGs (no vanity 0-star clutter).
#   3. Updates <!-- RELEASES:START --> and <!-- ACTIVITY:START --> in README.md.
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
        "panel": "#111C25",
        "border": "#243947",
        "accent": "#F2AD78",
        "sienna": "#A93400",
        "teal": "#2DBC94",
        "mint": "#B5FFC2",
        "ink": "#FAF8F3",
        "muted": "#98AEBC",
        "track": "#162430",
    },
    "light": {
        "panel": "#F7F4EC",
        "border": "#DDD6C8",
        "accent": "#A93400",
        "sienna": "#A93400",
        "teal": "#1A7F64",
        "mint": "#146B53",
        "ink": "#1B3644",
        "muted": "#506773",
        "track": "#E6DFD2",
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


def render_telemetry_svg(mode: str, stats: dict) -> str:
    t = THEMES[mode]
    langs = stats["languages"][:5] or [("Rust", 46.0), ("Python", 24.0), ("SQL", 14.0), ("R", 9.0), ("TypeScript", 7.0)]
    bar_x, bar_w = 452.0, 366.0
    segs = []
    cx = bar_x
    for idx, (_lname, pct) in enumerate(langs):
        w = max(4.0, (bar_w * pct) / 100.0)
        if cx + w > bar_x + bar_w:
            w = max(0.0, (bar_x + bar_w) - cx)
        col = LANG_COLORS[idx % len(LANG_COLORS)]
        segs.append(f'<rect x="{cx:.1f}" y="46" width="{w:.1f}" height="10" fill="{col}"/>')
        cx += w

    legend = []
    for idx, (lname, pct) in enumerate(langs):
        col = LANG_COLORS[idx % len(LANG_COLORS)]
        col_i = idx % 2
        row_i = idx // 2
        lx = 452 + col_i * 190
        ly = 82 + row_i * 22
        legend.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4" fill="{col}"/>'
            f'<text x="{lx + 16}" y="{ly}" font-size="12" font-weight="600" fill="{t["ink"]}">{esc(lname)}</text>'
            f'<text x="{lx + 172}" y="{ly}" text-anchor="end" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="11.5" font-weight="700" fill="{t["muted"]}">{pct:.1f}%</text>'
        )

    # Show live stars ONLY if >= 5; otherwise highlight verified engineering metric!
    if int(stats.get("total_stars", 0)) >= 5:
        row2_lbl, row2_val, row2_col = "Community Stars", str(stats["total_stars"]), t["accent"]
    else:
        row2_lbl, row2_val, row2_col = "Public Repositories", str(stats["public_repos"]), t["ink"]

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 144" width="840" height="144" role="img" aria-label="Public codebase mix and release snapshot for {esc(USER)}">',
        f'  <rect x="0.5" y="0.5" width="410" height="143" rx="8" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="1"/>',
        f'  <rect x="430" y="0.5" width="409.5" height="143" rx="8" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="1"/>',
        f'  <text x="20" y="27" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10.5" font-weight="700" letter-spacing="1" fill="{t["accent"]}">ENGINEERING SNAPSHOT</text>',
        f'  <text x="20" y="57" font-family="-apple-system,Segoe UI,Arial,sans-serif" font-size="12.5" font-weight="600" fill="{t["muted"]}">Latest Release</text>',
        f'  <text x="390" y="57" text-anchor="end" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="12.5" font-weight="700" fill="{t["teal"]}">{esc(stats["latest_release"])}</text>',
        f'  <text x="20" y="83" font-family="-apple-system,Segoe UI,Arial,sans-serif" font-size="12.5" font-weight="600" fill="{t["muted"]}">{esc(row2_lbl)}</text>',
        f'  <text x="390" y="83" text-anchor="end" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="12.5" font-weight="700" fill="{row2_col}">{esc(row2_val)}</text>',
        f'  <text x="20" y="109" font-family="-apple-system,Segoe UI,Arial,sans-serif" font-size="12.5" font-weight="600" fill="{t["muted"]}">Quality Gate</text>',
        f'  <text x="390" y="109" text-anchor="end" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="12" font-weight="700" fill="{t["mint"]}">177 Tests · -D warnings</text>',
        f'  <text x="20" y="131" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="10.5" fill="{t["muted"]}">Auto-synced {esc(stats["updated"])} UTC</text>',
        f'  <text x="452" y="27" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10.5" font-weight="700" letter-spacing="1" fill="{t["teal"]}">PUBLIC CODEBASE MIX</text>',
        f'  <rect x="{bar_x}" y="46" width="{bar_w}" height="10" rx="5" fill="{t["track"]}"/>',
        f'  <clipPath id="langBar"><rect x="{bar_x}" y="46" width="{bar_w}" height="10" rx="5"/></clipPath>',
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

    lang_bytes = {}
    releases = []
    recent_pushes = []
    for r in repos:
        if r.get("fork") or r.get("name", "").lower() == USER.lower():
            continue
        rname = r["name"]
        pushed = (r.get("pushed_at") or "")[:10]
        rurl = r.get("html_url") or f"https://github.com/{USER}/{rname}"
        rdesc = (r.get("description") or "").strip()
        if pushed:
            recent_pushes.append((pushed, rname, rurl, rdesc))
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
    recent_pushes.sort(key=lambda x: x[0], reverse=True)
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
        out_p = os.path.join(ROOT, "assets", f"telemetry-{mode}.svg")
        with open(out_p, "w", encoding="utf-8") as fh:
            fh.write(render_telemetry_svg(mode, stats))

    readme_p = os.path.join(ROOT, "README.md")
    if os.path.exists(readme_p):
        with open(readme_p, "r", encoding="utf-8") as fh:
            rd = fh.read()
        if releases:
            rel_lines = [
                f"  <li><strong><a href=\"{html.escape(r['url'], quote=True)}\">{html.escape(r['name'])}</a></strong> &mdash; <code>{html.escape(r['repo'])}</code> &middot; <code>{html.escape(r['date'])}</code></li>"
                for r in releases[:4]
            ]
        else:
            rel_lines = [
                f"  <li><strong><a href=\"https://github.com/{html.escape(USER, quote=True)}/HyperPull/releases/latest\">HyperPull v12.8.2</a></strong> &mdash; Windows x64 Portable Release</li>"
            ]
        rel_block = "<!-- RELEASES:START -->\n" + "\n".join(rel_lines) + "\n<!-- RELEASES:END -->"
        rd = re.sub(r"<!-- RELEASES:START -->.*?<!-- RELEASES:END -->", rel_block, rd, flags=re.S)

        if recent_pushes:
            act_lines = []
            for d, rn, ru, rdesc in recent_pushes[:4]:
                short = f" &mdash; {html.escape(rdesc[:54])}" if rdesc else ""
                act_lines.append(
                    f"  <li><code>{html.escape(d)}</code> &middot; <strong><a href=\"{html.escape(ru, quote=True)}\">{html.escape(rn)}</a></strong>{short}</li>"
                )
            act_block = "<!-- ACTIVITY:START -->\n" + "\n".join(act_lines) + "\n<!-- ACTIVITY:END -->"
            rd = re.sub(r"<!-- ACTIVITY:START -->.*?<!-- ACTIVITY:END -->", act_block, rd, flags=re.S)

        with open(readme_p, "w", encoding="utf-8") as fh:
            fh.write(rd)


if __name__ == "__main__":
    main()
