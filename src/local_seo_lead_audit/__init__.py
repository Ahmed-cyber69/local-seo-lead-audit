"""Audit local business websites and rank them as SEO outreach leads."""

from .audit import AuditResult, analyse_html, audit_site, score_lead

__version__ = "0.2.0"
__all__ = ["AuditResult", "analyse_html", "audit_site", "score_lead", "__version__"]
