#!/usr/bin/env python3
"""Fail if the skill version differs between plugin.json, SKILL.md and CHANGELOG.md.

Run from the repo root before every release:  python3 scripts/check-version.py
"""
import json
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
plugin = json.loads((root / ".claude-plugin" / "plugin.json").read_text())["version"]
skill = (root / "skills" / "fmea-from-source" / "SKILL.md").read_text()
changelog = (root / "CHANGELOG.md").read_text()

found = {
    "plugin.json": plugin,
    "SKILL.md metadata": (re.search(r'^\s+version:\s*"([^"]+)"', skill, re.M) or [None, None])[1],
    "SKILL.md body": (re.search(r"\*\*Skill version: ([0-9][^*]*)\*\*", skill) or [None, None])[1],
    "SKILL.md print line": (re.search(r"`fmea-from-source v([0-9][^`]*)`", skill) or [None, None])[1],
    "CHANGELOG.md latest": (re.search(r"^## \[?v?([0-9][^\]\s]*)", changelog, re.M) or [None, None])[1],
}
for name, value in found.items():
    print(f"{name:22} {value}")

if len(set(found.values())) != 1 or None in found.values():
    print("\nVERSION MISMATCH: fix before releasing", file=sys.stderr)
    sys.exit(1)
print("\nOK: all versions agree")
