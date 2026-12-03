#!/usr/bin/env python3
"""Start a commonplace code snippet, or run one to make its figure. Never runs git.

A snippet is a short script on real data with one figure, published as a commonplace entry of type
code. Each one has two parts:
    drafts/commonplace/<slug>.md                 the entry: question, figure, what it shows
    drafts/commonplace/snippets/<slug>/<slug>.py the code, which writes <slug>.png beside itself

Usage:
    python3 tools/snippet.py new <slug> "<Title>"   write both from the templates below
    python3 tools/snippet.py run <slug>             run <slug>.py with uv, check it made <slug>.png

Then ./preview.sh to see it, and python3 tools/promote.py <slug> to publish it. The templates leave
<!-- CHECK: ... --> and # CHECK: comments at every gap, and promote.py refuses the entry until
each one is filled in and deleted.

The script declares its own packages (PEP 723, the "# /// script" block at its top), so
`uv run <slug>.py` works for anyone who downloads it, with no environment to set up.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from string import Template

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from build import DRAFT_ENTRIES, DRAFT_SNIPPETS, ENTRIES, PNG_SIGNATURE, ROOT, SNIPPETS  # noqa: E402
from commonplace import RESERVED_SLUGS, SNIPPET_TOKEN, slugify  # noqa: E402

ENTRY_TEMPLATE = Template("""\
---
title: "$title"
summary: "Draft."   # CHECK: one sentence that answers the question, for Home, search and the feed
type: code
topics: [signal-processing]
added: $today
data:
  source: open      # open (a public dataset), own (recorded from myself) or walker-lab (only with written permission)
  name: ""          # the dataset and the recording shown, e.g. "MNE sample data, channel EEG 053"
  url: ""           # open data: the dataset's own page (https://)
  license: ""       # open data: the license as that page states it, e.g. CC0-1.0
  cite: ""          # optional: the paper the dataset asks you to cite
  permission: ""    # walker-lab only: who said yes, when, and where it is written. Study IDs never go on the site
not_ids: []         # optional: words the study-ID check trips on that are not IDs, e.g. [burst10]
---

## The question

<!-- CHECK: one or two sentences: what you wanted to know. -->

![Caption: what the figure shows, in one line](/commonplace/snippets/$slug/$slug.png){.snippet-figure}

<!-- CHECK: replace the caption above. It is also the image's alt text. -->

## What it shows

<!-- CHECK: two to four sentences in your own words. End with the one thing to remember. -->

## Where it came up

<!-- CHECK: optional. One sentence on where this mattered (a toolbox function, a class). Delete the section if there is none. -->

$token
""")

CODE_TEMPLATE = Template('''\
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "matplotlib"]
# ///
"""$title

Run with:  uv run $slug.py
It writes $slug.png beside this file.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw into a file, open no window
import matplotlib.pyplot as plt

FIGURE = Path(__file__).with_suffix(".png")


def load():
    """Download the recording (first run only) and return it."""
    raise NotImplementedError("CHECK: load the data")


def main() -> None:
    data = load()
    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    # CHECK: the analysis and the plot
    fig.savefig(FIGURE, dpi=150)


if __name__ == "__main__":
    main()
''')


def new_problems(slug: str, roots: tuple[Path, ...]) -> list[str]:
    """Why `slug` cannot start a new snippet; `roots` are the places an entry or snippet may already be."""
    if not slug or slug != slugify(slug):
        return [f"{slug!r} is not a slug (lowercase words joined by hyphens)"]
    if slug in RESERVED_SLUGS:
        return [f"{slug!r} is reserved"]
    return [f"{path.relative_to(ROOT) if path.is_relative_to(ROOT) else path} already exists"
            for path in (root / name for root in roots for name in (f"{slug}.md", slug)) if path.exists()]


def new(slug: str, title: str, today: dt.date, drafts: Path = DRAFT_ENTRIES, snippets: Path = DRAFT_SNIPPETS) -> None:
    """Write the entry and the code from the templates.

    Raises FileExistsError, writing nothing, if either already exists. The files are opened with
    "x", so even a file that appears in the meantime is never overwritten.
    """
    entry, folder = drafts / f"{slug}.md", snippets / slug
    for path in (entry, folder):
        if os.path.lexists(path):          # a broken link counts too
            raise FileExistsError(path)
    yaml_title = title.replace("\\", "\\\\").replace('"', '\\"')   # inside a double-quoted YAML string
    py_title = title.replace("\\", "/").replace('"', "'")          # inside a Python docstring
    folder.mkdir(parents=True)
    with entry.open("x", encoding="utf-8") as f:
        f.write(ENTRY_TEMPLATE.substitute(title=yaml_title, slug=slug, today=today.isoformat(), token=SNIPPET_TOKEN))
    with (folder / f"{slug}.py").open("x", encoding="utf-8") as f:
        f.write(CODE_TEMPLATE.substitute(title=py_title, slug=slug))


def find_code(slug: str, folders: tuple[Path, ...] = (DRAFT_SNIPPETS, SNIPPETS)) -> Path | None:
    """The snippet's <slug>.py: the draft if there is one, else the published one, else None.

    A snippet folder or script that is a link is skipped, so run never executes code from elsewhere.
    """
    return next((f / slug / f"{slug}.py" for f in folders if (f / slug / f"{slug}.py").is_file()
                 and not (f / slug).is_symlink() and not (f / slug / f"{slug}.py").is_symlink()), None)


def run(code: Path) -> int:
    """Run the script with uv in its own folder; 0 only when it exits cleanly and writes the figure.

    The old figure is deleted first, so a failed run leaves no figure and promote.py refuses the entry.
    """
    if not shutil.which("uv"):
        print("snippet.py: uv is not installed (https://docs.astral.sh/uv/)", file=sys.stderr)
        return 1
    figure, started = code.with_suffix(".png"), time.time()
    figure.unlink(missing_ok=True)
    result = subprocess.run(["uv", "run", "--script", code.name], cwd=code.parent,
                            env={**os.environ, "MPLBACKEND": "Agg"})
    if result.returncode:
        figure.unlink(missing_ok=True)     # a figure from a failed run is never published
        print(f"snippet.py: {code.name} failed (exit {result.returncode}); see the error above", file=sys.stderr)
        return result.returncode
    if not figure.exists() or figure.stat().st_mtime < started:
        print(f"snippet.py: {code.name} ran but did not write {figure.name}", file=sys.stderr)
        return 1
    if not figure.read_bytes().startswith(PNG_SIGNATURE):
        print(f"snippet.py: {figure.name} is not a PNG image (save it with fig.savefig)", file=sys.stderr)
        return 1
    print(f"Wrote {figure.relative_to(ROOT) if figure.is_relative_to(ROOT) else figure} "
          f"({figure.stat().st_size / 1e3:.0f} kB). Next: ./preview.sh")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Start or run a commonplace code snippet.")
    sub = parser.add_subparsers(dest="command", required=True)
    start = sub.add_parser("new", help="write the entry and the code from the templates")
    start.add_argument("slug", help="the entry's file name without .md, e.g. zero-phase-filtering")
    start.add_argument("title", help='the title, e.g. "Zero-phase filtering with filtfilt"')
    sub.add_parser("run", help="run the code with uv to make the figure").add_argument("slug")
    args = parser.parse_args(argv)

    if args.command == "new":
        problems = new_problems(args.slug, (DRAFT_ENTRIES, ENTRIES, DRAFT_SNIPPETS, SNIPPETS))
        if problems:
            print("snippet.py: nothing written:\n  - " + "\n  - ".join(problems), file=sys.stderr)
            return 1
        new(args.slug, args.title, dt.date.today())
        print(f"Wrote drafts/commonplace/{args.slug}.md and drafts/commonplace/snippets/{args.slug}/{args.slug}.py.\n"
              f"Next: write the code, then python3 tools/snippet.py run {args.slug}")
        return 0
    if args.slug != slugify(args.slug):
        print(f"snippet.py: {args.slug!r} is not a slug (lowercase words joined by hyphens)", file=sys.stderr)
        return 1
    code = find_code(args.slug)
    if code is None:
        print(f"snippet.py: no {args.slug}.py in drafts/commonplace/snippets/ or commonplace/snippets/",
              file=sys.stderr)
        return 1
    return run(code)


if __name__ == "__main__":
    sys.exit(main())
