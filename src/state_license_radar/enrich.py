"""Domain, phone, and email enrichment with offline CSV and optional Firecrawl."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from state_license_radar.csvutil import get_field, read_csv_rows
from state_license_radar.models import EnrichedPractice, LicenseRecord
from state_license_radar.normalize import (
    domain_from_email,
    domain_from_url,
    extract_emails,
    extract_phones,
    normalize_city,
    normalize_email,
    normalize_name,
    normalize_phone,
    normalize_zip,
)

FIRECRAWL_SEARCH_URL = "https://api.firecrawl.dev/v2/search"


def load_enrichment_csv(path: str | Path | None) -> list[dict[str, str]]:
    if not path:
        return []
    return read_csv_rows(path)


def _csv_match(record: LicenseRecord, row: dict[str, str]) -> bool:
    name = get_field(row, "practice_name", "name", "business_name")
    if not name or normalize_name(name) != normalize_name(record.practice_name):
        return False
    row_zip = normalize_zip(get_field(row, "zip", "zip_code", "postal_code"))
    rec_zip = normalize_zip(record.zip_code)
    if row_zip and rec_zip:
        return row_zip == rec_zip
    row_city = normalize_city(get_field(row, "city"))
    rec_city = normalize_city(record.city)
    if row_city and rec_city:
        return row_city == rec_city
    return True


def lookup_csv(record: LicenseRecord, rows: list[dict[str, str]]) -> dict[str, str]:
    for row in rows:
        if _csv_match(record, row):
            website = get_field(row, "website", "url", "domain")
            email = get_field(row, "email", "email_address")
            phone = get_field(row, "phone", "telephone")
            return {
                "website": website,
                "email": email,
                "phone": phone,
                "domain": get_field(row, "domain") or domain_from_url(website) or domain_from_email(email),
            }
    return {}


def _firecrawl_search(query: str, api_key: str, timeout: int = 25) -> dict[str, Any]:
    payload = json.dumps(
        {
            "query": query,
            "limit": 5,
            "sources": ["web"],
            "scrapeOptions": {"formats": [{"type": "markdown"}]},
        }
    ).encode("utf-8")
    request = Request(
        FIRECRAWL_SEARCH_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "state-license-radar/0.1",
        },
        method="POST",
    )
    with urlopen(request, timeout=timeout) as response:  # noqa: S310 - official API
        return json.loads(response.read().decode("utf-8"))


def _web_results(payload: dict[str, Any]) -> list[dict[str, Any]]:
    data = payload.get("data")
    if isinstance(data, dict):
        web = data.get("web") or []
        return web if isinstance(web, list) else []
    if isinstance(data, list):
        return data
    return []


def lookup_firecrawl(record: LicenseRecord, api_key: str) -> dict[str, str]:
    query = f"{record.practice_name} {record.city} {record.state} med spa phone email"
    try:
        payload = _firecrawl_search(query, api_key)
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError, OSError):
        return {}
    website = ""
    markdown_chunks: list[str] = []
    for item in _web_results(payload):
        url = str(item.get("url") or "")
        if url and not website and "google." not in url and "yelp." not in url:
            website = url
        markdown_chunks.append(str(item.get("markdown") or item.get("description") or ""))
        markdown_chunks.append(url)
    blob = "\n".join(markdown_chunks)
    emails = extract_emails(blob)
    phones = extract_phones(blob)
    email = emails[0] if emails else ""
    phone = phones[0] if phones else ""
    return {
        "website": website,
        "email": email,
        "phone": phone,
        "domain": domain_from_url(website) or domain_from_email(email),
    }


def enrich_record(
    record: LicenseRecord,
    *,
    csv_rows: list[dict[str, str]] | None = None,
    firecrawl_key: str | None = None,
) -> EnrichedPractice:
    website = record.website
    email = record.email
    phone = record.phone
    domain = domain_from_url(website) or domain_from_email(email)
    source = "license"

    csv_hit = lookup_csv(record, csv_rows or [])
    if csv_hit:
        website = csv_hit.get("website") or website
        email = csv_hit.get("email") or email
        phone = csv_hit.get("phone") or phone
        domain = csv_hit.get("domain") or domain
        source = "csv"

    key = firecrawl_key if firecrawl_key is not None else os.environ.get("FIRECRAWL_API_KEY", "")
    if key and (not website or not email or not phone):
        live = lookup_firecrawl(record, key)
        if live:
            website = website or live.get("website", "")
            email = email or live.get("email", "")
            phone = phone or live.get("phone", "")
            domain = domain or live.get("domain", "")
            source = "firecrawl" if source == "license" else f"{source}+firecrawl"

    email = normalize_email(email)
    phone = normalize_phone(phone) if phone else ""
    if website and "://" not in website and "." in website:
        website = "https://" + website.lstrip("/")
    domain = domain or domain_from_url(website) or domain_from_email(email)
    return EnrichedPractice(
        record=record,
        website=website,
        domain=domain,
        phone=phone,
        email=email,
        enrichment_source=source,
    )
