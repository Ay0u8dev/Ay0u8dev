#!/usr/bin/env python3
"""Render the tech-stack card (assets/stack.svg).

Pulls each logo, normalises it into the same 24x24 optical box and lays the
tiles out on a fixed grid, so no icon looks bigger than another.

Usage:  python scripts/build_stack.py
"""

from __future__ import annotations

import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "stack.svg"

BG = "#0B0F14"
PANEL = "#111827"
TEXT = "#E2E8F0"
MUTED = "#64748B"
TEAL = "#14B8A6"
CYAN = "#22D3EE"

FONT = 'ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace'

# label, slug, colour, source
ICONS = [
    ("Linux", "linux", "FCC624", "simple"),
    ("Bash", "gnubash", "4EAA25", "simple"),
    ("Docker", "docker", "2496ED", "simple"),
    ("Kubernetes", "kubernetes", "326CE5", "simple"),
    ("Terraform", "terraform", "7B42BC", "simple"),
    ("Ansible", "ansible", "EE0000", "simple"),
    ("Helm", "helm", "6EA8FE", "simple"),
    ("Argo CD", "argo", "EF7B4D", "simple"),
    ("Traefik", "traefikproxy", "24A1C1", "simple"),
    ("Nginx", "nginx", "009639", "simple"),
    ("Actions", "githubactions", "2088FF", "simple"),
    ("Prometheus", "prometheus", "E6522C", "simple"),
    ("Grafana", "grafana", "F46800", "simple"),
    ("Trivy", "trivy", "1904DA", "simple"),
    ("Sonar", "sonar", "F3702A", "simple"),
    ("PostgreSQL", "postgresql", "4169E1", "simple"),
    ("MySQL", "mysql", "4479A1", "simple"),
    ("Redis", "redis", "FF4438", "simple"),
    ("Kafka", "apachekafka", "FFFFFF", "simple"),
    ("Qdrant", "qdrant", "DC244C", "simple"),
    ("n8n", "n8n", "EA4B71", "simple"),
    ("Tailscale", "tailscale", "FFFFFF", "simple"),
    ("Go", "go", "00ADD8", "simple"),
    ("Java", "openjdk", "ED8B00", "simple"),
    ("Spring", "springboot", "6DB33F", "simple"),
    ("Python", "python", "3776AB", "simple"),
    ("FastAPI", "fastapi", "009688", "simple"),
    ("TypeScript", "typescript", "3178C6", "simple"),
    ("Angular", "angular", "DD0031", "simple"),
    ("React", "react", "61DAFB", "simple"),
    ("Flutter", "flutter", "02569B", "simple"),
    ("COBOL", "cobol", "E2E8F0", "devicon"),
    ("LangGraph", "langgraph", "E2E8F0", "simple"),
    ("vLLM", "vllm", "F5B300", "simple"),
    ("MCP", "modelcontextprotocol", "D4D4D4", "simple"),
    ("TensorFlow", "tensorflow", "FF6F00", "simple"),
]

COLS = 12
TILE_W = 72
TILE_H = 82
ICON = 40
MARGIN_TOP = 58
W = 900
H = 44 + MARGIN_TOP - 44 + 3 * TILE_H + 18

# a few marks are drawn small inside their 24x24 canvas; nudge them optically
SCALE = {"mysql": 1.32, "tailscale": 1.18}


def get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "profile-stack-builder"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


def source_url(slug: str, color: str, kind: str) -> str:
    if kind == "devicon":
        return f"https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/{slug}/{slug}-original.svg"
    return f"https://cdn.simpleicons.org/{slug}/{color}"


def parse(svg: str) -> tuple[float, float, float, float, str]:
    m = re.search(r'viewBox="([^"]+)"', svg)
    if m:
        x, y, w, h = (float(v) for v in m.group(1).replace(",", " ").split())
    else:
        x, y, w, h = 0.0, 0.0, 24.0, 24.0

    inner = svg[svg.index(">") + 1 : svg.rindex("</svg>")]
    inner = re.sub(r"<title>.*?</title>", "", inner, flags=re.S).strip()
    return x, y, w, h, inner


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def tile(x: int, y: int, label: str, slug: str, color: str, kind: str) -> str:
    vx, vy, vw, vh, inner = parse(get(source_url(slug, color, kind)))

    scale = 22.0 / max(vw, vh)
    tx = (24.0 - vw * scale) / 2 - vx * scale
    ty = (24.0 - vh * scale) / 2 - vy * scale

    k = SCALE.get(slug, 1.0)
    size = ICON * k
    ix = x + (TILE_W - size) / 2
    iy = y - (size - ICON) / 2
    icon = (
        f'<g transform="translate({ix:.1f},{iy:.1f}) scale({size / 24:.5f})">'
        f'<g transform="translate({tx:.3f},{ty:.3f}) scale({scale:.5f})" fill="#{color}">'
        f"{inner}</g></g>"
    )
    text = (
        f'<text x="{x + TILE_W / 2:.1f}" y="{y + ICON + 17}" text-anchor="middle" '
        f'font-family=\'{FONT}\' font-size="9.5" fill="{MUTED}">{esc(label)}</text>'
    )
    return icon + text


def build() -> str:
    start_x = (W - COLS * TILE_W) / 2
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Tech stack">',
        "<defs>",
        '<pattern id="g" width="24" height="24" patternUnits="userSpaceOnUse">'
        '<path d="M24 0H0V24" fill="none" stroke="#1E293B" stroke-width="1" stroke-opacity="0.30"/></pattern>',
        '<linearGradient id="e" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{TEAL}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient>',
        "</defs>",
        f'<rect width="{W}" height="{H}" rx="14" fill="{BG}"/>',
        f'<rect width="{W}" height="{H}" rx="14" fill="url(#g)"/>',
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="13.5" fill="none" stroke="url(#e)" stroke-opacity="0.40"/>',
        f'<text x="24" y="30" font-family=\'{FONT}\' font-size="11.5" letter-spacing="1.6" fill="{MUTED}">~/stack</text>',
        f'<circle cx="104" cy="26" r="3.5" fill="{TEAL}"/>',
        f'<text x="116" y="30" font-family=\'{FONT}\' font-size="11.5" fill="{TEAL}">{len(ICONS)} tools</text>',
        f'<text x="{W - 24}" y="30" text-anchor="end" font-family=\'{FONT}\' font-size="11" fill="{MUTED}">normalised icons, one grid</text>',
        f'<line x1="24" y1="44" x2="{W - 24}" y2="44" stroke="#1F2937"/>',
    ]

    for i, (label, slug, color, kind) in enumerate(ICONS):
        col = i % COLS
        row = i // COLS
        x = start_x + col * TILE_W
        y = MARGIN_TOP + row * TILE_H
        parts.append(tile(int(x), int(y), label, slug, color, kind))

    parts.append("</svg>")
    return "".join(parts)


def main() -> int:
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(build(), encoding="utf-8")
    print(f"[ok] assets/stack.svg -> {len(ICONS)} icons")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
