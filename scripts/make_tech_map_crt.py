#!/usr/bin/env python3
"""Tech map on a storage-tube CRT: one beam writes a branching discharge from a low root
out to every tech, the picture stays lit and hazes up, then the PAGE key flashes it clear."""
import math
import random
from html import escape
from pathlib import Path

W, H = 900, 560
FRAME, EDGE, GLASS = "#0b1a1f", "#1e4a52", "#06110f"
TRACE, BEAM = "#62f0bd", "#effff8"     # stored phosphor, writing beam
ROOT = (360, 515)                       # low, off centre
BOX = (112, 52, 770)                    # left, top, right limits for leaves
CYCLE = 11.0
CW = 7.5                                # character width at 12px mono

DOMAINS = [
    ("DISTRIBUTED SYSTEMS", ["RAFT", "CRDTS", "GOSSIP", "SWIM", "GRPC"]),
    ("AI INFRASTRUCTURE", ["LANGGRAPH", "RAG", "TEMPORAL", "MCP"]),
    ("BACKEND", ["GO", "PYTHON", "TYPESCRIPT", "JAVA", "SQL"]),
    ("OBSERVABILITY", ["PROMETHEUS", "LOKI", "TEMPO", "KUBERNETES"]),
    ("STORAGE", ["POSTGRESQL", "REDIS", "QDRANT", "FAISS"]),
]
rng = random.Random(1979)  # same discharge on every run


def reach(theta):
    """Distance from ROOT to the leaf box along angle theta."""
    dx, dy = math.cos(theta), math.sin(theta)
    left, top, right = BOX
    hits = [(top - ROOT[1]) / dy] if dy < 0 else []
    if dx < 0:
        hits.append((left - ROOT[0]) / dx)
    if dx > 0:
        hits.append((right - ROOT[0]) / dx)
    return min(h for h in hits if h > 0)


def jag(a, b, depth=3, amount=0.14):
    """Midpoint displacement: a straight run broken into a discharge."""
    pts = [a, b]
    for _ in range(depth):
        out = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            length = math.dist(p, q)
            nx, ny = (q[1] - p[1]) / length, (p[0] - q[0]) / length
            k = rng.uniform(-amount, amount) * length
            out += [((p[0] + q[0]) / 2 + nx * k, (p[1] + q[1]) / 2 + ny * k), q]
        pts, amount = out, amount * 0.6
    return pts


def d(pts):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def frac(t):
    return f"{t / CYCLE:.4f}"


class Screen:
    def __init__(self):
        self.lines, self.texts, self.defs = [], [], []

    def line(self, pts, t0, t1, width=1.6):
        path = d(pts)
        self.lines.append((path, width, t0, t1))

    def text(self, x, y, value, anchor, t0, size=12, spacing=1):
        self.texts.append((x, y, value, anchor, t0, size, spacing))

    def render(self, animated):
        out = []
        for i, (path, width, t0, t1) in enumerate(self.lines):
            if not animated:
                out.append(f'<path d="{path}" stroke-width="{width}"/>')
                continue
            a, b = frac(t0), frac(t1)
            out.append(
                f'<path d="{path}" stroke-width="{width}" pathLength="100" stroke-dasharray="100 102" stroke-dashoffset="101">'
                f'<animate attributeName="stroke-dashoffset" values="101;101;0;0" keyTimes="0;{a};{b};1" '
                f'dur="{CYCLE}s" repeatCount="indefinite"/></path>'
                f'<circle r="2.6" fill="{BEAM}" stroke="none" opacity="0">'
                f'<animateMotion path="{path}" keyPoints="0;0;1;1" keyTimes="0;{a};{b};1" calcMode="linear" '
                f'dur="{CYCLE}s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0;1;0" keyTimes="0;{a};{b}" calcMode="discrete" '
                f'dur="{CYCLE}s" repeatCount="indefinite"/></circle>')
        for i, (x, y, value, anchor, t0, size, spacing) in enumerate(self.texts):
            label = (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" letter-spacing="{spacing}" '
                     f'text-anchor="{anchor}"{{clip}}>{escape(value)}</text>')
            if not animated:
                out.append(label.format(clip=""))
                continue
            cw = size / 12 * CW + spacing
            full = len(value) * cw
            x0 = {"start": x, "end": x - full, "middle": x - full / 2}[anchor] - 3
            step = 0.045  # the beam writes one character at a time
            times = ["0"] + [frac(t0 + k * step) for k in range(len(value) + 1)]
            widths = ["0"] + [f"{(k + 1) * cw:.1f}" for k in range(len(value))] + [f"{full + 8:.1f}"]
            self.defs.append(
                f'<clipPath id="c{i}"><rect x="{x0:.1f}" y="{y - size - 2:.1f}" width="0" height="{size + 7}">'
                f'<animate attributeName="width" values="{";".join(widths)}" keyTimes="{";".join(times)}" '
                f'calcMode="discrete" dur="{CYCLE}s" repeatCount="indefinite"/></rect></clipPath>')
            out.append(label.format(clip=f' clip-path="url(#c{i})"'))
        return "".join(out)


def build():
    scr = Screen()
    total = sum(len(t) for _, t in DOMAINS)
    span_lo, span_hi, gap = math.radians(-165), math.radians(-6), math.radians(9)
    step = (span_hi - span_lo - gap * (len(DOMAINS) - 1)) / (total - 1)
    clock, theta, leaf_no = 0.7, span_lo, 0
    for name, techs in DOMAINS:
        angles = [theta + k * step for k in range(len(techs))]
        theta = angles[-1] + step + gap
        mid = sum(angles) / len(angles)
        r = reach(mid) * 0.46
        node = (ROOT[0] + r * math.cos(mid), ROOT[1] + r * math.sin(mid))

        trunk = jag(ROOT, node)
        scr.line(trunk, clock, clock + 0.32, 2.2)
        # dead-end sprigs: the discharge forks and gives up
        for p in rng.sample(trunk[2:-2], 2):
            ang = mid + rng.choice((-1, 1)) * rng.uniform(0.5, 1.0)
            tip = (p[0] + 28 * math.cos(ang), p[1] + 28 * math.sin(ang))
            scr.line(jag(p, tip, 2, 0.2), clock + 0.32, clock + 0.4, 1.1)
        clock += 0.34

        if name == "AI INFRASTRUCTURE":  # below-left is taken by the distributed-systems leaves
            scr.text(node[0] - 14, node[1] + 4, name, "end", clock, 11, 2)
        elif math.cos(mid) > -0.2:
            scr.text(node[0] + 10, node[1] + 16, name, "start", clock, 11, 2)
        else:
            scr.text(node[0] - 10, node[1] + 22, name, "end", clock, 11, 2)

        for ang in angles:
            # stagger only the steep leaves, whose labels would otherwise touch
            stagger = 0.84 if abs(math.cos(ang)) < 0.7 and leaf_no % 2 == 0 else 0.97
            dist = reach(ang) * stagger
            leaf = (ROOT[0] + dist * math.cos(ang), ROOT[1] + dist * math.sin(ang))
            scr.line(jag(node, leaf, 2, 0.12), clock, clock + 0.13, 1.3)
            c = math.cos(ang)
            tech = techs[angles.index(ang)]
            if c < -0.3:
                scr.text(leaf[0] - 8, leaf[1] + 4, tech, "end", clock + 0.13)
            elif c > 0.3:
                scr.text(leaf[0] + 8, leaf[1] + 4, tech, "start", clock + 0.13)
            else:
                scr.text(leaf[0], leaf[1] - 9, tech, "middle", clock + 0.13)
            clock += 0.17
            leaf_no += 1
        clock += 0.1

    label = "Tech map written by a CRT beam from one root. " + " ".join(
        f"{n.title()}: {', '.join(t)}." for n, t in DOMAINS)
    sx, sy, sw, sh = 14, 14, W - 28, H - 28
    style = (f"g.ink{{fill:{TRACE};stroke:{TRACE};font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}}"
             "g.ink path{fill:none;stroke-linecap:round;stroke-linejoin:round}g.ink text{stroke:none}"
             ".still{display:none}"
             "@media (prefers-reduced-motion:reduce){.live{display:none}.still{display:inline}}")
    live = scr.render(True)
    still = scr.render(False)
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="{escape(label)}">',
        f"<style>{style}</style>",
        "<defs>",
        f'<clipPath id="glass"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="34"/></clipPath>',
        '<filter id="bloom" x="-5%" y="-5%" width="110%" height="110%">'
        '<feGaussianBlur stdDeviation="2.4" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
        f'<radialGradient id="curve" cx="0.45" cy="0.55" r="0.75">'
        f'<stop offset="0.6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.55"/>'
        f"</radialGradient>",
        *scr.defs,
        "</defs>",
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{FRAME}" stroke="{EDGE}"/>',
        f'<g clip-path="url(#glass)">',
        f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="{GLASS}"/>',
        # a storage tube's background slowly fades up until the page is erased
        f'<rect class="live" x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="{TRACE}" opacity="0">'
        f'<animate attributeName="opacity" values="0;0.07" dur="{CYCLE}s" repeatCount="indefinite"/></rect>',
        f'<g class="ink" filter="url(#bloom)">',
        f'<circle cx="{ROOT[0]}" cy="{ROOT[1]}" r="4.5" stroke="none"/>',
        f'<g class="live">{live}</g><g class="still">{still}</g>',
        "</g>",
        # PAGE: the whole screen flashes green, then it is blank
        f'<rect class="live" x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="{TRACE}" opacity="0">'
        f'<animate attributeName="opacity" values="0.4;0;0" keyTimes="0;0.04;1" dur="{CYCLE}s" repeatCount="indefinite"/></rect>',
        f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="url(#curve)"/>',
        "</g>",
        f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="34" fill="none" stroke="{EDGE}" stroke-width="2"/>',
        "</svg>",
    ])


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "assets" / "tech-map-crt.svg"
    out.write_text(build(), encoding="utf-8")
