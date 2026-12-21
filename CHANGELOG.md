# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.1.0] - 2026-12-21

### Added
- Initial release.
- Website audit checks: title, meta description, HTTPS, mobile viewport,
  JSON-LD schema, H1, and time to first byte.
- WordPress detection via generator meta, asset paths, and the
  `Link: <.../wp-json/>` response header.
- Lead scoring (0-100) with HOT / WARM / COLD tiers based on review
  count, rating, and number of SEO issues.
- CLI with CSV/JSON output, parallel fetching, and a
  `--wordpress-only` filter.
- Offline unit test suite.
