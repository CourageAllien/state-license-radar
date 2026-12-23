from __future__ import annotations

from pathlib import Path

from state_license_radar.cache import SeenCache
from state_license_radar.models import LicenseRecord


def _record(license_number: str = "CE1234501") -> LicenseRecord:
    return LicenseRecord(
        state="FL",
        source="Florida DBPR",
        license_number=license_number,
        license_type="CE",
        practice_name="Lumen Aesthetics",
        city="Miami",
    )


def test_sqlite_dedup_skips_seen_licenses(tmp_path: Path) -> None:
    cache = SeenCache(tmp_path / "seen.db")
    first = _record()
    second = _record("CE1234502")
    cache.mark(first)
    unseen = cache.filter_new([first, second])
    assert [item.license_number for item in unseen] == ["CE1234502"]
    cache.mark(second)
    assert cache.filter_new([first, second]) == []
    assert cache.count() == 2
    cache.reset()
    assert cache.count() == 0
    cache.close()
