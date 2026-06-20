# Contributing to social-audit-cli

Thanks for considering a contribution. This project is small on purpose — please keep
PRs focused and avoid introducing new abstractions or dependencies unless they're
clearly needed.

## Setup

```bash
git clone https://github.com/Marshmallow-Projects/Social-Audit-CLI.git
cd Social-Audit-CLI
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## Running the test suite

```bash
pytest
ruff check social_audit tests
```

All new code should be covered by tests in `tests/`. Prefer the `--demo` data fixtures in
`social_audit/demo_data.py` over live network calls — tests must not depend on Instagram
or LinkedIn being reachable or unblocked.

## Project layout

```
social_audit/
  instagram.py    # Instagram fetching + scoring
  linkedin.py     # LinkedIn fetching + scoring
  scoring.py       # shared scoring primitives (grading, weighting, frequency curves)
  models.py        # dataclasses shared across the codebase
  demo_data.py     # deterministic sample data for --demo / tests
  report.py        # Rich terminal rendering
  export.py        # JSON / PDF export
  compare.py       # side-by-side brand comparison
  cli.py           # Click entry point
```

## A note on live data

Instagram and LinkedIn do not offer a stable, fully public API for the data this tool
scores (bio, follower counts, post history, engagement). The fetchers in `instagram.py`
and `linkedin.py` are best-effort against unauthenticated endpoints and will break when
those platforms change their markup or rate-limit harder — that's expected, not a bug to
silently work around with stealthier scraping. If you're fixing a fetcher:

- Don't add headless-browser stealth, proxy rotation, or CAPTCHA-solving.
- Always fail with a clear `DataUnavailableError` rather than returning fabricated data.
- Add or update the corresponding demo fixture so `--demo` and tests stay deterministic.

## Pull requests

1. Fork, branch, and make your change.
2. Add/update tests.
3. Run `pytest` and `ruff check` locally — CI runs both on every PR.
4. Open a PR describing the *why*, not just the *what*.

## Reporting issues

Open a GitHub issue with reproduction steps. For scraping/fetcher breakage, include the
exact command and the error message (these are the most common and most useful reports).
