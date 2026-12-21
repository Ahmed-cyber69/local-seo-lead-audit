"""Command-line interface for local-seo-lead-audit.

Reads a CSV of local businesses, audits each website, and writes a
ranked CSV (or JSON) of leads with their SEO issues and lead score.

Input CSV columns:  name,url[,phone,reviews,rating]
Output CSV columns: name,url,phone,reachable,is_wordpress,status_code,
                    ttfb_seconds,title,issues,score,tier,error
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor

from .audit import AuditResult, audit_site

OUTPUT_FIELDS = [
    "name",
    "url",
    "phone",
    "reachable",
    "is_wordpress",
    "status_code",
    "ttfb_seconds",
    "title",
    "issues",
    "score",
    "tier",
    "error",
]


def _to_int(value: str | None) -> int | None:
    try:
        return int(float(value)) if value not in (None, "") else None
    except ValueError:
        return None


def _to_float(value: str | None) -> float | None:
    try:
        return float(value) if value not in (None, "") else None
    except ValueError:
        return None


def read_input(path: str) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    businesses = []
    for row in rows:
        url = (row.get("url") or row.get("website") or "").strip()
        if not url:
            continue
        businesses.append(
            {
                "name": (row.get("name") or "").strip(),
                "url": url,
                "phone": (row.get("phone") or "").strip(),
                "reviews": _to_int(row.get("reviews")),
                "rating": _to_float(row.get("rating")),
            }
        )
    return businesses


def run(businesses: list[dict], *, timeout: float, workers: int) -> list[dict]:
    def _audit(business: dict) -> dict:
        result: AuditResult = audit_site(
            business["name"],
            business["url"],
            reviews=business["reviews"],
            rating=business["rating"],
            timeout=timeout,
        )
        row = result.to_dict()
        row["phone"] = business["phone"]
        return row

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        rows = list(pool.map(_audit, businesses))
    rows.sort(key=lambda r: r["score"], reverse=True)
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="local-seo-lead-audit",
        description=(
            "Audit local business websites for SEO issues, detect WordPress, "
            "and rank them as agency outreach leads."
        ),
    )
    parser.add_argument("input", help="Input CSV with name,url[,phone,reviews,rating]")
    parser.add_argument("-o", "--output", default="-", help="Output file (default: stdout)")
    parser.add_argument("--format", choices=("csv", "json"), default="csv")
    parser.add_argument("--timeout", type=float, default=15.0, help="Per-site timeout seconds")
    parser.add_argument("--workers", type=int, default=8, help="Parallel fetches")
    parser.add_argument(
        "--wordpress-only",
        action="store_true",
        help="Only keep leads whose site runs WordPress",
    )
    parser.add_argument(
        "--min-score",
        type=int,
        default=0,
        help="Only keep leads with a score at or above this value",
    )
    parser.add_argument(
        "--hot-only",
        action="store_true",
        help="Only keep HOT leads (score 70+)",
    )
    args = parser.parse_args(argv)

    businesses = read_input(args.input)
    if not businesses:
        print("No businesses with a URL found in input.", file=sys.stderr)
        return 2

    rows = run(businesses, timeout=args.timeout, workers=args.workers)
    if args.wordpress_only:
        rows = [r for r in rows if r["is_wordpress"]]
    if args.hot_only:
        rows = [r for r in rows if r["tier"] == "HOT"]
    if args.min_score:
        rows = [r for r in rows if r["score"] >= args.min_score]

    out = sys.stdout if args.output == "-" else open(args.output, "w", newline="", encoding="utf-8")
    try:
        if args.format == "json":
            json.dump(rows, out, indent=2, ensure_ascii=False)
            out.write("\n")
        else:
            writer = csv.DictWriter(out, fieldnames=OUTPUT_FIELDS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
    finally:
        if out is not sys.stdout:
            out.close()

    hot = sum(1 for r in rows if r["tier"] == "HOT")
    warm = sum(1 for r in rows if r["tier"] == "WARM")
    print(
        f"Audited {len(rows)} sites: {hot} HOT, {warm} WARM, {len(rows) - hot - warm} COLD",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
