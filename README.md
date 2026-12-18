# danieldavid.apexdigitallabs.io

[![CI](https://github.com/dan-david/portfolio/actions/workflows/ci.yml/badge.svg)](https://github.com/dan-david/portfolio/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

My personal site: **[danieldavid.apexdigitallabs.io](https://danieldavid.apexdigitallabs.io)**

## Run it

```bash
uv run python serve.py    # http://127.0.0.1:8796
```

`serve.py` is a tiny standard-library server: it serves only `public/`, answers GET and HEAD, and sends strict security
headers (Content-Security-Policy, nosniff, no framing). Any static host works just as well: the site is the `public/` folder.

## How it is checked

- **CI** (GitHub Actions, every push and pull request): ruff lint and format; pytest for the server (no path traversal,
  strict headers).

## Development

```bash
uv sync                      # Python 3.12 and the dev tools, pinned in uv.lock
uv run pre-commit install    # ruff before every commit
uv run ruff check . && uv run ruff format --check .
uv run pytest
```

## License

The code (HTML structure, CSS, JavaScript, `serve.py`) is MIT licensed: reuse it freely.
The text about me is mine: please don't copy it as your own.
