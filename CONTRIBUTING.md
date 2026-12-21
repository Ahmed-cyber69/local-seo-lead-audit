# Contributing

Thanks for your interest in improving local-seo-lead-audit.

## Getting started

```bash
git clone https://github.com/Ahmed-cyber69/local-seo-lead-audit.git
cd local-seo-lead-audit
python -m unittest discover -s tests
```

The project is standard-library only. Please keep it that way — zero
dependencies is a feature.

## Guidelines

- Add a test for every behaviour change. Tests must run offline
  (use HTML fixtures, not live websites).
- Keep issue codes stable; add new ones rather than renaming old ones,
  since people build spreadsheets on top of the CSV output.
- Small, focused pull requests are reviewed fastest.

## Reporting bugs

Open an issue with the input row that misbehaves (redact phone numbers),
the output you got, and the output you expected.
