# Security policy

Please report a vulnerability privately through GitHub:
**[Report a vulnerability](https://github.com/dan-david/portfolio/security/advisories/new)**.
Do not open a public issue. I reply within a few days.

## What is checked automatically

| Check | Tool |
|---|---|
| Code scanning (Python, JavaScript, workflows) | [CodeQL](https://codeql.github.com/) |
| Project security practices | [OpenSSF Scorecard](https://scorecard.dev/) |
| Secrets committed by mistake | [gitleaks](https://github.com/gitleaks/gitleaks), plus GitHub secret scanning with push protection |
| Unsafe GitHub Actions patterns | [zizmor](https://github.com/zizmorcore/zizmor) |
| Insecure Python patterns | [ruff](https://docs.astral.sh/ruff/) `S` rules (bandit) |
| Outdated actions | Dependabot (every action is pinned to a commit SHA) |

## Design

- The server serves only `public/`, answers GET and HEAD, and sends a strict Content-Security-Policy.
- The deploy hook accepts only requests signed with HMAC-SHA256 and less than five minutes old. The secret lives in a
  GitHub Actions secret and in a file on the server, never in the repository.
- The server is reachable only through a Cloudflare Tunnel: no port is open on the host.
