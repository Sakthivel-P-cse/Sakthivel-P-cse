#!/usr/bin/env python3
"""Project cards: each one replays the failure its project is built to survive."""
from typing import Callable

from crt import ALERT, DIM, TRACE, Screen, crt_svg, frac, pathd, write


def card(title: str, caption: str, w: int, h: int, cycle: float,
         draw: Callable[[Screen], None], label: str, linked: bool) -> str:
    """Title and caption are typed in; `draw` adds the animated part; linked cards show VIEW REPO at top right."""
    scr = Screen(cycle)
    scr.text(28, 44, title, "start", 0.4, 15, 3)
    scr.text(28, h - 26, caption, "start", 0.9, 11, 1.5)
    if linked:
        scr.text(w - 28, 44, "VIEW REPO →", "end", 0.0, 11, 1)
    draw(scr)
    return crt_svg(w, h, label, scr, inset=10, radius=24)


# ---- Viper: leader killed, a follower takes term 2, the old leader catches up from its WAL ----

VIPER_NODES = {"N1": (110, 170), "N2": (220, 112), "N3": (330, 170)}


def _wal_entry(scr: Screen, node: str, n: int, t: float) -> None:
    """Shows WAL square n (0-3) under a node from time t."""
    cx, cy = VIPER_NODES[node]
    x = cx - 22 + n * 12
    scr.show(f'<rect x="{x}" y="{cy + 52}" width="9" height="9" fill="{TRACE}"/>', t)


def _ring(scr: Screen, node: str, t_on: float, t_off: float) -> None:
    """Election countdown: a DIM ring that empties between t_on and t_off, then disappears."""
    cx, cy = VIPER_NODES[node]
    a, b = frac(t_on, scr.cycle), frac(t_off, scr.cycle)
    markup = (f'<circle cx="{cx}" cy="{cy}" r="30" fill="none" stroke="{DIM}" stroke-width="3" '
              f'pathLength="100" stroke-dasharray="100 100" stroke-dashoffset="0">'
              f'<animate attributeName="stroke-dashoffset" values="0;0;100;100" keyTimes="0;{a};{b};1" '
              f'dur="{scr.cycle}s" repeatCount="indefinite"/></circle>')
    scr.show(markup, t_on, t_off)


def _circle(node: str, color: str) -> str:
    cx, cy = VIPER_NODES[node]
    return f'<circle cx="{cx}" cy="{cy}" r="22" fill="none" stroke="{color}" stroke-width="2"/>'


def viper() -> str:
    return card(
        "VIPER", "LEADER KILLED → TERM 2 → LOG INTACT", 440, 300, 12.0, _draw_viper,
        "Viper: Raft-backed distributed key-value store with linearizable reads and WAL recovery.",
        linked=True,
    )


def _draw_viper(scr: Screen) -> None:
    nodes = VIPER_NODES
    n1, n2, n3 = nodes["N1"], nodes["N2"], nodes["N3"]

    # 0.5-1.4: the beam draws the three links, then the nodes appear
    for a, b in ((n1, n2), (n2, n3), (n1, n3)):
        scr.line([a, b], 0.5, 1.4, 1.6)
    scr.show(_circle("N1", TRACE), 1.4)
    scr.show(_circle("N3", TRACE), 1.4)
    scr.show(_circle("N2", TRACE), 1.4, 4.0)
    for name in nodes:
        scr.text(nodes[name][0], nodes[name][1] + 46, name, "middle", 0.6, 11, 2)

    # term 1: N2 leads, heartbeats go out, WAL entries 1-3 land everywhere
    scr.show(f'<text x="220" y="80" font-size="11" letter-spacing="1.5" text-anchor="middle" '
             f'fill="{TRACE}">LEADER · T1</text>', 1.5, 4.0)
    for t, idx in ((1.8, 0), (2.5, 1), (3.2, 2)):
        scr.dot(pathd([n2, n1]), t, t + 0.6)
        scr.dot(pathd([n2, n3]), t, t + 0.6)
        for name in nodes:
            _wal_entry(scr, name, idx, t)

    # 4.0: leader dies, election timers run down
    scr.show(_circle("N2", ALERT), 4.0, 8.0)
    scr.show(f'<path d="M{n2[0] - 10} {n2[1] - 10}L{n2[0] + 10} {n2[1] + 10}'
             f'M{n2[0] + 10} {n2[1] - 10}L{n2[0] - 10} {n2[1] + 10}" stroke="{ALERT}" '
             f'stroke-width="2" fill="none"/>', 4.0, 8.0)
    _ring(scr, "N1", 4.0, 6.0)
    _ring(scr, "N3", 4.0, 5.4)

    # 5.4: N3 wins term 2 and asks N1 for a vote
    scr.text(330, 118, "LEADER · T2", "middle", 5.4, 11, 1.5)
    scr.dot(pathd([n1, n3]), 5.4, 5.9)

    # 6.2: new leader heartbeats; entry 4 lands on N1 and N3
    scr.dot(pathd([n3, n1]), 6.2, 6.8)
    _wal_entry(scr, "N1", 3, 6.2)
    _wal_entry(scr, "N3", 3, 6.2)

    # 8.0: N2 returns and catches up from the WAL
    scr.show(_circle("N2", TRACE), 8.0)
    scr.text(220, 252, "CATCHING UP FROM WAL", "middle", 8.0, 11, 1.5)
    scr.dot(pathd([n3, n2]), 8.6, 9.2)
    _wal_entry(scr, "N2", 3, 8.6)


CARDS: list[tuple[str, Callable[[], str]]] = [
    ("assets/projects/viper.svg", viper),
]


if __name__ == "__main__":
    for path, build in CARDS:
        write(path, build())
