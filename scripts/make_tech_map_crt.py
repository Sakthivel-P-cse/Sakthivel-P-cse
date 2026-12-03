#!/usr/bin/env python3
"""Tech map on a storage-tube CRT: one beam writes a branching discharge from a low root
out to every tech, the picture stays lit and hazes up, then the PAGE key flashes it clear."""
import math
import random

from crt import Screen, crt_svg, jag, write

W, H = 900, 560
ROOT = (360, 515)                       # low, off centre
BOX = (112, 52, 770)                    # left, top, right limits for leaves
CYCLE = 11.0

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


def beam(scr, pts, t0, t1, width):
    """A stroke the beam draws, with a packet travelling along it."""
    scr.dot(scr.line(pts, t0, t1, width), t0, t1)


def build():
    scr = Screen(CYCLE)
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

        trunk = jag(rng, ROOT, node)
        beam(scr, trunk, clock, clock + 0.32, 2.2)
        # dead-end sprigs: the discharge forks and gives up
        for p in rng.sample(trunk[2:-2], 2):
            ang = mid + rng.choice((-1, 1)) * rng.uniform(0.5, 1.0)
            tip = (p[0] + 28 * math.cos(ang), p[1] + 28 * math.sin(ang))
            beam(scr, jag(rng, p, tip, 2, 0.2), clock + 0.32, clock + 0.4, 1.1)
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
            beam(scr, jag(rng, node, leaf, 2, 0.12), clock, clock + 0.13, 1.3)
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
    return crt_svg(W, H, label, scr,
                   extra=f'<circle cx="{ROOT[0]}" cy="{ROOT[1]}" r="4.5" stroke="none"/>')


if __name__ == "__main__":
    write("assets/tech-map-crt.svg", build())
