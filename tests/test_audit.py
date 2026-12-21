"""Offline tests — no network access required."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from local_seo_lead_audit.audit import (
    MISSING_META_DESC,
    MISSING_OG_TAGS,
    MISSING_TITLE,
    MULTIPLE_H1,
    NO_CANONICAL,
    NO_H1,
    NO_SCHEMA,
    NO_SSL,
    NO_VIEWPORT,
    analyse_html,
    detect_wordpress,
    score_lead,
)

GOOD_PAGE = """
<!doctype html>
<html><head>
<title>Joe's Plumbing | Galway</title>
<meta name="description" content="Fast local plumbers in Galway.">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="generator" content="WordPress 6.7">
<meta property="og:title" content="Joe's Plumbing | Galway">
<meta property="og:description" content="Fast local plumbers in Galway.">
<link rel="canonical" href="https://example.ie/">
<script type="application/ld+json">{"@type":"LocalBusiness"}</script>
</head><body>
<h1>Joe's Plumbing</h1>
<link rel="stylesheet" href="/wp-content/themes/joe/style.css">
</body></html>
"""

BARE_PAGE = "<html><head></head><body><p>Hello</p></body></html>"


class AnalyseHtmlTests(unittest.TestCase):
    def test_good_wordpress_page_has_no_issues(self):
        result = analyse_html(GOOD_PAGE, "https://example.ie")
        self.assertEqual(result["issues"], [])
        self.assertTrue(result["is_wordpress"])
        self.assertEqual(result["title"], "Joe's Plumbing | Galway")

    def test_bare_http_page_flags_everything(self):
        result = analyse_html(BARE_PAGE, "http://example.ie")
        self.assertEqual(
            set(result["issues"]),
            {MISSING_TITLE, MISSING_META_DESC, NO_SSL, NO_VIEWPORT, NO_SCHEMA, NO_H1,
             NO_CANONICAL, MISSING_OG_TAGS},
        )
        self.assertFalse(result["is_wordpress"])

    def test_wordpress_detection_via_link_header(self):
        headers = {"Link": '<https://example.ie/wp-json/>; rel="https://api.w.org/"'}
        self.assertTrue(detect_wordpress("<html></html>", headers))

    def test_multiple_h1_flagged(self):
        page = GOOD_PAGE.replace("</body>", "<h1>Second heading</h1></body>")
        result = analyse_html(page, "https://example.ie")
        self.assertEqual(result["issues"], [MULTIPLE_H1])

    def test_partial_og_tags_flagged(self):
        page = GOOD_PAGE.replace(
            '<meta property="og:description" content="Fast local plumbers in Galway.">', ""
        )
        result = analyse_html(page, "https://example.ie")
        self.assertEqual(result["issues"], [MISSING_OG_TAGS])

    def test_malformed_html_does_not_crash(self):
        result = analyse_html("<html><head><title>Oops", "https://example.ie")
        self.assertIn("title", result)


class ScoreLeadTests(unittest.TestCase):
    def test_unreachable_scores_zero(self):
        self.assertEqual(score_lead(reachable=False, issues=["UNREACHABLE"]), (0, "COLD"))

    def test_small_business_with_issues_is_hot(self):
        score, tier = score_lead(
            reachable=True,
            issues=[MISSING_META_DESC, NO_SCHEMA, NO_H1, NO_VIEWPORT],
            reviews=40,
            rating=4.2,
        )
        self.assertGreaterEqual(score, 70)
        self.assertEqual(tier, "HOT")

    def test_huge_established_business_scores_lower(self):
        big, _ = score_lead(reachable=True, issues=[], reviews=5000, rating=4.9)
        small, _ = score_lead(reachable=True, issues=[], reviews=40, rating=4.9)
        self.assertLess(big, small)

    def test_score_is_capped_at_100(self):
        score, _ = score_lead(
            reachable=True,
            issues=["A", "B", "C", "D", "E", "F"],
            reviews=10,
            rating=3.0,
        )
        self.assertLessEqual(score, 100)


if __name__ == "__main__":
    unittest.main()
