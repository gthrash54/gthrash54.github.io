#!/usr/bin/env bash
# Render tools/og-card.html to og.png (1200x630) with headless Chrome or Chromium.
# Run by hand after editing the card; build.sh does not run it.
set -euo pipefail
cd "$(dirname "$0")/.."
browser=$(command -v chromium || command -v google-chrome-stable || command -v google-chrome) \
  || { echo "make-og.sh: needs chromium or google-chrome" >&2; exit 1; }
# Use an isolated profile and inline the existing SVG symbol for local file rendering.
python3 - "$browser" <<'PY'
from pathlib import Path
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory() as tmp:
    card = Path(tmp) / "card.html"
    drawing = Path("img/cajal-purkinje.svg").read_text()
    card.write_text(Path("tools/og-card.html").read_text().replace("<!-- drawing -->", drawing))
    subprocess.run([sys.argv[1], "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--window-size=1200,630", "--virtual-time-budget=5000", "--no-first-run",
                    "--disable-background-networking", "--user-data-dir=" + tmp + "/profile",
                    "--screenshot=" + str(Path("og.png").resolve()), card.as_uri()], check=True)
PY
echo "wrote og.png"
