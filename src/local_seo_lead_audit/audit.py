"""Core auditing logic for local-seo-lead-audit.

Fetches a business website, checks it for common local-SEO problems,
detects whether it runs WordPress, and scores it as a sales lead for
agencies and freelancers who sell website/SEO improvements.

Standard library only — no third-party dependencies.
"""

from __future__ import annotations

import re
import ssl
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from html.parser import HTMLParser
from urllib.parse import urlparse

USER_AGENT = (
    "local-seo-lead-audit/0.1 (+https://github.com/; "
    "audits public business websites for SEO issues)"
)

# Issue codes emitted by the audit. Kept stable so CSV consumers can rely on them.
MISSING_TITLE = "MISSING_TITLE"
MISSING_META_DESC = "MISSING_META_DESC"
NO_SSL = "NO_SSL"
SLOW_TTFB = "SLOW_TTFB"
NO_VIEWPORT = "NO_VIEWPORT"
NO_SCHEMA = "NO_SCHEMA"
NO_H1 = "NO_H1"
MULTIPLE_H1 = "MULTIPLE_H1"
NO_CANONICAL = "NO_CANONICAL"
MISSING_OG_TAGS = "MISSING_OG_TAGS"
UNREACHABLE = "UNREACHABLE"

SLOW_TTFB_SECONDS = 1.0


@dataclass
class AuditResult:
    """Result of auditing one website."""

    name: str
    url: str
    reachable: bool = False
    is_wordpress: bool = False
    status_code: int | None = None
    ttfb_seconds: float | None = None
    title: str = ""
    issues: list[str] = field(default_factory=list)
    score: int = 0
    tier: str = "COLD"
    error: str = ""

    def to_dict(self) -> dict:
        data = asdict(self)
        data["issues"] = ";".join(self.issues)
        return data


class _PageParser(HTMLParser):
    """Collects the handful of signals the audit needs from raw HTML."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self._in_title = False
        self.meta_description = ""
        self.has_viewport = False
        self.generator = ""
        self.h1_count = 0
        self.has_schema = False
        self.has_canonical = False
        self.og_tags: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = {k.lower(): (v or "") for k, v in attrs}
        if tag == "title":
            self._in_title = True
        elif tag == "meta":
            name = attr.get("name", "").lower()
            if name == "description":
                self.meta_description = attr.get("content", "").strip()
            elif name == "viewport":
                self.has_viewport = True
            elif name == "generator":
                self.generator = attr.get("content", "")
            prop = attr.get("property", "").lower()
            if prop in ("og:title", "og:description") and attr.get("content", "").strip():
                self.og_tags.add(prop)
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "script" and attr.get("type", "").lower() == "application/ld+json":
            self.has_schema = True
        elif tag == "link" and "canonical" in attr.get("rel", "").lower().split():
            self.has_canonical = bool(attr.get("href", "").strip())

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)

    @property
    def title(self) -> str:
        return " ".join("".join(self.title_parts).split())


def detect_wordpress(html: str, headers: dict[str, str], generator: str = "") -> bool:
    """Heuristics for WordPress detection from page source and headers."""
    if "wordpress" in generator.lower():
        return True
    lowered = html.lower()
    markers = ("/wp-content/", "/wp-includes/", "wp-json", "wp-emoji")
    if any(marker in lowered for marker in markers):
        return True
    link_header = {k.lower(): v for k, v in headers.items()}.get("link", "").lower()
    return "wp-json" in link_header


def analyse_html(html: str, url: str, headers: dict[str, str] | None = None) -> dict:
    """Analyse already-fetched HTML. Pure function — easy to test offline."""
    headers = {k.lower(): v for k, v in (headers or {}).items()}
    parser = _PageParser()
    try:
        parser.feed(html)
    except Exception:
        # Malformed HTML should not crash an audit run; use what we parsed.
        pass

    issues: list[str] = []
    if not parser.title:
        issues.append(MISSING_TITLE)
    if not parser.meta_description:
        issues.append(MISSING_META_DESC)
    if urlparse(url).scheme.lower() != "https":
        issues.append(NO_SSL)
    if not parser.has_viewport:
        issues.append(NO_VIEWPORT)
    if not parser.has_schema:
        issues.append(NO_SCHEMA)
    if parser.h1_count == 0:
        issues.append(NO_H1)
    elif parser.h1_count > 1:
        issues.append(MULTIPLE_H1)
    if not parser.has_canonical:
        issues.append(NO_CANONICAL)
    if parser.og_tags != {"og:title", "og:description"}:
        issues.append(MISSING_OG_TAGS)

    return {
        "title": parser.title,
        "issues": issues,
        "is_wordpress": detect_wordpress(html, headers, parser.generator),
    }


def score_lead(
    *,
    reachable: bool,
    issues: list[str],
    reviews: int | None = None,
    rating: float | None = None,
) -> tuple[int, str]:
    """Score a business as an outreach lead (0–100) and assign a tier.

    The model favours businesses that are clearly trading (some reviews)
    but not so established that they already have an agency, and whose
    website has fixable problems an agency can pitch on.
    """
    if not reachable:
        return 0, "COLD"

    score = 40
    if reviews is not None:
        if reviews < 150:
            score += 25
        elif reviews < 500:
            score += 10
        if reviews > 2000:
            score -= 15
    score += min(len(issues) * 5, 20)
    if rating is not None and reviews is not None and rating < 4.5 and reviews >= 20:
        score += 5

    score = max(0, min(score, 100))
    tier = "HOT" if score >= 70 else "WARM" if score >= 45 else "COLD"
    return score, tier


def fetch(url: str, timeout: float = 15.0) -> tuple[int, str, dict[str, str], float]:
    """Fetch a URL. Returns (status, html, headers, ttfb_seconds)."""
    if not re.match(r"^https?://", url, re.IGNORECASE):
        url = "https://" + url
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    context = ssl.create_default_context()
    start = time.monotonic()
    with urllib.request.urlopen(request, timeout=timeout, context=context) as response:
        ttfb = time.monotonic() - start
        raw = response.read(2_000_000)
        charset = response.headers.get_content_charset() or "utf-8"
        html = raw.decode(charset, errors="replace")
        headers = {k: v for k, v in response.headers.items()}
        return response.status, html, headers, ttfb


def audit_site(
    name: str,
    url: str,
    *,
    reviews: int | None = None,
    rating: float | None = None,
    timeout: float = 15.0,
) -> AuditResult:
    """Audit one business website end to end."""
    result = AuditResult(name=name, url=url)
    try:
        status, html, headers, ttfb = fetch(url, timeout=timeout)
    except (urllib.error.URLError, TimeoutError, ssl.SSLError, ValueError) as exc:
        result.issues = [UNREACHABLE]
        result.error = str(exc)
        result.score, result.tier = score_lead(reachable=False, issues=result.issues)
        return result

    analysis = analyse_html(html, url, headers)
    result.reachable = True
    result.status_code = status
    result.ttfb_seconds = round(ttfb, 3)
    result.title = analysis["title"]
    result.is_wordpress = analysis["is_wordpress"]
    result.issues = analysis["issues"]
    if ttfb > SLOW_TTFB_SECONDS:
        result.issues.append(SLOW_TTFB)
    result.score, result.tier = score_lead(
        reachable=True, issues=result.issues, reviews=reviews, rating=rating
    )
    return result
