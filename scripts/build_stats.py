#!/usr/bin/env python3
"""Generate self-hosted stats cards for the GitHub profile README.

No third-party image service: pulls data through the `gh` CLI (GH_TOKEN in CI)
and renders static SVGs into assets/.

Usage:  python scripts/build_stats.py [owner]
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

BG = "#0B0F14"
PANEL = "#111827"
BORDER = "#14B8A6"
TEXT = "#E2E8F0"
MUTED = "#64748B"
TEAL = "#14B8A6"
CYAN = "#22D3EE"
AMBER = "#F59E0B"

FONT = 'ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace'

LANG_COLORS = {
    "Java": "#B07219", "Python": "#3572A5", "TypeScript": "#3178C6",
    "JavaScript": "#F1E05A", "Dart": "#00B4AB", "Go": "#00ADD8",
    "C#": "#178600", "HTML": "#E34C26", "CSS": "#563D7C", "Shell": "#89E051",
    "Jupyter Notebook": "#DA5B0B", "Kotlin": "#A97BFF", "C++": "#F34B7D",
    "C": "#555555", "Rust": "#DEA584", "Ruby": "#701516", "PHP": "#4F5D95",
    "Dockerfile": "#384D54", "HCL": "#844FBA", "Vue": "#41B883", "SCSS": "#C6538C",
}
FALLBACK = ["#14B8A6", "#22D3EE", "#8B5CF6", "#F59E0B", "#10B981", "#EC4899"]


def gh(args: list[str]) -> dict:
    out = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8")
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip() or f"gh {' '.join(args)} failed")
    return json.loads(out.stdout)


def fetch(owner: str) -> dict:
    query = """
    query($login: String!) {
      user(login: $login) {
        followers { totalCount }
        repositories(privacy: PUBLIC) { totalCount }
        contributionsCollection {
          totalCommitContributions
          totalPullRequestContributions
          contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
        }
      }
    }
    """
    data = gh(["api", "graphql", "-f", f"query={query}", "-f", f"login={owner}"])["data"]["user"]
    cc = data["contributionsCollection"]

    days = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    days.sort(key=lambda d: d["date"])

    streak = longest = run = 0
    for d in days:
        if d["contributionCount"] > 0:
            run += 1
            longest = max(longest, run)
        else:
            run = 0
    for d in reversed(days):
        if d["contributionCount"] > 0:
            streak += 1
        else:
            break

    repos = gh(["api", f"users/{owner}/repos?per_page=100&sort=pushed"])
    stars = sum(r.get("stargazers_count", 0) for r in repos)

    langs: dict[str, int] = {}
    for r in repos:
        if r.get("fork") or r.get("archived"):
            continue
        try:
            for name, size in gh(["api", f"repos/{owner}/{r['name']}/languages"]).items():
                langs[name] = langs.get(name, 0) + size
        except Exception:
            continue

    return {
        "contributions": cc["contributionCalendar"]["totalContributions"],
        "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"],
        "repos": data["repositories"]["totalCount"],
        "followers": data["followers"]["totalCount"],
        "stars": stars,
        "streak": streak,
        "longest": longest,
        "langs": sorted(langs.items(), key=lambda kv: kv[1], reverse=True)[:6],
        "updated": date.today().isoformat(),
    }


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def stat_block(x: int, y: int, value: str, label: str, color: str) -> str:
    return (
        f'<text x="{x}" y="{y}" font-family=\'{FONT}\' font-size="32" font-weight="700" '
        f'fill="{color}">{esc(value)}</text>'
        f'<text x="{x}" y="{y + 18}" font-family=\'{FONT}\' font-size="10.5" '
        f'letter-spacing="1.4" fill="{MUTED}">{esc(label.upper())}</text>'
    )


def build(d: dict) -> str:
    W, H = 900, 250
    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub metrics">',
        "<defs>",
        '<pattern id="g" width="24" height="24" patternUnits="userSpaceOnUse">'
        '<path d="M24 0H0V24" fill="none" stroke="#1E293B" stroke-width="1" stroke-opacity="0.30"/></pattern>',
        '<linearGradient id="e" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{TEAL}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient>',
        "</defs>",
        f'<rect width="{W}" height="{H}" rx="14" fill="{BG}"/>',
        f'<rect width="{W}" height="{H}" rx="14" fill="url(#g)"/>',
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="13.5" fill="none" stroke="url(#e)" stroke-opacity="0.40"/>',
        # header
        f'<text x="30" y="30" font-family=\'{FONT}\' font-size="11.5" letter-spacing="1.6" fill="{MUTED}">~/metrics</text>',
        f'<circle cx="128" cy="26" r="3.5" fill="{TEAL}"/>',
        f'<text x="140" y="30" font-family=\'{FONT}\' font-size="11.5" fill="{TEAL}">live</text>',
        f'<text x="{W - 30}" y="30" text-anchor="end" font-family=\'{FONT}\' font-size="11" fill="{MUTED}">last 12 months</text>',
        f'<line x1="24" y1="44" x2="{W - 24}" y2="44" stroke="#1F2937"/>',
        # metrics
        stat_block(34, 96, f"{d['contributions']:,}", "contributions", TEAL),
        stat_block(232, 96, f"{d['commits']:,}", "commits", TEXT),
        stat_block(34, 164, f"{d['prs']:,}", "pull requests", TEXT),
        stat_block(232, 164, f"{d['repos']:,}", "public repos", CYAN),
        # divider
        f'<line x1="420" y1="62" x2="420" y2="196" stroke="#1F2937"/>',
        # languages
        f'<text x="452" y="70" font-family=\'{FONT}\' font-size="10.5" letter-spacing="1.4" fill="{MUTED}">TOP LANGUAGES</text>',
    ]

    total = sum(v for _, v in d["langs"]) or 1
    y = 94
    for i, (name, size) in enumerate(d["langs"]):
        pct = size / total * 100
        color = LANG_COLORS.get(name, FALLBACK[i % len(FALLBACK)])
        bar_w = max(4, round(220 * pct / 100))
        parts += [
            f'<text x="452" y="{y}" font-family=\'{FONT}\' font-size="12" fill="{TEXT}">{esc(name)}</text>',
            f'<text x="{W - 30}" y="{y}" text-anchor="end" font-family=\'{FONT}\' font-size="11" fill="{MUTED}">{pct:.1f}%</text>',
            f'<rect x="600" y="{y - 9}" width="220" height="7" rx="3.5" fill="#1F2937"/>',
            f'<rect x="600" y="{y - 9}" width="{bar_w}" height="7" rx="3.5" fill="{color}"/>',
        ]
        y += 22

    parts += [
        f'<line x1="24" y1="212" x2="{W - 24}" y2="212" stroke="#1F2937"/>',
        f'<text x="34" y="234" font-family=\'{FONT}\' font-size="11" fill="{MUTED}">'
        f'<tspan fill="{AMBER}">&#9679;</tspan> {streak_text(d)}'
        f' &#160;|&#160; {d["followers"]} followers &#183; {d["stars"]} stars'
        f'</text>',
        f'<text x="{W - 30}" y="234" text-anchor="end" font-family=\'{FONT}\' font-size="10" fill="#334155">updated {d["updated"]}</text>',
        "</svg>",
    ]
    return "".join(parts)


def streak_text(d: dict) -> str:
    if d["streak"] > 0:
        return f'streak {d["streak"]}d current &#183; {d["longest"]}d longest'
    return f'longest streak {d["longest"]}d'


def main() -> int:
    owner = sys.argv[1] if len(sys.argv) > 1 else "Ay0u8dev"
    try:
        data = fetch(owner)
    except Exception as exc:  # keep the previous card if the API hiccups
        print(f"[warn] keeping existing stats.svg: {exc}", file=sys.stderr)
        return 1

    ASSETS.mkdir(exist_ok=True)
    (ASSETS / "stats.svg").write_text(build(data), encoding="utf-8")
    print(f"[ok] assets/stats.svg -> {data['contributions']} contributions, "
          f"{len(data['langs'])} languages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
