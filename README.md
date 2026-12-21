# local-seo-lead-audit

Audit a list of local business websites for common SEO problems, detect
whether each site runs WordPress, and rank the businesses as outreach
leads for agencies and freelancers who sell website and local-SEO
improvements.

**Standard library only** — no dependencies, nothing to install beyond
Python 3.10+.

## Why

If you sell web design or local SEO to trades and local services
(plumbers, roofers, electricians, clinics…), the hard part is not
finding businesses — it is knowing which ones actually need help and
are likely to buy. This tool takes a CSV of businesses you already
have (from Google Maps, a directory, your CRM) and tells you:

- Is the website reachable, and how fast does it respond (TTFB)?
- Does it run **WordPress**? (useful if that is your stack)
- What is broken: missing title, missing meta description, no HTTPS,
  no mobile viewport, no schema markup, no H1, slow response?
- A **lead score (0–100) and tier (HOT / WARM / COLD)** that favours
  businesses which are clearly trading (some reviews) but not so
  established that they already have an agency — and whose website has
  fixable problems you can pitch on.

## Install

```bash
git clone https://github.com/Ahmed-cyber69/local-seo-lead-audit.git
cd local-seo-lead-audit
pip install .
```

Or run it without installing:

```bash
PYTHONPATH=src python -m local_seo_lead_audit examples/sample_input.csv
```

## Usage

Prepare a CSV with one business per row:

```csv
name,url,phone,reviews,rating
Example Plumbing,https://example.com,+353 87 000 0000,42,4.3
Example Roofing,https://example.org,+31 6 0000 0000,310,4.8
```

`phone`, `reviews` and `rating` are optional, but review count and
rating make the lead score much more useful.

Run the audit:

```bash
local-seo-lead-audit businesses.csv -o leads.csv
```

Output, ranked by score:

```csv
name,url,phone,reachable,is_wordpress,status_code,ttfb_seconds,title,issues,score,tier,error
Example Plumbing,https://example.com,+353 87 000 0000,True,False,200,0.46,Example Domain,MISSING_META_DESC;NO_SCHEMA;NO_H1,85,HOT,
```

Options:

| Flag | Meaning |
| --- | --- |
| `-o, --output FILE` | Output file (default: stdout) |
| `--format csv\|json` | Output format |
| `--wordpress-only` | Keep only WordPress sites |
| `--workers N` | Parallel fetches (default 8) |
| `--timeout SECONDS` | Per-site timeout (default 15) |

## Issue codes

| Code | Meaning |
| --- | --- |
| `MISSING_TITLE` | No `<title>` tag |
| `MISSING_META_DESC` | No meta description |
| `NO_SSL` | Site served over plain HTTP |
| `SLOW_TTFB` | Time to first byte over 1 second |
| `NO_VIEWPORT` | No mobile viewport meta tag |
| `NO_SCHEMA` | No JSON-LD structured data (important for local SEO) |
| `NO_H1` | No `<h1>` heading |
| `MULTIPLE_H1` | More than one `<h1>` heading |
| `NO_CANONICAL` | No canonical link tag |
| `MISSING_OG_TAGS` | Missing Open Graph title/description (broken-looking social shares) |
| `UNREACHABLE` | Site could not be fetched at all |

## Lead scoring

Base score 40 for a reachable site, then:

- `+25` if the business has fewer than 150 reviews, `+10` if fewer
  than 500 — small enough to need help, established enough to pay.
- `−15` if it has over 2,000 reviews — likely already has an agency.
- `+5` per SEO issue found, capped at `+20` — more to fix, better pitch.
- `+5` if rating is below 4.5 with at least 20 reviews — reputation
  help is an easy conversation starter.

Tiers: **HOT ≥ 70**, **WARM ≥ 45**, otherwise **COLD**.

## Use it as a library

```python
from local_seo_lead_audit import audit_site

result = audit_site("Example Plumbing", "https://example.com", reviews=42, rating=4.3)
print(result.tier, result.score, result.issues)
```

## Development

```bash
python -m unittest discover -s tests
```

Tests run fully offline against HTML fixtures.

## Roadmap

- [ ] Sitemap / robots.txt checks
- [ ] Google Business Profile link detection on the homepage
- [ ] Page-weight and image-alt checks
- [ ] Optional outreach-message draft per lead, based on its top issue

## Contributing

Issues and pull requests are welcome — see
[CONTRIBUTING.md](CONTRIBUTING.md). If you use this tool in your agency
workflow, a star helps other freelancers find it.

## License

[MIT](LICENSE)
