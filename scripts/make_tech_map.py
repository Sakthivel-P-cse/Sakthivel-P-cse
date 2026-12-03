#!/usr/bin/env python3
"""Tech map: contribution-graph cubes in 3D, wired to a core. A chaos test knocks stacks over."""
import random
from html import escape
from pathlib import Path

W, H = 900, 660
# palette of the dark contribution card (assets/cards.dark.svg)
BG, LINE, TEXT, MUTED, RED = "#0b1a1f", "#1e4a52", "#d6f5f2", "#7fb5b5", "#f78166"
TEAL, BLUE = "#4fd1c5", "#6fb3ff"
# top, left, right faces
TOWER = ("#1f8f9a", "#12333a", "#16606a")
CORE = ("#2f6bff", "#0a1e43", "#124e92")
CORE_HI = ("#6fb3ff", "#124e92", "#2f6bff")
REDS = ("#f78166", "#8e2f24", "#c4503c")
CX, CY = 450, 385       # core
A, PITCH = 18, 30       # cube half-width, vertical distance between cubes
BEAT, SLOT = 3, 5       # seconds between pulses; seconds between chaos kills

# name, x, base y, label side, techs (bottom cube first)
TOWERS = [
    ("distributed systems", 205, 306, -1, ["gRPC", "SWIM", "Gossip", "CRDTs", "Raft"]),
    ("AI infrastructure", 450, 222, 1, ["MCP", "Temporal", "RAG", "LangGraph"]),
    ("backend", 695, 306, 1, ["SQL", "Java", "TypeScript", "Python", "Go"]),
    ("storage", 660, 560, 1, ["FAISS", "Qdrant", "Redis", "PostgreSQL"]),
    ("observability", 240, 560, -1, ["Kubernetes", "Tempo", "Loki", "Prometheus"]),
]
CYCLE = SLOT * len(TOWERS)


def cube(x, y, colors, a=A, extra=""):
    h = a / 2
    faces = (
        f"M{x} {y - h}l{a} {h}l{-a} {h}l{-a} {-h}z",
        f"M{x - a} {y}l{a} {h}v{a}l{-a} {-h}z",
        f"M{x + a} {y}l{-a} {h}v{a}l{a} {-h}z",
    )
    return "".join(f'<path d="{d}" fill="{c}" stroke="{BG}" stroke-width="1" {extra}/>' for d, c in zip(faces, colors))


def txt(x, y, value, fill=TEXT, size=14, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" text-anchor="{anchor}" {extra}>'
            f"{escape(value)}</text>")


def floor():
    lines = []
    for k in range(-9, 10):
        offset = k * 56
        lines.append(f"M0 {CY - 225 + offset}L{W} {CY + 225 + offset}M0 {CY + 225 + offset}L{W} {CY - 225 + offset}")
    return (f'<path d="{"".join(lines)}" stroke="{LINE}" stroke-width="0.7" opacity="0.35" '
            f'fill="none" clip-path="url(#frame)"/>')


def core():
    """3x3x3 block of small cubes that breathes apart on every pulse."""
    a, parts = 15, []
    cells = [(i, j, k) for i in range(3) for j in range(3) for k in range(3)]
    for i, j, k in sorted(cells, key=lambda c: (c[2], c[0] + c[1])):  # back to front, bottom to top
        x = CX + (i - j) * a
        y = CY + (i + j - 2) * a / 2 - (k - 1) * a
        dx, dy = (i - j) * 5, (i + j - 2) * 2.5 - (k - 1) * 5
        shade = CORE if (i + 2 * j + k) % 4 else CORE_HI
        parts.append(f'<g class="core" style="--dx:{dx}px;--dy:{dy}px">{cube(x, y, shade, a)}</g>')
    return "".join(parts)


def build():
    rng = random.Random(7)  # same rubble on every run
    wires, stacks = [], []
    for t, (name, x, base, side, techs) in enumerate(TOWERS):
        foot = base + A + 4
        bend = f"{(CX + x) / 2} {max(CY, foot) + 45}" if x != CX else f"{CX} {(CY + foot) / 2}"
        path = f"M{CX} {CY + 20}Q{bend} {x} {foot}"
        wires.append(f'<path d="{path}" stroke="{LINE}" stroke-width="2" fill="none"/>')
        wires.append(f'<path class="pulse" d="{path}" pathLength="100" stroke="{BLUE}" stroke-width="3" '
                     f'stroke-linecap="round" fill="none"/>')
        wires.append(f'<path d="M{x} {foot - 18}l36 18l-36 18l-36 -18z" fill="{BG}" stroke="{LINE}"/>')
        kill = 2 + t * SLOT
        for j, tech in enumerate(techs):
            y = base - j * PITCH
            fall = j * PITCH + rng.randint(-5, 7)
            style = f"--dx:{-side * rng.randint(14, 40)}px;--dy:{fall}px;--r:{rng.randint(-35, 35)}deg;animation-delay:{kill + j * 0.07:.2f}s"
            hop = f"animation-delay:{1 + j * 0.1:.2f}s"
            stacks.append(
                f'<g class="fall" style="{style}"><g class="hop" style="{hop}">{cube(x, y, TOWER)}'
                f'<g class="hurt" style="animation-delay:{kill + j * 0.07:.2f}s">{cube(x, y, REDS)}</g></g></g>')
            stacks.append(txt(x + side * (A + 14), y + 14, tech, anchor="start" if side > 0 else "end"))
        top = base - (len(techs) - 1) * PITCH - 28
        stacks.append(txt(x, top, name.upper(), TEAL, 12, "middle", 'letter-spacing="2"'))
        stacks.append(f'<g class="down" style="animation-delay:{kill}s">'
                      f'{txt(x, top - 19, "KILLED → REBUILDING", RED, 11, "middle", 'letter-spacing="1.5"')}</g>')

    css = f"""
.core{{animation:breathe {BEAT}s ease-in-out infinite}}
.pulse{{stroke-dasharray:7 200;stroke-dashoffset:8;animation:travel {BEAT}s linear infinite}}
.hop{{animation:hop {BEAT}s ease-out infinite}}
.fall{{transform-box:fill-box;transform-origin:center;animation:fall {CYCLE}s ease-in infinite}}
.hurt{{opacity:0;animation:hurt {CYCLE}s linear infinite}}
.down{{opacity:0;animation:hurt {CYCLE}s linear infinite}}
@keyframes breathe{{0%,30%,100%{{transform:translate(0,0)}}12%{{transform:translate(var(--dx),var(--dy))}}}}
@keyframes travel{{0%{{stroke-dashoffset:8}}35%,100%{{stroke-dashoffset:-101}}}}
@keyframes hop{{0%,12%,100%{{transform:translateY(0)}}5%{{transform:translateY(-7px)}}}}
@keyframes fall{{0%,17%,100%{{transform:translate(0,0) rotate(0)}}2.5%,11%{{transform:translate(var(--dx),var(--dy)) rotate(var(--r))}}}}
@keyframes hurt{{0%{{opacity:0}}0.5%,13%{{opacity:1}}17%,100%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.pulse{{display:none}}}}
"""
    label = "What I build, wired to one core. " + " ".join(
        f"{name}: {', '.join(reversed(techs))}." for name, *_, techs in TOWERS)
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="{escape(label)}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">',
        f"<style>{css}</style>",
        f'<defs><clipPath id="frame"><rect width="{W}" height="{H}" rx="12"/></clipPath>'
        f'<radialGradient id="glow" gradientUnits="userSpaceOnUse" cx="{W}" cy="0" r="480">'
        f'<stop offset="0" stop-color="{TEAL}" stop-opacity="0.06"/><stop offset="1" stop-color="{TEAL}" stop-opacity="0"/>'
        f'</radialGradient></defs>',
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{BG}" stroke="{LINE}"/>',
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="url(#glow)"/>',
        floor(),
        txt(24, 36, "CHAOS TEST · KILL ONE STACK", TEAL, 12, extra='letter-spacing="2"'),
        *wires,
        core(),
        *stacks,
        txt(CX, H - 20, "EVERY 5 S A STACK GOES DOWN · IT COMES BACK", MUTED, 11, "middle"),
        "</svg>",
    ])


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "assets" / "tech-map.svg"
    out.write_text(build(), encoding="utf-8")
