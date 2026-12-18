# danieldavid.apexdigitallabs.io

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

My personal site: **[danieldavid.apexdigitallabs.io](https://danieldavid.apexdigitallabs.io)**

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
