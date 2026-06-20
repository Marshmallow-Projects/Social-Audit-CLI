# Roadmap

This is a working list of planned directions, not a commitment with dates. Contributions
toward any of these are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

## Platform coverage

- [ ] **Twitter/X support** — bio quality, posting frequency, engagement estimate, and
      handle consistency, mirroring the Instagram analyzer.
- [ ] **TikTok support** — bio/link-in-bio audit, posting cadence, and engagement rate
      from public video stats.
- [ ] **Facebook Page support** — about-section completeness and CTA presence, similar to
      the LinkedIn company-page audit.

## Features

- [ ] **Scheduling recommendations** — suggest concrete posting-time/cadence adjustments
      based on the gap between current frequency and the benchmark ranges already used in
      scoring.
- [ ] **Historical tracking** — store audit runs over time (local SQLite) and show
      score trend deltas between runs for the same brand.
- [ ] **HTML export** — a shareable single-file report alongside the existing JSON/PDF
      exports.
- [ ] **Config file support** — persist default keywords, export format, and output
      directory in a `.social-audit.toml` so repeat audits need fewer flags.
- [ ] **Pluggable data providers** — a documented interface for swapping in an
      authenticated data source (e.g. Meta Graph API with your own token) when you have
      legitimate access, instead of relying on best-effort public scraping.

## Non-goals

- Bypassing login walls, CAPTCHAs, or rate limits on any platform. If a platform locks
  down a data point, this project reports it as unavailable rather than working around
  the restriction.
