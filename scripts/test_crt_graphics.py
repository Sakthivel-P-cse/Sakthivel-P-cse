#!/usr/bin/env python3
"""Checks every CRT graphic: it parses, stays small, is GitHub-safe, and keeps its copy."""
import os
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SVG_NS = "{http://www.w3.org/2000/svg}"

# SVG path (repo-relative) -> strings that must appear as the text of some <text> element
GRAPHICS: dict[str, list[str]] = {
    "assets/tech-map-crt.svg": ["RAFT", "BACKEND", "STORAGE"],
    "assets/projects/viper.svg": ["VIPER", "LEADER · T2", "CATCHING UP FROM WAL"],
    "assets/projects/crdt-limiter.svg": ["CRDT RATE LIMITER", "PARTITION", "[3,2,3] = 8"],
    "assets/projects/trustchain.svg": ["TRUSTCHAIN", "REPLAYED TOKEN", "SESSION REVOKED"],
    "assets/projects/causa.svg": ["CAUSA", "VIEW REPO", "LATENCY ALERT", "ROOT CAUSE"],
    "assets/projects/autobuild.svg": ["AUTOBUILD", "WORKER KILLED", "REPLAY HISTORY", "PR OPENED"],
    "assets/boot-log.svg": ["[  OK  ]", "login:"],
}


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


class CrtGraphicsTest(unittest.TestCase):
    def test_parses_and_small(self):
        for rel in GRAPHICS:
            with self.subTest(path=rel):
                ET.fromstring(read(rel))
                self.assertLess(os.path.getsize(ROOT / rel), 200_000)

    def test_no_owner_name(self):
        for rel in GRAPHICS:
            with self.subTest(path=rel):
                self.assertNotIn("sakthi", read(rel).lower())

    def test_github_safe(self):
        for rel in GRAPHICS:
            with self.subTest(path=rel):
                text = read(rel)
                self.assertNotIn("<script", text)
                self.assertNotIn("foreignObject", text)
                self.assertNotIn("http", text.replace("http://www.w3.org/2000/svg", ""))

    def test_reduced_motion_copy(self):
        for rel in GRAPHICS:
            with self.subTest(path=rel):
                root = ET.fromstring(read(rel))
                style = "".join(el.text or "" for el in root.iter(f"{SVG_NS}style"))
                self.assertIn("prefers-reduced-motion", style)
                still = [g for g in root.iter(f"{SVG_NS}g") if g.get("class") == "still"]
                self.assertTrue(still and len(list(still[0])) >= 1)

    def test_min_font_size(self):
        for rel in GRAPHICS:
            with self.subTest(path=rel):
                for size in re.findall(r'font-size="(\d+)"', read(rel)):
                    self.assertGreaterEqual(int(size), 11)

    def test_required_text(self):
        # substring match: a longer <text> such as "[  OK  ] Started" satisfies "[  OK  ]"
        for rel, required in GRAPHICS.items():
            root = ET.fromstring(read(rel))
            texts = ["".join(el.itertext()) for el in root.iter(f"{SVG_NS}text")]
            for want in required:
                with self.subTest(path=rel, text=want):
                    self.assertTrue(any(want in t for t in texts), f"no <text> contains {want!r}")

    def test_boot_log_facts(self):
        texts = " ".join("".join(el.itertext()) for el in ET.fromstring(read("assets/boot-log.svg")).iter(f"{SVG_NS}text"))
        for fact in ("Brakes India", "Allgigi Tech", "Chennai Institute of Technology",
                     "Machine Learning Developer", "Data Analytics", "Generative AI Engineering"):
            with self.subTest(fact=fact):
                self.assertIn(fact, texts)

    def test_readme_links(self):
        readme = read("README.md")
        for rel in ("assets/projects/autobuild.svg", "assets/projects/causa.svg", "assets/projects/trustchain.svg",
                    "assets/projects/crdt-limiter.svg", "assets/projects/viper.svg", "assets/boot-log.svg"):
            with self.subTest(path=rel):
                self.assertIn(rel, readme)
        for repo in ("TrustChain-Zero-Trust-Authentication-System-with-Continuous-Trust-Scoring",
                     "CRDT-based-decentralized-rate-limiting", "Viper", "CAUSA"):
            with self.subTest(repo=repo):
                self.assertRegex(readme, rf'<a href="https://github.com/Sakthivel-P-cse/{repo}"><img ')
        self.assertNotIn("cat focus.txt", readme)


if __name__ == "__main__":
    unittest.main()
