"""Render the 8-bit cyber-terminal header bar, top button, and 2-tab footer dock SVGs.

Outputs (English-only, day/night pairs):
  - assets/header-{mode}.svg      (984x74, 82% width)
  - assets/projects-{mode}.svg    (216x74, 18% width)
  - assets/dock-zangai-{mode}.svg (600x56, 50% width)
  - assets/dock-blog-{mode}.svg   (600x56, 50% width)
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

THEMES = {
    "night": {
        "bg": "#080d1d",
        "panel": "#0d162e",
        "rail": "#2df5ff",
        "rail_dim": "#19355c",
        "accent": "#ff4fd8",
        "accent2": "#ffb347",
        "title": "#edfaff",
        "prompt": "#2df5ff",
        "cmd": "#b8dfff",
        "muted": "#5c7ca8",
        "led": "#2df5ff",
        "scan": "#2df5ff",
        "scan_op": "0.04",
        "av_bg": "#0a1329",
        "av_glow": "#17325c",
        "av_hood": "#141a2b",
        "av_hood_hi": "#24304d",
        "av_shadow": "#050811",
        "av_rim_l": "#2df5ff",
        "av_rim_r": "#ff4fd8",
        "av_skin": "#d6c2b4",
        "av_skin_dk": "#a89286",
        "av_eye": "#0a0f1e",
        "av_eye_glint": "#7ef8ff",
        "av_mask": "#0b101d",
        "av_mask_edge": "#3a547a",
        "av_mark": "#eefaff",
        "av_cord": "#7fb3d9",
    },
    "day": {
        "bg": "#f5ebff",
        "panel": "#efe0ff",
        "rail": "#e044a7",
        "rail_dim": "#c6a6eb",
        "accent": "#00a8c6",
        "accent2": "#ff8a4c",
        "title": "#231242",
        "prompt": "#d12d93",
        "cmd": "#3e2469",
        "muted": "#7e60a8",
        "led": "#00b4cc",
        "scan": "#7b3bb8",
        "scan_op": "0.035",
        "av_bg": "#231242",
        "av_glow": "#45237a",
        "av_hood": "#151226",
        "av_hood_hi": "#2d254d",
        "av_shadow": "#090714",
        "av_rim_l": "#5ef2ff",
        "av_rim_r": "#ff6ac1",
        "av_skin": "#e6cfc0",
        "av_skin_dk": "#bfa395",
        "av_eye": "#120c24",
        "av_eye_glint": "#5ef2ff",
        "av_mask": "#0c0a1a",
        "av_mask_edge": "#6c529e",
        "av_mark": "#ffffff",
        "av_cord": "#d6b8ff",
    },
}

# Crisp 24x24 close-up pixel-art Alan Walker hooded head + sleek black face mask (cropped at chin)
AVATAR_SPRITE = (
    "........................",
    "......ggllHHHHrrgg......",
    "....ggllHHHHHHHHrrgg....",
    "...glHHHHHHHHHHHHHHrg...",
    "..glHHhHHHHHHHHHHhHHrg..",
    "..glHHddddddddddddHHrg..",
    ".glHHddddddddddddddHHrg.",
    ".glHdddkkkkkkkkkkdddHrg.",
    ".glHddksssssssssskddHrg.",
    ".glHddssegessegessddHrg.",
    ".glHddksssmmmmssskddHrg.",
    ".glHddmmmMMMMMMmmmddHrg.",
    ".glHHdmMMMMMMMMMMmdHHrg.",
    ".glHHdMMMMMMMMMMMMdHHrg.",
    ".glHHdMMMMmMMmMMMMdHHrg.",
    "..glHdMMMMMmmMMMMMdHrg..",
    "..glHHdMMMMMMMMMMdHHrg..",
    "..glHHmMMMMMMMMMMmHHrg..",
    "...glHHmMMMMMMMMmHHrg...",
    "...glHHHmMMMMMMmHHHrg...",
    "....glHHHmMMMMmHHHrg....",
    "....glHHHHmmmmHHHHrg....",
    "....glHHHHHHHHHHHHrg....",
    "........................",
)


def pixel_emblem(t: dict[str, str]) -> str:
    """Render the 24x24 pixel-art Alan Walker hoodie + mask avatar at 2x scale."""
    palette = {
        "g": t["av_glow"],
        "l": t["av_rim_l"],
        "r": t["av_rim_r"],
        "H": t["av_hood"],
        "h": t["av_hood_hi"],
        "d": t["av_shadow"],
        "s": t["av_skin"],
        "S": t["av_skin"],
        "k": t["av_skin_dk"],
        "e": t["av_eye"],
        "m": t["av_mask_edge"],
        "M": t["av_mask"],
        "w": t["av_mark"],
        "W": t["av_rim_l"],
        "c": t["av_cord"],
    }
    # Merge identical colors into compact paths
    by_color: dict[str, list[str]] = {}
    for ch, col in palette.items():
        for y, row in enumerate(AVATAR_SPRITE):
            for m in re.finditer(re.escape(ch) + "+", row):
                x = m.start()
                w = len(m.group(0))
                by_color.setdefault(col, []).append(f"M{x} {y}h{w}v1h-{w}z")

    # Bright eye glint pixels rendered last with subtle pulse
    paths = [f'<path fill="{col}" d="{"".join(steps)}"/>' for col, steps in by_color.items()]
    return (
        f'<g transform="translate(22 13) scale(2)">'
        f'<rect x="0" y="0" width="24" height="24" fill="{t["av_bg"]}" stroke="{t["rail_dim"]}" stroke-width="1"/>'
        f'{"".join(paths)}'
        f'<rect x="9" y="9" width="1" height="1" fill="{t["av_eye_glint"]}">'
        f'<animate attributeName="opacity" values="0.7;1;0.7" dur="3.2s" repeatCount="indefinite"/></rect>'
        f'<rect x="14" y="9" width="1" height="1" fill="{t["av_eye_glint"]}">'
        f'<animate attributeName="opacity" values="0.7;1;0.7" dur="3.2s" repeatCount="indefinite"/></rect>'
        f'<rect x="0" y="0" width="24" height="24" fill="none" stroke="{t["rail"]}" stroke-width="0.6" opacity="0.6"/>'
        f"</g>"
    )


def render_header(mode: str) -> str:
    t = THEMES[mode]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="984" height="74" viewBox="0 0 984 74" role="img" xml:lang="en">
<title>ZNH · Night City High-Altitude Safehouse</title>
<defs>
  <pattern id="hdr-scan-{mode}" width="4" height="4" patternUnits="userSpaceOnUse">
    <rect width="4" height="1" fill="{t['scan']}" opacity="{t['scan_op']}"/>
  </pattern>
  <clipPath id="type-clip-{mode}">
    <rect x="268" y="0" width="664" height="70" class="type-mask"/>
  </clipPath>
</defs>
<style>
  text {{ font-family: Consolas, "Cascadia Code", "Liberation Mono", Menlo, monospace; font-weight: 700; }}
  @keyframes typing {{
    0%, 52% {{ width: 620px; }}
    64%, 69% {{ width: 0px; }}
    88%, 100% {{ width: 620px; }}
  }}
  @keyframes blink {{
    0%, 49% {{ opacity: 1; }}
    50%, 100% {{ opacity: 0; }}
  }}
  .type-mask {{ animation: typing 10.5s steps(54, end) infinite; }}
  .cursor {{ animation: blink 0.9s steps(1, end) infinite; }}
  @media (prefers-reduced-motion: reduce) {{
    .type-mask {{ animation: none; width: 620px; }}
    .cursor {{ animation: none; opacity: 1; }}
  }}
</style>
<rect width="984" height="74" fill="{t['bg']}"/>
<rect width="984" height="70" fill="url(#hdr-scan-{mode})"/>
<rect y="0" width="984" height="2" fill="{t['rail_dim']}"/>
<rect y="70" width="984" height="4" fill="{t['rail']}"/>
<rect x="0" y="70" width="180" height="4" fill="{t['accent']}"/>
{pixel_emblem(t)}
<text x="88" y="48" font-size="34" letter-spacing="4" fill="{t['title']}">ZNH</text>
<rect x="180" y="21" width="6" height="6" fill="{t['led']}">
  <animate attributeName="opacity" values="1;1;0.25;1" dur="2.6s" repeatCount="indefinite"/>
</rect>
<text x="192" y="28" font-size="11" letter-spacing="1.5" fill="{t['muted']}">ONLINE</text>
<text x="180" y="49" font-size="11" letter-spacing="1.2" fill="{t['accent']}">SEC-09</text>
<rect x="248" y="18" width="2" height="36" fill="{t['rail_dim']}"/>
<g clip-path="url(#type-clip-{mode})">
  <text x="270" y="45" font-size="20" fill="{t['cmd']}"><tspan fill="{t['prompt']}">root@znh</tspan><tspan fill="{t['muted']}">:</tspan><tspan fill="{t['accent']}">~</tspan><tspan fill="{t['muted']}">$ </tspan>./watch_rain --sector=megacity</text>
</g>
<rect x="795" y="27" width="11" height="22" fill="{t['rail']}" class="cursor"/>
</svg>
"""


def render_projects_btn(mode: str) -> str:
    t = THEMES[mode]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="216" height="74" viewBox="0 0 216 74" role="img" xml:lang="en">
<title>Projects</title>
<defs>
  <pattern id="btn-scan-{mode}" width="4" height="4" patternUnits="userSpaceOnUse">
    <rect width="4" height="1" fill="{t['scan']}" opacity="{t['scan_op']}"/>
  </pattern>
</defs>
<style>
  text {{ font-family: Consolas, "Cascadia Code", "Liberation Mono", Menlo, monospace; font-weight: 700; }}
</style>
<rect width="216" height="74" fill="{t['bg']}"/>
<rect width="216" height="70" fill="url(#btn-scan-{mode})"/>
<rect y="0" width="216" height="2" fill="{t['rail_dim']}"/>
<rect y="70" width="216" height="4" fill="{t['rail']}"/>
<rect x="0" y="18" width="2" height="36" fill="{t['rail_dim']}"/>
<rect x="18" y="16" width="180" height="40" fill="{t['panel']}" stroke="{t['rail_dim']}" stroke-width="2"/>
<rect x="18" y="16" width="6" height="40" fill="{t['accent']}"/>
<text x="42" y="43" font-size="21" letter-spacing="1.5" fill="{t['title']}">PROJECTS</text>
<path fill="{t['rail']}" d="M170 27h14v14h-3.5v-8l-10.5 10.5-2.5-2.5L178 30.5h-8z"/>
</svg>
"""


def render_dock_tab(
    mode: str,
    *,
    slug: str,
    code: str,
    label: str,
    tag: str,
    width: int,
    accent_key: str,
    left_sep: bool,
) -> str:
    t = THEMES[mode]
    accent = t[accent_key]
    sep = f'<rect x="0" y="12" width="2" height="32" fill="{t["rail_dim"]}"/>' if left_sep else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="56" viewBox="0 0 {width} 56" role="img" xml:lang="en">
<title>{code} // {label} ({tag})</title>
<defs>
  <pattern id="dock-scan-{slug}-{mode}" width="4" height="4" patternUnits="userSpaceOnUse">
    <rect width="4" height="1" fill="{t['scan']}" opacity="{t['scan_op']}"/>
  </pattern>
</defs>
<style>
  text {{ font-family: Consolas, "Cascadia Code", "Liberation Mono", Menlo, monospace; font-weight: 700; }}
</style>
<rect width="{width}" height="56" fill="{t['bg']}"/>
<rect width="{width}" height="56" fill="url(#dock-scan-{slug}-{mode})"/>
<rect y="53" width="{width}" height="3" fill="{accent}"/>
{sep}
<rect x="14" y="10" width="{width - 28}" height="34" fill="{t['panel']}" stroke="{t['rail_dim']}" stroke-width="1.5"/>
<rect x="14" y="10" width="5" height="34" fill="{accent}"/>
<rect x="30" y="24" width="6" height="6" fill="{accent}">
  <animate attributeName="opacity" values="1;0.3;1" dur="3.0s" repeatCount="indefinite"/>
</rect>
<text x="48" y="33" font-size="16" letter-spacing="1.6" fill="{t['title']}"><tspan fill="{accent}">{code}</tspan> // {label}</text>
<text x="{width - 52}" y="32" font-size="11.5" letter-spacing="1.1" text-anchor="end" fill="{t['muted']}">[{tag}]</text>
<path fill="{t['rail']}" d="M{width - 40} 21h11v11h-2.5v-6.5l-7.5 7.5-1.8-1.8 7.5-7.5H{width - 40}z"/>
</svg>
"""


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    tabs = [
        ("zangai", "01", "ZANGAI", "zangai.family", 600, "rail", False),
        ("blog", "02", "BLOG", "blog.zangai.family", 600, "accent", True),
    ]
    for mode in ("night", "day"):
        (ASSETS / f"header-{mode}.svg").write_text(render_header(mode), encoding="utf-8", newline="\n")
        (ASSETS / f"projects-{mode}.svg").write_text(render_projects_btn(mode), encoding="utf-8", newline="\n")
        for slug, code, label, tag, width, accent_key, left_sep in tabs:
            svg = render_dock_tab(
                mode,
                slug=slug,
                code=code,
                label=label,
                tag=tag,
                width=width,
                accent_key=accent_key,
                left_sep=left_sep,
            )
            (ASSETS / f"dock-{slug}-{mode}.svg").write_text(svg, encoding="utf-8", newline="\n")
    print("Generated header (Alan Walker avatar), projects button, and 2-tab footer dock SVGs.")


if __name__ == "__main__":
    main()
