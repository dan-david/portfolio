"""The page is generated from content/site.toml: escaped, validated and committed up to date."""

import tomllib
from pathlib import Path

import pytest

import build

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"


def content():
    return tomllib.loads((ROOT / "content" / "site.toml").read_text())


def test_committed_page_is_up_to_date():
    assert build.main(["--check"]) == 0


def test_values_are_escaped():
    c = content()
    c["intro"]["tagline"] = "<script>alert(1)</script>"
    c["cards"][0]["text"] = 'a "quoted" & <b>bold</b> claim'
    page = build.render(c, TEMPLATES)
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page
    assert "&lt;b&gt;bold&lt;/b&gt;" in page


def test_headline_emphasis():
    assert build.headline(["Plain", "with *accent*"]) == "Plain<br>with <em>accent</em>"
    assert build.headline(["<i>no</i> *html*"]) == "&lt;i&gt;no&lt;/i&gt; <em>html</em>"


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [("color", "red", "color must be one of"), ("width", "w3", "width must be one of"), ("drawing", "../serve", "no drawing")],
)
def test_bad_cards_are_rejected(field, value, message):
    c = content()
    c["cards"][0][field] = value
    with pytest.raises(build.ContentError, match=message):
        build.render(c, TEMPLATES)


def test_only_https_links():
    c = content()
    c["contact"]["links"][0]["url"] = "javascript:alert(1)"
    with pytest.raises(build.ContentError, match="https"):
        build.render(c, TEMPLATES)


def test_check_fails_when_out_of_date(tmp_path):
    out = tmp_path / "index.html"
    out.write_text("old")
    assert build.main(["--check", "--out", str(out)]) == 1
    assert build.main(["--out", str(out)]) == 0
    assert build.main(["--check", "--out", str(out)]) == 0


def test_example_content_builds_without_personal_data(tmp_path):
    out = tmp_path / "index.html"
    assert build.main(["--content", str(ROOT / "examples" / "site.toml"), "--out", str(out)]) == 0
    page = out.read_text()
    assert "Jane Doe" in page
    personal = tomllib.loads((ROOT / "content" / "site.toml").read_text())["site"]["name"]
    assert personal not in page
