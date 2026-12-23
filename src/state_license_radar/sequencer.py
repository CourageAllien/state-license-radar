"""Sequencer-agnostic draft CSV layouts. Draft-only; never sends email."""

from __future__ import annotations

SEQUENCERS = ("instantly", "smartlead", "plusvibe", "generic")
SEQUENCER_CHOICES = SEQUENCERS + ("all",)

# Instantly.ai auto-maps these snake_case headers and treats extra columns as
# custom variables. Column names stay under Instantly's 20-character limit.
INSTANTLY_FIELDS = [
    "email",
    "first_name",
    "last_name",
    "company_name",
    "website",
    "subject",
    "body",
    "city",
    "state",
    "phone",
    "lane",
]

# Smartlead auto-maps email, first_name, last_name, company_name, website,
# phone_number, and location. Remaining columns import as custom fields.
SMARTLEAD_FIELDS = [
    "email",
    "first_name",
    "last_name",
    "company_name",
    "website",
    "phone_number",
    "location",
    "subject",
    "body",
    "city",
    "state",
    "lane",
]

PLUSVIBE_FIELDS = [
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

GENERIC_FIELDS = [
    "email",
    "first_name",
    "last_name",
    "company_name",
    "website",
    "phone",
    "city",
    "state",
    "subject",
    "body",
    "lane",
    "lint_status",
]

SEQUENCER_FIELDS = {
    "instantly": INSTANTLY_FIELDS,
    "smartlead": SMARTLEAD_FIELDS,
    "plusvibe": PLUSVIBE_FIELDS,
    "generic": GENERIC_FIELDS,
}


def resolve_sequencer(value: str | None) -> str:
    key = (value or "instantly").strip().lower()
    if key not in SEQUENCER_CHOICES:
        allowed = ", ".join(SEQUENCER_CHOICES)
        raise ValueError(f"Unsupported sequencer '{value}'. Use one of: {allowed}.")
    return key


def fields_for(sequencer: str) -> list[str]:
    return list(SEQUENCER_FIELDS[resolve_sequencer(sequencer)])


def _location(draft: dict[str, str]) -> str:
    city = (draft.get("city") or "").strip()
    state = (draft.get("state") or "").strip()
    if city and state:
        return f"{city}, {state}"
    return city or state


def format_draft(draft: dict[str, str], sequencer: str) -> dict[str, str]:
    sequencer = resolve_sequencer(sequencer)
    if sequencer == "all":
        raise ValueError("format_draft() needs a single sequencer, not 'all'.")
    row = {
        "email": draft.get("email", ""),
        "first_name": draft.get("first_name", ""),
        "last_name": draft.get("last_name", ""),
        "company_name": draft.get("company_name", ""),
        "website": draft.get("website", ""),
        "subject": draft.get("subject", ""),
        "body": draft.get("body", ""),
        "city": draft.get("city", ""),
        "state": draft.get("state", ""),
        "phone": draft.get("phone", ""),
        "phone_number": draft.get("phone", ""),
        "location": _location(draft),
        "lane": draft.get("lane", ""),
        "lint_status": draft.get("lint_status", ""),
    }
    return {field: row.get(field, "") for field in fields_for(sequencer)}


def format_drafts(drafts: list[dict[str, str]], sequencer: str) -> list[dict[str, str]]:
    sequencer = resolve_sequencer(sequencer)
    if sequencer == "all":
        raise ValueError("format_drafts() needs a single sequencer, not 'all'.")
    return [format_draft(draft, sequencer) for draft in drafts]


def export_targets(sequencer: str) -> list[str]:
    sequencer = resolve_sequencer(sequencer)
    if sequencer == "all":
        return list(SEQUENCERS)
    return [sequencer]
