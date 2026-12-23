from __future__ import annotations

from state_license_radar.copygen import build_draft
from state_license_radar.linter import lint_draft, lint_text
from state_license_radar.models import EnrichedPractice, LicenseRecord


def test_linter_flags_emoji_dashes_and_dollar_prices() -> None:
    issues = lint_text("Hello ✨ clinic — intro – priced at $199", "body")
    rules = {issue.rule for issue in issues}
    assert "emoji" in rules
    assert "em_dash" in rules
    assert "en_dash" in rules
    assert "dollar_price" in rules


def test_linter_flags_source_mentions() -> None:
    issues = lint_draft("New filing", "We scraped the state license board and LLC filings.")
    assert any(issue.rule == "forbidden_source_mention" for issue in issues)


def test_generated_draft_passes_linter() -> None:
    practice = EnrichedPractice(
        record=LicenseRecord(
            state="TX",
            source="Texas TDLR",
            license_number="TX1",
            license_type="Cosmo Salon",
            practice_name="Shoal Creek Aesthetics",
            owner_name="Hannah Cole",
            city="Austin",
        ),
        email="hannah@shoalcreekaes.example",
        lane="new_practices_email_lane",
    )
    draft = build_draft(practice)
    assert "{{state}}" in draft["subject"]
    assert "booking, intake, and patient follow-ups" in draft["body"]
    assert draft["lint_status"] == "pass"
    assert lint_draft(draft["subject"], draft["body"]) == []
