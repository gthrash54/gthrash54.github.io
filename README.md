# garrettthrash.com

Garrett Thrash's site. Markdown sources rendered by pandoc and one Python script into plain HTML, hosted on GitHub Pages. The design follows the CV: EB Garamond, small-caps headings, a date column, black on white with a deep green accent, dark mode from the system setting. Home has its own layout (the name beside Cajal's Purkinje cells, a closed-loop DBS strip, then stacked lists), and on wide screens every page carries Cajal's cortical column in the right margin.

## Working on the site

    ./preview.sh        # build and check, then build a preview with drafts and serve it at
                        # http://localhost:8000 (Ctrl+C to stop)
    ./build.sh          # build and check only

Neither script runs git. When the preview looks right:

    git status                    # see what changed
    git diff                      # read it
    git add -A
    git commit                    # your message
    git push

GitHub Pages publishes `main` about a minute after a push.

## Files

| Path | What it is |
| --- | --- |
| `pages/*.md` | Page sources. `home.md` becomes `index.html`; `research.md` becomes `research/index.html`, and so on |
| `pages/projects/*.md` | One page per project, at `/projects/<name>/` |
| `pages/publications/*.md` | One page per featured paper, at `/publications/<name>/` |
| `publications/filter.js` | Optional topic filters for the peer-reviewed list |
| `writing/posts/*.md` | Published essays and pieces published elsewhere. See Writing below |
| `img/` | Santiago Ramón y Cajal's drawings (public domain), traced to SVG: the Purkinje cells on Home and the cortical column in the margin |
| `drafts/` | Unpublished essays in `drafts/writing/` and preview output in `drafts/_site/`. Git ignores this folder. |
| `templates/base.html` | The one header, navigation, margin drawing and footer every page shares |
| `style.css` | All styling: light, dark, print. Home's own rules sit under `.home` (from `class: home` in its front matter) |
| `build.py` | Renders everything; its docstring lists the front matter and tokens pages can use |
| `commonplace.py` | Shared date helpers and local notebook preview tools |
| `build.sh`, `preview.sh` | Tests, build, site check; preview also builds drafts into `drafts/_site` and serves it |
| `site.json` | Where the bibliography and CV PDF live outside the repo |
| `tests/` | Unit tests for `build.py`, `commonplace.py` and the tools (`python3 -m unittest discover -s tests`) |
| `tools/check-site.py` | Broken links and anchors, head tags, banned words, British spellings, em dashes, CHECK comments |
| `tools/serve.py` | Serves `drafts/_site` over the repository on 127.0.0.1, for the preview |
| `tools/og-card.html`, `tools/make-og.sh` | Source and renderer for `og.png`, the link-preview image |
| `build-manifest.txt` | Files the last build generated, so stale ones get removed |

Generated files (`index.html`, `*/index.html`, `sitemap.xml`, the three redirect pages `research.html`, `publications.html`, `talks.html`) are committed because Pages serves the repository as it is. Edit the sources, not these.

The public build excludes Commonplace, and Git ignores its former source folder. Only the local preview can render a notebook when its index is present.

## House rules

- **Status wording** matches the CV: "MD Candidate (Class of 2027) • Incoming PhD Student, Neuroengineering (2027)". Not physician, engineer, clinician or founder. Revisit at formal enrollment in May 2027.
- **Research and Teaching use short academic outlines.** List affiliations, roles, dates, research topics, and selected work. Keep personal projects off the site.
- **Credit AI implementation** once beside the relevant group of research tools and on each project page. The three DBS toolboxes Garrett writes with AI assistance do not need that credit.
- **Nothing interactive goes up unless Garrett designed it.** Omit empty sections.
- **No patient-level data**, in figures or anywhere else.
- American English; no em dashes. The checker enforces both.

## Common edits

**A paper publishes.** Zotero's Better BibTeX export updates `~/Dropbox/CV/publications.bib`. The next build lists it on Publications. Remove it from the In Press or Under Review list in `pages/publications.md`. Use `<!-- pubs:compact thrash2026neures ... -->` for selected papers on Home and Research.

**Topics.** Add the citation key to the relevant lists under `topics` in `pages/publications.md`. A paper can appear in several topics. New imports always appear under All. The full bibliography is available in print and without JavaScript. Topic selections use shareable URLs such as `/publications/?topic=neuromodulation`.

**Featured papers.** Add `pages/publications/<slug>.md` with `paper` set to the bibliography key and a short `description` in the front matter. The build fills in the title, journal, year, authors, and source links. It also links the title to this page wherever the paper appears on Home, Research, and Publications. Include a verified contribution, a figure using published aggregate data, and related papers. Use a verified author abstract or a short summary linked to the published abstract. Only link code released for that study.

**About & CV.** Maintain the short biography, education, appointments, honors, service, talks, and speaker resources in `pages/about.md`. The full CV is the linked PDF.

**A research project.** Copy `pages/projects/ai-evidence-screening.md`, edit it, and link it from the appropriate section in `pages/research.md`.

**Research figure.** The `<!-- figure:dbs -->` marker inserts `templates/dbs-figure.html` on Research and the paper page. The chart uses published aggregate counts from [Thrash et al. (2026)](https://doi.org/10.1016/j.neurom.2026.08.008). The SVG widths match the patient counts in the table. Each bar uses the full review population of 875 as its scale. Outcome groups overlap.

**Teaching.** Keep roles, lectures, and mentorship in `pages/teaching.md`. About retains the old `#teaching` anchor and links to the full page.

**Home.** `pages/home.md` holds the hero and the closed-loop strip as raw HTML, then Markdown. Research and Teaching use definition lists with a linked topic followed by the role or affiliation. Keep the project details and software on this site so readers can find them without a separate lab site. `<!-- pubs:compact key ... -->` fills Selected Publications from the bibliography. `<!-- writing:recent -->` adds Recent Writing with up to three published posts.

**A CV-style entry** in any page:

    ::: entry
    2024 – present

    **Title**\
    Place\
    *Note*

    - Bullet
    :::

The first paragraph is the date column; everything after it sits on the right.

## Writing

`/writing/` is always built and always in the navigation. **Essays** lists posts hosted here. **Published Elsewhere** lists posts that link out. Each appears once it has at least one post, newest first. The feed (`/feed.xml`) and its link in every page's head appear once anything is published, and cover both kinds.

**An essay hosted here.** Write `writing/posts/<slug>.md`; the file name is the address (`/writing/<slug>/`).

    ---
    title: Why a medical student is doing a neuroengineering PhD
    date: 2027-01-12
    summary: One sentence, shown on /writing/, on Home and in the feed.
    updated: 2027-02-03        # optional; shown as "updated February 3, 2027"
    draft: true                # optional; drafts show only in the preview
    ---

    The text, in Markdown. Use ## for headings.

The page shows the title, then "January 12, 2027 • 4 min read" (words / 230, rounded up), the text, and Previous and Next links to the neighboring essays by date. Images go in `writing/images/` and are referenced as `/writing/images/name.jpg`. Write it in `drafts/writing/<slug>.md` while it is unfinished: git ignores that folder, and the repository and every file in it are public, so a draft in `writing/posts/` can be read even when it is not built. `./preview.sh` shows drafts. To publish, move the file to `writing/posts/` and delete `draft: true` if you used it.

**A piece published elsewhere.** The same front matter plus `external: <url>` and `outlet: <name>` (both are required together), and no body. It is listed under Published Elsewhere, links to the outlet, and has no page here.

**Related reading.** Use an optional `related` map in either kind of post to link to papers or other pages on this site. See `writing/posts/the-tortilla-gap.md`. Link back to the piece with `/writing/#<slug>`. The extra links stay out of the RSS summary.

The build stops on a date that is not YYYY-MM-DD, an `updated` earlier than `date`, or an `external` without an `outlet` (or the reverse), and lists every problem at once.
