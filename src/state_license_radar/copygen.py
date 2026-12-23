"""PlusVibe-ready draft generation. Never sends email."""

from __future__ import annotations

from state_license_radar.linter import lint_draft
from state_license_radar.models import EnrichedPractice
from state_license_radar.normalize import first_last_name

STATE_NAMES = {
    "FL": "Florida",
    "TX": "Texas",
    "CA": "California",
}

DRAFT_FIELDS = [
    "email",
    "first_name",
    "last_name",
    "company_name",
    "city",
    "state",
    "phone",
    "website",
    "lane",
    "subject",
    "body",
    "lint_status",
]


def _state_label(code: str) -> str:
    return STATE_NAMES.get(code.upper(), code)


def build_draft(practice: EnrichedPractice) -> dict[str, str]:
    record = practice.record
    first, last = first_last_name(record.owner_name)
    if not first:
        first = "there"
    state_name = _state_label(record.state)
    subject = f"How newer med spas in {{{{state}}}} set up booking from day one"
    body = (
        f"Hi {{{{first_name}}}},\n\n"
        f"I put together a short breakdown of how newer med spas in {{{{state}}}} "
        "set up booking, intake, and patient follow-ups from day one without "
        "duct-taping three separate tools together.\n\n"
        f"It covers the first-week workflow we see at practices like {{{{company_name}}}} "
        f"in {{{{city}}}}: one calendar, a simple intake form, and follow-up that "
        "does not live in three inboxes.\n\n"
        "If it would help, I can send the one-pager over.\n\n"
        "Best"
    )
    # Keep a filled preview in lint so generated copy cannot sneak in dashes or source mentions.
    preview_subject = subject.replace("{{state}}", state_name)
    preview_body = (
        body.replace("{{first_name}}", first)
        .replace("{{state}}", state_name)
        .replace("{{company_name}}", record.practice_name)
        .replace("{{city}}", record.city or "your city")
    )
    issues = lint_draft(preview_subject, preview_body) + lint_draft(subject, body)
    return {
        "email": practice.email,
        "first_name": first,
        "last_name": last,
        "company_name": record.practice_name,
        "city": record.city,
        "state": state_name,
        "phone": practice.phone,
        "website": practice.website,
        "lane": practice.lane,
        "subject": subject,
        "body": body,
        "lint_status": "pass" if not issues else "fail",
    }


def generate_drafts(practices: list[EnrichedPractice]) -> list[dict[str, str]]:
    drafts: list[dict[str, str]] = []
    for practice in practices:
        if not practice.email:
            continue
        drafts.append(build_draft(practice))
    return drafts
