"""CSV helpers that tolerate official state export quirks."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable, Iterator


def _normalize_header(name: str) -> str:
    return " ".join((name or "").replace("\ufeff", "").strip().lower().split())


def read_csv_rows(path: str | Path) -> list[dict[str, str]]:
    file_path = Path(path)
    with file_path.open("r", encoding="utf-8-sig", newline="") as handle:
        sample = handle.read(4096)
        handle.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",\t|;")
        except csv.Error:
            dialect = csv.excel
        reader = csv.reader(handle, dialect)
        rows = list(reader)
    if not rows:
        return []
    header = rows[0]
    looks_like_header = any(
        any(ch.isalpha() for ch in cell) and not cell.strip().isdigit() for cell in header
    )
    if looks_like_header:
        keys = [_normalize_header(col) or f"col_{idx}" for idx, col in enumerate(header)]
        data_rows = rows[1:]
    else:
        keys = [f"col_{idx}" for idx in range(len(header))]
        data_rows = rows
    parsed: list[dict[str, str]] = []
    for raw in data_rows:
        if not any(cell.strip() for cell in raw):
            continue
        item = {keys[idx]: (raw[idx].strip() if idx < len(raw) else "") for idx in range(len(keys))}
        parsed.append(item)
    return parsed


def get_field(row: dict[str, str], *aliases: str) -> str:
    normalized = {_normalize_header(key): value for key, value in row.items()}
    for alias in aliases:
        key = _normalize_header(alias)
        if key in normalized and normalized[key]:
            return normalized[key]
        # headerless DBPR files use col_N keys
        if alias in row and row[alias]:
            return row[alias]
    return ""


def write_csv(path: str | Path, rows: Iterable[dict[str, str]], fieldnames: list[str]) -> int:
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with file_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in fieldnames})
            count += 1
    return count


def iter_nonempty(rows: Iterator[dict[str, str]]) -> Iterator[dict[str, str]]:
    for row in rows:
        if any((value or "").strip() for value in row.values()):
            yield row
