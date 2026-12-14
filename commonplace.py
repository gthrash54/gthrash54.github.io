"""The commonplace book: entries, topics and reading paths, rendered to HTML. Pure functions only.

build.py reads the files and calls these functions. tools/stage.py and tools/promote.py use the same
checks, so an entry that promotes cleanly also builds.

Sources:
    commonplace/index.md             front matter lists the topics and the reading paths; its body,
                                     if any, is the introduction on /commonplace/
    commonplace/entries/<slug>.md    published entries
    drafts/commonplace/<slug>.md     staged drafts (git ignores drafts/); only `build.py --preview`
                                     shows them

Entry front matter:
    title: Band power and the aperiodic exponent
    summary: One sentence, used with thumbnails, in search results and in the feed.
    type: note                       note, derivation, code or reading; or a list: [derivation, code]
    topics: [signal-processing]      topic slugs from commonplace/index.md
    added: 2027-01-12
    updated: 2027-02-03              optional
    thumbnail: /commonplace/media/example-thumb.webp   optional image for entry listings
    data:                            only for a code snippet (an entry with <!-- snippet:code -->)
      source: open                   open (a public dataset), own (recorded from myself) or walker-lab
      name: Dataset and recording    what the figure shows, e.g. "MNE sample data, EEG 053"
      url: https://...               open data: the dataset's own page
      license: CC0-1.0               open data: as that page states it
      cite: Author et al. 2013 ...   optional: the paper the dataset asks readers to cite
      permission: ...                walker-lab only: who said yes, when, and where that is written
    not_ids: [burst10]               optional: strings that look like study IDs but are not (never uh/ug IDs)

Code snippets: the entry's text holds <!-- snippet:code -->, and its folder holds <slug>.py (a script
uv can run, which writes <slug>.png beside itself). Drafts keep that folder in
drafts/commonplace/snippets/<slug>/, published entries in commonplace/snippets/<slug>/. The build
puts the data credit, a download link and the highlighted code where the token is. tools/snippet.py
starts and runs snippets.

Pages: /commonplace/ (the topic directory) and one page per topic, /commonplace/topics/<slug>/, are
always built; a topic with no entries says "Coming soon.". Entry pages, reading-path pages and the feed
are built only for entries that exist.
"""
from __future__ import annotations

import datetime as dt
import html
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

RELATED_MAX = 3            # related entries listed under each entry
INDEX_RECENT = 5           # newest entries listed under Recent on /commonplace/
TYPES = {"note": "Note", "derivation": "Derivation", "code": "Code", "reading": "Reading"}
REQUIRED = ("title", "summary", "type", "topics", "added")
RESERVED_SLUGS = {"entries", "images", "media", "paths", "snippets", "topics"}   # folder names under commonplace/
CHECK = "CHECK:"           # tools/stage.py leaves <!-- CHECK: ... --> comments; none may publish
COMING_SOON = "<p>Coming soon.</p>"   # the only placeholder text on the site

SNIPPET_TOKEN = "<!-- snippet:code -->"
SNIPPET_RE = re.compile(r"<!--\s*snippet:code\s*-->")         # the token, however it is spaced
ANY_SNIPPET_RE = re.compile(r"<!--\s*snippet:", re.I)           # any snippet token, to catch misspellings
DATA_SOURCES = {"open": ("name", "url", "license"), "own": ("name",), "walker-lab": ("name", "permission")}
MAX_SNIPPET_FILE = 2_000_000                        # bytes, per file in a snippet folder, inclusive
# Study IDs link a recording to a patient through the crosswalk, so they never go on the site.
# The cohort prefixes are those in clean_dbs/cohorts.py (public): a prefix, an optional _ or -, then
# 2 to 5 digits, as clean_dbs's ID_IN_NAME_RE reads them (a space between is not caught, so prose
# like "or 10" passes). uh and ug IDs are caught even inside a word (sessionuh3021).
# Condition names can trip it (burst10, pp10): list such strings under `not_ids` in the front matter.
COHORT_PREFIXES = ("bb", "bi", "bpp", "burst", "bv", "chr", "dlpfc", "dys", "ecog", "joy", "lfp", "mc", "motif",
                   "or", "orbv", "pns", "pp", "pr", "pt", "sdc", "sensory", "sep", "tm", "tmscs", "ug", "uh")
_PREFIXES = "|".join(sorted(COHORT_PREFIXES, key=len, reverse=True))   # longest first: tmscs before tm
STUDY_ID = re.compile(rf"(?<![a-z])(?:{_PREFIXES})[_-]?\d{{2,5}}(?!\d)|(?:uh|ug)[_-]?\d{{4}}(?!\d)", re.I)
UH_UG_ID = re.compile(r"(?:uh|ug)[_-]?\d{2,5}", re.I)                # never allowed under not_ids
# A path on this computer: readers could not run the code, and it can reveal where lab data lives.
# [\\/]+ takes C:\Users, C:/Users and a Python source's doubled C:\\Users.
LOCAL_PATH = re.compile(r"/home/|/Users/|[A-Za-z]:[\\/]+Users|DBS Data|DBS Derivatives|Dropbox", re.I)
DATA_FILE_RE = r"{slug}-data(?:-[a-z0-9]+)*\.(?:csv|npy|npz|txt)"   # own recordings: band-power-data-2.csv

Meta = dict[str, object]   # front matter with every string already reduced to plain text


class CommonplaceError(ValueError):
    """A problem in the commonplace sources that should stop the build."""


@dataclass(frozen=True)
class Topic:
    """A topic: a line in the index's directory and a page of its own.

    `vault` is the PhD Vault folder whose notes default to this topic when staged.
    """
    slug: str
    title: str
    vault: str = ""

    @property
    def url(self) -> str:
        return f"/commonplace/topics/{self.slug}/"


@dataclass(frozen=True)
class Trail:
    """A reading path: entries meant to be read in order."""
    slug: str
    title: str
    entries: tuple[str, ...]

    @property
    def url(self) -> str:
        return f"/commonplace/paths/{self.slug}/"


@dataclass(frozen=True)
class Entry:
    """One commonplace entry, read from its front matter."""
    slug: str
    title: str
    summary: str
    types: tuple[str, ...]
    topics: tuple[str, ...]
    added: dt.date
    updated: dt.date | None
    source: Path
    draft: bool = False
    thumbnail: str = ""
    snippet: Path | None = None              # the folder holding <slug>.py, for a code snippet
    data: tuple[tuple[str, str], ...] = ()   # the snippet's `data` block, as (key, value) pairs

    @property
    def url(self) -> str:
        return f"/commonplace/{self.slug}/"


@dataclass(frozen=True)
class Book:
    """Everything the commonplace pages are built from."""
    title: str
    description: str
    intro: str                     # rendered HTML of commonplace/index.md's body, often empty
    topics: tuple[Topic, ...]
    trails: tuple[Trail, ...]
    entries: tuple[Entry, ...]


# ---------- small helpers ----------------------------------------------------------------------

def long_date(d: dt.date) -> str:
    """January 12, 2027."""
    return f"{d:%B} {d.day}, {d.year}"


def short_date(d: dt.date) -> str:
    """Jan 2027."""
    return f"{d:%b} {d.year}"


def slugify(title: str) -> str:
    """'Band power and the 1/f exponent' -> 'band-power-and-the-1-f-exponent'."""
    ascii_text = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")


def as_list(value: object) -> list[str]:
    """A front-matter value as a list of strings: 'note' -> ['note'], None -> []."""
    if value is None or value == "":
        return []
    return [str(v) for v in value] if isinstance(value, list) else [str(value)]


def to_date(value: object) -> dt.date | None:
    """'2027-01-12' -> date, or None if it is not a YYYY-MM-DD date."""
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError:
        return None


def type_label(types: tuple[str, ...]) -> str:
    """('derivation', 'code') -> 'Derivation and code'."""
    words = [TYPES[types[0]]] + [TYPES[t].lower() for t in types[1:]]
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


# ---------- checks -----------------------------------------------------------------------------

def entry_problems(slug: str, meta: Meta, topic_slugs: set[str]) -> list[str]:
    """What is wrong with an entry's file name and front matter; empty when it can be built."""
    problems = [f"missing `{key}`" for key in REQUIRED if not as_list(meta.get(key))]
    if slug != slugify(slug):
        problems.append(f"file name {slug!r} must be lowercase words joined by hyphens")
    if slug in RESERVED_SLUGS:
        problems.append(f"file name {slug!r} is reserved")
    problems += [f"unknown type {t!r} (use {', '.join(TYPES)})" for t in as_list(meta.get("type")) if t not in TYPES]
    problems += [f"unknown topic {t!r} (add it to commonplace/index.md)"
                 for t in as_list(meta.get("topics")) if t not in topic_slugs]
    for key in ("added", "updated"):
        value = meta.get(key)
        if value is not None and value != "" and to_date(value) is None:   # catches `added: false` too
            problems.append(f"`{key}` must be YYYY-MM-DD, got {value!r}")
    added, updated = to_date(meta.get("added", "")), to_date(meta.get("updated", ""))
    if added and updated and updated < added:
        problems.append("`updated` is earlier than `added`")
    return problems


FENCE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")


def code_mask(lines: list[str]) -> tuple[list[bool], bool]:
    """(True for each line of a fenced code block, fences included; whether a fence is left open).

    A fence closes on a line of the same character at least as long as the opening run, with nothing
    after it, as in CommonMark. tools/stage.py uses this too, so staging and promotion agree on what
    counts as code.
    """
    mask, fence = [], ""
    for line in lines:
        m = FENCE.match(line)
        if fence:
            mask.append(True)
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not m.group(2).strip():
                fence = ""
        elif m and not (m.group(1)[0] == "`" and "`" in m.group(2)):   # ``` with a backtick after it is not a fence
            mask.append(True)
            fence = m.group(1)
        else:
            mask.append(False)
    return mask, bool(fence)


def without_code(text: str) -> str:
    """Markdown with fenced code blocks and `inline code` removed, so code like a[[0, 1]] is ignored."""
    lines = text.split("\n")
    mask, _ = code_mask(lines)
    prose = "\n".join(line for line, in_code in zip(lines, mask) if not in_code)
    return re.sub(r"`[^`\n]*`", "", prose)


def body_of(text: str) -> str:
    """The Markdown after its front matter (the whole text when there is none)."""
    m = re.match(r"---\n.*?\n(?:---|\.\.\.)\n", text, re.S)
    return text[m.end():] if m else text


def snippet_count(text: str) -> int:
    """How many <!-- snippet:code --> tokens the body holds outside code (a fenced example, or the
    front matter, is not one)."""
    return len(SNIPPET_RE.findall(without_code(body_of(text))))


def text_problems(text: str) -> list[str]:
    """Leftovers from staging in an entry's Markdown source, and misspelled or repeated snippet tokens."""
    prose = without_code(text)
    problems = []
    if len(ANY_SNIPPET_RE.findall(prose)) != len(SNIPPET_RE.findall(prose)):
        problems.append(f"a snippet token is misspelled (the only one is {SNIPPET_TOKEN})")
    if snippet_count(text) > 1:
        problems.append(f"{SNIPPET_TOKEN} appears {snippet_count(text)} times; an entry has one snippet")
    if (n := text.count(CHECK)):
        problems.append(f"{n} CHECK comment(s) left from staging")
    if code_mask(text.split("\n"))[1]:
        problems.append("a code fence is never closed")
    if "[[" in without_code(text):
        problems.append("vault wikilinks ([[...]]) left in the text")
    return problems


def data_problems(meta: Meta) -> list[str]:
    """What is wrong with a snippet's `data` block; empty when the data may be shown on the site."""
    data = meta.get("data")
    if not isinstance(data, dict):
        return ["a code snippet needs a `data` block (see the commonplace.py docstring)"]
    source = str(data.get("source") or "")
    if source not in DATA_SOURCES:
        return [f"`data.source` must be {', '.join(DATA_SOURCES)}; got {source!r}"]
    problems = [f"`data.{key}` is required for {source} data" for key in DATA_SOURCES[source]
                if not str(data.get(key) or "").strip()]
    url = str(data.get("url") or "").strip()
    if url and not url.startswith("https://"):
        problems.append(f"`data.url` must start with https://; got {url!r}")
    return problems


def privacy_problems(text: str, is_code: bool, not_ids: tuple[str, ...] = ()) -> list[str]:
    """Study IDs anywhere, and paths on this computer in code. Every hit fails, so nothing slips by.

    `not_ids` are strings declared not to be IDs (condition names like burst10). HTML entities are
    decoded first, so u&#104;3021 counts as uh3021.
    """
    problems = []
    allowed = {s.lower() for s in not_ids if not UH_UG_ID.fullmatch(s)}
    ids = sorted({m.group(0) for m in STUDY_ID.finditer(html.unescape(text))}, key=str.lower)
    if (ids := [i for i in ids if i.lower() not in allowed]):
        problems.append(f"{', '.join(ids)} looks like a study ID (a cohort prefix such as uh, then digits). "
                        "Study IDs never go on the site. If it is not one, rename it or list it under `not_ids`")
    if is_code and (m := LOCAL_PATH.search(text)):
        problems.append(f"{m.group(0)!r} is a path on this computer. Load the data from the web "
                        "(or the dataset's downloader) so readers can run the code")
    return problems


def snippet_problems(slug: str, meta: Meta, text: str, code: str, files: dict[str, int]) -> list[str]:
    """Everything that stops a code snippet from being published; empty when it is ready.

    `text` is the entry's Markdown, `code` its <slug>.py, `files` the snippet folder as {name: bytes}.
    Only the code, its figure and (for a recording of my own) small data files may be published:
    open datasets are downloaded by the code from their own site, under their own license.
    """
    not_ids = tuple(as_list(meta.get("not_ids")))
    problems = data_problems(meta)
    if "code" not in as_list(meta.get("type")):
        problems.append("an entry with a code snippet needs `type: code` (or a list that includes code)")
    if (refused := [s for s in not_ids if UH_UG_ID.fullmatch(s)]):
        problems.append(f"`not_ids` may not list {', '.join(refused)}: that is a uh or ug study ID")
    # not_ids never covers file names: a downloadable file must not even look like a study ID.
    problems += (privacy_problems(text, False, not_ids) + privacy_problems(code, True, not_ids)
                 + [f"file name: {p}" for p in privacy_problems("\n".join(files), False)])
    if f"/commonplace/snippets/{slug}/{slug}.png" not in body_of(text):
        problems.append(f"the entry does not show its figure: /commonplace/snippets/{slug}/{slug}.png")
    source = str(meta["data"].get("source")) if isinstance(meta.get("data"), dict) else ""
    if CHECK in code:
        problems.append(f"{code.count(CHECK)} CHECK comment(s) left in {slug}.py")
    if f"{slug}.png" not in files:
        problems.append(f"no figure {slug}.png yet: run python3 tools/snippet.py run {slug}")
    data_file = re.compile(DATA_FILE_RE.format(slug=re.escape(slug)))
    for name, size in sorted(files.items()):
        is_data = bool(data_file.fullmatch(name))
        if name not in (f"{slug}.py", f"{slug}.png") and not (is_data and source == "own"):
            allowed = f"{slug}.py, {slug}.png" + (f" and {slug}-data.csv (.npy, .npz, .txt)" if source == "own" else "")
            problems.append(f"{name} may not be published (only {allowed})")
        elif size > MAX_SNIPPET_FILE:
            problems.append(f"{name} is {size / 1e6:.1f} MB; the limit is {MAX_SNIPPET_FILE / 1e6:.0f} MB")
    return problems


def snippet_html(slug: str, data: dict[str, str], code_html: str, data_files: tuple[str, ...] = ()) -> str:
    """What <!-- snippet:code --> becomes: the data credit, then the code in a collapsible box.

    `code_html` is the highlighted code, already HTML; everything else is escaped here.
    """
    esc = html.escape
    name = esc(data.get("name", ""))
    if data.get("source") == "open":
        credit = f'<a href="{esc(data.get("url", ""))}">{name}</a> ({esc(data.get("license", ""))})'
    elif data.get("source") == "own":
        credit = f"{name}, recorded from myself"
    else:
        credit = f"{name}, Walker Lab, UAB, shared with permission"
    cite = f" Cite: {esc(data['cite'])}" if data.get("cite") else ""
    base = f"/commonplace/snippets/{slug}/"
    links = [f'<a href="{base}{slug}.py" download="{slug}.py">Download {slug}.py</a>']
    links += [f'<a href="{base}{esc(f)}" download="{esc(f)}">{esc(f)}</a>' for f in data_files]
    run = (f"Run it with <code>uv run {slug}.py</code>"
           + (", which downloads the data on the first run." if data.get("source") == "open" else "."))
    return (f'<div class="snippet-foot">\n<p class="snippet-data">Data: {credit}.{cite}</p>\n'
            f'<details class="bench-details snippet-code"><summary>Python code</summary>\n'
            f"<p>{' • '.join(links)}. {run}</p>\n{code_html}\n</details>\n</div>")


def make_entry(slug: str, meta: Meta, source: Path, draft: bool = False, snippet: Path | None = None) -> Entry:
    """Build an Entry from front matter that has already passed entry_problems."""
    data = meta.get("data") if snippet and isinstance(meta.get("data"), dict) else {}
    return Entry(slug=slug, title=str(meta["title"]), summary=str(meta["summary"]),
                 types=tuple(as_list(meta["type"])), topics=tuple(as_list(meta["topics"])),
                 added=to_date(meta["added"]), updated=to_date(meta.get("updated", "")),
                 source=source, draft=draft, thumbnail=str(meta.get("thumbnail") or ""),
                 snippet=snippet, data=tuple((str(k), str(v)) for k, v in data.items() if v is not None))


def parse_config(meta: Meta) -> tuple[tuple[Topic, ...], tuple[Trail, ...]]:
    """Topics and reading paths from commonplace/index.md's front matter."""
    def text(item: object, key: str) -> str:
        return str(item.get(key, "")) if isinstance(item, dict) else ""
    topics = tuple(Topic(text(t, "slug"), text(t, "title"), text(t, "vault")) for t in meta.get("topics") or [])
    trails = tuple(Trail(text(p, "slug"), text(p, "title"),
                         tuple(as_list(p.get("entries")) if isinstance(p, dict) else []))
                   for p in meta.get("paths") or [])
    return topics, trails


def config_problems(topics: tuple[Topic, ...], trails: tuple[Trail, ...], entry_slugs: set[str]) -> list[str]:
    """Duplicate or malformed topics and paths, and paths that list entries that don't exist."""
    problems = []
    for kind, items in (("topic", topics), ("path", trails)):
        slugs = [item.slug for item in items]
        problems += [f"{kind} {s!r} is listed twice" for s in sorted({s for s in slugs if slugs.count(s) > 1})]
        problems += [f"each {kind} needs a lowercase-hyphen `slug` and a `title` (got slug {item.slug!r})"
                     for item in items if not item.slug or item.slug != slugify(item.slug) or not item.title]
    for trail in trails:
        problems += [f"path {trail.slug!r} lists {s!r}, which is not an entry" for s in trail.entries
                     if s not in entry_slugs]
        if len(set(trail.entries)) != len(trail.entries):
            problems.append(f"path {trail.slug!r} lists an entry twice")
    return problems


# ---------- ordering ---------------------------------------------------------------------------

def newest_first(entries: tuple[Entry, ...]) -> list[Entry]:
    """Entries by date added, newest first; ties by title."""
    return sorted(entries, key=lambda e: (-e.added.toordinal(), e.title.lower()))


def related(entry: Entry, entries: tuple[Entry, ...], n: int = RELATED_MAX) -> list[Entry]:
    """Up to n other entries sharing a topic with `entry`: most shared topics first, then newest."""
    shared = [(len(set(entry.topics) & set(other.topics)), other) for other in entries if other.slug != entry.slug]
    shared = [(count, other) for count, other in shared if count]
    shared.sort(key=lambda pair: (-pair[0], -pair[1].added.toordinal(), pair[1].title.lower()))
    return [other for _, other in shared[:n]]


# ---------- HTML -------------------------------------------------------------------------------

def photo_entry(e: Entry) -> str:
    """One link for an entry's thumbnail, title and summary."""
    title = html.escape(e.title)
    return (f'<a class="photo-entry" href="{e.url}" aria-label="{title}">'
            f'<img src="{html.escape(e.thumbnail)}" alt="" width="480" height="360" loading="lazy">'
            f'<span class="photo-entry-copy"><span class="photo-entry-date">'
            f'{type_label(e.types)} • {short_date(e.added)}</span>'
            f'<strong>{title}</strong><span>{html.escape(e.summary)}</span></span></a>')


def entry_row(e: Entry) -> str:
    """An index line: month on the left, title and type on the right."""
    if e.thumbnail:
        return photo_entry(e)
    return (f'<div class="entry"><p>{short_date(e.added)}</p>'
            f'<p><a href="{e.url}">{html.escape(e.title)}</a></p>'
            f'<p class="kind">{type_label(e.types)}</p></div>')


def count_label(n: int) -> str:
    """1 -> '1 entry', 4 -> '4 entries'."""
    return f"{n} entry" if n == 1 else f"{n} entries"


def in_topic(topic: Topic, entries: tuple[Entry, ...]) -> list[Entry]:
    """The entries filed under a topic, newest first."""
    return [e for e in newest_first(entries) if topic.slug in e.topics]


def topic_row(topic: Topic, entries: tuple[Entry, ...]) -> str:
    """A directory line: the entry count (or "Coming soon.") on the left, the linked topic on the right."""
    n = len(in_topic(topic, entries))
    count = count_label(n) if n else "Coming soon."
    return f'<div class="entry topic"><p>{count}</p><p><a href="{topic.url}">{html.escape(topic.title)}</a></p></div>'


def index_body(book: Book) -> str:
    """The body of /commonplace/: the introduction, every topic, then Recent and Paths when they have anything."""
    parts = [book.intro.strip()] if book.intro.strip() else []
    parts.append('<h2 id="topics">Topics</h2>')
    parts += [topic_row(t, book.entries) for t in book.topics]
    if book.entries:
        parts.append('<h2 id="recent">Recent</h2>')
        parts += [entry_row(e) for e in newest_first(book.entries)[:INDEX_RECENT]]
    if (trails := [t for t in book.trails if t.entries]):
        parts.append('<h2 id="paths">Paths</h2>')
        parts += [f'<div class="entry"><p>{count_label(len(t.entries))}</p>'
                  f'<p><a href="{t.url}">{html.escape(t.title)}</a></p></div>' for t in trails]
    return "\n".join(parts)


def topic_body(topic: Topic, entries: tuple[Entry, ...]) -> str:
    """A topic's page: a breadcrumb, the topic as the h1, then its entries newest first or "Coming soon."."""
    rows = [entry_row(e) for e in in_topic(topic, entries)] or [COMING_SOON]
    return ('<p class="crumb"><a href="/commonplace/">Commonplace</a></p>\n'
            f'<h1 class="page-title">{html.escape(topic.title)}</h1>\n' + "\n".join(rows))


def entry_head(e: Entry, topics: dict[str, Topic]) -> str:
    """Breadcrumb (the book, then each of the entry's topic pages), title and dates above an entry's text."""
    crumbs = ['<a href="/commonplace/">Commonplace</a>'] + [
        f'<a href="{topics[slug].url}">{html.escape(topics[slug].title)}</a>' for slug in e.topics]
    facts = (["Draft"] if e.draft else []) + [type_label(e.types), long_date(e.added)]
    if e.updated:
        facts.append(f"updated {long_date(e.updated)}")
    return (f'<p class="crumb">{" • ".join(crumbs)}</p>\n'
            f'<h1 class="page-title">{html.escape(e.title)}</h1>\n'
            f'<p class="meta">{" • ".join(facts)}</p>\n')


def trail_nav(e: Entry, trails: tuple[Trail, ...], by_slug: dict[str, Entry]) -> list[str]:
    """'Reading a power spectrum, 2 of 4 • Previous: ... • Next: ...' for each path holding e."""
    lines = []
    for trail in trails:
        if e.slug not in trail.entries:
            continue
        i = trail.entries.index(e.slug)
        parts = [f'<a href="{trail.url}">{html.escape(trail.title)}</a>, {i + 1} of {len(trail.entries)}']
        if i > 0:
            prev = by_slug[trail.entries[i - 1]]
            parts.append(f'Previous: <a href="{prev.url}">{html.escape(prev.title)}</a>')
        if i < len(trail.entries) - 1:
            nxt = by_slug[trail.entries[i + 1]]
            parts.append(f'Next: <a href="{nxt.url}">{html.escape(nxt.title)}</a>')
        lines.append(f'<p class="trail-nav">{" • ".join(parts)}</p>')
    return lines


def entry_foot(e: Entry, book: Book) -> str:
    """Related entries and path navigation below an entry's text."""
    parts = []
    if (rel := related(e, book.entries)):
        parts.append('<h2 id="related-entries">Related</h2>')
        parts += [entry_row(other) for other in rel]
    parts += trail_nav(e, book.trails, {x.slug: x for x in book.entries})
    return "\n".join(parts)


def trail_body(trail: Trail, by_slug: dict[str, Entry]) -> str:
    """A reading path's page: its entries, numbered in order."""
    return "\n".join(
        f'<div class="entry"><p>{i}</p><p><a href="{by_slug[s].url}">{html.escape(by_slug[s].title)}</a></p>'
        f'<p class="kind">{type_label(by_slug[s].types)}</p></div>'
        for i, s in enumerate(trail.entries, start=1))

