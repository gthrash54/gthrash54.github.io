"""Tests for build.py, tools/check-site.py and tools/serve.py.

Most tests cover pure functions. SiteBuildTests and ReadBookTests run real pandoc on temporary files.

Run from the repository root:  python3 -m unittest discover -s tests
"""
import contextlib
import datetime as dt
import importlib.util
import io
import re
import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402


def load_tool(name: str, filename: str):
    """Import a script from tools/ (its file name may have a hyphen, so plain import can't)."""
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_site = load_tool("check_site", "check-site.py")
serve = load_tool("serve", "serve.py")

BIB = r"""
@article{thrash2026demo,
  title = {Therapeutic {{Deep Brain Stimulation}} for Restless Legs},
  author = {Thrash, Garrett W. and Wang, Emily and family=Campo, given=Rocio Vazquez, prefix=do, useprefix=true},
  date = {2026-03},
  journaltitle = {Sleep and Breathing},
  volume = {30},
  number = {1},
  pages = {28--35},
  doi = {10.1007/x},
  eprinttype = {pubmed},
  eprint = {41806217}
}
@article{other2025correction,
  title = {Correction to: Something},
  author = {Thrash, Garrett W.},
  date = {2025-12}
}
@online{misfiled2025,
  title = {Not His Paper},
  author = {Someone, Else},
  date = {2025-01}
}
"""


class BibTests(unittest.TestCase):
    def setUp(self):
        self.pubs = build.select_publications(build.parse_bib(BIB))

    def test_selection_drops_errata_and_misfiled(self):
        self.assertEqual(list(self.pubs), ["thrash2026demo"])

    def test_fields_parsed(self):
        e = self.pubs["thrash2026demo"]
        self.assertEqual(e["volume"], "30")
        self.assertEqual(build.pub_date(e), (2026, 3, 0))

    def test_reference_format(self):
        html = build.fmt_pub(self.pubs["thrash2026demo"])
        self.assertIn("<p>2026</p>", html)
        self.assertIn("<strong>Thrash GW</strong>, Wang E, do Campo RV.", html)
        self.assertIn("Therapeutic Deep Brain Stimulation for Restless Legs.", html)
        self.assertIn("<em>Sleep and Breathing</em> 30(1):28–35.", html)
        self.assertIn("https://doi.org/10.1007/x", html)
        self.assertIn("https://pubmed.ncbi.nlm.nih.gov/41806217/", html)

    def test_long_author_lists_are_shortened(self):
        names = " and ".join(f"Author{i}, A" for i in range(20)) + " and Thrash, Garrett W."
        out = build.fmt_authors(names)
        self.assertTrue(out.startswith("Author0 A, Author1 A, Author2 A, …, <strong>Thrash GW</strong>"))


class PublicationPageTests(unittest.TestCase):
    def setUp(self):
        self.pubs = build.select_publications(build.parse_bib(BIB))
        self.article = self.pubs["thrash2026demo"]

    def test_topics_can_overlap_and_untagged_imports_remain_visible(self):
        pubs = {**self.pubs, "recent": dict(self.article, title="Recent article")}
        html = build.publication_list(pubs, {"neuromodulation": ["thrash2026demo"],
                                              "health-policy": ["thrash2026demo"]})
        self.assertIn('data-topics="neuromodulation health-policy"', html)
        self.assertIn('data-topics=""', html)
        self.assertEqual(html.count('class="entry ref"'), 2)
        self.assertIn('data-topic="all"', html)
        self.assertNotIn('data-topic="global-neurosurgery"', html)
        self.assertIn('hidden="hidden"', html.split("</nav>")[0])
        self.assertNotRegex(html.split("</nav>")[1], r'<article[^>]*\shidden\b')

    def test_invalid_topics_and_keys_fail(self):
        for bad in [{"unknown": []}, {"health-policy": ["typo"]}, {"health-policy": "key"}, ["key"]]:
            with self.subTest(bad=bad), self.assertRaises(build.BuildError):
                build.publication_list(self.pubs, bad)

    def test_citation_uses_standard_names_and_only_bibliographic_fields(self):
        entry = dict(self.article, file="unpublished.pdf", note="private note", abstract="draft text")
        bib = build.bibtex(entry)
        self.assertIn("do Campo, Rocio Vazquez", bib)
        self.assertNotIn("family=", bib)
        parsed, = build.parse_bib(bib)
        for key in ("key", "title", "doi", "volume", "pages"):
            self.assertEqual(parsed[key], entry[key])
        self.assertEqual(parsed["journal"], entry["journaltitle"])
        self.assertEqual(parsed["year"], "2026")
        for value in ("unpublished.pdf", "private note", "draft text"):
            self.assertNotIn(value, build.paper_item(entry, []))

    def test_cards_and_detail_pages_share_a_citation_and_verified_links(self):
        article = dict(self.article, thumbnail="outcomes", pmcid="PMC1234", study_code="https://example.org/code")
        card = build.paper_item(article, ["neuromodulation"])
        self.assertIn('class="mini-chart"', card)
        for part in (card, build.paper_header(article)):
            self.assertIn(build.citation(article), part)
            self.assertIn("https://pmc.ncbi.nlm.nih.gov/articles/PMC1234/", part)
            self.assertIn('href="https://example.org/code"', part)
        self.assertNotIn(">Code</a>", build.paper_item(self.article, []))

    def test_explorer_includes_controls_without_repeating_citations(self):
        content = build.publication_list(self.pubs, {"health-policy": list(self.pubs)})
        for control in ('type="search"', 'data-view="cards"', 'data-view="list"', 'class="copy-bib"'):
            self.assertIn(control, content)
        self.assertEqual(content.count("@article{"), 1)
        self.assertIn("Health Policy", content)
        self.assertIn("publications/filter.js", content)

    def test_public_work_sorted_across_projects_essays_and_papers(self):
        post = build.make_post(Path("recent.md"), {"title": "New essay", "summary": "Text", "date": "2026-05-01"})
        project = build.PAGES / "projects" / "a-tool.md"
        sources = {project: {"released": "2026-04-01", "title": "Tool release"},
                   build.PAGES / "projects" / "undated.md": {"title": "Undated"}}
        work = build.latest_work(self.pubs, [post], sources)
        self.assertLess(work.index("New essay"), work.index("Tool release"))
        self.assertLess(work.index("Tool release"), work.index("Therapeutic"))
        self.assertNotIn("Undated", work)
        self.assertIn('href="/projects/a-tool/"', work)
        self.assertIn("Mar 2026", work)
        sources[project] = {"listed": "2026-04-01", "title": "A tool"}
        self.assertIn("Software", build.latest_work(self.pubs, [], sources))
        sources[project]["listed"] = "approximately May"
        with self.assertRaises(build.BuildError):
            build.latest_work(self.pubs, [], sources)

    def test_source_links_and_pubmed_fallback(self):
        header = build.paper_header(self.article)
        self.assertIn("41806217/#abstract", header)
        self.assertIn("https://doi.org/10.1007/x", header)
        self.assertNotIn("Search PubMed", header)
        header = build.paper_header(dict(self.article, eprint=""))
        self.assertIn("?term=10.1007%2Fx%5Bdoi%5D", header)
        self.assertEqual(header.count('href="https://doi.org/10.1007/x"'), 1)
        self.assertNotIn("41806217", header)

    @unittest.skipUnless(shutil.which("pandoc"), "needs pandoc")
    def test_paper_page_supplies_links_and_rejects_duplicate_sources(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(build, "PAGES", Path(folder)):
            papers = build.PAGES / "publications"
            papers.mkdir()
            (build.PAGES / "home.md").write_text("---\ntitle: Home\ndescription: Home\n---\n"
                                                  "<!-- pubs:compact thrash2026demo -->\n")
            (build.PAGES / "publications.md").write_text("---\ntitle: Publications\ndescription: Papers\n"
                                                          "topics:\n  neuromodulation: [thrash2026demo]\n"
                                                          "---\n<!-- pubs:all -->\n")
            source = "---\npaper: thrash2026demo\ndescription: Review\n---\nBody text.\n"
            (papers / "demo.md").write_text(source)
            args = ("{{heading}}{{body}}", self.pubs, {}, {"css_version": "1", "feed_link": ""})
            outputs, urls = build.build_pages(*args)
            self.assertIn("/publications/demo/", urls)
            for path in ("index.html", "publications/index.html"):
                self.assertIn('href="/publications/demo/"', outputs[path])
            self.assertIn('data-topics="neuromodulation"', outputs["publications/index.html"])
            page = outputs["publications/demo/index.html"]
            self.assertEqual(page.count("<h1"), 1)
            self.assertIn("Therapeutic Deep Brain Stimulation", page)
            self.assertIn("Body text.", page)
            self.assertNotIn("site_url", self.article)
            (papers / "duplicate.md").write_text(source)
            with self.assertRaisesRegex(build.BuildError, "duplicate paper"):
                build.build_pages(*args)


class CompactTests(unittest.TestCase):
    """<!-- pubs:compact ... -->: journal and year, the linked title, the first author."""

    def setUp(self):
        self.pubs = build.select_publications(build.parse_bib(BIB))

    def test_compact_format(self):
        self.assertEqual(
            build.fmt_compact(self.pubs["thrash2026demo"]),
            '<div class="card"><p>Sleep and Breathing • 2026</p>'
            '<p><a href="https://doi.org/10.1007/x">Therapeutic Deep Brain Stimulation for Restless Legs</a></p>'
            '<p><strong>Thrash GW</strong>, et al.</p></div>')

    def test_pubmed_when_there_is_no_doi_and_no_link_without_either(self):
        paper = {**self.pubs["thrash2026demo"]}
        del paper["doi"]
        self.assertIn('<a href="https://pubmed.ncbi.nlm.nih.gov/41806217/">', build.fmt_compact(paper))
        del paper["eprint"]
        self.assertIn("<p>Therapeutic Deep Brain Stimulation for Restless Legs</p>", build.fmt_compact(paper))

    def test_short_author_line(self):
        self.assertEqual(build.short_authors("Thrash, Garrett W."), "<strong>Thrash GW</strong>")
        self.assertEqual(build.short_authors("Sun, Yi and Thrash, Garrett W."), "Sun Y, et al.")
        self.assertEqual(build.short_authors(""), "")

    def test_missing_journal_or_year_fails(self):
        with self.assertRaises(build.BuildError):
            build.fmt_compact({"key": "k", "title": "T", "author": "Thrash, G", "date": "2026"})
        with self.assertRaises(build.BuildError):
            build.fmt_compact({"key": "k", "title": "T", "author": "Thrash, G", "journaltitle": "J"})

    def test_token_lists_newest_first_in_one_stacked_list(self):
        pubs = {**self.pubs, "old2020": {"type": "article", "key": "old2020", "title": "Older",
                                         "author": "Thrash, Garrett W.", "date": "2020", "journaltitle": "Old J"}}
        out = build.expand_tokens("<!-- pubs:compact old2020 thrash2026demo -->", pubs, {}, "test")
        self.assertTrue(out.startswith('<div class="cards">\n<div class="card"><p>Sleep and Breathing • 2026</p>'))
        self.assertLess(out.index("Sleep and Breathing"), out.index("Old J • 2020"))
        self.assertTrue(out.endswith("</div>\n</div>"))

    def test_token_fails_on_unknown_or_missing_keys(self):
        for token in ("<!-- pubs:compact nope -->", "<!-- pubs:compact -->", "<!-- pubs:compactx -->"):
            with self.subTest(token=token), self.assertRaises(build.BuildError):
                build.expand_tokens(token, self.pubs, {}, "test")


class BibEdgeCaseTests(unittest.TestCase):
    def test_pages_without_volume_are_kept(self):
        self.assertEqual(build.fmt_source({"journaltitle": "Stereotact Funct Neurosurg", "pages": "1--19"}),
                         "<em>Stereotact Funct Neurosurg</em>, 1–19")

    def test_tex_escapes_decode_and_unknown_commands_fail(self):
        self.assertEqual(build.plain(r"Mergers \& {Acquisitions}"), "Mergers & Acquisitions")
        with self.assertRaises(build.BuildError):
            build.plain(r"\emph{Drosophila}")

    def test_unsupported_bib_syntax_fails(self):
        with self.assertRaises(build.BuildError):
            build.parse_bib("@article{k, author = {A, B}, title = {A} # {B}}")
        with self.assertRaises(build.BuildError):
            build.parse_bib("@article(k, title = {A})")

    def test_name_forms(self):
        self.assertEqual(build.parse_name("Thrash, Jr., Garrett W."), ("Thrash", "Garrett W.", "", "Jr."))
        self.assertEqual(build.parse_name("Ludwig van Beethoven"), ("Beethoven", "Ludwig", "van", ""))
        self.assertEqual(build.parse_name("{World Health Organization}"), ("World Health Organization", "", "", ""))
        self.assertEqual(build.split_authors("{Smith and Sons} and Thrash, G"), ["{Smith and Sons}", "Thrash, G"])

    def test_only_owner_articles_are_peer_reviewed(self):
        bib = ("@online{pre, title = {Preprint}, author = {Thrash, Garrett W.}, date = {2026}}\n"
               "@article{near, title = {Other}, author = {Thrasher, Bob}, date = {2026}}\n"
               "@article{his, title = {His}, author = {Thrash, Garrett W.}, date = {2026}}\n")
        self.assertEqual(list(build.select_publications(build.parse_bib(bib))), ["his"])


class TokenTests(unittest.TestCase):
    def setUp(self):
        self.pubs = build.select_publications(build.parse_bib(BIB))

    def test_keys_and_counts_expand(self):
        body = "<!-- pubs:keys thrash2026demo -->\n<p>{{pub_count}} papers</p>"
        out = build.expand_tokens(body, self.pubs, {"pub_count": "1"}, "test")
        self.assertIn('class="entry ref"', out)
        self.assertIn("<p>1 papers</p>", out)

    def test_unknown_key_fails_loudly(self):
        with self.assertRaises(build.BuildError):
            build.expand_tokens("<!-- pubs:keys nope -->", self.pubs, {}, "test")

    def test_leftover_token_fails_loudly(self):
        with self.assertRaises(build.BuildError):
            build.expand_tokens("{{typo}}", self.pubs, {}, "test")

    def test_template_requires_every_field(self):
        with self.assertRaises(build.BuildError):
            build.fill_template("{{a}} {{b}}", {"a": "x"})

    def test_inserted_values_are_not_reread_as_tokens(self):
        self.assertEqual(build.fill_template("{{a}}|{{b}}", {"a": "{{b}}", "b": "B"}), "{{b}}|B")

    def test_two_sources_for_one_file_fail(self):
        outputs = {"writing/index.html": "page"}
        with self.assertRaises(build.BuildError):
            build.merge(outputs, {"writing/index.html": "posts"})

    def test_section_tokens_expand(self):
        body = "<p>x</p>\n<!-- writing:recent -->\n\n<!-- commonplace:recent -->"
        sections = {"writing": "<h2>W</h2>", "commonplace": "<h2>C</h2>"}
        self.assertEqual(build.expand_tokens(body, self.pubs, {}, "test", sections),
                         "<p>x</p>\n<h2>W</h2>\n\n<h2>C</h2>")

    def test_section_token_without_a_section_fails(self):
        with self.assertRaises(build.BuildError):
            build.expand_tokens("<!-- writing:recent -->", self.pubs, {}, "writing/posts/x.md")

    def test_malformed_section_tokens_fail(self):
        for token in ("<!-- commonplace:latest -->", "<!-- writing:newest -->"):
            with self.subTest(token=token), self.assertRaises(build.BuildError):
                build.expand_tokens(token, self.pubs, {}, "test", {"writing": "", "commonplace": ""})


class PageTests(unittest.TestCase):
    def test_out_paths(self):
        self.assertEqual(build.out_path("home"), ("index.html", "/"))
        self.assertEqual(build.out_path("404"), ("404.html", "/404.html"))
        self.assertEqual(build.out_path("research"), ("research/index.html", "/research/"))
        self.assertEqual(build.out_path("projects/x"), ("projects/x/index.html", "/projects/x/"))

    def test_nav_always_lists_everything_in_order(self):
        nav = build.nav_html("about")
        self.assertIn('href="/about/" aria-current="page"', nav)
        self.assertEqual(re.findall(r'href="([^"]+)"', nav),
                         ["/research/", "/publications/", "/teaching/", "/writing/", "/about/"])
        self.assertIn('href="/publications/" aria-current="page">Publications', build.nav_html("publications"))
        self.assertIn('href="/teaching/" aria-current="page">Teaching', build.nav_html("teaching"))
        self.assertEqual(build.REDIRECTS["talks.html"][1]["teaching"], "/teaching/")
        self.assertEqual(build.nav_html("").count("aria-current"), 0)

    def test_no_publishing_thresholds(self):
        self.assertFalse(hasattr(build, "WRITING_NAV_AT"))
        self.assertFalse(hasattr(build.cp, "VISIBLE_AT"))

    def test_body_class(self):
        self.assertEqual(build.body_class({"class": "home"}), ' class="home"')
        self.assertEqual(build.body_class({}), "")
        for bad in ("Home", "home page", 'x" onload="y'):
            with self.subTest(bad=bad), self.assertRaises(build.BuildError):
                build.body_class({"class": bad})

    def test_feed_links(self):
        self.assertEqual(build.feed_links(False, False), "")
        self.assertEqual(build.feed_links(True, True).count('rel="alternate"'), 2)
        self.assertIn('href="/commonplace/feed.xml"', build.feed_links(False, True))
        self.assertNotIn('href="/feed.xml"', build.feed_links(False, True))

    def test_feed_items_and_channel(self):
        items = [build.FeedItem("A & B", "https://garrettthrash.com/commonplace/a/", "Sum.", dt.date(2027, 1, 12))]
        rss = ET.fromstring(build.feed_xml("Commonplace", "/commonplace/", "/commonplace/feed.xml", items))
        self.assertEqual(rss.findtext("channel/title"), "Garrett W. Thrash: Commonplace")
        self.assertEqual(rss.findtext("channel/link"), "https://garrettthrash.com/commonplace/")
        self.assertEqual(rss.findtext("channel/item/title"), "A & B")
        self.assertEqual(rss.findtext("channel/item/pubDate"), "Tue, 12 Jan 2027 12:00:00 +0000")

    def test_now_label_and_age(self):
        label, age = build.now_label("2026-10", dt.date(2026, 11, 17))
        self.assertEqual((label, age), ("October 2026", 47))
        with self.assertRaises(build.BuildError):
            build.now_label("Oct 2026", dt.date(2026, 11, 17))

    def test_redirect_points_at_new_address(self):
        html = build.redirect_html("/about/#talks", {"teaching": "/about/#teaching"})
        self.assertIn('content="0; url=/about/#talks"', html)
        self.assertIn('href="https://garrettthrash.com/about/"', html)
        self.assertIn('{"teaching": "/about/#teaching"}[location.hash.slice(1)] || "/about/#talks"', html)

    def test_missing_anchors(self):
        outputs = {"about/index.html": '<h2 id="talks">', "index.html": ""}
        self.assertEqual(build.missing_anchors(outputs, ["/about/#talks", "/", "/about/#gone", "/nope/"]),
                         ["/about/#gone", "/nope/"])


def post(slug: str, date: str, external: str = "", outlet: str = "", updated: str = "",
         draft: bool = False) -> build.Post:
    """A made-up post; its title is its slug with spaces and its summary 'About <slug>.'."""
    return build.Post(path=Path(f"{slug}.md"), slug=slug, title=slug.replace("-", " "), summary=f"About {slug}.",
                      date=dt.date.fromisoformat(date), external=external, outlet=outlet,
                      updated=dt.date.fromisoformat(updated) if updated else None, draft=draft)


def cp_entry(slug: str, added: str) -> build.cp.Entry:
    """A made-up commonplace entry."""
    return build.cp.Entry(slug=slug, title=slug, summary=f"About {slug}.", types=("derivation",),
                          topics=("statistics",), added=dt.date.fromisoformat(added), updated=None,
                          source=Path(f"{slug}.md"))


class HomeSectionTests(unittest.TestCase):
    def test_empty_writing_is_omitted_and_notebook_keeps_its_placeholder(self):
        self.assertEqual(build.writing_recent([]), "")
        self.assertEqual(build.commonplace_recent(()), '<h2 id="commonplace">Commonplace</h2>\n<p>Coming soon.</p>')

    def test_writing_section_shows_the_three_newest(self):
        posts = [post(f"p{i}", f"2027-01-0{i}") for i in range(5, 0, -1)]            # newest first
        html = build.writing_recent(posts)
        self.assertTrue(html.startswith('<h2 id="writing">Recent Writing</h2>\n<div class="cards">'))
        self.assertEqual([s for s in ("p5", "p4", "p3", "p2", "p1") if f"/writing/{s}/" in html], ["p5", "p4", "p3"])
        self.assertIn('<div class="card"><p>January 5, 2027</p><p><a href="/writing/p5/">p5</a></p>'
                      '<p>About p5.</p></div>', html)
        self.assertTrue(html.endswith('<p><a href="/writing/">All writing</a></p>'))

    def test_commonplace_section_shows_the_three_newest(self):
        entries = tuple(cp_entry(f"e{i}", f"2027-01-0{i}") for i in range(1, 6))
        html = build.commonplace_recent(entries)
        self.assertTrue(html.startswith('<h2 id="commonplace">Commonplace</h2>\n<div class="cards">'))
        self.assertEqual([s for s in ("e5", "e4", "e3", "e2", "e1") if f"/commonplace/{s}/" in html], ["e5", "e4", "e3"])
        self.assertIn('<p>Derivation • Jan 2027</p><p><a href="/commonplace/e5/">e5</a></p><p>About e5.</p>', html)
        self.assertTrue(html.endswith('<p><a href="/commonplace/">All entries</a></p>'))


class WritingTests(unittest.TestCase):
    def test_writing_only_displays_populated_sections(self):
        self.assertEqual(build.writing_index([]), "")
        for piece, section in [
            (post("essay", "2027-01-01"), "essays"),
            (post("op-ed", "2027-02-01", "https://example.org/op-ed", "The Outlet"), "published-elsewhere"),
        ]:
            with self.subTest(section=section):
                html = build.writing_index([piece])
                self.assertEqual(re.findall(r'<h2 id="([^"]+)"', html), [section])
                self.assertIn(build.post_card(piece), html)
                self.assertNotIn("Coming soon.", html)

    def test_essays_and_pieces_elsewhere_are_listed_apart(self):
        posts = [post("newer", "2027-03-01"), post("op-ed", "2027-02-01", "https://example.org/op-ed", "The Outlet"),
                 post("older", "2027-01-01")]
        html = build.writing_index(posts)
        essays, elsewhere = html.split('<h2 id="published-elsewhere">')
        self.assertLess(essays.index("/writing/newer/"), essays.index("/writing/older/"))
        self.assertNotIn("op-ed", essays)
        self.assertIn('<p>February 1, 2027</p><p><a href="https://example.org/op-ed">op ed</a></p>'
                      '<p><em>The Outlet</em> • About op-ed.</p>', elsewhere)
        self.assertNotIn("Coming soon.", html)

    def test_reading_time(self):
        def words(n: int) -> str:
            return "<p>" + "word " * n + "</p>"

        self.assertEqual(build.reading_minutes(""), 1)
        self.assertEqual(build.reading_minutes(words(230)), 1)
        self.assertEqual(build.reading_minutes(words(231)), 2)
        self.assertEqual(build.reading_minutes(words(690)), 3)
        hidden = "<!-- " + "note " * 500 + "-->" + '<a href="https://example.org/a/very/long/url">two words</a>'
        self.assertEqual(build.reading_minutes(hidden + words(228)), 1)        # 230 words: the link text counts,
        self.assertEqual(build.reading_minutes(hidden + words(229)), 2)        # comments and tags don't

    def test_meta_line(self):
        self.assertEqual(build.post_meta(post("a", "2027-01-12"), 4), '<p class="meta">January 12, 2027 • 4 min read</p>')
        self.assertEqual(build.post_meta(post("a", "2027-01-12", updated="2027-02-03", draft=True), 1),
                         '<p class="meta">Draft • January 12, 2027 • updated February 3, 2027 • 1 min read</p>')

    def test_previous_and_next_skip_pieces_elsewhere(self):
        first, elsewhere, middle, last = (post("first", "2027-01-01"), post("ext", "2027-01-15", "https://x.org/", "X"),
                                          post("middle", "2027-02-01"), post("last", "2027-03-01"))
        posts = [last, middle, elsewhere, first]                                   # newest first, as built
        self.assertEqual(build.post_nav(middle, posts),
                         '<p class="post-nav">Previous: <a href="/writing/first/">first</a> • '
                         'Next: <a href="/writing/last/">last</a> • <a href="/writing/">All writing</a></p>')
        self.assertNotIn("Previous", build.post_nav(first, posts))
        self.assertNotIn("Next", build.post_nav(last, posts))
        self.assertEqual(build.post_nav(first, [first]), '<p class="post-nav"><a href="/writing/">All writing</a></p>')

    def test_post_front_matter_problems(self):
        good = {"title": "T", "summary": "S", "date": "2027-01-12"}
        self.assertEqual(build.post_problems(good), [])
        self.assertEqual(build.post_problems({**good, "updated": "2027-02-01"}), [])
        self.assertEqual(build.post_problems({"title": "T"}), ["missing `date`", "missing `summary`"])
        self.assertEqual(build.post_problems({**good, "date": "Jan 12", "updated": "soon"}),
                         ["`date` must be YYYY-MM-DD, got 'Jan 12'", "`updated` must be YYYY-MM-DD, got 'soon'"])
        self.assertEqual(build.post_problems({**good, "updated": "2027-01-01"}), ["`updated` is earlier than `date`"])
        self.assertEqual(build.post_problems({**good, "external": "https://x.org/"}),
                         ["`external` and `outlet` go together: give both or neither"])

    def test_related_reading_links(self):
        meta = {"title": "T", "summary": "S", "date": "2027-01-12",
                "related": {"Research & service": "/about/#service"}}
        self.assertFalse(build.post_problems(meta))
        card = build.post_card(build.make_post(Path("op-ed.md"), meta))
        self.assertIn('id="op-ed"', card)
        self.assertIn('href="/about/#service">Research &amp; service</a>', card)
        for url in ["//example.org", "https://example.org", "../drafts/"]:
            self.assertTrue(build.post_problems(dict(meta, related={"Link": url})))

    def test_make_post(self):
        p = build.make_post(Path("a-post.md"), {"title": "T", "summary": "S", "date": "2027-01-12",
                                                "updated": "2027-02-03", "draft": True})
        self.assertEqual((p.slug, p.url, p.updated, p.draft), ("a-post", "/writing/a-post/", dt.date(2027, 2, 3), True))
        ext = build.make_post(Path("x.md"), {"title": "T", "summary": "S", "date": "2027-01-12",
                                             "external": "https://x.org/", "outlet": "X"})
        self.assertEqual((ext.url, ext.updated, ext.draft), ("https://x.org/", None, False))


class ManifestTests(unittest.TestCase):
    def test_prune_removes_only_files_no_longer_built(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = root / "build-manifest.txt"
            build.write_outputs({"a/index.html": "a", "b.html": "b"}, root)
            build.prune_stale({"a/index.html": "a", "b.html": "b"}, manifest, root)
            removed = build.prune_stale({"b.html": "b"}, manifest, root)
            self.assertEqual(removed, ["a/index.html"])
            self.assertFalse((root / "a").exists())
            self.assertTrue((root / "b.html").exists())
            self.assertEqual(manifest.read_text(), "b.html\n")

    def test_prune_never_touches_sources_or_files_outside(self):
        with tempfile.TemporaryDirectory() as tmp:
            outside = Path(tmp) / "outside.html"
            outside.write_text("keep")
            root = Path(tmp) / "site"
            (root / "templates").mkdir(parents=True)
            (root / "templates" / "base.html").write_text("keep")
            (root / "notes.md").write_text("keep")
            manifest = root / "build-manifest.txt"
            manifest.write_text("../outside.html\ntemplates/base.html\nnotes.md\n" + str(outside) + "\n")
            with contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(build.prune_stale({}, manifest, root), [])
            self.assertEqual(err.getvalue().count("left alone"), 4)
            self.assertTrue(outside.exists())
            self.assertTrue((root / "templates" / "base.html").exists())
            self.assertTrue((root / "notes.md").exists())

    def test_prune_rejects_disguised_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "templates").mkdir()
            (root / "templates" / "base.html").write_text("keep")
            (root / "index.html").write_text("fresh")
            manifest = root / "build-manifest.txt"
            manifest.write_text("./templates/base.html\n./index.html\ntemplates//base.html\n")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(build.prune_stale({"index.html": "fresh"}, manifest, root), [])
            self.assertTrue((root / "templates" / "base.html").exists())
            self.assertTrue((root / "index.html").exists())

    def test_commonplace_sources_and_drafts_are_never_pruned(self):
        self.assertFalse(build.prunable("commonplace/entries/x.html"))
        self.assertFalse(build.prunable("drafts/_site/index.html"))
        self.assertTrue(build.prunable("commonplace/index.html"))
        self.assertTrue(build.prunable("commonplace/feed.xml"))

    def test_manifest_paths_with_spaces(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = root / "build-manifest.txt"
            build.write_outputs({"a b/index.html": "x"}, root)
            build.prune_stale({"a b/index.html": "x"}, manifest, root)
            self.assertEqual(build.prune_stale({}, manifest, root), ["a b/index.html"])


class PreviewTests(unittest.TestCase):
    def test_preview_replaces_only_its_own_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            drafts = Path(tmp) / "drafts"
            (drafts / "commonplace").mkdir(parents=True)
            (drafts / "commonplace" / "staged.md").write_text("keep")
            (drafts / "_site").mkdir()
            (drafts / "_site" / "stale.html").write_text("old")
            build.write_preview({"index.html": "new"}, drafts / "_site", drafts)
            self.assertEqual((drafts / "_site" / "index.html").read_text(), "new")
            self.assertFalse((drafts / "_site" / "stale.html").exists())
            self.assertTrue((drafts / "commonplace" / "staged.md").exists())

    def test_preview_refuses_folders_outside_drafts(self):
        with tempfile.TemporaryDirectory() as tmp:
            drafts = Path(tmp) / "drafts"
            (drafts / "commonplace").mkdir(parents=True)
            for out in (drafts, Path(tmp), Path(tmp) / "site", drafts / ".." / "elsewhere"):
                with self.assertRaises(build.BuildError):
                    build.write_preview({"index.html": "x"}, out, drafts)
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), ["drafts"])
            self.assertTrue((drafts / "commonplace").exists())


class CheckSiteTests(unittest.TestCase):
    def test_wording(self):
        problems = check_site.wording_problems("<p>For organisers — and modelling</p>")
        self.assertEqual(len(problems), 3)
        self.assertEqual(check_site.wording_problems("<p>For organizers and modeling</p>"), [])

    def test_staging_comments_are_banned(self):
        self.assertEqual(check_site.wording_problems("<!-- CHECK: is this right? --><p>x</p>"), ["banned 'CHECK:'"])

    def test_commonplace_pages_are_checked_and_the_preview_is_not(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel in ("index.html", "commonplace/index.html", "commonplace/x/index.html",
                        "commonplace/paths/p/index.html", "drafts/_site/index.html"):
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text("")
            found = [p.relative_to(root).as_posix() for p in check_site.site_pages(root)]
            self.assertEqual(found, ["commonplace/index.html", "commonplace/paths/p/index.html",
                                     "commonplace/x/index.html", "index.html"])

    def test_commonplace_feed_must_parse(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "sitemap.xml").write_text("<urlset/>")
            (root / "commonplace").mkdir()
            (root / "commonplace" / "feed.xml").write_text("<rss><channel></rss>")
            problems = check_site.xml_problems(root)
            self.assertEqual(len(problems), 1)
            self.assertTrue(problems[0].startswith("commonplace/feed.xml:"))

    def test_links_and_anchors(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "about").mkdir()
            (root / "about" / "index.html").write_text('<h2 id="talks">Talks</h2>')
            page = root / "index.html"
            ok = check_site.link_problems(page, '<a href="/about/#talks">x</a>', root)
            bad = check_site.link_problems(page, '<a href="/about/#nope">x</a><a href="/gone/">y</a>', root)
            self.assertEqual(ok, [])
            self.assertEqual(len(bad), 2)
            single = check_site.link_problems(page, "<a href='/gone/'>x</a>", root)
            same_site = check_site.link_problems(page, '<a href="https://garrettthrash.com/gone/">x</a>', root)
            self.assertEqual((len(single), len(same_site)), (1, 1))

    def test_duplicate_ids(self):
        problems = check_site.head_problems('<h1 id="a">x</h1><h2 id="a">y</h2>')
        self.assertIn("duplicate id 'a'", problems)


class ServeTests(unittest.TestCase):
    def test_overlay_first_then_repository(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            overlay = root / "drafts" / "_site"
            for rel in ("drafts/_site/index.html", "drafts/_site/commonplace/index.html", "index.html", "style.css"):
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text(rel)
            self.assertEqual(serve.pick("", overlay, root), overlay / "index.html")
            self.assertEqual(serve.pick("commonplace/", overlay, root), overlay / "commonplace" / "index.html")
            self.assertEqual(serve.pick("style.css", overlay, root), root / "style.css")
            self.assertEqual(serve.pick("missing.png", overlay, root), root / "missing.png")
            # A folder without its slash: the server answers with a redirect to add it.
            self.assertEqual(serve.pick("commonplace", overlay, root), overlay / "commonplace")

    def test_unsafe_paths_are_refused(self):
        for bad in ("../secret", "a/../../b", "/etc/passwd"):
            with self.assertRaises(ValueError):
                serve.pick(bad, Path("overlay"), Path("root"))

    def test_port(self):
        self.assertEqual(serve.parse_port([]), 8000)
        self.assertEqual(serve.parse_port(["8001"]), 8001)
        with self.assertRaises(SystemExit):
            serve.parse_port(["eight"])


# ---------- commonplace book fixtures (real pandoc) ---------------------------------------------

def book_index(path_entries: list[str]) -> str:
    """commonplace/index.md for a made-up book: two topics, a reading path if any entries, an intro."""
    paths = (f"paths:\n  - slug: fixture-path\n    title: Fixture Path\n    entries: [{', '.join(path_entries)}]\n"
             if path_entries else "paths: []\n")
    return ("---\ntitle: Commonplace\ndescription: Fixture notes for tests.\ntopics:\n"
            "  - slug: signal-processing\n    title: Signal Processing\n"
            "  - slug: statistics\n    title: Statistics\n" + paths + "---\n\nA fixture introduction.\n")


def entry_source(title: str, added: str, topics: str = "[signal-processing]", kind: str = "note",
                 body: str = "Fixture text.") -> str:
    """The Markdown of a made-up commonplace entry."""
    return (f"---\ntitle: {title}\nsummary: Summary of {title}.\ntype: {kind}\ntopics: {topics}\n"
            f"added: {added}\n---\n\n{body}\n")


def make_book(root: Path, entries: dict[str, str], drafts: dict[str, str] | None = None,
              path_entries: list[str] | None = None) -> tuple[Path, Path, Path]:
    """Write a book under root; return (book folder, published entries folder, drafts folder)."""
    book_dir, entries_dir, drafts_dir = root / "commonplace", root / "commonplace" / "entries", root / "drafts"
    entries_dir.mkdir(parents=True)
    drafts_dir.mkdir()
    (book_dir / "index.md").write_text(book_index(path_entries or []))
    for folder, sources in ((entries_dir, entries), (drafts_dir, drafts or {})):
        for slug, text in sources.items():
            (folder / f"{slug}.md").write_text(text)
    return book_dir, entries_dir, drafts_dir


FAKE_PUBS = {"fixture2027": {"type": "article", "key": "fixture2027", "title": "A fixture article",
                             "author": "Thrash, Garrett W.", "date": "2026", "journaltitle": "Fixture Journal"}}

# A two-page site. Building the real pages too would cost about 4 seconds a build (pandoc starts in
# about 0.2 s, twice per page), on every ./build.sh; test_home_has_the_tokens guards the real Home.
FIXTURE_PAGES = {
    "home.md": "---\ntitle: Home\ndescription: Fixture home.\nheading: false\nclass: home\n---\n\n<h1>Home</h1>\n\n"
               "[All publications](/publications/)\n\n<!-- writing:recent -->\n",
    "research.md": "---\ntitle: Research\ndescription: Fixture research.\nnav: research\n---\n\nText.\n",
}


def post_source(title: str, date: str, words: int = 10, extra: str = "") -> str:
    """The Markdown of a made-up post with `words` words of body text."""
    return f"---\ntitle: {title}\nsummary: Summary of {title}.\ndate: {date}\n{extra}---\n\n" + "word " * words + "\n"


POSTS = {
    "first-essay": post_source("First Essay", "2027-01-01", words=300),
    "second-essay": post_source("Second Essay", "2027-02-01", extra="updated: 2027-02-10\n"),
    "op-ed": post_source("An Op-Ed", "2027-01-15", extra="external: https://example.org/op-ed\noutlet: The Outlet\n"),
    "unfinished": post_source("Unfinished", "2027-03-01", extra="draft: true\n"),
}


THREE = {
    "fixture-a": entry_source("Fixture A", "2027-01-01", body="Math $x^2$ and a citation.\n\n<!-- pubs:keys fixture2027 -->"),
    "fixture-b": entry_source("Fixture B", "2027-01-02", topics="[signal-processing, statistics]", kind="[derivation, code]"),
    "fixture-c": entry_source("Fixture C", "2027-01-03", topics="[statistics]"),
}


@unittest.skipUnless(shutil.which("pandoc"), "needs pandoc")
class ReadBookTests(unittest.TestCase):
    def test_every_problem_is_reported_at_once(self):
        entries = {
            "bad-type": entry_source("Bad type", "2027-01-01", kind="poem"),
            "leftovers": entry_source("Leftovers", "2027-01-01", body="<!-- CHECK: source? -->\n\nSee [[donoghue2020]]."),
            "Bad_Name": entry_source("Bad name", "2027-01-01"),
            "twice": entry_source("Twice", "2027-01-01"),
        }
        drafts = {"twice": entry_source("Twice", "2027-01-01"),
                  "drafty": entry_source("Drafty", "2027-01-01", body="<!-- CHECK: reword -->\n\nText.")}
        with tempfile.TemporaryDirectory() as tmp:
            dirs = make_book(Path(tmp), entries, drafts, path_entries=["twice", "ghost"])
            with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(build.BuildError) as caught:
                build.read_book(True, *dirs)
        message = str(caught.exception)
        for expected in ("bad-type.md: unknown type 'poem'", "leftovers.md: 1 CHECK comment(s)",
                         "leftovers.md: vault wikilinks", "Bad_Name.md: file name 'Bad_Name'",
                         "'twice' is both published", "path 'fixture-path' lists 'ghost', which is not an entry"):
            self.assertIn(expected, message)
        self.assertNotIn("drafty", message)                      # leftovers in a draft only warn
        self.assertIn("drafty.md: 1 CHECK comment(s)", err.getvalue())


@unittest.skipUnless(shutil.which("pandoc"), "needs pandoc")
class SiteBuildTests(unittest.TestCase):
    """The whole build, with real pandoc, run on a two-page fixture site, temporary posts and a temporary book."""

    def build_site(self, entries: dict[str, str], drafts: dict[str, str] | None = None,
                   preview: bool = False, posts: dict[str, str] | None = None) -> tuple[dict[str, str], build.cp.Book | None]:
        """build.build() with the pages, posts, book and bibliography swapped for fixtures."""
        with tempfile.TemporaryDirectory() as tmp, contextlib.ExitStack() as patches:
            book_dir, entries_dir, drafts_dir = make_book(Path(tmp), entries, drafts,
                                                          ["fixture-b", "fixture-a"] if entries else [])
            pages, posts_dir = Path(tmp) / "pages", Path(tmp) / "posts"
            pages.mkdir()
            posts_dir.mkdir()
            for name, text in FIXTURE_PAGES.items():
                (pages / name).write_text(text)
            for slug, text in (posts or {}).items():
                (posts_dir / f"{slug}.md").write_text(text)
            fixtures = {"PAGES": pages, "POSTS": posts_dir, "REDIRECTS": {}, "BOOK": book_dir,
                        "ENTRIES": entries_dir, "DRAFT_ENTRIES": drafts_dir,
                        "DRAFT_POSTS": Path(tmp) / "draft-posts"}   # never the real drafts/writing/
            for name, value in fixtures.items():
                patches.enter_context(mock.patch.object(build, name, value))
            patches.enter_context(mock.patch.object(build, "read_publications", return_value=FAKE_PUBS))
            outputs, _, _, book = build.build(preview)
        return outputs, book

    def test_home_has_the_tokens(self):
        """The fixture Home stands in for the real one, so the real one must keep its tokens and class."""
        home = (ROOT / "pages" / "home.md").read_text(encoding="utf-8")
        for token in ("\n<!-- pubs:compact ", "\n<!-- latest:work -->\n", "<!-- areas:featured -->",
                      "\nclass: home\n", "\nheading: false\n", "\njsonld: true\n"):
            self.assertIn(token, home)
        self.assertLess(home.index("pubs:compact"), home.index("/teaching/"))
        self.assertLess(home.index("latest:work"), home.index("pubs:compact"))
        self.assertIn('href="/cv.pdf"', home)
        self.assertNotIn("commonplace:recent", home)

    def test_companion_links_only_published_posts_in_the_public_build(self):
        page = "---\ntitle: Topic\ndescription: Summary\n---\n\n<!-- writing:post op-ed -->"
        with mock.patch.dict(FIXTURE_PAGES, {"topic.md": page}):
            outputs, _ = self.build_site({}, posts=POSTS)
            self.assertIn('href="https://example.org/op-ed"', outputs["topic/index.html"])
            self.assertNotIn("Unfinished", outputs["topic/index.html"])
            FIXTURE_PAGES["topic.md"] = page.replace("op-ed", "unfinished")
            with self.assertRaises(build.BuildError):
                self.build_site({}, posts=POSTS)

    def test_research_links_keep_their_original_fragments(self):
        html = build.research_fragments("<!-- areas:featured -->")
        for name in ("adaptive-dbs", "neuromodulation", "equity", "neurosurgery", "health-policy"):
            self.assertIn(f'id="{name}"', html)
        self.assertIn('class="loopline"', html)
        self.assertIn('class="mini-chart"', html)
        self.assertNotIn("<!-- figure:", html)

    def test_empty_preview_keeps_writing_out_of_home_and_builds_the_notebook(self):
        outputs, _ = self.build_site({}, preview=True)
        for path in ("writing/index.html", "commonplace/index.html", "commonplace/topics/signal-processing/index.html",
                     "commonplace/topics/statistics/index.html"):
            self.assertIn(path, outputs)
        self.assertEqual(sorted(p for p in outputs if p.endswith("feed.xml")), [])
        self.assertEqual(sorted(p for p in outputs if p.startswith(("commonplace/paths/", "writing/")) and
                                p != "writing/index.html"), [])
        writing = outputs["writing/index.html"]
        self.assertNotIn("Coming soon.", writing)
        self.assertEqual(outputs["commonplace/index.html"].count("<p>Coming soon.</p>"), 2)   # one per topic
        self.assertIn("<p>Coming soon.</p>", outputs["commonplace/topics/statistics/index.html"])
        home = outputs["index.html"]
        self.assertIn('<body class="home">', home)
        self.assertNotIn('id="writing"', home)
        self.assertNotIn('id="commonplace"', home)
        for page in ("index.html", "research/index.html", "writing/index.html", "commonplace/index.html"):
            self.assertIn('<a href="/publications/"', outputs[page])
            self.assertIn('<a href="/writing/"', outputs[page])
            self.assertNotIn('rel="alternate"', outputs[page])               # no feeds to link to
            self.assertIn('class="margin-neurons" aria-hidden="true"', outputs[page])
        self.assertIn("<body>", outputs["research/index.html"])
        for url in ("/writing/", "/commonplace/", "/commonplace/topics/signal-processing/"):
            self.assertIn(f"<loc>https://garrettthrash.com{url}</loc>", outputs["sitemap.xml"])

    def test_local_notebook_preview(self):
        outputs, _ = self.build_site(THREE, preview=True)
        for path in ("commonplace/index.html", "commonplace/paths/fixture-path/index.html", "commonplace/feed.xml",
                     *(f"commonplace/{slug}/index.html" for slug in THREE)):
            self.assertIn(path, outputs)
        self.assertNotIn('<a href="/commonplace/">Commonplace</a>', outputs["research/index.html"])
        self.assertNotIn('<a href="/commonplace/">Commonplace</a>', outputs["index.html"])
        self.assertNotIn('id="commonplace"', outputs["index.html"])
        self.assertIn('href="/commonplace/feed.xml"', outputs["research/index.html"])
        self.assertNotIn('href="/feed.xml"', outputs["research/index.html"])      # no posts, no writing feed
        index = outputs["commonplace/index.html"]
        self.assertIn("<p>A fixture introduction.</p>", index)
        self.assertIn('<p>2 entries</p><p><a href="/commonplace/topics/signal-processing/">', index)
        for heading in ('<h2 id="topics">', '<h2 id="recent">', '<h2 id="paths">'):
            self.assertIn(heading, index)
        topic = outputs["commonplace/topics/statistics/index.html"]
        self.assertLess(topic.index("/commonplace/fixture-c/"), topic.index("/commonplace/fixture-b/"))
        self.assertNotIn("/commonplace/fixture-a/", topic)
        self.assertEqual(len(re.findall(r"<h1[\s>]", topic)), 1)
        feed = ET.fromstring(outputs["commonplace/feed.xml"])
        self.assertEqual([item.findtext("title") for item in feed.iter("item")], ["Fixture C", "Fixture B", "Fixture A"])
        for url in ("/commonplace/", "/commonplace/fixture-a/", "/commonplace/paths/fixture-path/",
                    "/commonplace/topics/statistics/"):
            self.assertIn(f"<loc>https://garrettthrash.com{url}</loc>", outputs["sitemap.xml"])
        page = outputs["commonplace/fixture-a/index.html"]
        self.assertEqual(len(re.findall(r"<h1[\s>]", page)), 1)
        self.assertIn('<a href="/commonplace/topics/signal-processing/">Signal Processing</a>', page)   # breadcrumb
        self.assertIn("Fixture Journal", page)                   # publication tokens work in entries
        self.assertIn("<math", page)                             # math rendered to MathML
        self.assertIn('Previous: <a href="/commonplace/fixture-b/">', page)

    def test_public_site_excludes_local_notebook_even_when_populated(self):
        outputs, book = self.build_site(THREE, {"broken": "---\ntitle: x\n---\n"}, posts=POSTS)
        self.assertIsNone(book)
        for path, body in outputs.items():
            self.assertFalse(path.startswith("commonplace/"), path)
            self.assertNotIn("/commonplace/", body, path)
        self.assertIn('href="/publications/"', outputs["index.html"])
        self.assertIn('href="/feed.xml"', outputs["index.html"])
        self.assertIn("feed.xml", outputs)

    def test_posts_here_and_elsewhere(self):
        outputs, _ = self.build_site({}, posts=POSTS)
        self.assertEqual(sorted(p for p in outputs if p.startswith("writing/")),
                         ["writing/first-essay/index.html", "writing/index.html", "writing/second-essay/index.html"])
        index = outputs["writing/index.html"]
        essays, elsewhere = index.split('<h2 id="published-elsewhere">')
        self.assertLess(essays.index("/writing/second-essay/"), essays.index("/writing/first-essay/"))
        self.assertIn('<a href="https://example.org/op-ed">An Op-Ed</a></p><p><em>The Outlet</em>', elsewhere)
        self.assertNotIn("Unfinished", index)                                      # drafts stay out
        first = outputs["writing/first-essay/index.html"]
        self.assertIn('<p class="meta">January 1, 2027 • 2 min read</p>', first)  # 300 words
        self.assertIn('Next: <a href="/writing/second-essay/">Second Essay</a> • <a href="/writing/">All writing</a>',
                      first)
        second = outputs["writing/second-essay/index.html"]
        self.assertIn('<p class="meta">February 1, 2027 • updated February 10, 2027 • 1 min read</p>', second)
        self.assertIn('Previous: <a href="/writing/first-essay/">First Essay</a>', second)
        feed = ET.fromstring(outputs["feed.xml"])
        self.assertEqual([(i.findtext("title"), i.findtext("link")) for i in feed.iter("item")],
                         [("Second Essay", "https://garrettthrash.com/writing/second-essay/"),
                          ("An Op-Ed", "https://example.org/op-ed"),
                          ("First Essay", "https://garrettthrash.com/writing/first-essay/")])
        self.assertIn('href="/feed.xml"', outputs["research/index.html"])
        self.assertIn("<loc>https://garrettthrash.com/writing/first-essay/</loc>", outputs["sitemap.xml"])
        self.assertIn('<a href="/writing/second-essay/">Second Essay</a>', outputs["index.html"])

    def test_preview_includes_draft_posts(self):
        outputs, _ = self.build_site({}, posts=POSTS, preview=True)
        self.assertIn("Draft • March 1, 2027", outputs["writing/unfinished/index.html"])
        self.assertIn("/writing/unfinished/", outputs["writing/index.html"])

    def test_bad_post_dates_stop_the_build_all_at_once(self):
        bad = {"a": post_source("A", "2027-13-01"), "b": post_source("B", "2027-01-02", extra="updated: 2027-01-01\n")}
        with self.assertRaises(build.BuildError) as caught:
            self.build_site({}, posts=bad)
        message = str(caught.exception)
        self.assertIn("a.md: `date` must be YYYY-MM-DD, got '2027-13-01'", message)
        self.assertIn("b.md: `updated` is earlier than `date`", message)

    def test_preview_shows_a_single_draft(self):
        draft = {"fixture-d": entry_source("Fixture D", "2027-01-04", body="<!-- CHECK: fixture -->\n\nText.")}
        with contextlib.redirect_stderr(io.StringIO()) as err:
            outputs, book = self.build_site({}, draft, preview=True)
        self.assertIn("fixture-d.md: 1 CHECK comment(s)", err.getvalue())
        self.assertIn("Draft • Note", outputs["commonplace/fixture-d/index.html"])
        self.assertNotIn('<a href="/commonplace/">Commonplace</a>', outputs["index.html"])
        self.assertIn("/commonplace/fixture-d/", outputs["commonplace/index.html"])
        self.assertNotIn("/commonplace/fixture-d/", outputs["index.html"])


SNIPPET_ENTRY = ("---\ntitle: Band power\nsummary: One sentence.\ntype: code\ntopics: [signal-processing]\n"
                 "added: 2027-01-12\ndata:\n  source: open\n  name: Fixture data\n  url: https://example.org/data\n"
                 "  license: CC0-1.0\n---\n\n## The question\n\nText.\n\n"
                 "![Caption](/commonplace/snippets/band-power/band-power.png){.snippet-figure}\n\n<!-- snippet:code -->\n")
SNIPPET_CODE = 'x = "a < b"  # comment\nprint(x)\n'


def write_snippet(folder: Path, slug: str = "band-power", code: str = SNIPPET_CODE, figure: bool = True) -> None:
    """A snippet folder holding <slug>.py and, unless figure is False, a stand-in <slug>.png."""
    (folder / slug).mkdir(parents=True)
    (folder / slug / f"{slug}.py").write_text(code)
    if figure:
        (folder / slug / f"{slug}.png").write_bytes(build.PNG_SIGNATURE + b"rest of a PNG")


@unittest.skipUnless(shutil.which("pandoc"), "needs pandoc")
class SnippetBuildTests(unittest.TestCase):
    def test_published_snippet_renders_credit_link_and_highlighted_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            dirs = make_book(Path(tmp), {"band-power": SNIPPET_ENTRY})
            write_snippet(dirs[0] / "snippets")
            book = build.read_book(False, *dirs)
            entry = book.entries[0]
            self.assertEqual(entry.snippet, dirs[0] / "snippets" / "band-power")
            body = build.entry_body(entry, book, FAKE_PUBS)
        self.assertNotIn("snippet:code", body)
        self.assertIn('Data: <a href="https://example.org/data">Fixture data</a> (CC0-1.0).', body)
        self.assertIn('<span class="co"># comment</span>', body)
        self.assertIn("&quot;a &lt; b&quot;", body)            # the code is escaped, not injected
        self.assertIn('download="band-power.py"', body)

    def test_unfinished_published_snippet_stops_the_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            dirs = make_book(Path(tmp), {"band-power": SNIPPET_ENTRY.replace("  license: CC0-1.0\n", "")})
            write_snippet(dirs[0] / "snippets", code="f = 'uh3021.h5'\n", figure=False)
            with self.assertRaises(build.BuildError) as caught:
                build.read_book(False, *dirs)
        for expected in ("`data.license` is required", "study ID", "no figure band-power.png"):
            self.assertIn(expected, str(caught.exception))

    def test_unfinished_draft_snippet_only_warns(self):
        with tempfile.TemporaryDirectory() as tmp:
            dirs = make_book(Path(tmp), {}, {"band-power": SNIPPET_ENTRY.replace("  license: CC0-1.0\n", "")})
            write_snippet(dirs[2] / "snippets", figure=False)
            with contextlib.redirect_stderr(io.StringIO()) as err:
                book = build.read_book(True, *dirs)
        self.assertTrue(book.entries[0].draft)
        self.assertIn("`data.license` is required", err.getvalue())
        self.assertIn("no figure", err.getvalue())

    def test_token_without_code_file_stops_even_a_draft(self):
        with tempfile.TemporaryDirectory() as tmp:
            dirs = make_book(Path(tmp), {}, {"band-power": SNIPPET_ENTRY})
            with self.assertRaises(build.BuildError) as caught:
                build.read_book(True, *dirs)
        self.assertIn("band-power.py", str(caught.exception))

    def test_orphaned_published_folder_stops_the_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            dirs = make_book(Path(tmp), {"band-power": SNIPPET_ENTRY.replace("<!-- snippet:code -->", "")})
            write_snippet(dirs[0] / "snippets")                       # the entry lost its token
            with self.assertRaises(build.BuildError) as caught:
                build.read_book(False, *dirs)
        self.assertIn("snippets/band-power has no published entry", str(caught.exception))

    def test_links_and_fake_figures_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "band-power"
            write_snippet(Path(tmp), figure=False)
            (folder / "band-power.png").write_bytes(b"\x89HDF\r\n")    # a recording renamed .png
            (Path(tmp) / "secret.csv").write_text("x")
            (folder / "band-power-data.csv").symlink_to(Path(tmp) / "secret.csv")
            meta = {"type": "code", "data": {"source": "own", "name": "n"}}
            problems = " ".join(build.snippet_folder_problems(folder, "band-power", meta, "Text."))
        self.assertIn("band-power.png is not a PNG image", problems)
        self.assertIn("band-power-data.csv is a link", problems)

    def test_spaced_token_is_found_and_a_fenced_one_is_not(self):
        with tempfile.TemporaryDirectory() as tmp:
            spaced = SNIPPET_ENTRY.replace("<!-- snippet:code -->", "<!--  snippet:code -->")
            dirs = make_book(Path(tmp), {"band-power": spaced, "example": entry_source(
                "Example", "2027-01-01", body="```\n<!-- snippet:code -->\n```")})
            write_snippet(dirs[0] / "snippets")
            book = build.read_book(False, *dirs)
            by_slug = {e.slug: e for e in book.entries}
            self.assertIsNone(by_slug["example"].snippet)
            self.assertIn("Download band-power.py", build.entry_body(by_slug["band-power"], book, FAKE_PUBS))

    def test_snippet_ids_do_not_clash_with_the_text_code_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            dirs = make_book(Path(tmp), {"band-power": SNIPPET_ENTRY.replace("Text.", "```python\ny = 2\n```")})
            write_snippet(dirs[0] / "snippets")
            book = build.read_book(False, *dirs)
            body = build.entry_body(book.entries[0], book, FAKE_PUBS)
        ids = re.findall(r' id="([^"]+)"', body)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("snippet-cb1", ids)

    def test_a_draft_does_not_vouch_for_a_published_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            dirs = make_book(Path(tmp), {}, {"band-power": SNIPPET_ENTRY})
            write_snippet(dirs[0] / "snippets")                       # published entry deleted, folder left
            write_snippet(dirs[2] / "snippets")
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(build.BuildError) as caught:
                build.read_book(True, *dirs)
        self.assertIn("has no published entry", str(caught.exception))

    def test_linked_folder_wrong_file_contents_and_png_metadata_are_refused(self):
        meta = {"type": "code", "data": {"source": "own", "name": "n"}}
        text = "![C](/commonplace/snippets/band-power/band-power.png)"
        with tempfile.TemporaryDirectory() as tmp:
            real = Path(tmp) / "elsewhere"
            write_snippet(real)
            (Path(tmp) / "snippets").mkdir()
            (Path(tmp) / "snippets" / "band-power").symlink_to(real / "band-power")
            self.assertIn("is a link", build.snippet_folder_problems(Path(tmp) / "snippets" / "band-power",
                                                                       "band-power", meta, text)[0])
            folder = real / "band-power"
            (folder / "band-power-data.csv").write_bytes(b"\x89HDF\r\n\x1a\n\xff\xfe")   # a recording renamed .csv
            (folder / "band-power-data.npy").write_bytes(b"not numpy")
            chunk = b"Title\0Recording uh3021"
            text_chunk = len(chunk).to_bytes(4, "big") + b"tEXt" + chunk + b"\0\0\0\0"
            (folder / "band-power.png").write_bytes(build.PNG_SIGNATURE + text_chunk)
            problems = " ".join(build.snippet_folder_problems(folder, "band-power", meta, text))
        for expected in ("band-power-data.csv is not text", "band-power-data.npy is not a .npy file",
                         "band-power.png metadata: uh3021"):
            self.assertIn(expected, problems)

    def test_highlight_survives_backticks_in_the_code(self):
        html_out = build.highlight('s = "```"\n')
        self.assertIn("```", html_out)
        self.assertIn('class="sourceCode python"', html_out)


class SnippetPreviewTests(unittest.TestCase):
    def test_preview_serves_draft_snippets_at_their_published_address(self):
        with tempfile.TemporaryDirectory() as tmp:
            drafts = Path(tmp) / "drafts"
            snippets = drafts / "commonplace" / "snippets"
            write_snippet(snippets)
            write_snippet(snippets, slug="orphan")                     # no draft entry
            (drafts / "commonplace" / "band-power.md").write_text("Text.\n\n<!-- snippet:code -->\n")
            write_snippet(snippets, slug="tokenless")                   # its draft entry has no token
            (drafts / "commonplace" / "tokenless.md").write_text("Text.\n")
            (snippets / "band-power" / "raw.h5").write_text("x")       # not a name that may be published
            (snippets / "band-power" / "cache").mkdir()
            (snippets / "band-power" / "cache" / "raw.h5").write_text("x")
            (snippets / "band-power" / "link.csv").symlink_to(Path(tmp) / "elsewhere.csv")
            build.write_preview({"index.html": "x"}, drafts / "_site", drafts)
            copied = drafts / "_site" / "commonplace" / "snippets"
            self.assertEqual(sorted(p.name for p in copied.iterdir()), ["band-power"])
            self.assertEqual(sorted(p.name for p in (copied / "band-power").iterdir()), ["band-power.png", "band-power.py"])
            self.assertTrue((snippets / "band-power" / "band-power.py").exists())   # copied, not moved


if __name__ == "__main__":
    unittest.main()
