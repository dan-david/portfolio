"""The page is well formed, accessible and has nothing that would break the strict CSP."""

import re
from html.parser import HTMLParser
from pathlib import Path

HTML = (Path(__file__).resolve().parents[1] / "public" / "index.html").read_text()


class Collect(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr", "path", "circle", "rect"}

    def __init__(self):
        super().__init__()
        self.stack, self.errors, self.ids, self.links, self.svgs, self.imgs = [], [], [], [], [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "a" and "href" in a:
            self.links.append(a["href"])
        if tag == "svg":
            self.svgs.append(a)
        if tag == "img":
            self.imgs.append(a)
        if tag not in self.VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if tag in self.VOID:
            return
        if not self.stack or self.stack[-1] != tag:
            self.errors.append(f"unexpected </{tag}> (open: {self.stack[-3:]})")
            if tag in self.stack:
                while self.stack and self.stack.pop() != tag:
                    pass
            return
        self.stack.pop()


def parse():
    p = Collect()
    p.feed(HTML)
    return p


def test_tags_are_balanced():
    p = parse()
    assert not p.errors, p.errors[:5]


def test_ids_are_unique():
    p = parse()
    assert len(p.ids) == len(set(p.ids))


def test_in_page_links_point_somewhere():
    p = parse()
    for href in p.links:
        if href.startswith("#") and href != "#":
            assert href[1:] in p.ids, href


def test_external_links_are_https():
    p = parse()
    for href in p.links:
        if not href.startswith("#"):
            assert href.startswith("https://"), href


def test_decorative_drawings_are_hidden_from_screen_readers():
    p = parse()
    assert p.svgs, "expected the card drawings"
    for svg in p.svgs:
        assert svg.get("aria-hidden") == "true" or svg.get("role") == "img"


def test_basics_for_search_and_phones():
    assert re.search(r'<html lang="en">', HTML)
    assert 'name="viewport"' in HTML
    assert 'name="description"' in HTML


def test_respects_reduced_motion():
    assert "prefers-reduced-motion" in HTML


def test_no_external_scripts():
    assert not re.search(r"<script[^>]+src=", HTML), "scripts must be inline: the CSP allows only 'self' and inline"
