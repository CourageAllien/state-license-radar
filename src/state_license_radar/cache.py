"""SQLite cache of license records already processed."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from state_license_radar.models import LicenseRecord


class SeenCache:
    def __init__(self, path: str | Path = "state/seen.db") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path)
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS seen_licenses (
                cache_key TEXT PRIMARY KEY,
                state TEXT NOT NULL,
                license_number TEXT NOT NULL,
                practice_name TEXT,
                first_seen_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL
            )
            """
        )
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "SeenCache":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def has(self, record: LicenseRecord) -> bool:
        cur = self._conn.execute(
            "SELECT 1 FROM seen_licenses WHERE cache_key = ?",
            (record.cache_key,),
        )
        return cur.fetchone() is not None

    def mark(self, record: LicenseRecord) -> None:
        now = datetime.now(timezone.utc).isoformat()
        self._conn.execute(
            """
            INSERT INTO seen_licenses (
                cache_key, state, license_number, practice_name, first_seen_at, last_seen_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(cache_key) DO UPDATE SET
                practice_name = excluded.practice_name,
                last_seen_at = excluded.last_seen_at
            """,
            (
                record.cache_key,
                record.state,
                record.license_number,
                record.practice_name,
                now,
                now,
            ),
        )
        self._conn.commit()

    def filter_new(self, records: list[LicenseRecord], *, include_seen: bool = False) -> list[LicenseRecord]:
        if include_seen:
            return records
        return [record for record in records if not self.has(record)]

    def reset(self) -> None:
        self._conn.execute("DELETE FROM seen_licenses")
        self._conn.commit()

    def count(self) -> int:
        cur = self._conn.execute("SELECT COUNT(*) FROM seen_licenses")
        row = cur.fetchone()
        return int(row[0]) if row else 0
