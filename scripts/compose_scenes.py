"""Compose animated SVG hero scenes from 8-bit PNGs + deterministic SVG SMIL overlays.

Inputs (in raw/):
  - safehouse-night.png (1600x768)
  - safehouse-day.png   (1600x768)

Outputs (in assets/):
  - safehouse-night.svg
  - safehouse-day.svg
"""

from __future__ import annotations

import base64
import io
from pathlib import Path
from random import Random
from xml.sax.saxutils import escape as xml_escape
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
ASSETS = ROOT / "assets"


def encode_png(im: Image.Image, *, colors: int = 256) -> str:
    """Palette-optimize pixel art cleanly and return base64 PNG string."""
    rgb = im.convert("RGB")
    pal = rgb.quantize(colors=colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    buf = io.BytesIO()
    pal.save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def anim(attr: str, values: str, dur: float, begin: float = 0.0, key_times: str = "") -> str:
    kt = f' keyTimes="{key_times}"' if key_times else ""
    bg = f' begin="-{begin:.2f}s"' if begin else ""
    return (
        f'<animate attributeName="{attr}" values="{values}" '
        f'dur="{dur:.2f}s"{bg} repeatCount="indefinite"{kt}/>'
    )


def anim_move(values: str, dur: float, begin: float = 0.0) -> str:
    bg = f' begin="-{begin:.2f}s"' if begin else ""
    return (
        f'<animateTransform attributeName="transform" type="translate" '
        f'values="{values}" dur="{dur:.2f}s"{bg} repeatCount="indefinite"/>'
    )


def rain_layers(
    rng: Random,
    w: int,
    h: int,
    stroke: str,
    specs: list[tuple[int, int, int, int, float, float, float]],
) -> str:
    """Seamless repeating diagonal rain sheets."""
    out: list[str] = []
    for count, drop, wind, length, width, opacity, dur in specs:
        paths: list[str] = []
        for _ in range(count):
            x = rng.randrange(-220, w + 260)
            y = rng.randrange(0, drop)
            run = rng.randint(length // 2, length)
            dx = run * wind / drop
            for k in range(-1, h // drop + 2):
                tx = x + k * wind
                ty = y + k * drop
                if -60 < tx < w + 60 and -drop - 50 < ty < h + 20:
                    paths.append(f"M{tx} {ty}l{dx:.1f} {run}")
        out.append(
            f'<path d="{"".join(paths)}" fill="none" stroke="{stroke}" '
            f'stroke-width="{width}" stroke-linecap="round" opacity="{opacity}">'
            + anim_move(f"0 0;{wind} {drop}", dur)
            + "</path>"
        )
    return "".join(out)


def floating_motes(
    rng: Random,
    points: list[tuple[int, int]],
    color: str,
    dur: float,
) -> str:
    """Gentle sunlit vaporwave dust motes for daytime mode."""
    out: list[str] = []
    for i, (x, y) in enumerate(points):
        dx = rng.randint(-18, 22)
        dy = rng.randint(-28, -12)
        r = round(rng.uniform(1.4, 2.5), 1)
        b = i * 0.85
        out.append(
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" opacity="0">'
            + anim_move(f"0 0;{dx} {dy};0 0", dur + (i % 3) * 1.1, b)
            + anim("opacity", "0;.78;.35;.82;0", dur + (i % 3) * 1.1, b)
            + "</circle>"
        )
    return "".join(out)


def safehouse_effects(mode: str) -> str:
    night = mode == "night"
    rng = Random(2077 if night else 1984)
    defs: list[str] = []
    items: list[str] = []

    # Window glass clip path: strictly outside glass panes, excluding CRT monitors & Dr Pepper top rim
    defs.append(
        '<clipPath id="sh-win">'
        '<path d="M0 0H46V465H0ZM98 0H1492V566H1086V526H1002V566H812V412H242V566H98ZM1548 0H1600V566H1548Z"/>'
        '</clipPath>'
        '<clipPath id="sh-crt-l"><rect x="285" y="452" width="227" height="143"/></clipPath>'
        '<clipPath id="sh-crt-r"><rect x="572" y="450" width="208" height="140"/></clipPath>'
        '<radialGradient id="sh-beacon-red">'
        '<stop offset="0%" stop-color="#fff0f6"/><stop offset="35%" stop-color="#ff3b7f" stop-opacity="0.78"/>'
        '<stop offset="100%" stop-color="#ff1a66" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="sh-crt-beam" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#2df5ff" stop-opacity="0"/>'
        '<stop offset="50%" stop-color="#2df5ff" stop-opacity="0.22"/>'
        '<stop offset="100%" stop-color="#2df5ff" stop-opacity="0"/></linearGradient>'
    )

    # 1. Outdoor skyscraper forest atmosphere (clipped to window glass)
    outdoor: list[str] = []
    if night:
        outdoor.append(
            rain_layers(
                rng,
                1600,
                580,
                "#9ce8ff",
                [
                    (48, 220, -34, 18, 1.1, 0.21, 0.62),
                    (32, 290, -48, 28, 1.5, 0.31, 0.52),
                    (16, 360, -62, 42, 1.9, 0.42, 0.46),
                ],
            )
        )
        # Raindrop streaks gliding down the window glass
        for i, (gx, gy) in enumerate([(175, 80), (415, 125), (690, 62), (960, 105), (1210, 88), (1415, 140)]):
            dur = round(5.2 + i * 0.65, 2)
            outdoor.append(
                f'<path d="M{gx} {gy}v14" stroke="#d4f6ff" stroke-width="1.6" stroke-linecap="round" opacity="0">'
                + anim_move("0 0;0 135", dur, i * 1.1)
                + anim("opacity", "0;.46;.36;0", dur, i * 1.1, "0;.15;.8;1")
                + "</path>"
            )
    else:
        # Crisp cyan-blue daytime: drifting sunlit aqua motes & sky-glass glints
        outdoor.append(
            floating_motes(
                rng,
                [
                    (185, 155), (345, 210), (540, 145), (790, 170),
                    (1015, 220), (1210, 165), (1385, 215), (860, 325), (1120, 300),
                ],
                "#e6fcff",
                7.2,
            )
        )
        for i, (sx, sy, sw) in enumerate([(520, 215, 68), (820, 240, 82), (1035, 265, 64), (1345, 230, 56)]):
            outdoor.append(
                f'<rect x="{sx}" y="{sy}" width="{sw}" height="2.2" fill="#b8f4ff" opacity="0">'
                + anim("opacity", "0;.45;0", 4.4 + i * 0.5, i * 0.9)
                + anim_move("-8 0;10 0;-8 0", 5.6, i * 0.7)
                + "</rect>"
            )

    # Flat-roof corner & mast aviation warning beacons (calibrated to Willis-style boxy monoliths)
    beacon_op = "0.08;0.95;0.12;0.08" if night else "0.05;0.65;0.10;0.05"
    spires = [
        (230, 29, 13),
        (269, 44, 11),
        (473, 50, 14),
        (647, 89, 12),
        (701, 102, 11),
        (875, 42, 14),
        (929, 59, 13),
        (1151, 86, 12),
        (1304, 64, 12),
        (1368, 56, 13),
    ]
    for i, (bx, by, br) in enumerate(spires):
        dur = round(2.2 + (i % 4) * 0.42, 2)
        bg = round(i * 0.53, 2)
        outdoor.append(
            f'<circle cx="{bx}" cy="{by}" r="{br}" fill="url(#sh-beacon-red)">'
            + anim("opacity", beacon_op, dur, bg, "0;.22;.48;1")
            + "</circle>"
            + f'<rect x="{bx - 1.5}" y="{by - 1.5}" width="3" height="3" fill="#ff9cc2">'
            + anim("opacity", "0.2;1;0.2", dur, bg, "0;.22;1")
            + "</rect>"
        )

    # Subtle electric pulse along the straight vertical neon corner strips
    neon_strips = [
        (225, 105, 5, 325, "#2df5ff", 4.8, 0.4),
        (398, 192, 5, 220, "#ff4fd8", 5.2, 1.7),
        (488, 112, 5, 295, "#ffb347", 4.6, 2.3),
        (654, 265, 5, 145, "#ff4fd8", 3.9, 0.9),
        (904, 175, 5, 275, "#2df5ff", 5.5, 3.1),
        (1174, 150, 5, 300, "#2df5ff", 4.4, 1.2),
        (1243, 382, 5, 180, "#ff4fd8", 4.1, 2.6),
    ]
    strip_peak = "0.42" if night else "0.28"
    for nx, ny, nw, nh, col, dur, bg in neon_strips:
        outdoor.append(
            f'<rect x="{nx}" y="{ny}" width="{nw}" height="{nh}" fill="{col}" opacity="0">'
            + anim("opacity", f"0;{strip_peak};0.06;{strip_peak};0", dur, bg, "0;.45;.5;.55;1")
            + "</rect>"
        )

    # Distant aerial traffic light-trails weaving through skyscraper canyons
    traffic = [
        (110, 215, 1480, 200, "#ff4fd8", 12.2, 0.0),
        (1470, 278, 115, 294, "#2df5ff", 13.4, 4.5),
        (820, 345, 1480, 330, "#ffb347", 9.6, 2.1),
        (1460, 168, 720, 176, "#ff6bd8", 10.8, 6.4),
    ]
    for x1, y1, x2, y2, col, dur, bg in traffic:
        outdoor.append(
            f'<g opacity="0">'
            f'<rect x="-7" y="-1.5" width="14" height="3" rx="1.5" fill="{col}"/>'
            f'<rect x="-2" y="-1" width="4" height="2" fill="#ffffff"/>'
            f'<animateMotion path="M{x1} {y1} L{x2} {y2}" dur="{dur}s" begin="-{bg}s" repeatCount="indefinite"/>'
            + anim("opacity", "0;.85;.85;0", dur, bg, "0;.08;.92;1")
            + "</g>"
        )

    items.append(f'<g clip-path="url(#sh-win)">{"".join(outdoor)}</g>')

    # 2. Dual CRT Monitor scanline sweep & blinking terminal cursor
    items.append(
        '<g clip-path="url(#sh-crt-l)">'
        '<rect x="285" y="430" width="227" height="22" fill="url(#sh-crt-beam)">'
        + anim_move("0 0;0 185", 5.2, 0.0)
        + "</rect></g>"
        '<g clip-path="url(#sh-crt-r)">'
        '<rect x="572" y="428" width="208" height="22" fill="url(#sh-crt-beam)">'
        + anim_move("0 0;0 182", 4.7, 1.8)
        + "</rect>"
        '<rect x="615" y="544" width="7" height="10" fill="#2df5ff">'
        + anim("opacity", "1;1;0;0", 1.0, 0.0, "0;.49;.5;1")
        + "</rect></g>"
    )

    for lx, ly in ((311, 631), (731, 616)):
        items.append(
            f'<rect x="{lx - 2}" y="{ly - 2}" width="4" height="4" fill="#7affb8">'
            + anim("opacity", "0.55;1;0.55", 3.4, lx * 0.003)
            + "</rect>"
        )

    # 3. Left Server Tower flickering activity LEDs
    server_leds = [
        (55, 554, "#2df5ff", 1.3, 0.1),
        (55, 574, "#2df5ff", 1.9, 0.7),
        (132, 525, "#2df5ff", 0.9, 0.2),
        (132, 555, "#ff4fd8", 1.4, 0.5),
        (132, 577, "#ff4fd8", 1.1, 0.9),
        (132, 600, "#ffb347", 1.7, 0.3),
        (132, 622, "#2df5ff", 0.85, 0.6),
        (132, 653, "#ff4fd8", 2.1, 0.4),
    ]
    for lx, ly, col, dur, bg in server_leds:
        items.append(
            f'<rect x="{lx - 2}" y="{ly - 2}" width="5" height="4" fill="{col}">'
            + anim("opacity", "0.15;1;0.3;0.95;0.15", dur, bg)
            + "</rect>"
        )

    # 4. Right-hand 3.5" HDD SATA Hub flickering read/write activity LEDs
    hdd_leds = [
        (1345, 657, "#4dffb8", 1.15, 0.2),
        (1365, 661, "#2df5ff", 0.72, 0.5),
        (1380, 666, "#ff3b7f", 0.58, 0.1),
        (1346, 678, "#2df5ff", 1.65, 0.8),
        (1379, 687, "#ff4fd8", 1.35, 0.4),
    ]
    for lx, ly, col, dur, bg in hdd_leds:
        items.append(
            f'<rect x="{lx - 2}" y="{ly - 2}" width="5" height="4" fill="{col}">'
            + anim("opacity", "0.15;1;0.25;0.95;0.15", dur, bg)
            + "</rect>"
        )

    # 5. Subtle chilled rim specular glint on the Dr Pepper can
    items.append(
        '<path d="M1018 538h10M1023 533v10" stroke="#ffffff" stroke-width="1.5" stroke-linecap="round" opacity="0">'
        + anim("opacity", "0;0;0.85;0;0", 5.8, 1.4, "0;.42;.48;.56;1")
        + "</path>"
    )

    return f'<defs>{"".join(defs)}</defs><g class="ambient">{"".join(items)}</g>'


def wrap_svg(*, title: str, w: int, h: int, b64_png: str, effects_svg: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" xml:lang="en">\n'
        f'<title>{xml_escape(title)}</title>\n'
        f'<style>@media(prefers-reduced-motion:reduce){{.ambient{{display:none}}}}</style>\n'
        f'<image width="{w}" height="{h}" image-rendering="pixelated" xlink:href="data:image/png;base64,{b64_png}"/>\n'
        f'{effects_svg}\n'
        f'</svg>\n'
    )


def build_mode(mode: str) -> None:
    hero_path = RAW / f"safehouse-{mode}.png"
    if not hero_path.exists():
        print(f"Skipping {mode}: missing {hero_path.name}")
        return
    hero_im = Image.open(hero_path)
    hw, hh = hero_im.size
    hero_svg = wrap_svg(
        title=f"ZNH High-Altitude Cyberpunk Skyscraper Forest Safehouse ({mode})",
        w=hw,
        h=hh,
        b64_png=encode_png(hero_im, colors=256),
        effects_svg=safehouse_effects(mode),
    )
    out_hero = ASSETS / f"safehouse-{mode}.svg"
    out_hero.write_text(hero_svg, encoding="utf-8", newline="\n")
    print(f"Wrote {out_hero.name}: {out_hero.stat().st_size / 1024:.1f} KB")


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    for mode in ("night", "day"):
        build_mode(mode)


if __name__ == "__main__":
    main()
