"""Split enriched practices into email, free/info, and call lanes."""

from __future__ import annotations

from state_license_radar.models import EnrichedPractice
from state_license_radar.normalize import is_free_email, is_info_email, normalize_email

EMAIL_LANE = "new_practices_email_lane"
FREE_LANE = "free_and_info_lane"
CALL_LANE = "no_website_call_list"


def classify_lane(practice: EnrichedPractice) -> tuple[str, str]:
    email = normalize_email(practice.email)
    website = (practice.website or "").strip()
    phone = (practice.phone or "").strip()
    flags: list[str] = []

    if email:
        if is_free_email(email):
            flags.append("free_mailbox")
        if is_info_email(email):
            flags.append("info_address")
        if flags:
            return FREE_LANE, ",".join(flags)
        return EMAIL_LANE, "custom_domain"

    if phone and not website:
        return CALL_LANE, "phone_no_website"

    return "", "unassigned"


def split_lanes(
    practices: list[EnrichedPractice],
) -> dict[str, list[EnrichedPractice]]:
    buckets: dict[str, list[EnrichedPractice]] = {
        EMAIL_LANE: [],
        FREE_LANE: [],
        CALL_LANE: [],
        "unassigned": [],
    }
    for practice in practices:
        lane, flags = classify_lane(practice)
        practice.lane = lane or "unassigned"
        practice.lane_flags = flags
        buckets[practice.lane].append(practice)
    return buckets
