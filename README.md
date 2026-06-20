<p align="center">
  <img src="assets/logo.svg" alt="social-audit-cli logo" width="420">
</p>

<h3 align="center">Know exactly why your social presence isn't converting.</h3>

<p align="center">
  <a href="https://github.com/Marshmallow-Projects/Social-Audit-CLI/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/badge/CI-passing-brightgreen"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue"></a>
  <a href="https://pypi.org/project/social-audit-cli/"><img alt="PyPI" src="https://img.shields.io/badge/pip%20install-social--audit--cli-informational"></a>
</p>

`social-audit-cli` audits a brand's public Instagram and LinkedIn presence and scores it
0-100 with a letter grade, category-by-category, with concrete recommendations — the kind
of thing you'd otherwise pay an agency for a slide deck to tell you.

## Install

```bash
pip install social-audit-cli
```

## Quick start

```bash
social-audit audit --instagram glossier --linkedin glossier --demo
```

`--demo` runs entirely offline against realistic sample data — perfect for a first run,
for CI, or for trying the tool before pointing it at a real brand.

## Example output

```
──────────────────────── Social Audit Report — glossier ────────────────────────
                             Instagram — @glossier
┏━━━━━━━━━━━━━━━━━━━━┳━━━━━━━┳━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Category           ┃ Score ┃ Weight ┃ Recommendations                        ┃
┡━━━━━━━━━━━━━━━━━━━━╇━━━━━━━╇━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ Bio Quality        │    94 │    25% │ —                                      │
│ Post Frequency     │   100 │    20% │ —                                      │
│ Engagement Rate    │    55 │    30% │ • Engagement is decent but below the   │
│                    │       │        │ 3-6% range typical of healthy brand    │
│                    │       │        │ accounts — experiment with more direct │
│                    │       │        │ questions/polls in captions.           │
│ Hashtag Analysis   │    88 │    15% │ —                                      │
│ Handle Consistency │   100 │    10% │ —                                      │
└────────────────────┴───────┴────────┴────────────────────────────────────────┘
╭────────────────────────── Instagram Overall Score ───────────────────────────╮
│                                   83 / 100                                   │
╰──────────────────────────────────────────────────────────────────────────────╯

                              LinkedIn — @glossier
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Category                    ┃     Score ┃     Weight ┃ Recommendations       ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━┩
│ About Completeness          │        94 │        30% │ —                     │
│ Post Frequency              │       100 │        20% │ —                     │
│ Follower Tier               │        70 │        20% │ —                     │
│ CTA Present                 │       100 │        30% │ —                     │
└─────────────────────────────┴───────────┴────────────┴───────────────────────┘
╭─────────────────────────── LinkedIn Overall Score ────────────────────────────╮
│                                   92 / 100                                   │
╰──────────────────────────────────────────────────────────────────────────────╯

╭──────────────────────────────────────────────────────────────────────────────╮
│                    Overall Brand Score: 88/100   Grade: B                    │
╰──────────────────────────────────────────────────────────────────────────────╯
```

A matching machine-readable version of this exact run is checked in at
[`examples/sample_output.json`](examples/sample_output.json).

## What it scores

**Instagram**
- Bio quality — length, keyword presence, CTA, link-in-bio
- Post frequency — posts/week over the last 30 days
- Engagement rate — estimated from likes + comments vs. followers
- Hashtag analysis — count, overuse, relevance to your brand keywords
- Handle consistency — how closely your handle matches your brand name / other platforms

**LinkedIn (company page)**
- About section completeness
- Posting frequency
- Follower count, benchmarked against tiers
- CTA presence in the description

Each category scores 0-100. Category scores roll up into a per-platform score, and
platform scores roll up into one overall brand score with a letter grade (A-F).

## Usage

```bash
social-audit audit --instagram <handle> --linkedin <company-slug> [options]
```

| Option | Description |
| --- | --- |
| `--instagram TEXT` | Instagram username to audit |
| `--linkedin TEXT` | LinkedIn company page slug to audit |
| `--brand TEXT` | Display name for the report (defaults to the handle) |
| `--keyword TEXT` | Brand/industry keyword to check for (repeatable) |
| `--demo` | Use deterministic sample data, no network calls |
| `--posts-file PATH` | JSON file supplying post-level likes/comments/dates (see below) |
| `--followers INT` | Manual LinkedIn follower override |
| `--compare-instagram TEXT` | Audit a second brand's Instagram and compare side by side |
| `--compare-linkedin TEXT` | Audit a second brand's LinkedIn and compare side by side |
| `--export [json\|pdf]` | Export the report (repeatable, e.g. `--export json --export pdf`) |
| `--output PATH` | Directory for exports (default `./reports`) |

### Comparing two brands

```bash
social-audit audit --instagram yourbrand --compare-instagram a-competitor --demo
```

### Supplying post-level data

Neither platform exposes like/comment counts or post history through any public,
unauthenticated API anymore (see **Data sources & limitations** below). If you have that
data from an authorized source — your own analytics export, the Graph API with a token
you hold, etc. — feed it in directly for a real engagement-rate score:

```json
{
  "instagram": [
    {"url": "https://instagram.com/p/abc", "caption": "New drop! #launch", "likes": 412, "comments": 38, "posted_at": "2026-06-01"}
  ],
  "linkedin": [
    {"url": "https://linkedin.com/company/acme/posts/1", "caption": "Case study...", "likes": 50, "comments": 5, "posted_at": "2026-06-03"}
  ]
}
```

```bash
social-audit audit --instagram yourbrand --posts-file posts.json
```

## Data sources & limitations

Be skeptical of any tool that claims to pull live Instagram/LinkedIn analytics with "no
auth required" — here's what's actually true and what this CLI does about it:

- **Instagram oEmbed** only ever returns embed HTML/author/thumbnail for a single public
  post URL. It has never exposed bio, followers, or like/comment counts.
- Bio, follower count, and external link come from the same unauthenticated
  `web_profile_info` JSON endpoint instagram.com's own web client uses to render a profile
  — the technique used by long-standing open-source tools like Instaloader. It's not
  logged in and doesn't bypass any wall, but Instagram may still throttle or block it.
- **LinkedIn** shows a login wall for almost everything. What survives in public HTML
  without logging in is the Open Graph title/description — that's what gets parsed for
  the About-section score. Follower count and post history are not available without
  authenticated access.
- This tool does **not** attempt to defeat bot detection — no stealth headers, no proxy
  rotation, no CAPTCHA solving. If a platform blocks the request, you'll see a clear
  warning and a suggestion to use `--demo` or supply your own data via `--posts-file`.

Use `--demo` to evaluate the tool risk-free, and treat live results as best-effort.

## Export

```bash
social-audit audit --instagram yourbrand --demo --export json --export pdf --output ./reports
```

## Built for founders, marketers, and agencies

- **Founders** — get an outside read on your own brand before you brief an agency.
- **Marketers** — turn "our socials feel off" into a scored, prioritized punch list.
- **Agencies** — generate a consistent, presentable audit for every pitch or QBR without
  rebuilding a spreadsheet each time.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Roadmap

See [ROADMAP.md](ROADMAP.md) for planned platform and feature additions.

## License

MIT — see [LICENSE](LICENSE).

---

<p align="center">
  Powered by <a href="https://www.facebook.com/Marshmallow.Projects">Marshmallow.Projects</a> — Business Infrastructure Company | Digital Marketing Services
</p>
