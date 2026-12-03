#!/usr/bin/env python3
"""Experience and certifications as a boot log on a CRT: lines are typed, then the picture rolls once."""
from crt import BEAM, TRACE, Screen, crt_svg, write

W, H = 900, 340
CYCLE = 14.0
ROLL_AT = 12.0
CHAR = 13 / 12 * 7.5                # character width at 13px, no letter-spacing
STEP = 0.012                        # seconds per typed character
X0, Y0, LINE = 48, 64, 26
OK_TAG = "[  OK  ]"


def build() -> str:
    scr = Screen(CYCLE)
    clock = 0.6
    row = 0

    def typed(x: float, value: str, color: str | None = None) -> None:
        nonlocal clock
        scr.text(x, Y0 + row * LINE, value, "start", clock, 13, 0, color, STEP)
        clock += len(value) * STEP + 0.1

    def ok_line(body: str) -> None:
        """'[  OK  ] body': the tag in the writing beam colour, the rest in phosphor."""
        nonlocal row
        typed(X0, OK_TAG, BEAM)
        typed(X0 + (len(OK_TAG) + 1) * CHAR, body, TRACE)
        row += 1

    def plain_line(x_chars: int, body: str) -> None:
        nonlocal row
        typed(X0 + x_chars * CHAR, body, TRACE)
        row += 1

    ok_line("Reached target BE Computer Science Engineering · Chennai Institute of Technology")
    ok_line("Started AIML Intern · Brakes India")
    ok_line("Started Software Developer & AI/ML Intern · Allgigi Tech")
    plain_line(11, "Loading certifications…")
    ok_line("Loaded certification Machine Learning Developer · IBM")
    ok_line("Loaded certification Data Analytics · Google")
    ok_line("Loaded certification Generative AI Engineering · IBM")
    row += 1  # blank line
    typed(X0, "login:", TRACE)
    scr.show(f'<text x="{X0 + 6 * CHAR + 4:.1f}" y="{Y0 + row * LINE}" font-size="13" fill="{BEAM}">█'
             f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1s" '
             f'repeatCount="indefinite"/></text>', clock)

    label = ("Experience and certifications, typed as a boot log: BE Computer Science Engineering at Chennai "
             "Institute of Technology; AIML Intern at Brakes India; Software Developer and AI/ML Intern at Allgigi "
             "Tech. Certifications: Machine Learning Developer (IBM), Data Analytics (Google), Generative AI "
             "Engineering (IBM).")
    return crt_svg(W, H, label, scr, inset=14, radius=34, roll_at=ROLL_AT, erase="wipe")


if __name__ == "__main__":
    write("assets/boot-log.svg", build())
