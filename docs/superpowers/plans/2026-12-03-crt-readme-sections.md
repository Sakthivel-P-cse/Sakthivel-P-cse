# CRT README Sections Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Implementers run on Haiku; reviewers on Haiku or Sonnet, never Opus.

**Goal:** Replace the plain projects table, focus block, experience list and certifications list in `README.md` with animated CRT graphics in the same style as `assets/tech-map-crt.svg`.

**Architecture:** Move the CRT drawing kit out of `scripts/make_tech_map_crt.py` into `scripts/crt.py`. Two new scripts use it: `make_project_cards.py` (five cards, one SVG each) and `make_boot_log.py` (one SVG). One stdlib `unittest` file checks every generated SVG. README links stay as HTML around the images, because links inside an SVG do not work on GitHub.

**Tech Stack:** Python 3 stdlib only, SVG with SMIL and CSS animation, `agent-browser` for frozen-frame screenshots.

**Spec:** This plan. The idea is described below, and the source facts are in the current `README.md`.

## The idea

**Projects: each card shows the failure that project is built to survive.** A table of claims becomes five small CRT screens. On each screen the claim runs as a loop, breaks, and recovers:

| Card | What the viewer watches |
|---|---|
| AUTOBUILD (full width) | A worker is killed during TEST. A second worker replays the event history and resumes at TEST, not at PLAN. |
| CAUSA | An alert fires at the edge service. The beam walks back along influence edges, three hops, and locks onto the real cause. |
| TrustChain | The trust score is drawn as an oscilloscope trace. A replayed token drops it below the threshold, and the session is revoked mid-stream. |
| CRDT rate limiter | A partition splits the cluster, and each side counts alone. The partition heals, the G-counter vectors merge by max, and both sides show one total. |
| Viper | The leader is killed. Election timers run down, a follower wins term 2, and the old leader returns and catches up from its WAL. |

**Focus: delete it.** The CRT tech map at the top already lists the same five domains and tools.

**Experience and certifications: one screen that boots.** Education, internships and certificates type out as systemd boot lines (`[  OK  ] Started …`, `[  OK  ] Loaded certification …`). The log ends at a blinking `login:` cursor. Once per loop the picture slips its vertical hold, rolls one frame, and locks again, a real CRT fault. Then the PAGE flash wipes it.

## Global Constraints

- Palette, copied from `scripts/make_tech_map_crt.py`: FRAME `#0b1a1f`, EDGE `#1e4a52`, GLASS `#06110f`, TRACE `#62f0bd`, BEAM `#effff8`. New colours: ALERT `#f78166` (failure states only) and DIM `#2c7a62` (inactive or dead parts).
- Use the machine font only: `ui-monospace,SFMono-Regular,Menlo,Consolas,monospace`. **All text inside the SVGs is UPPERCASE** except the boot log, which uses normal case so it reads like a real log.
- Text is at least 11 px. Labels must not overlap any line or other label in the final frame.
- Never put the owner's name in any graphic. The test checks for `sakthi`, case-insensitive.
- Make the SVGs safe for GitHub: no `<script>`, no `<foreignObject>`, no external URLs, fonts or images. Every SVG stays under 200 000 bytes.
- Every SVG has `role="img"` and an `aria-label` that states the facts. It also has a `.still` copy of the final frame, shown under `prefers-reduced-motion: reduce`, using the same mechanism as `tech-map-crt.svg`.
- Do not invent facts. The services, step names and counter values in the cards are a demo and must read as one. Do not add metrics, percentages, dates or employers that are not in the README.
- Python stdlib only. No new dependencies. Generation is deterministic, with a seeded `random.Random`.
- Branch: `feat/crt-sections`. One commit per task. End each commit message with the `Co-Authored-By` trailer your session gives you. **Do not push or merge.** The owner does that.

## Frozen-frame check (used by every drawing task)

The server is `python3 -m http.server 8765 --bind 127.0.0.1` from the repo root. Start it if `curl -s localhost:8765` fails. `$S` is any scratch directory.

```bash
F=assets/projects/viper.svg; W=440; H=300; T=11.5
agent-browser open "http://127.0.0.1:8765/$F" && agent-browser set viewport $W $H \
 && agent-browser eval "document.documentElement.pauseAnimations();document.documentElement.setCurrentTime($T);1" \
 && agent-browser wait 300 && agent-browser screenshot "$S/$(basename $F .svg)-$T.png"; agent-browser close
```

Read each PNG and compare it with the task's frame table. Also run `python3 ~/.claude/skills/antialgorithm/scripts/check.py <svg> --min-text 0.6`. Ignore its `draws nothing` lines, which come from typed text that is clipped at t=0. Fix every other problem it lists.

## Review Focus

1. **Card read on a phone at 49% width.** Text below 11 px turns to mush. The test asserts that every `font-size` is 11 or more (Task 1 test `test_min_font_size`).
2. **Viewer arrives mid-loop or at t=0.** Within 1.5 s the title must be on screen. Each task's frame table has a `1.5 s` row to check.
3. **Reduced motion.** The `.still` group must show the final state, not an empty screen (Task 1 test `test_reduced_motion_copy`).
4. **GitHub strips or blocks the image.** No scripts, no foreignObject and no `http` URLs other than the xmlns (Task 1 test `test_github_safe`).
5. **Links.** The cards for TrustChain, CRDT rate limiter and Viper must stay clickable, so the HTML `<a>` wraps the `<img>` (Task 8 test `test_readme_links`).

---

### Task 1: Extract `scripts/crt.py` and add the graphics test

**Files:**
- Create: `scripts/crt.py`
- Modify: `scripts/make_tech_map_crt.py` (keep only ROOT, BOX, DOMAINS, `reach`, `build`, `__main__`)
- Create: `scripts/test_crt_graphics.py`

**Interfaces:**
- Produces, in `scripts/crt.py`:
  - Constants `FRAME, EDGE, GLASS, TRACE, BEAM, ALERT, DIM, CW = 7.5`
  - `jag(rng: random.Random, a: tuple[float, float], b: tuple[float, float], depth: int = 3, amount: float = 0.14) -> list[tuple[float, float]]`
  - `pathd(pts: list[tuple[float, float]]) -> str` (today's `d()`)
  - `class Screen(cycle: float)` with:
    - `line(pts, t0: float, t1: float, width: float = 1.6, color: str | None = None) -> str`: the beam draws it; returns the path `d`.
    - `text(x, y, value: str, anchor: str, t0: float, size: int = 12, spacing: float = 1, color: str | None = None) -> None`: typed one character at a time.
    - `show(markup: str, t_on: float, t_off: float | None = None) -> None`: raw SVG, visible from `t_on` until `t_off` (discrete opacity). In the still render it is drawn only when `t_off is None`.
    - `dot(path_d: str, t0: float, t1: float, r: float = 2.6, color: str = BEAM) -> None`: a packet that travels the path. Never in the still render.
    - `render(animated: bool) -> str`, plus a `defs: list[str]` attribute.
  - `crt_svg(w: int, h: int, label: str, scr: Screen, extra: str = "", inset: int = 14, radius: int = 34) -> str`: the full document (frame, glass, haze, bloom, live and still groups, PAGE flash, vignette, bezel). `extra` goes inside the ink group before the live group, which is where the map's root dot sits today.
  - `write(path: str, svg: str) -> None`: writes relative to the repo root and creates the parent folders.
- Produces, in `scripts/test_crt_graphics.py`: dict `GRAPHICS: dict[str, list[str]]`, mapping each SVG path to the uppercase or exact strings that must appear as `<text>` content. Later tasks add entries.

- [ ] **Step 1: Write the test.** Use `unittest` and `xml.etree.ElementTree`. Start with `GRAPHICS = {"assets/tech-map-crt.svg": ["RAFT", "BACKEND", "STORAGE"]}`. Loop over every entry:
  - `test_parses_and_small`: the file parses, and `os.path.getsize < 200_000`.
  - `test_no_owner_name`: `"sakthi" not in text.lower()`.
  - `test_github_safe`: no `<script`, no `foreignObject`, and every `http` occurrence is `http://www.w3.org/2000/svg`.
  - `test_reduced_motion_copy`: `prefers-reduced-motion` appears in the style, and a `<g class="still">` exists with at least one child.
  - `test_min_font_size`: every `font-size="N"` has N ≥ 11.
  - `test_required_text`: each listed string equals some `<text>` element's text.

  End the file with `unittest.main()`.
- [ ] **Step 2: Run it.** Run `python3 scripts/test_crt_graphics.py -v`. Expected: PASS on the current SVG. This is the baseline the refactor must keep.
- [ ] **Step 3: Move the code.** Move `jag`, `d`, `frac`, `Screen` and the SVG assembly from `make_tech_map_crt.py` into `crt.py` with the signatures above. `Screen` gets the cycle as a constructor argument instead of the global `CYCLE`. `jag` takes the rng as an argument. Emit a `stroke=` or `fill=` attribute only when `color` is passed, so the map's output does not change.
- [ ] **Step 4: Regenerate and confirm the map is unchanged.** Run `python3 scripts/make_tech_map_crt.py && git diff --exit-code assets/tech-map-crt.svg && python3 scripts/test_crt_graphics.py`. Expected: no diff, and the tests pass. Any diff means the refactor changed behaviour; fix it, do not regenerate around it.
- [ ] **Step 5: Commit.** Run `git add scripts/crt.py scripts/make_tech_map_crt.py scripts/test_crt_graphics.py`, then `git commit -m "refactor(profile): extract CRT drawing kit"`.

### Task 2: Viper card (sets the card pattern)

**Files:**
- Create: `scripts/make_project_cards.py`, writes `assets/projects/viper.svg`
- Modify: `scripts/test_crt_graphics.py` (add one `GRAPHICS` entry)

**Interfaces:**
- Consumes: everything in `crt.py` from Task 1.
- Produces, in `make_project_cards.py`:
  - `card(title: str, caption: str, w: int, h: int, cycle: float, draw: Callable[[Screen], None], label: str, linked: bool) -> str`. It types `title` at (28, 44), size 15, spacing 3, t0 = 0.4. It types `caption` at (28, h − 26), size 11, spacing 1.5, t0 = 0.9. If `linked`, it shows `VIEW REPO →` at (w − 28, h − 26), anchor end, size 11, from t = 0. It then calls `draw(scr)` and returns `crt_svg(w, h, label, scr, inset=10, radius=24)`.
  - A module list `CARDS: list[tuple[str, Callable[[], str]]]` of (output path, builder). `__main__` writes every entry.

- [ ] **Step 1: Add the test entry.** `"assets/projects/viper.svg": ["VIPER", "LEADER · T2", "CATCHING UP FROM WAL"]`. Run the test. Expected: FAIL with FileNotFoundError.
- [ ] **Step 2: Implement `viper() -> str`.** Size 440×300, cycle 12 s, linked. Caption: `LEADER KILLED → TERM 2 → LOG INTACT`. Nodes are circles r 22 at N1 (110, 170), N2 (220, 112) and N3 (330, 170), with labels `N1` `N2` `N3` 34 px below each node centre. Edges N1–N2, N2–N3 and N1–N3 are drawn by the beam. The WAL for each node is a row of four 9×9 squares under its label, 3 px apart; an entry appears with `show()`.

  | t (s) | Event |
  |---|---|
  | 0.5–1.4 | Beam draws the three edges, then the nodes are shown |
  | 1.5 | `LEADER · T1` above N2 |
  | 1.8, 2.5, 3.2 | Heartbeat `dot`s N2→N1 and N2→N3; WAL entries 1, 2, 3 appear on all three nodes |
  | 4.0 | N2 stroke turns ALERT, an X appears over it, and `LEADER · T1` hides |
  | 4.0–5.4 | Countdown ring (r 30, dash animation) around N1 (runs 4.0–6.0) and N3 (runs 4.0–5.4) |
  | 5.4 | N3 ring stops, and `LEADER · T2` appears above N3; vote `dot` N1→N3 |
  | 6.2 | Heartbeat N3→N1; WAL entry 4 appears on N1 and N3 |
  | 8.0 | N2 returns in TRACE, and `CATCHING UP FROM WAL` appears under the WAL rows |
  | 8.6 | Dot N3→N2; WAL entry 4 appears on N2 (it already holds 1–3) |
  | 8.6–12 | Hold |

  Register the card in `CARDS`. The aria label is the README sentence: `Viper: Raft-backed distributed key-value store with linearizable reads and WAL recovery.`
- [ ] **Step 3: Generate and test.** Run `python3 scripts/make_project_cards.py && python3 scripts/test_crt_graphics.py`. Expected: PASS.
- [ ] **Step 4: Check frozen frames.** Frames at 1.5 s (title visible), 4.5 s (N2 red with X), 9.0 s (N3 leader, N2 catching up, four WAL squares on each node) and 11.5 s (clean final). Check that no label touches an edge or a ring.
- [ ] **Step 5: Commit.** Run `git add scripts/make_project_cards.py scripts/test_crt_graphics.py assets/projects/viper.svg`, then `git commit -m "feat(profile): add Viper failover card"`.

### Task 3: CRDT rate limiter card

**Files:** Modify `scripts/make_project_cards.py` and `scripts/test_crt_graphics.py`. Creates `assets/projects/crdt-limiter.svg`.

**Interfaces:** Consumes `card`, `CARDS` and `Screen.show/dot/line/text`.

- [ ] **Step 1: Add the test entry.** `"assets/projects/crdt-limiter.svg": ["CRDT RATE LIMITER", "PARTITION", "[3,2,3] = 8"]`. Run it. Expected: FAIL.
- [ ] **Step 2: Implement `crdt_limiter() -> str`.** Size 440×300, cycle 11 s, linked. Caption: `SPLIT · COUNTED ALONE · MERGED TO ONE TOTAL`. Nodes are 70×44 boxes A (40, 120), B (150, 120) and C (300, 120). Inside each box, the node letter sits top-left. Under each box is its vector text, `[a,b,c] = n`, size 11; each state is a separate `show()` window. Requests are `dot`s falling from y 80 onto a box.

  | t (s) | Event | Vectors after (A, B, C) |
  |---|---|---|
  | 0.5–1.2 | Boxes and gossip links A–B, B–C drawn | all `[0,0,0] = 0` |
  | 1.5–2.4 | 2 requests → A, 1 request → C, gossip dots cross | all `[2,0,1] = 3` |
  | 3.2 | ALERT dashed vertical line at x 255, y 95–200, with `PARTITION` above it | – |
  | 3.5–6.0 | 1 request → A, 2 → B, 2 → C | A, B `[3,2,1] = 6`; C `[2,0,3] = 5` |
  | 7.0 | Partition line hides; gossip dots B↔C | all `[3,2,3] = 8` |
  | 7.4 | `MERGE = ELEMENT-WISE MAX` at y 225, size 11 | – |
  | 7.6 | Limit bar at y 245: outline 300×8, fill 240 wide, `LIMIT 10` at its right | – |

  Register the card.
- [ ] **Step 3: Generate and test.** Expected: PASS.
- [ ] **Step 4: Check frozen frames.** At 1.5 s, 5.5 s (sides disagree, red line) and 10.5 s (all three show `[3,2,3] = 8`, the bar is 80% full).
- [ ] **Step 5: Commit.** `feat(profile): add CRDT partition card`.

### Task 4: TrustChain card

**Files:** Modify `scripts/make_project_cards.py` and the test. Creates `assets/projects/trustchain.svg`.

- [ ] **Step 1: Add the test entry.** `"assets/projects/trustchain.svg": ["TRUSTCHAIN", "REPLAYED TOKEN", "SESSION REVOKED"]`. Expected: FAIL.
- [ ] **Step 2: Implement `trustchain() -> str`.** Size 440×300, cycle 10 s, linked. Caption: `TRUST SCORED CONTINUOUSLY, NOT JUST AT LOGIN`. The scope box (40, 70)–(400, 225) has DIM ticks every 40 px on the x axis. The threshold is a DIM dashed line at y 185 with `REVOKE BELOW` at its right end, anchor end, y 180. The trust trace is one `line()` drawn 1.0–7.0 s through these points, with `jag` amount 0.04 for slight noise: (40, 100) (120, 96) (190, 98) (205, 132) (235, 118) (285, 112) (300, 205) (318, 212). After the crossing it turns ALERT: draw the segment after x 296 as a second line in ALERT, 6.2–7.0 s. Event markers are short vertical DIM ticks at x 120, 205 and 300. Their labels sit at y 62, typed when the beam reaches each one: `MTLS OK` at 2.0 s, `NEW DEVICE` at 3.4 s, `REPLAYED TOKEN` at 6.1 s (in ALERT). `SESSION REVOKED` is typed at (330, 150) in ALERT at 7.2 s.
- [ ] **Step 3: Generate and test.** Expected: PASS.
- [ ] **Step 4: Check frozen frames.** At 1.5 s, 4.0 s (the dip and recovery are visible) and 9.5 s (the red drop below the line, `SESSION REVOKED` not overlapping the trace).
- [ ] **Step 5: Commit.** `feat(profile): add TrustChain trust-trace card`.

### Task 5: CAUSA card

**Files:** Modify `scripts/make_project_cards.py` and the test. Creates `assets/projects/causa.svg`.

- [ ] **Step 1: Add the test entry.** `"assets/projects/causa.svg": ["CAUSA", "LATENCY ALERT", "ROOT CAUSE"]`. Expected: FAIL.
- [ ] **Step 2: Implement `causa() -> str`.** Size 440×300, cycle 11 s, **not** linked. Caption: `ALERT AT THE EDGE · CAUSE THREE HOPS DOWN`. Services are 16×16 squares with labels 14 px below, size 11: GATEWAY (70, 110), CART (190, 90), AUTH (190, 170), PAYMENTS (300, 120), QUEUE (300, 200), DB (390, 160). Edges: GATEWAY–CART, GATEWAY–AUTH, CART–PAYMENTS, AUTH–QUEUE, PAYMENTS–DB and QUEUE–DB, drawn by the beam 0.5–2.0 s.

  | t (s) | Event |
  |---|---|
  | 2.5 | GATEWAY square in ALERT, with a pulsing ring (r 14→22, repeating, until the end) and `LATENCY ALERT` above it |
  | 3.2–6.4 | The beam walks GATEWAY→CART→PAYMENTS→DB: each hop is redrawn at width 3 over 0.8 s, and three `dot`s per hop (metric, log, trace) travel it |
  | 6.8 | Reticle on DB: four L-shaped corner brackets 12 px outside the square |
  | 7.0 | `ROOT CAUSE` typed under DB's label, in ALERT |
- [ ] **Step 3: Generate and test.** Expected: PASS.
- [ ] **Step 4: Check frozen frames.** At 1.5 s, 5.0 s (the path halfway lit) and 10.5 s (reticle on DB, every label clear of the edges).
- [ ] **Step 5: Commit.** `feat(profile): add CAUSA root-cause card`.

### Task 6: AUTOBUILD card (full width)

**Files:** Modify `scripts/make_project_cards.py` and the test. Creates `assets/projects/autobuild.svg`.

- [ ] **Step 1: Add the test entry.** `"assets/projects/autobuild.svg": ["AUTOBUILD", "WORKER KILLED", "REPLAY HISTORY", "PR OPENED"]`. Expected: FAIL.
- [ ] **Step 2: Implement `autobuild() -> str`.** Size 900×260, cycle 13 s, not linked. Caption: `KILLED DURING TEST · RESUMED AT TEST, NOT AT PLAN`. Five step boxes, 110×40, have their centres at x 140, 290, 440, 590, 740 and y 140, labelled PLAN, CODE, TEST, REVIEW, PR, and are joined by beam lines. A DIM dashed bracket around CODE and TEST carries `GVISOR SANDBOX` above it (y 104). The event history is a row at y 200: `EVENT HISTORY` at x 60, then one 8×14 tick per completed step at x 200 + 18·n.

  | t (s) | Event |
  |---|---|
  | 0.5–1.5 | Boxes and links drawn |
  | 1.5–4.0 | Worker `W1` (a filled BEAM circle r 6 with the label above it) moves PLAN→CODE→TEST; on reaching each step the box fills DIM and a history tick appears (PLAN 2.2, CODE 3.2) |
  | 4.3 | At TEST, W1 turns ALERT with an X, and `WORKER KILLED` appears above TEST in ALERT |
  | 5.3 | `W2` appears at PLAN; `REPLAY HISTORY` above PLAN |
  | 5.3–6.5 | W2 moves fast PLAN→CODE→TEST while the history ticks flash once, in order (replay) |
  | 6.5–10.0 | TEST done 7.5, REVIEW done 8.6, PR done 9.6, with ticks 3–5 |
  | 10.0 | `PR OPENED` typed above PR |
- [ ] **Step 3: Generate and test.** Expected: PASS.
- [ ] **Step 4: Check frozen frames.** At 1.5 s, 4.6 s (dead worker at TEST), 6.0 s (W2 mid-replay) and 12.5 s (five boxes done, five ticks, `PR OPENED`).
- [ ] **Step 5: Commit.** `feat(profile): add AUTOBUILD durable-resume card`.

### Task 7: Boot log (experience and certifications)

**Files:**
- Create: `scripts/make_boot_log.py`, writes `assets/boot-log.svg`
- Modify: `scripts/crt.py` (add one parameter to `crt_svg`), `scripts/test_crt_graphics.py`

**Interfaces:**
- Produces: `crt_svg(..., roll_at: float | None = None)`. When this is set, the live group gets the vertical-hold roll described in Step 2. With the default `None`, the output stays byte-identical, so re-run Task 1 Step 4 to confirm.

- [ ] **Step 1: Add the test entry.** `"assets/boot-log.svg": ["[  OK  ]", "login:"]`. Also add a test that the SVG text contains `Brakes India`, `Allgigi Tech`, `Chennai Institute of Technology` and the three certificate names. Expected: FAIL.
- [ ] **Step 2: Implement `build() -> str`.** Size 900×340, cycle 14 s, `crt_svg(..., inset=14, radius=34)`. Lines are size 13 and 26 px apart, starting at (48, 64). `[  OK  ]` is drawn in BEAM; the rest is in TRACE. Each line is typed by `text()` 0.55 s after the previous one, starting at 0.6 s. The exact copy (do not change the facts):
  ```
  [  OK  ] Reached target BE Computer Science Engineering · Chennai Institute of Technology
  [  OK  ] Started AIML Intern · Brakes India
  [  OK  ] Started Software Developer & AI/ML Intern · Allgigi Tech
           Loading certifications…
  [  OK  ] Loaded certification Machine Learning Developer · IBM
  [  OK  ] Loaded certification Data Analytics · Google
  [  OK  ] Loaded certification Generative AI Engineering · IBM

  login: █
  ```
  The `█` cursor blinks (opacity 1/0, 1 s, repeating) from the moment `login:` is typed. **Vertical-hold roll** (`roll_at=12.0`): inside `crt_svg`, wrap the live group's contents in a `<g>`. Give it a discrete `animateTransform` translate with values `0 0; 0 -340; 0 0`, keyTimes `0; 0.86; 0.875`, so it jumps up once at about 12 s and snaps back. Put a second copy of the content at y + 340 inside the same group, so the roll shows the next frame and not an empty screen. **Exception to Global Constraints:** this card is not uppercase.
- [ ] **Step 3: Generate and test.** Run `python3 scripts/make_boot_log.py && python3 scripts/test_crt_graphics.py`. Expected: PASS.
- [ ] **Step 4: Check frozen frames.** At 1.5 s (first line typing), 6.0 s (all lines) and 12.1 s (mid-roll: text is visible, not blank). Check that no line runs past x 860.
- [ ] **Step 5: Commit.** `feat(profile): add boot-log experience screen`.

### Task 8: Wire into README and index.html

**Files:** Modify `README.md`, `index.html` and the test.

- [ ] **Step 1: Write `test_readme_links`.** README contains each `assets/projects/*.svg` path and `assets/boot-log.svg`. The TrustChain, CRDT and Viper `<img>` tags sit directly inside `<a href="https://github.com/Sakthivel-P-cse/...">` with the existing URLs. `cat focus.txt` does not appear. Expected: FAIL.
- [ ] **Step 2: Replace the README sections.** Replace everything from `## \`$ cat projects.txt\`` up to the `<sub>` footer:
  ```markdown
  ## `$ ls ~/projects`

  Each card replays the failure that project is built to survive.

  <p align="center">
  <img src="./assets/projects/autobuild.svg" width="100%" alt="AUTOBUILD: Durable agentic software engineering workflows with Temporal, PostgreSQL, LangGraph, GitHub, and gVisor" />
  <img src="./assets/projects/causa.svg" width="49%" alt="CAUSA: Observability-driven Kubernetes root-cause analysis with metrics, logs, traces, and influence graphs" />
  <a href="https://github.com/Sakthivel-P-cse/TrustChain-Zero-Trust-Authentication-System-with-Continuous-Trust-Scoring"><img src="./assets/projects/trustchain.svg" width="49%" alt="TrustChain: Continuous zero-trust authentication with RBAC, ABAC, mTLS, replay protection, and trust scoring" /></a>
  <a href="https://github.com/Sakthivel-P-cse/CRDT-based-decentralized-rate-limiting"><img src="./assets/projects/crdt-limiter.svg" width="49%" alt="CRDT rate limiter: Partition-tolerant Go rate limiter using G-Counters, delta gossip, SWIM, and gRPC" /></a>
  <a href="https://github.com/Sakthivel-P-cse/Viper"><img src="./assets/projects/viper.svg" width="49%" alt="Viper: Raft-backed distributed key-value store with linearizable reads and WAL recovery" /></a>
  </p>

  ## `$ journalctl -b` — experience & certifications

  <img src="./assets/boot-log.svg" width="100%" alt="Experience: AIML Intern at Brakes India; Software Developer & AI/ML Intern at Allgigi Tech; BE Computer Science Engineering, Chennai Institute of Technology. Certifications: Certified Machine Learning Developer (IBM), Certified Data Analytics (Google), Generative AI Engineering (IBM)." />
  ```
  Change the footer `<sub>` to: `Every graphic on this page is drawn by a Python script in scripts/. GitHub Actions redraws the activity cards every hour.`
- [ ] **Step 3: Mirror the changes in `index.html`.**
  - In "Selected work", replace the `.projects` div with the same five images, at full width each, linked the same way.
  - Delete the "Engineering focus" section and its `.focus` CSS rules.
  - Add a section `<h2>Experience &amp; certifications</h2>` with the boot-log image before "Contribution activity".
- [ ] **Step 4: Run every test.** Run `python3 scripts/test_crt_graphics.py -v`. Expected: all pass.
- [ ] **Step 5: Check the page.** Open `http://127.0.0.1:8765/index.html` at 1100×900 and at 390×844. Screenshot each new section, and check that the cards load and nothing overflows.
- [ ] **Step 6: Commit and stop.** Run `git add README.md index.html scripts/test_crt_graphics.py`, then `git commit -m "feat(profile): replace text sections with CRT graphics"`. Report to the owner. Do not push.

KISS: one shared drawing kit, two scripts, one stdlib test file. Every graphic is a static SVG GitHub can show, and the links stay in plain HTML.
