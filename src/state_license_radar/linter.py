"""Copy guardrails for outbound drafts. Draft-only; never sends email."""

from __future__ import annotations

import re
from dataclasses import dataclass

EMOJI_RE = re.compile(
    "["
    "\U0001f300-\U0001faff"
    "\U00002700-\U000027bf"
    "\U0001f1e6-\U0001f1ff"
    "\U00002600-\U000026ff"
    "]+"
)
PRICE_DOLLAR_RE = re.compile(r"\$\s*\d")
FORBIDDEN_PHRASES = (
    "scraping",
    "scraped",
    "scrape",
    "license board",
    "licensing board",
    "state license board",
    "dbpr",
    "tdlr",
    "dca.ca.gov",
    "llc filing",
    "llc filings",
    "secretary of state",
    "public records dump",
)


@dataclass
class LintIssue:
    field: str
    rule: str
    detail: str


def lint_text(text: str, field: str = "body") -> list[LintIssue]:
    issues: list[LintIssue] = []
    value = text or ""
    if EMOJI_RE.search(value):
        issues.append(LintIssue(field, "emoji", "Emoji characters are not allowed."))
    if "—" in value:
        issues.append(LintIssue(field, "em_dash", "Em dashes are not allowed."))
    if "–" in value:
        issues.append(LintIssue(field, "en_dash", "En dashes are not allowed."))
    if PRICE_DOLLAR_RE.search(value):
        issues.append(LintIssue(field, "dollar_price", "Do not put $ before prices."))
    lowered = value.lower()
    for phrase in FORBIDDEN_PHRASES:
        if phrase in lowered:
            issues.append(
                LintIssue(
                    field,
                    "forbidden_source_mention",
                    f"Copy must not mention '{phrase}'.",
                )
            )
    return issues


def lint_draft(subject: str, body: str) -> list[LintIssue]:
    return lint_text(subject, "subject") + lint_text(body, "body")


def lint_drafts(rows: list[dict[str, str]]) -> list[tuple[int, LintIssue]]:
    found: list[tuple[int, LintIssue]] = []
    for idx, row in enumerate(rows, start=1):
        for issue in lint_draft(row.get("subject", ""), row.get("body", "")):
            found.append((idx, issue))
    return found
