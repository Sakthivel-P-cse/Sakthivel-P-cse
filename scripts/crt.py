"""CRT drawing kit: a storage-tube screen that a beam writes on, then the PAGE key erases.

Plain SVG with CSS and SMIL only, so it renders on GitHub. Shared by the generators in scripts/.
"""
import math
import random
from html import escape
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FRAME, EDGE, GLASS = "#0b1a1f", "#1e4a52", "#06110f"
TRACE, BEAM = "#62f0bd", "#effff8"     # stored phosphor, writing beam
ALERT, DIM = "#f78166", "#2c7a62"       # failure states only, inactive or dead parts
CW = 7.5                                # character width at 12px mono


def jag(rng: random.Random, a: tuple[float, float], b: tuple[float, float],
        depth: int = 3, amount: float = 0.14) -> list[tuple[float, float]]:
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


def pathd(pts: list[tuple[float, float]]) -> str:
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def frac(t: float, cycle: float) -> str:
    return f"{t / cycle:.4f}"


class Screen:
    """Records beam strokes, dots and text on a timeline of `cycle` seconds."""

    def __init__(self, cycle: float):
        self.cycle = cycle
        self.marks: list[tuple[str, str]] = []   # (live, still) markup for lines, dots and shows, in call order
        self.labels: list[tuple[str, str]] = []  # (live, still) markup for text, drawn after the marks
        self.defs: list[str] = []                # clipPaths for typed text

    def line(self, pts: list[tuple[float, float]], t0: float, t1: float,
             width: float = 1.6, color: str | None = None) -> str:
        """The beam draws a stroke between t0 and t1. Returns its path d, for dot()."""
        path = pathd(pts)
        paint = f' stroke="{color}"' if color else ""
        a, b = frac(t0, self.cycle), frac(t1, self.cycle)
        live = (f'<path d="{path}"{paint} stroke-width="{width}" pathLength="100" stroke-dasharray="100 102" '
                f'stroke-dashoffset="101"><animate attributeName="stroke-dashoffset" values="101;101;0;0" '
                f'keyTimes="0;{a};{b};1" dur="{self.cycle}s" repeatCount="indefinite"/></path>')
        self.marks.append((live, f'<path d="{path}"{paint} stroke-width="{width}"/>'))
        return path

    def text(self, x: float, y: float, value: str, anchor: str, t0: float, size: int = 12,
             spacing: float = 1, color: str | None = None, step: float = 0.045) -> None:
        """Types the value one character at a time from t0."""
        i = len(self.labels)
        fill = f' fill="{color}"' if color else ""
        head = (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" letter-spacing="{spacing}" '
                f'text-anchor="{anchor}"{fill}')
        body = f">{escape(value)}</text>"
        cw = size / 12 * CW + spacing
        full = len(value) * cw
        x0 = {"start": x, "end": x - full, "middle": x - full / 2}[anchor] - 3
        # step: seconds per character, the beam writes one character at a time
        times = ["0"] + [frac(t0 + k * step, self.cycle) for k in range(len(value) + 1)]
        widths = ["0"] + [f"{(k + 1) * cw:.1f}" for k in range(len(value))] + [f"{full + 8:.1f}"]
        self.defs.append(
            f'<clipPath id="c{i}"><rect x="{x0:.1f}" y="{y - size - 2:.1f}" width="0" height="{size + 7}">'
            f'<animate attributeName="width" values="{";".join(widths)}" keyTimes="{";".join(times)}" '
            f'calcMode="discrete" dur="{self.cycle}s" repeatCount="indefinite"/></rect></clipPath>')
        self.labels.append((f'{head} clip-path="url(#c{i})"{body}', f"{head}{body}"))

    def dot(self, path_d: str, t0: float, t1: float, r: float = 2.6, color: str = BEAM) -> None:
        """A packet that travels path_d while the beam is on it (t0 to t1). Live render only."""
        a, b = frac(t0, self.cycle), frac(t1, self.cycle)
        live = (f'<circle r="{r}" fill="{color}" stroke="none" opacity="0">'
                f'<animateMotion path="{path_d}" keyPoints="0;0;1;1" keyTimes="0;{a};{b};1" calcMode="linear" '
                f'dur="{self.cycle}s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0;1;0" keyTimes="0;{a};{b}" calcMode="discrete" '
                f'dur="{self.cycle}s" repeatCount="indefinite"/></circle>')
        self.marks.append((live, ""))

    def show(self, markup: str, t_on: float, t_off: float | None = None) -> None:
        """Raw SVG, visible from t_on until t_off. The still render shows it only when t_off is None."""
        if t_off is None:
            a = frac(t_on, self.cycle)
            live = (f'<g opacity="0"><animate attributeName="opacity" values="0;1;1" keyTimes="0;{a};1" '
                    f'calcMode="discrete" dur="{self.cycle}s" repeatCount="indefinite"/>{markup}</g>')
            self.marks.append((live, markup))
        else:
            a, b = frac(t_on, self.cycle), frac(t_off, self.cycle)
            live = (f'<g opacity="0"><animate attributeName="opacity" values="0;1;0;0" keyTimes="0;{a};{b};1" '
                    f'calcMode="discrete" dur="{self.cycle}s" repeatCount="indefinite"/>{markup}</g>')
            self.marks.append((live, ""))

    def render(self, animated: bool) -> str:
        pick = 0 if animated else 1
        return "".join(m[pick] for m in self.marks + self.labels)


def _roll(live: str, t: float, cycle: float, w: int, h: int) -> str:
    """Vertical-hold fault at time t: the picture jumps up, a dark band rolls down over it, then it locks."""
    a, b = frac(t, cycle), frac(t + 0.2, cycle)
    jump = (f'<animateTransform attributeName="transform" type="translate" values="0 0;0 -18;0 0;0 0" '
            f'keyTimes="0;{a};{b};1" calcMode="discrete" dur="{cycle}s" repeatCount="indefinite"/>')
    band = (f'<rect x="0" y="-60" width="{w}" height="60" fill="{GLASS}">'
            f'<animate attributeName="y" values="-60;-60;{h};{h}" keyTimes="0;{a};{b};1" calcMode="linear" '
            f'dur="{cycle}s" repeatCount="indefinite"/></rect>')
    return f"<g>{jump}{live}</g>{band}"


def _erase(kind: str, sx: float, sy: float, sw: float, sh: float, cycle: float) -> str:
    """How the picture is cleared at the end of each cycle. Every style is live-only and ends blank."""
    if kind == "flash":  # the whole screen flashes green, then it is blank
        return (f'<rect class="live" x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="{TRACE}" opacity="0">'
                f'<animate attributeName="opacity" values="0.4;0;0" keyTimes="0;0.04;1" dur="{cycle}s" '
                f'repeatCount="indefinite"/></rect>')
    if kind == "wipe":  # a dark band sweeps down over the picture
        return (f'<rect class="live" x="{sx}" y="{sy - sh}" width="{sw}" height="{sh}" fill="{GLASS}">'
                f'<animate attributeName="y" values="{sy - sh};{sy - sh};{sy}" keyTimes="0;0.9;1" '
                f'dur="{cycle}s" repeatCount="indefinite"/></rect>')
    if kind == "fade":  # the picture dims to black, then cuts
        return (f'<rect class="live" x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="{GLASS}" opacity="0">'
                f'<animate attributeName="opacity" values="0;0;1;1" keyTimes="0;0.86;0.99;1" dur="{cycle}s" '
                f'repeatCount="indefinite"/></rect>')
    if kind == "flicker":  # two unstable brightness spikes just before the cut
        return (f'<rect class="live" x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="{TRACE}" opacity="0">'
                f'<animate attributeName="opacity" values="0;0;0.35;0;0.2;0" keyTimes="0;0.93;0.95;0.965;0.98;1" '
                f'calcMode="discrete" dur="{cycle}s" repeatCount="indefinite"/></rect>')
    raise ValueError(f"unknown erase style: {kind}")


def crt_svg(w: int, h: int, label: str, scr: Screen, extra: str = "",
            inset: int = 14, radius: int = 34, roll_at: float | None = None, erase: str = "flash") -> str:
    """The full document: frame, glass, haze, bloom, live and still groups, PAGE flash, vignette, bezel.

    `extra` is drawn inside the ink group, before the live group. `roll_at` adds a vertical-hold fault
    to the live picture at that second of the cycle. `erase` picks how the picture is cleared (see _erase).
    """
    sx, sy, sw, sh = inset, inset, w - 2 * inset, h - 2 * inset
    style = (f"g.ink{{fill:{TRACE};stroke:{TRACE};font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}}"
             "g.ink path{fill:none;stroke-linecap:round;stroke-linejoin:round}g.ink text{stroke:none}"
             ".still{display:none}"
             "@media (prefers-reduced-motion:reduce){.live{display:none}.still{display:inline}}")
    live = scr.render(True)
    if roll_at is not None:
        live = _roll(live, roll_at, scr.cycle, w, h)
    still = scr.render(False)
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{escape(label)}">',
        f"<style>{style}</style>",
        "<defs>",
        f'<clipPath id="glass"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="{radius}"/></clipPath>',
        '<filter id="bloom" x="-5%" y="-5%" width="110%" height="110%">'
        '<feGaussianBlur stdDeviation="2.4" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
        f'<radialGradient id="curve" cx="0.45" cy="0.55" r="0.75">'
        f'<stop offset="0.6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.55"/>'
        f"</radialGradient>",
        *scr.defs,
        "</defs>",
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="{FRAME}" stroke="{EDGE}"/>',
        '<g clip-path="url(#glass)">',
        f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="{GLASS}"/>',
        # a storage tube's background slowly fades up until the page is erased
        f'<rect class="live" x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="{TRACE}" opacity="0">'
        f'<animate attributeName="opacity" values="0;0.07" dur="{scr.cycle}s" repeatCount="indefinite"/></rect>',
        '<g class="ink" filter="url(#bloom)">',
        extra,
        f'<g class="live">{live}</g><g class="still">{still}</g>',
        "</g>",
        _erase(erase, sx, sy, sw, sh, scr.cycle),
        f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="url(#curve)"/>',
        "</g>",
        f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="{radius}" fill="none" stroke="{EDGE}" stroke-width="2"/>',
        "</svg>",
    ])


def write(path: str, svg: str) -> None:
    """Writes svg to path, relative to the repo root, creating folders as needed."""
    out = REPO / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(svg, encoding="utf-8")
