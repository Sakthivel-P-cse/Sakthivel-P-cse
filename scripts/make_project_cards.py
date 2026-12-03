#!/usr/bin/env python3
"""Project cards: each one replays the failure its project is built to survive."""
import random
from typing import Callable

from crt import ALERT, BEAM, DIM, TRACE, Screen, crt_svg, frac, jag, pathd, write


def card(title: str, caption: str, w: int, h: int, cycle: float,
         draw: Callable[[Screen], None], label: str, linked: bool,
         erase: str = "flash", roll_at: float | None = None) -> str:
    """Title and caption are typed in; `draw` adds the animated part; linked cards show VIEW REPO at top right."""
    scr = Screen(cycle)
    scr.text(28, 44, title, "start", 0.4, 15, 3)
    scr.text(28, h - 26, caption, "start", 0.9, 11, 1.5)
    if linked:
        scr.text(w - 28, 44, "VIEW REPO →", "end", 0.0, 11, 1)
    draw(scr)
    return crt_svg(w, h, label, scr, inset=10, radius=24, roll_at=roll_at, erase=erase)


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
        linked=True, erase="flicker",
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


# ---- CRDT rate limiter: a partition splits the counters, the merge takes the element-wise max ----

CRDT_NODES = {"A": (40, 120), "B": (150, 120), "C": (300, 120)}  # top-left corners of 70x44 boxes


def crdt_limiter() -> str:
    return card(
        "CRDT RATE LIMITER", "SPLIT · COUNTED ALONE · MERGED TO ONE TOTAL", 440, 300, 11.0, _draw_crdt,
        "CRDT rate limiter: Partition-tolerant Go rate limiter using G-Counters, delta gossip, SWIM, and gRPC.",
        linked=True,
    )


def _draw_crdt(scr: Screen) -> None:
    def vector(name: str, text: str, t_on: float, t_off: float | None = None) -> None:
        cx = CRDT_NODES[name][0] + 35
        scr.show(f'<text x="{cx}" y="180" font-size="11" text-anchor="middle">{text}</text>', t_on, t_off)

    for name, (x, y) in CRDT_NODES.items():
        scr.show(f'<rect x="{x}" y="{y}" width="70" height="44" rx="4" fill="none" stroke="{TRACE}" '
                 f'stroke-width="1.5"/>', 0.5)
        scr.show(f'<text x="{x + 6}" y="{y + 14}" font-size="11">{name}</text>', 0.5)
    scr.line([(110, 142), (150, 142)], 0.5, 1.2)
    scr.line([(220, 142), (300, 142)], 0.5, 1.2)

    # counts are shown per node as [A,B,C] = total; each node updates when it hears the gossip
    for name in CRDT_NODES:
        vector(name, "[0,0,0] = 0", 0.5, 2.4)
        vector(name, "[2,0,1] = 3", 2.4, 4.6 if name != "C" else 5.4)
    vector("A", "[3,2,1] = 6", 4.6, 7.0)
    vector("B", "[3,2,1] = 6", 4.6, 7.0)
    vector("C", "[2,0,3] = 5", 5.4, 7.0)
    for name in CRDT_NODES:
        vector(name, "[3,2,3] = 8", 7.0)

    # requests fall onto a box; gossip packets cross the links
    for name, t in (("A", 1.5), ("A", 1.9), ("C", 2.0), ("A", 3.6),
                    ("B", 4.0), ("B", 4.3), ("C", 4.8), ("C", 5.1)):
        scr.dot(pathd([(CRDT_NODES[name][0] + 35, 80), (CRDT_NODES[name][0] + 35, 120)]), t, t + 0.4)
    scr.dot(pathd([(110, 142), (150, 142)]), 2.2, 2.5)
    scr.dot(pathd([(300, 142), (220, 142)]), 2.3, 2.6)

    # 3.2-7.0: the network splits between B and C
    scr.show(f'<line x1="255" y1="95" x2="255" y2="200" stroke="{ALERT}" stroke-width="1.5" '
             f'stroke-dasharray="4 4"/>', 3.2, 7.0)
    scr.show(f'<text x="255" y="86" font-size="11" letter-spacing="1.5" text-anchor="middle" '
             f'fill="{ALERT}">PARTITION</text>', 3.2, 7.0)

    # 7.0: heal, the vectors merge by max
    scr.dot(pathd([(220, 142), (300, 142)]), 7.0, 7.4)
    scr.dot(pathd([(300, 142), (220, 142)]), 7.0, 7.4)
    scr.text(220, 225, "MERGE = ELEMENT-WISE MAX", "middle", 7.4, 11, 1.5)
    # limit bar, scaled to 272 px so LIMIT 10 fits on the card; fill is 8 of 10
    scr.show(f'<rect x="28" y="245" width="272" height="8" fill="none" stroke="{DIM}" stroke-width="1"/>'
             f'<rect x="28" y="245" width="217.6" height="8" fill="{TRACE}"/>', 7.6)
    scr.text(312, 253, "LIMIT 10", "start", 7.6, 11, 1.5)


# ---- TrustChain: the trust score drifts, a replayed token drops it under the line, the session is revoked ----

TRUST_POINTS = [(40, 100), (120, 96), (190, 98), (205, 132), (235, 118), (285, 112), (300, 205), (318, 212)]


def _trust_line() -> list[tuple[float, float]]:
    """The trust trace with a little noise, one jagged run per segment."""
    rng = random.Random(3)  # same noise on every run
    pts = [TRUST_POINTS[0]]
    for a, b in zip(TRUST_POINTS, TRUST_POINTS[1:]):
        pts += jag(rng, a, b, 2, 0.04)[1:]
    return pts


def trustchain() -> str:
    return card(
        "TRUSTCHAIN", "TRUST SCORED CONTINUOUSLY, NOT JUST AT LOGIN", 440, 300, 10.0, _draw_trustchain,
        "TrustChain: Continuous zero-trust authentication with RBAC, ABAC, mTLS, replay protection, and trust scoring.",
        linked=True, roll_at=9.6,
    )


def _draw_trustchain(scr: Screen) -> None:
    scr.show(f'<rect x="40" y="70" width="360" height="155" fill="none" stroke="{DIM}" stroke-width="1"/>', 0.5)
    for x in range(40, 401, 40):  # DIM ticks on the time axis
        scr.show(f'<line x1="{x}" y1="225" x2="{x}" y2="229" stroke="{DIM}" stroke-width="1"/>', 0.5)
    scr.show(f'<line x1="40" y1="185" x2="400" y2="185" stroke="{DIM}" stroke-width="1" '
             f'stroke-dasharray="3 4"/>', 0.5)
    scr.show(f'<text x="48" y="178" font-size="11" fill="{DIM}">REVOKE BELOW</text>', 0.5)

    trace = _trust_line()
    scr.line(trace, 1.0, 7.0, 2.0)
    # from the crossing on, the same trace turns ALERT once the replayed token lands
    scr.line([p for p in trace if p[0] >= 294], 6.2, 7.0, 2.0, color=ALERT)

    # event markers on the top edge, each labelled as the beam reaches it
    for x, t, label, color in ((120, 2.0, "MTLS OK", None), (205, 3.4, "NEW DEVICE", None),
                               (300, 6.1, "REPLAYED TOKEN", ALERT)):
        scr.show(f'<line x1="{x}" y1="70" x2="{x}" y2="78" stroke="{DIM}" stroke-width="1"/>', t)
        anchor = "start" if label == "REPLAYED TOKEN" else "middle"
        x_label = 296 if label == "REPLAYED TOKEN" else x
        scr.text(x_label, 62, label, anchor, t, 11, 1, color)
    scr.text(318, 140, "SESSION REVOKED", "start", 7.2, 11, 0.5, ALERT)


# ---- CAUSA: an alert at the edge, the beam walks back three hops to the database ----

CAUSA_NODES = {"GATEWAY": (70, 110), "CART": (190, 90), "AUTH": (190, 170),
               "PAYMENTS": (300, 120), "QUEUE": (300, 200), "DB": (390, 160)}
CAUSA_EDGES = [("GATEWAY", "CART"), ("GATEWAY", "AUTH"), ("CART", "PAYMENTS"),
               ("AUTH", "QUEUE"), ("PAYMENTS", "DB"), ("QUEUE", "DB")]
CAUSA_LABEL_ABOVE = {"GATEWAY", "CART", "PAYMENTS"}  # the others sit below, clear of the links
WALK = [("GATEWAY", "CART"), ("CART", "PAYMENTS"), ("PAYMENTS", "DB")]


def causa() -> str:
    return card(
        "CAUSA", "ALERT AT THE EDGE · CAUSE THREE HOPS DOWN", 440, 300, 11.0, _draw_causa,
        "CAUSA: Observability-driven Kubernetes root-cause analysis with metrics, logs, traces, and influence graphs.",
        linked=False, erase="wipe",
    )


def _draw_causa(scr: Screen) -> None:
    nodes = CAUSA_NODES
    for a, b in CAUSA_EDGES:
        scr.line([nodes[a], nodes[b]], 0.5, 2.0, 1.6)
    for name, (x, y) in nodes.items():
        scr.show(f'<rect x="{x - 8}" y="{y - 8}" width="16" height="16" fill="{TRACE}"/>', 0.5)
        ly = y - 22 if name in CAUSA_LABEL_ABOVE else y + 22
        scr.text(x, ly, name, "middle", 0.6, 11, 1.5)

    # 2.5: the gateway goes ALERT and a ring pulses around it until the end
    gx, gy = nodes["GATEWAY"]
    scr.show(f'<rect x="{gx - 8}" y="{gy - 8}" width="16" height="16" fill="{ALERT}"/>', 2.5)
    scr.show(f'<circle cx="{gx}" cy="{gy}" r="14" fill="none" stroke="{ALERT}" stroke-width="1.5">'
             f'<animate attributeName="r" values="14;22" dur="1.4s" repeatCount="indefinite"/>'
             f'<animate attributeName="opacity" values="1;0" dur="1.4s" repeatCount="indefinite"/></circle>', 2.5)
    scr.text(gx, 66, "LATENCY ALERT", "middle", 2.5, 11, 1.5, ALERT)

    # 3.2-6.4: the beam walks back hop by hop; each hop carries metric, log and trace packets
    for i, (a, b) in enumerate(WALK):
        t0 = 3.2 + i * 1.07
        path = [nodes[a], nodes[b]]
        scr.line(path, t0, t0 + 0.9, 3.0)
        for k in range(3):
            scr.dot(pathd(path), t0 + k * 0.15, t0 + 0.6 + k * 0.15)

    # 6.8: reticle on the database, root cause typed under its label
    dx, dy = nodes["DB"]
    corners = [((dx - 14, dy - 14), (1, 0), (0, 1)), ((dx + 14, dy - 14), (-1, 0), (0, 1)),
               ((dx - 14, dy + 14), (1, 0), (0, -1)), ((dx + 14, dy + 14), (-1, 0), (0, -1))]
    for (cx, cy), (ax, _), (_, ay) in corners:
        scr.show(f'<path d="M{cx} {cy + ay * 8}L{cx} {cy}L{cx + ax * 8} {cy}" stroke="{ALERT}" '
                 f'stroke-width="1.5" fill="none"/>', 6.8)
    scr.text(404, 200, "ROOT CAUSE", "end", 7.0, 11, 1.5, ALERT)


# ---- AUTOBUILD: a worker dies mid-TEST, a second worker replays the event history and resumes ----

AUTO_STEPS = ["PLAN", "CODE", "TEST", "REVIEW", "PR"]
AUTO_X = {"PLAN": 140, "CODE": 290, "TEST": 440, "REVIEW": 590, "PR": 740}
AUTO_DONE = {"PLAN": 2.2, "CODE": 3.2, "TEST": 7.5, "REVIEW": 8.6, "PR": 9.6}


def autobuild() -> str:
    return card(
        "AUTOBUILD", "KILLED DURING TEST · RESUMED AT TEST, NOT AT PLAN", 900, 260, 13.0, _draw_autobuild,
        "AUTOBUILD: Durable agentic software engineering workflows with Temporal, PostgreSQL, LangGraph, GitHub, and gVisor.",
        linked=False, erase="fade",
    )


def _worker(scr: Screen, name: str, step: str, t_on: float, t_off: float | None = None) -> None:
    x = AUTO_X[step]
    scr.show(f'<circle cx="{x}" cy="180" r="6" fill="{BEAM}"/>'
             f'<text x="{x + 11}" y="184" font-size="11">{name}</text>', t_on, t_off)


def _draw_autobuild(scr: Screen) -> None:
    for step in AUTO_STEPS:
        x = AUTO_X[step]
        scr.show(f'<rect x="{x - 55}" y="120" width="110" height="40" rx="4" fill="none" stroke="{TRACE}" '
                 f'stroke-width="1.5"/>', 0.5)
        scr.text(x, 146, step, "middle", 0.6, 12, 2)
    for a, b in zip(AUTO_STEPS, AUTO_STEPS[1:]):
        scr.line([(AUTO_X[a] + 55, 140), (AUTO_X[b] - 55, 140)], 0.5, 1.5)

    # GVISOR SANDBOX bracket over CODE and TEST
    scr.show(f'<path d="M235 110L235 100L495 100L495 110" fill="none" stroke="{DIM}" stroke-width="1" '
             f'stroke-dasharray="3 3"/>', 0.5)
    scr.text(365, 94, "GVISOR SANDBOX", "middle", 0.8, 11, 1.5, DIM)
    scr.show(f'<text x="60" y="204" font-size="11" letter-spacing="1.5">EVENT HISTORY</text>', 0.5)

    # worker 1 runs PLAN, CODE, TEST, then dies at TEST
    _worker(scr, "W1", "PLAN", 1.5, 2.5)
    _worker(scr, "W1", "CODE", 2.5, 3.5)
    _worker(scr, "W1", "TEST", 3.5, 5.3)
    scr.show(f'<circle cx="{AUTO_X["TEST"]}" cy="180" r="6" fill="{ALERT}"/>'
             f'<path d="M{AUTO_X["TEST"] - 4} 176L{AUTO_X["TEST"] + 4} 184M{AUTO_X["TEST"] + 4} 176L{AUTO_X["TEST"] - 4} 184" '
             f'stroke="{BEAM}" stroke-width="1.5"/>', 4.3, 5.3)
    scr.text(440, 74, "WORKER KILLED", "middle", 4.3, 11, 1.5, ALERT)

    # each completed step fills its box and adds a history tick
    for i, step in enumerate(AUTO_STEPS):
        t = AUTO_DONE[step]
        x = AUTO_X[step]
        scr.show(f'<rect x="{x - 55}" y="120" width="110" height="40" rx="4" fill="{DIM}"/>', t)
        scr.show(f'<rect x="{200 + 18 * i}" y="193" width="8" height="14" fill="{TRACE}"/>', t)

    # worker 2 replays from PLAN, the first two ticks flash again, then it finishes TEST, REVIEW and PR
    scr.show(f'<text x="140" y="74" font-size="11" letter-spacing="1.5" text-anchor="middle" '
             f'fill="{TRACE}">REPLAY HISTORY</text>', 5.3)
    _worker(scr, "W2", "PLAN", 5.3, 5.7)
    _worker(scr, "W2", "CODE", 5.7, 6.1)
    _worker(scr, "W2", "TEST", 6.1, 7.5)
    _worker(scr, "W2", "REVIEW", 7.5, 8.6)
    _worker(scr, "W2", "PR", 8.6)
    for i, t in enumerate((5.6, 5.95)):
        scr.show(f'<rect x="{200 + 18 * i}" y="193" width="8" height="14" fill="{BEAM}"/>', t, t + 0.25)
    scr.text(740, 74, "PR OPENED", "middle", 10.0, 11, 1.5)


CARDS: list[tuple[str, Callable[[], str]]] = [
    ("assets/projects/viper.svg", viper),
    ("assets/projects/crdt-limiter.svg", crdt_limiter),
    ("assets/projects/trustchain.svg", trustchain),
    ("assets/projects/causa.svg", causa),
    ("assets/projects/autobuild.svg", autobuild),
]


if __name__ == "__main__":
    for path, build in CARDS:
        write(path, build())
