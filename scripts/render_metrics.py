"""Render the 8-bit CRT Scanner Heatmap Matrix SVGs (no snake).

Outputs:
  - assets/metrics-night.svg        (1600x252 desktop)
  - assets/metrics-day.svg          (1600x252 desktop, Vaporwave CRT)
  - assets/metrics-night-mobile.svg (800x360 mobile)
  - assets/metrics-day-mobile.svg   (800x360 mobile, Vaporwave CRT)

Uses only Python's standard library and scripts/stats.json.
"""

from __future__ import annotations

import json
import re
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATS_PATH = ROOT / "scripts/stats.json"
ASSETS = ROOT / "assets"

THEMES = {
    "night": {
        "chassis": "#070b18",
        "bezel": "#0e172f",
        "bezel_hi": "#1e325c",
        "bezel_dk": "#040711",
        "screw": "#34548a",
        "screen": "#050914",
        "screen_border": "#1d3d68",
        "grid_line": "#0c1830",
        "ink": "#ebfbff",
        "label": "#6ca7d9",
        "muted": "#3f6291",
        "cyan": "#2df5ff",
        "magenta": "#ff4fd8",
        "amber": "#ffb347",
        "levels": ("#0d182d", "#114569", "#168aa6", "#2df5ff", "#ff4fd8"),
        "beam_core": "#2df5ff",
        "beam_glow": "#2df5ff",
        "eq_low": "#168aa6",
        "eq_mid": "#2df5ff",
        "eq_hi": "#ff4fd8",
        "scan_color": "#2df5ff",
        "scan_op": "0.055",
    },
    "day": {
        # Vaporwave retro cream/lavender hardware shell + deep twilight CRT glass
        "chassis": "#e8d6fb",
        "bezel": "#f6ecff",
        "bezel_hi": "#ffffff",
        "bezel_dk": "#bfa0e6",
        "screw": "#9a74cc",
        "screen": "#1d1138",
        "screen_border": "#b182e3",
        "grid_line": "#2c1b52",
        "ink": "#251447",
        "label": "#6f44a8",
        "muted": "#8e6eb8",
        "cyan": "#00a8c6",
        "magenta": "#e03ea2",
        "amber": "#f2843a",
        "levels": ("#2c1b52", "#6734a3", "#b845c9", "#ff6ac1", "#5ef2ff"),
        "beam_core": "#5ef2ff",
        "beam_glow": "#ff6ac1",
        "eq_low": "#8d49c9",
        "eq_mid": "#ff6ac1",
        "eq_hi": "#5ef2ff",
        "scan_color": "#ff9ee3",
        "scan_op": "0.06",
    },
}

# Crisp 5x7 pixel bitmap font for digits and select uppercase characters
PIXEL_GLYPHS: dict[str, tuple[int, ...]] = {
    "0": (14, 17, 19, 21, 25, 17, 14),
    "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 6, 8, 16, 31),
    "3": (30, 1, 1, 14, 1, 1, 30),
    "4": (2, 6, 10, 18, 31, 2, 2),
    "5": (31, 16, 16, 30, 1, 1, 30),
    "6": (14, 16, 16, 30, 17, 17, 14),
    "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14),
    "9": (14, 17, 17, 15, 1, 1, 14),
    ",": (0, 0, 0, 0, 6, 6, 12),
    "/": (1, 1, 2, 4, 8, 16, 16),
    "D": (28, 18, 17, 17, 17, 18, 28),
    "K": (17, 18, 20, 24, 20, 18, 17),
    " ": (0, 0, 0, 0, 0, 0, 0),
}

# 9x9 pixel icons for the 4 telemetry slots
ICONS: dict[str, tuple[str, ...]] = {
    "contrib": (
        ".a.....a.",
        "aaaaaaaaa",
        "a.......a",
        "a.bb.bb.a",
        "a.......a",
        "a.bb.cc.a",
        "a.......a",
        "a.cc.bb.a",
        "aaaaaaaaa",
    ),
    "streak": (
        "....a....",
        "...aa....",
        "..aaa....",
        ".aaaaaaa.",
        "....aaa..",
        "...aaa...",
        "..aaa....",
        "..aa.....",
        "..a......",
    ),
    "repos": (
        ".aaaaaaa.",
        "a.......a",
        "a.bbbbb.a",
        "a.......a",
        "aaaaaaaaa",
        "a.cc....a",
        "a.......a",
        "a.bb.cc.a",
        ".aaaaaaa.",
    ),
    "stars": (
        "....a....",
        "....a....",
        "...aaa...",
        "aaaaaaaaa",
        ".aaaaaaa.",
        "..aaaaa..",
        "..aa.aa..",
        ".aa...aa.",
        ".a.....a.",
    ),
}


def pixel_text(text: str, x: float, y: float, unit: float, color: str) -> str:
    """Render a crisp 5x7 bitmap string as a single compact SVG path."""
    steps: list[str] = []
    cx = x
    for ch in text:
        glyph = PIXEL_GLYPHS.get(ch.upper(), PIXEL_GLYPHS[" "])
        for row_idx, bits in enumerate(glyph):
            # Merge contiguous set bits horizontally
            col = 0
            while col < 5:
                if bits & (1 << (4 - col)):
                    start = col
                    while col < 5 and (bits & (1 << (4 - col))):
                        col += 1
                    w = (col - start) * unit
                    steps.append(f"M{cx + start * unit:g} {y + row_idx * unit:g}h{w:g}v{unit:g}h{-w:g}z")
                else:
                    col += 1
        cx += (4 if ch == "," else 6) * unit
    if not steps:
        return ""
    return f'<path fill="{color}" d="{"".join(steps)}"/>'


def pixel_icon(name: str, x: float, y: float, unit: float, palette: dict[str, str]) -> str:
    rows = ICONS[name]
    out: list[str] = []
    for key, col in palette.items():
        steps = [
            f"M{x + m.start() * unit:g} {y + j * unit:g}h{len(m.group(0)) * unit:g}v{unit:g}h{-len(m.group(0)) * unit:g}z"
            for j, row in enumerate(rows)
            for m in re.finditer(key + "+", row)
        ]
        if steps:
            out.append(f'<path fill="{col}" d="{"".join(steps)}"/>')
    return "".join(out)


def build_grid(calendar: list[dict]) -> tuple[list[tuple[int, int, int, str]], int]:
    """Convert chronological calendar list into (col, row, level, date_str) tuples."""
    if not calendar:
        return [], 53
    first = date.fromisoformat(calendar[0]["date"])
    start_sunday = first - timedelta(days=(first.weekday() + 1) % 7)
    cells: list[tuple[int, int, int, str]] = []
    max_col = 0
    for item in calendar:
        d = date.fromisoformat(item["date"])
        delta = (d - start_sunday).days
        col = delta // 7
        row = delta % 7
        if col > max_col:
            max_col = col
        cells.append((col, row, int(item["level"]), item["date"]))
    return cells, max_col + 1


def render_heatmap_screen(
    *,
    mode: str,
    t: dict[str, str],
    cells: list[tuple[int, int, int, str]],
    num_cols: int,
    as_of: str,
    sx: float,
    sy: float,
    sw: float,
    sh: float,
    cell: float,
    gap: float,
    uid: str,
) -> tuple[str, str]:
    """Return (defs_svg, screen_group_svg) for the recessed CRT heatmap display."""
    grid_w = num_cols * (cell + gap) - gap
    grid_h = 7 * (cell + gap) - gap
    gx = sx + (sw - grid_w) / 2
    gy = sy + 30 + (sh - 46 - grid_h) / 2

    beam_w = max(56.0, sw * 0.11)
    beam_start = sx - beam_w - 10
    beam_end = sx + sw + 20

    defs = f"""
    <clipPath id="crt-clip-{uid}">
      <rect x="{sx + 2:g}" y="{sy + 2:g}" width="{sw - 4:g}" height="{sh - 4:g}" rx="3"/>
    </clipPath>
    <linearGradient id="beam-grad-{uid}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['beam_glow']}" stop-opacity="0"/>
      <stop offset="72%" stop-color="{t['beam_glow']}" stop-opacity="0.18"/>
      <stop offset="94%" stop-color="{t['beam_core']}" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0.88"/>
    </linearGradient>
    <pattern id="crt-scan-{uid}" width="4" height="4" patternUnits="userSpaceOnUse">
      <rect width="4" height="1" fill="{t['scan_color']}" opacity="{t['scan_op']}"/>
    </pattern>
    """

    # Group static cells by level into 5 compact paths
    level_paths: list[list[str]] = [[] for _ in range(5)]
    hot_cells: list[tuple[float, float, int, int]] = []
    for col, row, lvl, _ in cells:
        cx = gx + col * (cell + gap)
        cy = gy + row * (cell + gap)
        level_paths[lvl].append(f"M{cx:g} {cy:g}h{cell:g}v{cell:g}h{-cell:g}z")
        if lvl >= 3:
            hot_cells.append((cx, cy, lvl, col))

    # Pick up to 24 evenly spaced high-activity nodes for subtle SMIL phosphor shimmer
    pulse_svg: list[str] = []
    if hot_cells:
        step = max(1, len(hot_cells) // 24)
        for idx, (cx, cy, lvl, col) in enumerate(hot_cells[::step][:24]):
            fill = "#ffffff" if lvl == 4 else t["levels"][4]
            dur = round(2.6 + (idx % 5) * 0.45, 2)
            begin = round((col / max(1, num_cols)) * 6.5, 2)
            pulse_svg.append(
                f'<rect x="{cx:g}" y="{cy:g}" width="{cell:g}" height="{cell:g}" fill="{fill}" opacity="0">'
                f'<animate attributeName="opacity" values="0;0;0.75;0.15;0" keyTimes="0;0.35;0.5;0.68;1" '
                f'dur="{dur}s" begin="-{begin}s" repeatCount="indefinite"/></rect>'
            )

    # Month/legend chrome inside the dark CRT glass
    screen_ink = "#dffbff" if mode == "night" else "#f8e8ff"
    screen_sub = "#69c7e8" if mode == "night" else "#d99dff"
    legend_x = sx + sw - 122
    legend_y = sy + sh - 13
    legend_cells = "".join(
        f'<rect x="{legend_x + 28 + i * 11:g}" y="{legend_y - 7:g}" width="8" height="8" fill="{col}"/>'
        for i, col in enumerate(t["levels"])
    )

    body = f"""
    <!-- Recessed CRT Screen -->
    <rect x="{sx:g}" y="{sy:g}" width="{sw:g}" height="{sh:g}" rx="4" fill="{t['screen']}" stroke="{t['screen_border']}" stroke-width="2"/>
    <g clip-path="url(#crt-clip-{uid})">
      <!-- Subtle oscilloscope backdrop grid -->
      <path stroke="{t['grid_line']}" stroke-width="1" d="M{sx:g} {sy + 26:g}H{sx + sw:g}M{sx:g} {sy + sh - 22:g}H{sx + sw:g}"/>
      <!-- Top HUD bar inside CRT -->
      <rect x="{sx + 12:g}" y="{sy + 9:g}" width="7" height="7" fill="{t['beam_core']}">
        <animate attributeName="opacity" values="1;1;0.2;1" dur="2.2s" repeatCount="indefinite"/>
      </rect>
      <text x="{sx + 25:g}" y="{sy + 16.5:g}" font-size="11" letter-spacing="1.4" fill="{screen_ink}">CRT-SCAN // 52W ACTIVITY MATRIX</text>
      <text x="{sx + sw - 16:g}" y="{sy + 16.5:g}" font-size="11" letter-spacing="1" text-anchor="end" fill="{screen_sub}">SYNC {as_of}  <tspan fill="{t['beam_core']}">[ACTIVE]</tspan></text>

      <!-- Contribution cells (grouped by intensity level) -->
      {"".join(f'<path fill="{t["levels"][lvl]}" d="{"".join(p)}"/>' for lvl, p in enumerate(level_paths) if p)}

      <!-- High-activity phosphor node shimmer -->
      <g class="ambient">{"".join(pulse_svg)}</g>

      <!-- Sweeping CRT Laser Scanner Beam -->
      <g class="ambient">
        <g>
          <rect x="0" y="{sy + 26:g}" width="{beam_w:g}" height="{sh - 48:g}" fill="url(#beam-grad-{uid})"/>
          <rect x="{beam_w - 2.5:g}" y="{sy + 26:g}" width="2.5" height="{sh - 48:g}" fill="{t['beam_core']}" opacity="0.92"/>
          <path fill="{t['beam_core']}" d="M{beam_w - 5:g} {sy + 26:g}h7l-3.5 5zM{beam_w - 5:g} {sy + sh - 22:g}h7l-3.5 -5z"/>
          <animateTransform attributeName="transform" type="translate"
            values="{beam_start:g} 0;{beam_end:g} 0" dur="6.8s" begin="-2.2s" repeatCount="indefinite"/>
        </g>
      </g>

      <!-- CRT scanlines -->
      <rect x="{sx:g}" y="{sy:g}" width="{sw:g}" height="{sh:g}" fill="url(#crt-scan-{uid})"/>

      <!-- Bottom HUD bar inside CRT -->
      <text x="{sx + 12:g}" y="{legend_y:g}" font-size="10" letter-spacing="1.1" fill="{screen_sub}">&gt; SCAN_FREQ: 60Hz  //  USER: KINGSZNHONE</text>
      <text x="{legend_x:g}" y="{legend_y:g}" font-size="9.5" fill="{screen_sub}">LOW</text>
      {legend_cells}
      <text x="{legend_x + 86:g}" y="{legend_y:g}" font-size="9.5" fill="{screen_sub}">MAX</text>
    </g>
    """
    return defs, body


def render_equalizer(
    *,
    t: dict[str, str],
    weekly: list[int],
    x: float,
    y: float,
    w: float,
    h: float,
) -> str:
    """Render a 24-bar 8-bit synthwave equalizer driven by real recent weekly activity."""
    bars = weekly[-24:] if len(weekly) >= 24 else ([0] * (24 - len(weekly)) + weekly)
    peak = max(max(bars, default=1), 1)
    n = len(bars)
    gap = 4.0
    bw = (w - gap * (n - 1)) / n
    out = [
        f'<rect x="{x - 8:g}" y="{y - 16:g}" width="{w + 16:g}" height="{h + 24:g}" rx="3" '
        f'fill="{t["screen"]}" stroke="{t["screen_border"]}" stroke-width="1.5"/>',
        f'<text x="{x:g}" y="{y - 4:g}" font-size="9.5" letter-spacing="1.2" fill="{t["cyan"] if t["screen"] == "#050914" else "#d99dff"}">SIGNAL // 24W PULSE</text>',
    ]
    for i, val in enumerate(bars):
        ratio = max(0.14, val / peak)
        bh = round(ratio * h, 1)
        bx = x + i * (bw + gap)
        by = y + (h - bh)
        col = t["eq_hi"] if ratio > 0.72 else (t["eq_mid"] if ratio > 0.38 else t["eq_low"])
        # Subtle animated bounce around the real bar height
        bh2 = round(min(h, bh * 1.18 + 2), 1)
        by2 = round(y + (h - bh2), 1)
        dur = round(1.8 + (i % 5) * 0.35, 2)
        begin = round(i * 0.17, 2)
        out.append(
            f'<rect x="{bx:g}" y="{by:g}" width="{bw:g}" height="{bh:g}" fill="{col}">'
            f'<animate class="ambient" attributeName="height" values="{bh:g};{bh2:g};{bh:g}" dur="{dur}s" begin="-{begin}s" repeatCount="indefinite"/>'
            f'<animate class="ambient" attributeName="y" values="{by:g};{by2:g};{by:g}" dur="{dur}s" begin="-{begin}s" repeatCount="indefinite"/>'
            f'</rect>'
        )
    return "".join(out)


def render_desktop(mode: str, stats: dict) -> str:
    t = THEMES[mode]
    cells, num_cols = build_grid(stats["calendar"])
    defs, screen = render_heatmap_screen(
        mode=mode,
        t=t,
        cells=cells,
        num_cols=num_cols,
        as_of=stats["as_of"],
        sx=486,
        sy=22,
        sw=1086,
        sh=208,
        cell=14,
        gap=5.5,
        uid=f"desk-{mode}",
    )

    c_str = f"{stats['contributions']:,}"
    s_str = f"{stats['current_streak']}D/{stats['longest_streak']}D"
    r_str = str(stats.get("public_repos", 0))
    st_str = str(stats.get("stars", 0))

    cards = [
        ("CONTRIBUTIONS", c_str, "contrib", {"a": t["cyan"], "b": t["magenta"], "c": t["amber"]}, 30, 26),
        ("STREAK CUR/MAX", s_str, "streak", {"a": t["amber"]}, 252, 26),
        ("PUBLIC REPOS", r_str, "repos", {"a": t["cyan"], "b": t["amber"], "c": t["magenta"]}, 30, 102),
        ("TOTAL STARS", st_str, "stars", {"a": t["magenta"]}, 252, 102),
    ]
    cards_svg: list[str] = []
    for label, val, icon_name, pal, cx, cy in cards:
        cards_svg.append(
            f'<rect x="{cx}" y="{cy}" width="208" height="66" rx="3" fill="{t["bezel"]}" stroke="{t["bezel_hi"]}" stroke-width="1.5"/>'
            f'<rect x="{cx}" y="{cy}" width="4" height="66" fill="{t["cyan"] if cx == 30 else t["magenta"]}"/>'
            f'{pixel_icon(icon_name, cx + 14, cy + 16, 3.2, pal)}'
            f'<text x="{cx + 54}" y="{cy + 22}" font-size="10.5" letter-spacing="1.1" fill="{t["label"]}">{label}</text>'
            f'{pixel_text(val, cx + 54, cy + 32, 3.0 if len(val) <= 7 else 2.4, t["ink"])}'
        )

    eq = render_equalizer(t=t, weekly=stats.get("weekly_intensity", []), x=38, y=194, w=414, h=28)

    screws = "".join(
        f'<rect x="{x}" y="{y}" width="8" height="8" fill="{t["screw"]}"/>'
        f'<rect x="{x + 2}" y="{y + 3}" width="4" height="2" fill="{t["chassis"]}"/>'
        for x, y in ((10, 10), (1582, 10), (10, 234), (1582, 234))
    )

    title = (
        f"ZNH Telemetry: {c_str} contributions in the last year, "
        f"{stats['current_streak']} day streak (longest {stats['longest_streak']}), "
        f"{r_str} repos, {st_str} stars."
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="252" viewBox="0 0 1600 252" role="img" xml:lang="en">
<title>{title}</title>
<defs>{defs}</defs>
<style>
  text {{ font-family: Consolas, "Cascadia Code", "Liberation Mono", Menlo, monospace; font-weight: 700; }}
  @media (prefers-reduced-motion: reduce) {{ .ambient {{ display: none; }} }}
</style>
<rect width="1600" height="252" fill="{t['chassis']}"/>
<rect x="4" y="4" width="1592" height="244" rx="4" fill="none" stroke="{t['bezel_hi']}" stroke-width="2"/>
<rect x="0" y="0" width="1600" height="3" fill="{t['cyan']}"/>
<rect x="0" y="249" width="1600" height="3" fill="{t['magenta']}"/>
{screws}
{"".join(cards_svg)}
{eq}
{screen}
</svg>
"""


def render_mobile(mode: str, stats: dict) -> str:
    t = THEMES[mode]
    cells, num_cols = build_grid(stats["calendar"])
    defs, screen = render_heatmap_screen(
        mode=mode,
        t=t,
        cells=cells,
        num_cols=num_cols,
        as_of=stats["as_of"],
        sx=20,
        sy=156,
        sw=760,
        sh=184,
        cell=10,
        gap=3.6,
        uid=f"mob-{mode}",
    )

    c_str = f"{stats['contributions']:,}"
    s_str = f"{stats['current_streak']}D/{stats['longest_streak']}D"
    r_str = str(stats.get("public_repos", 0))
    st_str = str(stats.get("stars", 0))

    cards = [
        ("CONTRIBS", c_str, "contrib", {"a": t["cyan"], "b": t["magenta"], "c": t["amber"]}, 20, 20),
        ("STREAK", s_str, "streak", {"a": t["amber"]}, 212, 20),
        ("REPOS", r_str, "repos", {"a": t["cyan"], "b": t["amber"], "c": t["magenta"]}, 404, 20),
        ("STARS", st_str, "stars", {"a": t["magenta"]}, 596, 20),
    ]
    cards_svg: list[str] = []
    for i, (label, val, icon_name, pal, cx, cy) in enumerate(cards):
        cards_svg.append(
            f'<rect x="{cx}" y="{cy}" width="184" height="66" rx="3" fill="{t["bezel"]}" stroke="{t["bezel_hi"]}" stroke-width="1.5"/>'
            f'<rect x="{cx}" y="{cy}" width="4" height="66" fill="{t["cyan"] if i % 2 == 0 else t["magenta"]}"/>'
            f'{pixel_icon(icon_name, cx + 12, cy + 18, 2.8, pal)}'
            f'<text x="{cx + 46}" y="{cy + 23}" font-size="10.5" letter-spacing="1" fill="{t["label"]}">{label}</text>'
            f'{pixel_text(val, cx + 46, cy + 33, 2.5 if len(val) <= 6 else 2.1, t["ink"])}'
        )

    eq = render_equalizer(t=t, weekly=stats.get("weekly_intensity", []), x=28, y=114, w=744, h=24)

    title = (
        f"ZNH Telemetry: {c_str} contributions in the last year, "
        f"{stats['current_streak']} day streak (longest {stats['longest_streak']}), "
        f"{r_str} repos, {st_str} stars."
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="800" height="360" viewBox="0 0 800 360" role="img" xml:lang="en">
<title>{title}</title>
<defs>{defs}</defs>
<style>
  text {{ font-family: Consolas, "Cascadia Code", "Liberation Mono", Menlo, monospace; font-weight: 700; }}
  @media (prefers-reduced-motion: reduce) {{ .ambient {{ display: none; }} }}
</style>
<rect width="800" height="360" fill="{t['chassis']}"/>
<rect x="3" y="3" width="794" height="354" rx="4" fill="none" stroke="{t['bezel_hi']}" stroke-width="2"/>
<rect x="0" y="0" width="800" height="3" fill="{t['cyan']}"/>
<rect x="0" y="357" width="800" height="3" fill="{t['magenta']}"/>
{"".join(cards_svg)}
{eq}
{screen}
</svg>
"""


def main() -> None:
    stats = json.loads(STATS_PATH.read_text(encoding="utf-8"))
    ASSETS.mkdir(parents=True, exist_ok=True)
    for mode in ("night", "day"):
        (ASSETS / f"metrics-{mode}.svg").write_text(render_desktop(mode, stats), encoding="utf-8", newline="\n")
        (ASSETS / f"metrics-{mode}-mobile.svg").write_text(render_mobile(mode, stats), encoding="utf-8", newline="\n")
    print("Generated CRT Scanner Heatmap SVGs (desktop + mobile, day/night).")


if __name__ == "__main__":
    main()
