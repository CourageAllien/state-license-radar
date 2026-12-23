"""Base adapter contract for state license sources."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date, timedelta
from pathlib import Path
from typing import Iterable
from urllib.error import URLError
from urllib.request import Request, urlopen

from state_license_radar.csvutil import read_csv_rows
from state_license_radar.models import LicenseRecord
from state_license_radar.normalize import parse_date


class AdapterError(RuntimeError):
    """Raised when a state source cannot be loaded."""


class StateAdapter(ABC):
    state_code: str
    source_name: str
    sample_filename: str
    download_urls: tuple[str, ...] = ()

    def load(
        self,
        *,
        input_csv: str | Path | None = None,
        sample: bool = False,
        fetch: bool = False,
        data_dir: str | Path = "data",
        since_days: int = 120,
        as_of: date | None = None,
    ) -> list[LicenseRecord]:
        as_of = as_of or date.today()
        rows = self._load_rows(
            input_csv=input_csv,
            sample=sample,
            fetch=fetch,
            data_dir=data_dir,
        )
        records = [record for record in (self.parse_row(row) for row in rows) if record]
        return [record for record in records if self.is_recent(record, since_days, as_of)]

    def _load_rows(
        self,
        *,
        input_csv: str | Path | None,
        sample: bool,
        fetch: bool,
        data_dir: str | Path,
    ) -> list[dict[str, str]]:
        if input_csv:
            path = Path(input_csv)
            if not path.exists():
                raise AdapterError(f"Input CSV not found: {path}")
            return read_csv_rows(path)
        if sample or not fetch:
            sample_path = Path(data_dir) / self.sample_filename
            if not sample_path.exists():
                raise AdapterError(f"Sample file not found: {sample_path}")
            return read_csv_rows(sample_path)
        last_error: Exception | None = None
        for url in self.download_urls:
            try:
                downloaded = self._download(url)
                tmp = Path(data_dir) / f".download_{self.state_code.lower()}.csv"
                tmp.write_text(downloaded, encoding="utf-8")
                return read_csv_rows(tmp)
            except Exception as exc:  # noqa: BLE001 - fall back across public URLs
                last_error = exc
        sample_path = Path(data_dir) / self.sample_filename
        if sample_path.exists():
            return read_csv_rows(sample_path)
        raise AdapterError(
            f"{self.source_name} fetch failed and no sample file is available: {last_error}"
        )

    def _download(self, url: str, timeout: int = 20) -> str:
        request = Request(url, headers={"User-Agent": "state-license-radar/0.1"})
        try:
            with urlopen(request, timeout=timeout) as response:  # noqa: S310 - public data URLs
                payload = response.read()
        except URLError as exc:
            raise AdapterError(f"Download failed for {url}: {exc}") from exc
        return payload.decode("utf-8", errors="replace")

    @abstractmethod
    def parse_row(self, row: dict[str, str]) -> LicenseRecord | None:
        raise NotImplementedError

    def is_recent(self, record: LicenseRecord, since_days: int, as_of: date) -> bool:
        window_start = as_of - timedelta(days=since_days)
        original = parse_date(record.original_issue_date)
        effective = parse_date(record.effective_date)
        if original and original >= window_start:
            record.event_type = "issued"
            return True
        if effective and effective >= window_start and original and original < window_start:
            record.event_type = "transferred"
            return True
        if effective and effective >= window_start and not original:
            record.event_type = "issued"
            return True
        # Snapshot exports without dates stay eligible so CSV mode still works.
        if not original and not effective:
            return True
        return False

    def parse_rows(self, rows: Iterable[dict[str, str]]) -> list[LicenseRecord]:
        return [record for record in (self.parse_row(row) for row in rows) if record]
