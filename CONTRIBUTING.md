# Contributing

## Workflow

1. Every change starts from a ticket (Jira project key `PORT`) or a GitHub issue.
2. Branch from `main`: `PORT-12-short-description`.
3. Commit with [Conventional Commits](https://www.conventionalcommits.org/) and the ticket key:
   `feat(site): add a card for local LLMs (PORT-12)`.
4. Open a pull request with the template filled in. `main` accepts changes only through pull requests: no direct pushes,
   no force pushes.
5. The pull request merges when all checks pass. It is squash-merged, so its title becomes the commit on `main` and the
   changelog entry.

Jira links branches, commits and pull requests to the ticket automatically when the key appears in their names
([smart commits](https://support.atlassian.com/jira-software-cloud/docs/process-issues-with-smart-commits/) such as
`PORT-12 #comment ...` also work).

## Checks on every pull request

| Check | What it does |
|---|---|
| Lint and test | `ruff check`, `ruff format --check`, `pytest` (run with uv) |
| PR title | Conventional Commits format |
| Workflow security | zizmor on `.github/workflows` |
| Secret scan | gitleaks over the whole history |
| CodeQL | code scanning for Python, JavaScript and workflows |

Commits on `main` must be signed. GitHub signs squash merges itself.

## Local setup

```bash
uv sync                     # Python 3.12 and the dev tools, from uv.lock
uv run pre-commit install   # ruff, gitleaks and the commit-message format before every commit
uv run pytest
uv run python serve.py      # http://127.0.0.1:8796
```

## Releases

[release-please](https://github.com/googleapis/release-please) reads the Conventional Commit titles on `main`, keeps a
release pull request open with the next version and the changelog, and tags the release when that pull request merges.
Versions follow [Semantic Versioning](https://semver.org/).
