#!/usr/bin/env python3
"""Download the public site data the visualisations are built from.

    python3 fetch_site_data.py            # site.json tasks.json glance.json runs.json tokens.json

The files land next to this script (they are git-ignored: tasks.json and glance.json hold the
task statements, which the dataset terms do not allow redistributing).
"""
from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

BASE = "https://openrsi.foundation/openrsi-physics/data/"
FILES = ["site.json", "tasks.json", "glance.json", "runs.json", "tokens.json"]
DEST = Path(__file__).resolve().parent

for name in FILES:
    target = DEST / name
    with urllib.request.urlopen(BASE + name, timeout=60) as resp:
        data = resp.read()
    target.write_bytes(data)
    print(f"{name}: {len(data) / 1024:.0f} KB")
