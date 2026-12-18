#!/usr/bin/env python3
"""Build public/index.html from content/site.toml and templates/.

    uv run python build.py                      # write public/index.html
    uv run python build.py --check              # exit 1 if public/index.html is out of date (used in CI)
    uv run python build.py --content examples/site.toml --out /tmp/index.html

Standard library only. Every value from the content file is HTML-escaped; in the headline, *text* becomes <em>text</em>.
A card's drawing and the [education] table are optional.
"""

import argparse
import html
import re
import sys
import tomllib
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
COLORS = {"o", "b", "y", "g", "k5", "l", "m", "p"}
WIDTHS = {"w4", "w5", "w6", "w7", "w8", "w12"}


class ContentError(ValueError):
    pass


def esc(value) -> str:
    """Escape text content."""
    return html.escape(str(value), quote=False)


def attr(value) -> str:
    """Escape a value placed inside a double-quoted attribute."""
    return html.escape(str(value), quote=True)


def headline(lines: list[str]) -> str:
    return "<br>".join(re.sub(r"\*(.+?)\*", r"<em>\1</em>", esc(line)) for line in lines)


def word_size(word: str) -> str:
    """Font size that keeps one word on a single line inside its card (container query units)."""
    return str(min(24, round(165 / max(len(word), 1), 1)))


def card(c: dict, drawings: Path) -> str:
    for key in ("word", "kicker", "text", "color", "width"):
        if key not in c:
            raise ContentError(f"card {c.get('word', '?')!r} is missing {key!r}")
    if c["color"] not in COLORS:
        raise ContentError(f"card {c['word']!r}: color must be one of {sorted(COLORS)}")
    if c["width"] not in WIDTHS:
        raise ContentError(f"card {c['word']!r}: width must be one of {sorted(WIDTHS)}")
    drawing = ""
    if "drawing" in c:
        svg_file = drawings / f"{c['drawing']}.svg"
        if not re.fullmatch(r"[a-z0-9-]+", c["drawing"]) or not svg_file.is_file():
            raise ContentError(f"card {c['word']!r}: no drawing templates/drawings/{c['drawing']}.svg")
        drawing = f'<svg class="ill" viewBox="0 0 120 120" aria-hidden="true">{svg_file.read_text().strip()}</svg>'
    soon = '<span class="soon">In progress</span>' if c.get("in_progress") else ""
    return (
        f'  <article class="card {c["color"]} {c["width"]}">\n'
        f'    {soon}{drawing}<span class="k">{esc(c["kicker"])}</span>\n'
        f'    <div><div class="word" style="--f:{word_size(c["word"])}cqi">{esc(c["word"])}</div><p>{esc(c["text"])}</p></div>\n'
        "  </article>\n"
    )


def link(item: dict) -> str:
    url = item["url"]
    if not url.startswith("https://"):
        raise ContentError(f"link {item.get('label')!r}: only https:// links are allowed")
    cls = "pill solid" if item.get("primary") else "pill"
    return f'      <a class="{cls}" href="{attr(url)}" rel="me noopener">{esc(item["label"])}</a>\n'


def render(content: dict, templates: Path) -> str:
    site, intro, contact = content["site"], content["intro"], content["contact"]
    edu = content.get("education", {"degree": "", "school": "", "years": "", "summary": "", "courses": []})
    values = {
        "name": esc(site["name"]),
        "initials": attr(site["initials"]),
        "description": attr(site["description"]),
        "robots": '<meta name="robots" content="noindex">\n' if site.get("noindex") else "",
        "year": esc(site["year"]),
        "headline": headline(intro["headline"]),
        "tagline": esc(intro["tagline"]),
        "meta": esc(intro["meta"]),
        "cards": "".join(card(c, templates / "drawings") for c in content["cards"]),
        "degree": esc(edu["degree"]),
        "school": esc(edu["school"]),
        "years": esc(edu["years"]),
        "summary": esc(edu["summary"]),
        "courses": "".join(f"      <li><b>{esc(c['name'])}</b><span>{esc(c['about'])}</span></li>\n" for c in edu["courses"]),
        "contact_heading": esc(contact["heading"]),
        "note": esc(contact["note"]),
        "links": "".join(link(item) for item in contact["links"]),
    }
    return Template((templates / "index.html").read_text()).substitute(values)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--content", type=Path, default=HERE / "content" / "site.toml")
    parser.add_argument("--templates", type=Path, default=HERE / "templates")
    parser.add_argument("--out", type=Path, default=HERE / "public" / "index.html")
    parser.add_argument("--check", action="store_true", help="fail if the output file is not up to date")
    args = parser.parse_args(argv)

    try:
        page = render(tomllib.loads(args.content.read_text()), args.templates)
    except (ContentError, KeyError) as e:
        print(f"content error: {e}", file=sys.stderr)
        return 2
    if args.check:
        if not args.out.is_file() or args.out.read_text() != page:
            print(f"{args.out} is out of date: run `uv run python build.py`", file=sys.stderr)
            return 1
        print(f"{args.out} is up to date")
        return 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page)
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
