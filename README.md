# danieldavid.apexdigitallabs.io

[![CI/CD](https://github.com/dan-david/portfolio/actions/workflows/ci.yml/badge.svg)](https://github.com/dan-david/portfolio/actions/workflows/ci.yml)
[![CodeQL](https://github.com/dan-david/portfolio/actions/workflows/codeql.yml/badge.svg)](https://github.com/dan-david/portfolio/actions/workflows/codeql.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/dan-david/portfolio/badge)](https://scorecard.dev/viewer/?uri=github.com/dan-david/portfolio)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

My personal site: **[danieldavid.apexdigitallabs.io](https://danieldavid.apexdigitallabs.io)**

![The top of the site](docs/preview.png)

One static page, no framework: hand-written HTML, CSS and a few lines of JavaScript. The text lives in
[`content/site.toml`](content/site.toml); a small standard-library script ([`build.py`](build.py)) puts it into the
template and writes `public/index.html`.

- **Cards for the ideas I work with** (segmentation, transformers, quantization, agents…), each with a line drawing
  that draws itself when you hover it (SVG `stroke-dashoffset` animation; on touch screens it plays once as the card scrolls into view).
- **Education:** the M.S. in Analytics and the courses that matter for the work.
- **Responsive** down to phone width, with a dark mode that follows the system setting.
- **Accessible motion:** with "reduce motion" switched on, the drawings show complete and nothing animates.
- **Fast:** one HTML file of about 20 KB plus two web fonts; no images to load.

![A card mid-drawing](docs/hover.png)

## Edit the content

```bash
$EDITOR content/site.toml       # name, headline, cards, education, links
uv run python build.py         # writes public/index.html
```

Every value is HTML-escaped; in the headline, `*text*` is highlighted. Cards pick a colour, a width and a drawing from
[`templates/drawings/`](templates/drawings). CI fails if `public/index.html` is not rebuilt after a content change.

## Run it

```bash
uv run python serve.py    # http://127.0.0.1:8796
```

`serve.py` is a tiny standard-library server: it serves only `public/`, answers GET and HEAD, and sends strict security
headers (Content-Security-Policy, nosniff, no framing). Any static host works just as well: the site is the `public/` folder.

## How it is deployed

The server runs on a Mac behind a [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/),
so no port is open to the internet.

- **CI** (GitHub Actions, every push and pull request): ruff lint and format; pytest for the server (no path traversal,
  strict headers, signed deploy hook), the build (escaping, validation, up to date) and for the page (balanced tags, unique ids, working anchors, https links, accessible
  drawings, no external scripts).
- **Security**: CodeQL, OpenSSF Scorecard, gitleaks, zizmor, ruff's bandit rules; every action pinned to a commit SHA.
  See [SECURITY.md](SECURITY.md).
- **CD**: when CI passes on `main`, the Deploy job calls `POST /_deploy` signed with HMAC-SHA256 (the secret is a
  `production` environment secret, available to `main` only), the server pulls the new commit (`deploy/pull.sh`),
  and the job waits until the live page is that commit. A 5-minute pull timer stays as a fallback.

## Development

```bash
uv sync                      # Python 3.12 and the dev tools, pinned in uv.lock
uv run pre-commit install    # ruff and gitleaks before every commit
uv run ruff check . && uv run ruff format --check .
uv run pytest
```

## License

The code (HTML structure, CSS, JavaScript, `serve.py`) is MIT licensed: reuse it freely.
The text about me is mine: please don't copy it as your own.
